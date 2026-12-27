"""R74: peer information at the alert close, paired labels and replay kept separate."""

import copy
import json
import math
import random
import sys
from datetime import date
from pathlib import Path
from statistics import mean
from collections import defaultdict

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R73"))
import study73 as base  # noqa: E402
import study68 as room  # noqa: E402

prev, r, emit = base.prev, base.r, base.emit
PEERS = json.loads((HERE / "peers.json").read_text())
REF = r.CODE + ".SZ"
ARMS = "HTPBX"
assert REF not in PEERS and len(PEERS) == len(set(PEERS))


def iso(x):
    return date.fromisoformat(x).isoformat()


def inputs(folder, rows, meta, audit, older, d0):
    days = sorted([x["date"] for x in rows] + meta["suspensions"])
    assert len(days) == len(set(days))
    market = [x["date"] for x in prev.read("data/calendar.csv")]
    assert days[: len(market)] == market
    audit["files"] = {}
    sources = {}
    for code in [REF] + PEERS:

        def read(api):
            f = folder / f"{code}_{api}.json"
            t = json.loads(f.read_bytes())
            req = t["request"]
            assert req["api_name"] == api and req["params"] == dict(
                ts_code=code, start_date="20150101", end_date="20261225"
            )
            audit["files"][f.name] = dict(
                sha=r.sha(f), utc=t["utc"], request=req, rows=len(t["items"])
            )
            for line in t["items"]:
                x = dict(zip(t["fields"], line, strict=True))
                assert x["ts_code"] == code
                yield iso(x["trade_date"]), x

        def asmap(api):
            pairs = list(read(api))
            assert len(dict(pairs)) == len(pairs)
            return dict(pairs)

        quotes = asmap("daily")
        flows = asmap("moneyflow")
        assert quotes.keys() <= set(days) and max(quotes) == days[-1]
        gaps = {d for d in days if d >= min(quotes) and d not in quotes}
        stops = set()
        if gaps or (folder / f"{code}_suspend_d.json").exists():
            stops = {d for d, z in read("suspend_d") if z["suspend_type"] == "S"}
        assert gaps <= stops, (code, sorted(gaps - stops)[:10])
        if code == REF:
            assert list(sorted(quotes)) == [z["date"] for z in rows]
            for z in rows:
                x = quotes[z["date"]]
                assert x["close"] == z["close"] and x["open"] == z["open"]
            fresh = {}
            for root in (d0, older):
                t = json.loads((root / "provider/daily.json").read_bytes())
                for item in t["items"]:
                    y = dict(zip(t["fields"], item, strict=True))
                    fresh[iso(y["trade_date"])] = y
            assert all(fresh[when] == bar for when, bar in quotes.items())
        bars = {}
        for d, x in quotes.items():
            assert (
                0
                < x["low"]
                <= min(x["open"], x["close"])
                <= max(x["open"], x["close"])
                <= x["high"]
            )
            assert min(x["vol"], x["amount"], x["pre_close"]) > 0
            vals = [
                flows.get(d, {}).get(side + "_" + size + "_amount")
                for side in ("buy", "sell")
                for size in ("lg", "elg")
            ]
            diff = None
            if None not in vals:
                assert all(math.isfinite(v) and v >= 0 for v in vals)
                diff = (sum(vals[:2]) - sum(vals[2:])) * 10
            bars[d] = (x["close"] / x["pre_close"], x["amount"], diff)
        audit["coverage"].append(
            dict(
                code=code,
                start=min(quotes),
                end=max(quotes),
                quotes=len(quotes),
                suspensions=len(gaps),
                flows=len(flows),
                missing_flow=sum(t[2] is None for t in bars.values()),
                extra_flow=len(flows.keys() - quotes.keys()),
                zero_difference=sum(t[2] == 0 for t in bars.values()),
            )
        )
        sources[code] = bars
    return days, sources


def window(bars, days):
    if len(days) != 20 or min(bars) >= days[0] or not all(d in bars for d in days):
        return None
    x = [bars[d] for d in days]
    if any(v[2] is None for v in x[-10:]):
        return None

    def ratio(t):
        return 100 * sum(z[2] for z in t) / sum(z[1] for z in t)

    def ret(t):
        return 100 * (math.prod(z[0] for z in t) - 1)

    return dict(
        ret20=ret(x),
        ret5=ret(x[-5:]),
        prior5=ret(x[-10:-5]),
        flow=ratio(x[-5:]),
        improve=ratio(x[-5:]) - ratio(x[-10:-5]),
    )


def votes(own, peers):
    n = len(peers)
    ok = own is not None and n >= 3
    up = sum(z["ret20"] > 0 for z in peers)
    better = sum(z["improve"] > 0 for z in peers)

    def avg(k):
        return mean(z[k] for z in peers) if n else ""

    def xs(k):
        return own[k] - avg(k) if own and n else ""

    gap = xs("ret5") - xs("prior5") if own and n else ""
    A = int(up * 2 > n) if ok else ""
    F = int(own["improve"] > 0 and better * 2 > n) if ok else ""
    S = int(gap > 0) if ok else ""
    score = A + F + S if ok else ""
    return dict(
        n=n,
        up=up,
        improved=better,
        positive=sum(z["flow"] > 0 for z in peers),
        peer20=avg("ret20"),
        peer5=avg("ret5"),
        peer_flow=avg("flow"),
        peer_improve=avg("improve"),
        own_flow=own["flow"] if own else "",
        own_improve=own["improve"] if own else "",
        xs20=xs("ret20"),
        xs5=xs("ret5"),
        prior_xs=xs("prior5"),
        accel=gap,
        A=A,
        F=F,
        S=S,
        score=score,
        X=int(ok and score >= 2),
    )


def panel(days, sources, watch):
    result = {}
    details = []
    for j, day in enumerate(days):
        if day not in watch:
            continue
        vals = {c: window(b, days[max(0, j - 19) : j + 1]) for c, b in sources.items()}

        def calc(drop=None):
            return votes(vals[REF], [vals[c] for c in PEERS if c != drop and vals[c]])

        result[day] = dict(
            date=day, **calc(), **{"omit_" + c[:6]: calc(c)["X"] for c in PEERS}
        )
        for code, v in vals.items():
            if v:
                details.append(dict(date=day, code=code, **v))
    return result, details


def gated(h, features):
    g = copy.copy(h)
    g.sig = {
        i: dict(v, G=v["G"] and not features[h.dates[i]]["X"]) for i, v in h.sig.items()
    }
    return g


def events(h, days, features, phase, out):
    b = len(h.rows) - 1
    seen = set()
    alerts = []
    opportunities = []
    anchor = {
        z["origin"]: z
        for z in prev.read(room.HERE / f"report/events_{phase}.csv")
        if z["kind"] == "T"
    }
    for i, v in h.sig.items():
        wave, rank = h.ids[i]
        origin = h.dates[i]
        f = features[origin]
        state, k = prev.confirm(h.rows, i, v, b)
        label, j = prev.label(h.rows, i, v["peak"], b)
        pre = days[days.index(origin) - 1]
        z = dict(
            wave=wave,
            rank=rank,
            origin=origin,
            high=h.dates[v["peak"]],
            G=int(v["G"]),
            state=state,
            decision=h.dates[k] if k is not None else "",
            label=label,
            known=h.dates[j] if j is not None else "",
            P=int(base.old.protect(v)),
            late=features[pre]["X"],
            **f,
        )
        alerts.append(z)
        if k is None:
            continue
        y = room.actual(h.rows, k)
        ref = anchor.pop(origin)
        assert ref["decision"] == h.dates[k] and all(
            str(y[key]) == ref[key]
            for key in (
                "opportunity",
                "sale",
                "t_day",
                "t_change",
                "t_net",
                "maturity",
                "hit",
            )
        )
        changes = dict(first=int(wave not in seen), unresolved=int(j is None or j > k))
        seen.add(wave)
        for key in (
            "sale",
            "maturity",
            "observed",
            "best_change",
            "first_lot",
            "opportunity",
            "t_day",
            "t_change",
            "t_net",
            "hit",
        ):
            changes[key] = y[key]
        for key in ("t_change", "t_net"):
            changes["x" + key[1:]] = (0 if z["X"] else y[key]) if y[key] != "" else ""
        opportunities.append(dict(**z, **changes))
    assert not anchor
    waves = []
    for w in h.waves:
        group = [z for z in opportunities if z["wave"] == w["wave"]]
        waves.append(
            dict(
                **w,
                T=len(group),
                skip=sum(z["X"] for z in group),
                allow=sum(not z["X"] for z in group),
                mature=sum(bool(z["maturity"]) for z in group),
            )
        )
    for name, items in (
        ("alerts", alerts),
        ("waves", waves),
        ("decisions", opportunities),
    ):
        emit(out, name + "_" + phase, items)
    return alerts, opportunities


def summary(items, flag):
    blocked = [z for z in items if z[flag] == 1]
    counts = dict(
        total=len(items),
        unknown=sum(z["score"] == "" for z in items),
        skip=len(blocked),
    )
    for label in ("relay", "top", "pending", "timeout"):
        counts[label] = sum(z["label"] == label for z in items)
        counts["skip_" + label] = sum(z["label"] == label for z in blocked)
    if not items or "opportunity" not in items[0]:
        return counts
    assert all(z["maturity"] for z in items)
    t = [z["t_change"] for z in items]
    x = [z["t_change"] if z[flag] != 1 else 0 for z in items]
    return dict(
        **counts,
        win=sum(i > 0 for i in t),
        kept=sum(i > 0 for i in x),
        loss=sum(i < 0 for i in t),
        left=sum(i < 0 for i in x),
        no_lot=sum(not z["opportunity"] for z in items),
        avoid_no_lot=sum(not z["opportunity"] for z in blocked),
        saved=sum(max(0, -z["t_change"]) for z in blocked),
        missed=sum(max(0, z["t_change"]) for z in blocked),
        meanT=mean(t),
        meanX=mean(x),
        increment=mean(x) - mean(t),
        inc_nav=-sum(z["t_net"] for z in blocked) / len(items),
        tailT=base.short_tail(t),
        tailX=base.short_tail(x),
    )


def resample(items):
    groups = defaultdict(list)
    for z in items:
        groups[z["wave"]].append(z["x_change"] - z["t_change"])
    values = [(sum(g), len(g)) for g in groups.values()]

    def avg(seq):
        s, n = zip(*seq)
        return sum(s) / sum(n)

    rng = random.Random(74)
    boot = sorted(avg(rng.choices(values, k=len(values))) for _ in range(5000))
    drop = [avg(values[:i] + values[i + 1 :]) for i in range(len(values))]
    return dict(
        waves=len(groups),
        low=boot[124],
        high=boot[4874],
        omit_min=min(drop),
        omit_max=max(drop),
        positive=sum(x > 0 for x in drop),
    )


def diagnose(alerts, ts, out):
    flags = ["X", "A", "F", "S", "P", "late"] + ["omit_" + c[:6] for c in PEERS]
    emit(
        out,
        "shape",
        [
            dict(scope=name, flag=flag, **summary(data, flag))
            for name, data in [
                ("R", alerts),
                ("firstR", [z for z in alerts if z["rank"] == 1]),
                ("G", [z for z in alerts if z["G"]]),
            ]
            for flag in flags
        ],
    )
    results = []
    ci = []
    for name, subset in [
        ("T", ts),
        ("firstT", [z for z in ts if z["first"]]),
        ("open_label", [z for z in ts if z["unresolved"]]),
        ("complete", [z for z in ts if z["score"] != ""]),
    ]:
        ci.append(dict(scope=name, **resample(subset)))
        for flag in flags:
            results.append(dict(scope=name, flag=flag, **summary(subset, flag)))
    for key in ("P", "score", "label"):
        for val in sorted({z[key] for z in ts}, key=str):
            results.append(
                dict(
                    scope=f"{key}={val}",
                    flag="X",
                    **summary([z for z in ts if z[key] == val], "X"),
                )
            )
    emit(out, "groups", results)
    emit(out, "uncertainty", ci)


def play(h, g, a, b, k, scene, **kw):
    if k == "X":
        return base.replay(g, a, b, "T", scene, **kw)
    return base.replay(h, a, b, k, scene, **kw)


def accounts(h, g, subs, out, audit):
    key = (*base.prior.KEY, "arm")

    def ident(z):
        return tuple(z[f] for f in key)

    def read(name):
        return prev.read(base.HERE / f"report/{name}.csv")

    anchors = {ident(z): z for z in read("accounts")}
    legs = defaultdict(list)
    for z in read("cycles"):
        legs[ident(z)].append(z)

    def same(y, z):
        assert {f: str(v) for f, v in y.items()} == z, (y, z)

    records, cycles, omit, caps, daily = [], [], [], [], []
    for win, start, end, scene, who in anchors:
        if who != "H":
            continue
        a, b = h.idx[start], h.idx[end]
        recent = win == "extended" and start == base.JUL
        for k in ARMS:
            id_ = (win, start, end, scene, k)
            fields = dict(zip(key, id_, strict=True))
            rec, book, path, _, _ = play(h, g, a, b, k, scene)
            if k == "H":
                hold = rec
            z = dict(**fields, **base.relative(rec, hold))
            records.append(z)
            current = [dict(**fields, **leg) for leg in book]
            cycles += current
            if k != "X":
                same(z, anchors[id_])
                audit["anchors"] += 1
                for row, past in zip(current, legs[id_], strict=True):
                    same(row, past)
                    audit["anchor_legs"] += 1
            if k == "X" and win == "extended":
                for j, sub in subs.items():
                    if a <= j < b:
                        assert (
                            base.replay(sub, a, j, "T", scene)[2] == path[: j - a + 1]
                        )
                        audit["prefix"] += 1
            if recent and scene == "base":
                for j, (qty, cash, nav, wallet, pending, gap, watch, _) in enumerate(
                    path, a
                ):
                    daily.append(
                        dict(
                            arm=k,
                            date=h.dates[j],
                            shares=qty,
                            cash=cash / 100,
                            nav=nav / 100,
                            wallet=wallet / 100,
                            open_gap=int(gap is not None),
                            pending=("sell" if pending[1] else "buy")
                            if pending
                            else "",
                            watch=h.dates[watch] if watch is not None else "",
                        )
                    )
            if win == "main" or recent:
                if k == "X" and scene == "base":
                    for x in book:
                        alt = play(h, g, a, b, k, scene, omit=h.idx[x["origin"]])[0]
                        omit.append(
                            dict(
                                **fields,
                                removed=x["origin"],
                                **base.relative(alt, hold),
                            )
                        )
                if k in "HTX":
                    for cap in base.CAPS[:3]:
                        alt, trades, *_ = play(h, g, a, b, k, scene, capital=cap)
                        bench = base.replay(h, a, b, "H", scene, capital=cap)[0]
                        caps.append(
                            dict(
                                **fields,
                                capital=cap,
                                **base.relative(alt, bench),
                                max_order=max(
                                    (max(t["sold"], t["final"] or 0) for t in trades),
                                    default=0,
                                ),
                                sales=" ".join(t["sale"] for t in trades),
                            )
                        )
    for name, items in [
        ("accounts", records),
        ("cycles", cycles),
        ("omit", omit),
        ("capital", caps),
        ("recent", daily),
    ]:
        emit(out, name, items)
    audit.update(accounts=len(records), cycles=len(cycles), omit=len(omit))


def run(older, d, folder, out):
    rows, meta = prev.load(older, d)
    ref = base.HERE / "report/audit.json"
    assert meta == json.loads(ref.read_bytes())["input"]
    audit = dict(
        protocol=r.sha(HERE / "protocol.md"),
        peers=r.sha(HERE / "peers.json"),
        R73=r.sha(ref),
        input=meta,
        coverage=[],
        anchors=0,
        anchor_legs=0,
        prefix=0,
    )
    days, sources = inputs(folder, rows, meta, audit, older, d)
    out.mkdir(exist_ok=True, parents=True)
    h = base.History(rows)
    watch = {h.dates[i] for i in h.sig} | {d for d in days if d >= base.JUL}
    watch.update(days[days.index(day) - 1] for day in list(watch))
    features, detail = panel(days, sources, watch)
    emit(out, "features", list(features.values()))
    emit(out, "components", detail)
    g = gated(h, features)
    subs = {}
    for day, phase in [
        (r.POL["cut"], "cut"),
        (base.CUT, "pre"),
        (r.FREEZE, "freeze"),
        (r.END, "extended"),
    ]:
        b = h.idx[day]
        sub = base.History(rows[: b + 1])
        causal, _ = panel(
            [d for d in days if d <= day],
            {
                c: {t: v for t, v in bars.items() if t <= day}
                for c, bars in sources.items()
            },
            watch,
        )
        assert causal == {t: v for t, v in features.items() if t <= day}
        subs[b] = gated(sub, causal)
        assert subs[b].sig == {i: v for i, v in g.sig.items() if i <= b}
        if phase != "cut":
            alerts, ts = events(sub, days, causal, phase, out)
            if phase == "pre":
                diagnose(alerts, ts, out)
    accounts(h, g, subs, out, audit)
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print({k: v for k, v in audit.items() if k not in ("input", "files")})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(*map(Path, sys.argv[1:]))

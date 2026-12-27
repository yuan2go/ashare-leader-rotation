"""R75. Signal construction is isolated from future shape and execution labels."""

import json
import random
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R74"))
import study74 as old  # noqa: E402

base, r, prev, emit = old.base, old.r, old.prev, old.emit
ARMS = "HTPBXMY"
FLAGS = [
    "Y",
    "M",
    "Epositive",
    "Lpositive",
    "Ebetter",
    "Lbetter",
    "Cbetter",
    "M_level",
    "M_improve",
    "late",
    "P",
    "X",
]
ORDERS = ("L", "E", "C")


def past(name):
    return prev.read(old.HERE / "report" / f"{name}.csv")


def load_bars(folder, source):
    def raw(api):
        t = json.loads(
            (folder / f"{old.REF}_{api}.json").read_text(), parse_float=Decimal
        )
        return {
            old.iso(a[1]): dict(zip(t["fields"], a, strict=True)) for a in t["items"]
        }

    q = raw("daily")
    f = raw("moneyflow")
    assert q.keys() == f.keys() == source.keys()
    bars = {}
    for day, x in q.items():
        z = f[day]
        values = {
            k: Decimal(z[k])
            for k in (
                "buy_lg_amount",
                "sell_lg_amount",
                "buy_elg_amount",
                "sell_elg_amount",
            )
        }
        large = values["buy_lg_amount"] - values["sell_lg_amount"]
        e = values["buy_elg_amount"] - values["sell_elg_amount"]
        assert abs(float((large + e) * 10) - source[day][2]) < 1e-6
        bars[day] = dict(
            amount=Decimal(x["amount"]) / 10,
            L=large,
            E=e,
            C=large + e,
            down=x["close"] < x["pre_close"],
        )
    return bars


def ratio(group, k):
    return sum(z[k] for z in group) * 100 / sum(z["amount"] for z in group)


def rule(combined, extra, change):
    return int(combined > 0 and (extra > 0 or change > 0))


def quadrant(level, change):
    return ("positive" if level > 0 else "nonpositive") + (
        "_up" if change > 0 else "_not_up"
    )


def feature(window):
    ok = len(window) == 10 and all(window)
    rec = dict(available=int(ok))
    for k in ORDERS:
        rec.update(
            {
                k: "",
                "prior_" + k: "",
                "d" + k: "",
                "net_" + k: "",
                "state_" + k: "unknown",
                "down_" + k: "",
                k + "positive": "",
                k + "better": "",
            }
        )
    rec.update(
        down_days="",
        signs="unknown",
        M=0,
        Y=0,
        M_level=0,
        M_improve=0,
        flips="",
        M_flips="",
        min_C="",
        max_C="",
    )
    if not ok:
        return rec
    cur = window[5:]
    down = [x for x in cur if x["down"]]
    rec["down_days"] = len(down)
    for k in ORDERS:
        a, b = ratio(window[:5], k), ratio(cur, k)
        rec.update(
            {
                k: float(b),
                "prior_" + k: float(a),
                "d" + k: float(b - a),
                "net_" + k: float(sum(x[k] for x in cur)),
                "state_" + k: quadrant(b, b - a),
                "down_" + k: float(ratio(down, k)) if down else "",
                k + "positive": int(b > 0),
                k + "better": int(b > a),
            }
        )
    rec["signs"] = "".join("+" if rec[k + "positive"] else "-" for k in ("L", "E"))
    rec["M"] = rec["Cpositive"]
    rec["M_level"] = rec["M"] * rec["Epositive"]
    rec["M_improve"] = rec["M"] * rec["Ebetter"]
    rec["Y"] = rule(rec["C"], rec["E"], rec["dE"])
    # Influence of one day. Keep the previous block intact.
    cvals = []
    flips = 0
    for j in range(5):
        sample = cur[:j] + cur[j + 1 :]
        c = ratio(sample, "C")
        e = ratio(sample, "E")
        cvals.append(c)
        flips += rule(c, e, e - ratio(window[:5], "E")) != rec["Y"]
    rec.update(
        flips=flips,
        M_flips=sum((c > 0) != rec["M"] for c in cvals),
        min_C=float(min(cvals)),
        max_C=float(max(cvals)),
    )
    return rec


def panel(days, bars, peers):
    result = {}
    for j, day in enumerate(days):
        z = feature([bars.get(t) for t in days[max(0, j - 9) : j + 1]])
        peer = peers.get(day)
        if peer and peer["own_flow"] != "":
            assert abs(z["C"] - peer["own_flow"]) < 1e-8
            assert abs(z["dC"] - peer["own_improve"]) < 1e-8
        result[day] = dict(date=day, **z, late=result[days[j - 1]]["Y"] if j else 0)
    return result


def histories(h, features, peer):
    books = {}
    for arm in "MYX":
        source = peer if arm == "X" else features
        books[arm] = old.gated(
            h, {h.dates[i]: dict(X=source[h.dates[i]][arm]) for i in h.sig}
        )
    return books


def events(h, days, features, peers, phase, out):
    # Rebuild all R74 labels using a truncated price series before attaching R75.
    with TemporaryDirectory() as tmp:
        alerts, ts = old.events(h, days, peers, phase, Path(tmp))
        for key in ("alerts", "decisions", "waves"):
            name = f"{key}_{phase}.csv"
            assert (Path(tmp) / name).read_bytes() == (
                old.HERE / "report" / name
            ).read_bytes()

    def join(z):
        row = {
            k: z[k]
            for k in (
                "origin",
                "wave",
                "rank",
                "G",
                "state",
                "decision",
                "label",
                "known",
                "P",
                "X",
                "F",
            )
        }
        row.update(features[z["origin"]])
        row["peer_up"] = int(z["improved"] * 2 > z["n"]) if z["score"] != "" else ""
        if "t_change" in z:
            for field in (
                "first",
                "unresolved",
                "sale",
                "observed",
                "maturity",
                "opportunity",
                "best_change",
                "first_lot",
                "t_day",
                "t_change",
                "t_net",
            ):
                row[field] = z[field]
            for arm in "MY":
                for key in ("change", "net"):
                    raw = row["t_" + key]
                    assert arm + "_" + key not in row
                    row[arm + "_" + key] = "" if raw == "" else (0 if row[arm] else raw)
        return row

    alerts = list(map(join, alerts))
    ts = list(map(join, ts))
    waves = []
    for w in h.waves:
        group = [z for z in ts if z["wave"] == w["wave"]]
        waves.append(
            dict(
                **w,
                T=len(group),
                mature=sum(bool(z["maturity"]) for z in group),
                M_skipped=sum(z["M"] for z in group),
                Y_skipped=sum(z["Y"] for z in group),
                Y_kept=sum(1 - z["Y"] for z in group),
            )
        )
    for name, data in [("alerts", alerts), ("decisions", ts), ("waves", waves)]:
        emit(out, name + "_" + phase, data)
    return alerts, ts


def stats(group, arm):
    s = old.summary(group, arm)
    s["unknown"] = sum(1 - z["available"] for z in group)
    s["mean_after"] = s.pop("meanX")
    s["tail_after"] = s.pop("tailX")
    hard = [z for z in group if z["t_change"] < 0 and not z["opportunity"]]
    return dict(
        **s,
        hard=len(hard),
        avoided=sum(z[arm] == 1 for z in hard),
        changed=sum(z[arm] == 1 and bool(z["flips"]) for z in group)
        if arm == "Y"
        else "",
    )


def boot(items, ref):
    # Increment from Y relative to always accepting T or to the simpler M.
    groups = defaultdict(list)
    for z in items:
        groups[z["wave"]].append(
            (z["Y_change"] - z[ref + "_change"], z["Y_net"] - z[ref + "_net"])
        )
    v = [(sum(x for x, _ in a), sum(y for _, y in a), len(a)) for a in groups.values()]

    def avg(seq):
        x, y, n = zip(*seq)
        return sum(x) / sum(n), sum(y) / sum(n)

    rng = random.Random(75)
    samples = [avg(rng.choices(v, k=len(v))) for _ in range(5000)]
    drops = [avg(v[:i] + v[i + 1 :]) for i in range(len(v))]
    ans = dict(ref=ref, n=len(items), waves=len(v))
    for j, key in enumerate(("shares", "nav")):
        vals = sorted(t[j] for t in samples)
        omit = [t[j] for t in drops]
        ans.update(
            {
                key: avg(v)[j],
                key + "_lo": vals[124],
                key + "_hi": vals[4874],
                key + "_omit_min": min(omit),
                key + "_omit_max": max(omit),
                key + "_omit_positive": sum(i > 0 for i in omit),
            }
        )
    return ans


def describe(data):
    return dict(
        n=len(data),
        relay=sum(x["label"] == "relay" for x in data),
        top=sum(x["label"] == "top" for x in data),
        win=sum(x["t_change"] > 0 for x in data),
        loss=sum(x["t_change"] < 0 for x in data),
        no_lot=sum(not x["opportunity"] for x in data),
        mean_change=mean(x["t_change"] for x in data),
        mean_net=mean(x["t_net"] for x in data),
        skip_Y=sum(x["Y"] for x in data),
    )


def analyse(alerts, ts, out):
    def score(z):
        return dict(**z, score=1 if z["available"] else "")

    emit(
        out,
        "shape",
        [
            dict(scope=name, arm=arm, **old.summary(list(map(score, group)), arm))
            for name, group in [
                ("R", alerts),
                ("firstR", [z for z in alerts if z["rank"] == 1]),
                ("G", [z for z in alerts if z["G"]]),
            ]
            for arm in [
                "Y",
                "M",
                "Epositive",
                "Lpositive",
                "Ebetter",
                "Lbetter",
                "Cbetter",
            ]
        ],
    )
    results, intervals, details = [], [], []
    for scope, group in [
        ("T", ts),
        ("firstT", [z for z in ts if z["first"]]),
        ("unresolved", [z for z in ts if z["unresolved"]]),
        ("2015-20", [z for z in ts if z["origin"] < "2021"]),
        ("2021-26H1", [z for z in ts if z["origin"] >= "2021"]),
        ("complete", [z for z in ts if z["available"]]),
    ]:
        for arm in FLAGS:
            results.append(
                dict(scope=scope, arm=arm, **stats(list(map(score, group)), arm))
            )
        for ref in ("t", "M"):
            intervals.append(dict(scope=scope, **boot(group, ref)))
        for field in [
            "signs",
            "state_L",
            "state_E",
            "state_C",
            "down_L",
            "down_E",
            "down_C",
            "C_by_peers",
            "E_by_M",
            "M_by_Y",
            "Y_by_P",
        ]:
            splits = defaultdict(list)
            for z in group:
                if not z["available"]:
                    continue
                if field.startswith("down_"):
                    x = z[field]
                    state = (
                        "none" if x == "" else ("positive" if x > 0 else "nonpositive")
                    )
                elif field == "C_by_peers":
                    state = z["state_C"] + (
                        "_peers_up"
                        if z["peer_up"] == 1
                        else "_peers_not_up"
                        if z["peer_up"] == 0
                        else "_unknown"
                    )
                elif field == "E_by_M":
                    state = str(z["M"]) + "_" + z["state_E"]
                elif field == "M_by_Y":
                    state = f"{z['M']}_{z['Y']}"
                elif field == "Y_by_P":
                    state = f"{z['Y']}_{z['P']}"
                else:
                    state = z[field]
                splits[state].append(z)
            for level, cases in sorted(splits.items()):
                details.append(
                    dict(scope=scope, field=field, level=level, **describe(cases))
                )
    emit(out, "groups", results)
    emit(out, "uncertainty", intervals)
    emit(out, "states", details)


def replay(h, books, a, b, arm, scene, **kwargs):
    return base.replay(
        books.get(arm, h), a, b, "T" if arm in books else arm, scene, **kwargs
    )


def accounts(h, books, subs, audit, out):
    key = (*base.prior.KEY, "arm")
    ref = {tuple(z[k] for k in key): z for z in past("accounts")}
    prior = defaultdict(list)
    for z in past("cycles"):
        prior[tuple(z[k] for k in key)].append(z)

    def match(z, expected):
        assert {k: str(v) for k, v in z.items()} == expected, (z, expected)

    tables = {k: [] for k in ("accounts", "cycles", "omit", "capital", "recent")}
    for window, start, end, scene, who in ref:
        if who != "H":
            continue
        a, b = h.idx[start], h.idx[end]
        recent = window == "extended" and start == base.JUL
        for arm in ARMS:
            identity = (window, start, end, scene, arm)
            meta = dict(zip(key, identity, strict=True))
            rec, trades, path, _, _ = replay(h, books, a, b, arm, scene)
            if arm == "H":
                hold = rec
            item = dict(**meta, **base.relative(rec, hold))
            tables["accounts"].append(item)
            legs = [dict(**meta, **t) for t in trades]
            tables["cycles"].extend(legs)
            if arm in old.ARMS:
                match(item, ref[identity])
                audit["anchors"] += 1
                for z, other in zip(legs, prior[identity], strict=True):
                    match(z, other)
                    audit["anchor_legs"] += 1
            if arm in "MY" and window == "extended":
                for i, sub in subs.items():
                    if a <= i < b:
                        assert (
                            base.replay(sub[arm], a, i, "T", scene)[2]
                            == path[: i - a + 1]
                        )
                        audit["prefix"] += 1
            if recent and scene == "base":
                for j, (qty, cash, nav, wallet, pending, gap, watch, _) in enumerate(
                    path, a
                ):
                    tables["recent"].append(
                        dict(
                            arm=arm,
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
            if window != "main" and not recent:
                continue
            if arm in "MY" and scene == "base":
                for t in trades:
                    alt = replay(h, books, a, b, arm, scene, omit=h.idx[t["origin"]])[0]
                    tables["omit"].append(
                        dict(**meta, removed=t["origin"], **base.relative(alt, hold))
                    )
            if arm in "HTMY":
                for cap in base.CAPS[:3]:
                    alt, orders, *_ = replay(h, books, a, b, arm, scene, capital=cap)
                    bench = base.replay(h, a, b, "H", scene, capital=cap)[0]
                    tables["capital"].append(
                        dict(
                            **meta,
                            capital=cap,
                            **base.relative(alt, bench),
                            max_order=max(
                                (max(t["sold"], t["final"] or 0) for t in orders),
                                default=0,
                            ),
                            sales=" ".join(t["sale"] for t in orders),
                        )
                    )
    for name, items in tables.items():
        emit(out, name, items)
        audit[name] = len(items)


def run(older, d, folder, out):
    rows, meta = prev.load(older, d)
    ref = old.HERE / "report/audit.json"
    anchor = json.loads(ref.read_bytes())
    assert meta == anchor["input"]
    audit = dict(
        protocol=r.sha(HERE / "protocol.md"),
        R74=r.sha(ref),
        input=meta,
        coverage=[],
        anchors=0,
        anchor_legs=0,
        prefix=0,
        phases=[],
    )
    days, sources = old.inputs(folder, rows, meta, audit, older, d)
    assert audit["files"] == anchor["files"] and audit["coverage"] == anchor["coverage"]
    bars = load_bars(folder, sources[old.REF])
    h = base.History(rows)
    watch = {h.dates[i] for i in h.sig}
    watch.update(days[days.index(day) - 1] for day in list(watch))
    peers, _ = old.panel(days, sources, watch)
    features = panel(days, bars, peers)
    books = histories(h, features, peers)
    out.mkdir(exist_ok=True, parents=True)
    emit(
        out,
        "features",
        [features[t] for t in days if t in bars and (t in watch or t >= base.JUL)],
    )
    subs = {}
    for day, phase in [
        (r.POL["cut"], "cut"),
        (base.CUT, "pre"),
        (r.FREEZE, "freeze"),
        (r.END, "extended"),
    ]:
        b = h.idx[day]
        sub = base.History(rows[: b + 1])
        trunc = [t for t in days if t <= day]
        p, _ = old.panel(
            trunc,
            {c: {t: v for t, v in s.items() if t <= day} for c, s in sources.items()},
            watch,
        )
        z = panel(trunc, {t: v for t, v in bars.items() if t <= day}, p)
        assert z == {t: v for t, v in features.items() if t <= day}
        subs[b] = histories(sub, z, p)
        for arm, book in books.items():
            assert subs[b][arm].sig == {i: v for i, v in book.sig.items() if i <= b}
        if phase == "cut":
            continue
        alerts, ts = events(sub, trunc, z, p, phase, out)
        if phase == "pre":
            analyse(alerts, ts, out)
        audit["phases"].append(
            dict(
                end=day,
                days=b + 1,
                waves=len(sub.waves),
                no_R=sum(w["R"] == 0 for w in sub.waves),
                R=len(alerts),
                G=sum(x["G"] for x in alerts),
                T=len(ts),
                valid=sum(x["available"] for x in ts),
                mature=sum(bool(x["maturity"]) for x in ts),
            )
        )
    accounts(h, books, subs, audit, out)
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print({k: v for k, v in audit.items() if k not in ("input", "coverage", "files")})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run(*map(Path, sys.argv[1:]))

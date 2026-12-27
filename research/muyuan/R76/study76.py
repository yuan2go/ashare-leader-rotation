"""R76. Compare downside under selling pressure with a disjoint earlier period."""

import json
import random
import sys
from collections import defaultdict
from decimal import Decimal
from itertools import combinations
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R75"))
import study75 as last  # noqa: E402

old, base, r, prev, emit = last.old, last.base, last.r, last.prev, last.emit
NEW = ("U", "A", "late_M", "late_A")
ORDERS = ("L", "E", "C")


def prices(folder, bars):
    t = json.loads((folder / f"{old.REF}_daily.json").read_text(), parse_float=Decimal)
    out = {}
    for line in t["items"]:
        x = dict(zip(t["fields"], line, strict=True))
        day = old.iso(x["trade_date"])
        c, ref, lo, hi = (Decimal(x[k]) for k in ("close", "pre_close", "low", "high"))
        out[day] = dict(
            **bars[day],
            date=day,
            ret=100 * (c - ref) / ref,
            price=c,
            ref=ref,
            location=100 * (c - lo) / (hi - lo) if hi > lo else None,
        )
    return out


def impact(group, key):
    """Pressure is a sum of daily ratios. Never net out another day's buying."""
    p = d = Decimal(0)
    count = 0
    for x in group:
        if x[key] < 0:
            p -= Decimal(100) * x[key] / x["amount"]
            d += max(0, -x["ret"])
            count += 1
    return count, p, d, d / p if p else None


def describe(group, key):
    p = sum(x["location"] is not None and x[key] < 0 for x in group)
    loc = sum(x["location"] for x in group if x["location"] is not None and x[key] < 0)
    eligible = recovered = 0
    for x, y in zip(group, group[1:]):
        if x[key] < 0 and x["ret"] < 0:
            eligible += 1
            recovered += x["price"] * y["price"] >= x["ref"] * y["ref"]
    return {
        key + "_location": float(loc / p) if p else "",
        key + "_eligible": eligible,
        key + "_recovered": recovered,
    }


def gate(c, e, i5, i20):
    valid = i5 is not None and i20 is not None
    absorbed = valid and i5 < i20
    marginal = c <= 0 and e > 0
    return dict(
        U=int(c > 0 or e > 0),
        A=int(c > 0 or (marginal and absorbed)),
        extra=int(marginal),
    )


def feature(window, flow):
    cur = window[-5:]
    known = bool(flow["available"])
    complete = known and len(window) == 25 and all(window)
    prior = window[:-5] if complete else []
    row = dict(
        history=int(bool(complete)),
        down_amount_ratio="",
        U=0,
        A=0,
        extra=0,
        A_flips="",
        U_flips="",
        added=0,
    )
    for k in ORDERS:
        for suffix in (
            "count5",
            "count20",
            "pressure5",
            "pressure20",
            "drop5",
            "drop20",
            "I5",
            "I20",
            "absorbed",
            "location",
            "eligible",
            "recovered",
        ):
            row[k + "_" + suffix] = ""
    if not known:
        return row, []
    assert len(cur) == 5 and all(cur)
    for k in ORDERS:
        row.update(describe(cur, k))
        for group, n in [(cur, "5"), (prior, "20")]:
            if not group:
                continue
            count, p, d, unit = impact(group, k)
            row[k + "_count" + n] = count
            row[k + "_pressure" + n] = float(p)
            row[k + "_drop" + n] = float(d)
            row[k + "_I" + n] = float(unit) if unit is not None else ""
        now, then = impact(cur, k)[3], impact(prior, k)[3]
        if now is not None and then is not None:
            row[k + "_absorbed"] = int(now < then)
    if (v := [x["amount"] for x in cur if x["down"]]) and (
        b := [x["amount"] for x in prior if x["down"]]
    ):
        row["down_amount_ratio"] = float(mean(v) / mean(b))
    ref = impact(prior, "L")[3]

    def decide(a):
        return gate(
            sum(x["C"] for x in a), sum(x["E"] for x in a), impact(a, "L")[3], ref
        )

    row.update(decide(cur))
    row["added"] = row["A"] - flow["M"]
    assert flow["M"] <= row["A"] <= row["U"]
    details = []
    for j, x in enumerate(cur):
        sample = cur[:j] + cur[j + 1 :]
        test = decide(sample)
        unit = impact(sample, "L")[3]
        details.append(
            dict(
                origin=cur[-1]["date"],
                date=x["date"],
                ret=float(x["ret"]),
                L=float(x["L"]),
                E=float(x["E"]),
                L_pressure=float(max(0, -100 * x["L"] / x["amount"])),
                E_pressure=float(max(0, -100 * x["E"] / x["amount"])),
                location=float(x["location"]) if x["location"] is not None else "",
                without_C=float(last.ratio(sample, "C")),
                without_E=float(last.ratio(sample, "E")),
                without_I=float(unit) if unit is not None else "",
                without_A=test["A"],
                without_U=test["U"],
                without_M=int(sum(y["C"] for y in sample) > 0),
            )
        )
    for arm in ("A", "U"):
        row[arm + "_flips"] = sum(x["without_" + arm] != row[arm] for x in details)
    return row, details


def panel(days, bars, flows, watch):
    result, details = {}, []
    for i, date in enumerate(days):
        if date not in watch:
            continue
        z, parts = feature(
            [bars.get(d) for d in days[max(0, i - 24) : i + 1]], flows[date]
        )
        result[date] = z
        details += parts
    return result, details


def build(h, days, bars, sources):
    watch = {h.dates[i] for i in h.sig} | {d for d in days if d >= base.JUL}
    when = watch | {days[days.index(d) - 1] for d in watch}
    peer, _ = old.panel(days, sources, when)
    flow = last.panel(days, bars, peer)
    panel_rows, detail = panel(days, bars, flow, when)
    books = last.histories(h, flow, peer)
    for d in sorted(watch):
        previous = days[days.index(d) - 1]
        panel_rows[d].update(
            late_M=flow[previous]["M"], late_A=panel_rows[previous]["A"]
        )
    for arm in NEW:
        books[arm] = old.gated(
            h, {h.dates[i]: dict(X=panel_rows[h.dates[i]][arm]) for i in h.sig}
        )
    return (
        books,
        flow,
        peer,
        {d: panel_rows[d] for d in sorted(watch)},
        [x for x in detail if x["origin"] in watch],
    )


def events(h, days, flow, peer, signals, phase, out):
    with TemporaryDirectory() as tmp:
        alerts, ts = last.events(h, days, flow, peer, phase, Path(tmp))
        for key in ("alerts", "waves", "decisions"):
            name = key + "_" + phase + ".csv"
            assert (Path(tmp) / name).read_bytes() == (
                last.HERE / "report" / name
            ).read_bytes()
    for x in alerts + ts:
        z = signals[x["origin"]]
        assert not x.keys() & z.keys()
        x.update(z)
        if "t_change" in x:
            for arm in NEW:
                for k in ("change", "net"):
                    v = x["t_" + k]
                    x[arm + "_" + k] = "" if v == "" else (0 if x[arm] else v)
    waves = []
    for w in h.waves:
        group = [z for z in ts if z["wave"] == w["wave"]]
        waves.append(
            dict(
                **w,
                T=len(group),
                mature=sum(bool(z["maturity"]) for z in group),
                **{
                    arm + "_skip": sum(z[arm] for z in group) for arm in ("M", "U", "A")
                },
            )
        )
    for key, data in [("waves", waves), ("alerts", alerts), ("decisions", ts)]:
        emit(out, key + "_" + phase, data)
    return alerts, ts


def paired(items, ref):
    groups = defaultdict(list)
    for z in items:
        groups[z["wave"]].append(
            (z["A_change"] - z[ref + "_change"], z["A_net"] - z[ref + "_net"])
        )
    values = [
        (sum(x for x, _ in g), sum(y for _, y in g), len(g)) for g in groups.values()
    ]

    def avg(v):
        a, b, n = map(sum, zip(*v))
        return a / n, b / n

    gen = random.Random(76)
    boot = [avg(gen.choices(values, k=len(values))) for _ in range(5000)]
    drop = [avg(values[:i] + values[i + 1 :]) for i in range(len(values))]
    result = dict(ref=ref, n=len(items), waves=len(values))
    for i, key in enumerate(("shares", "nav")):
        b = sorted(x[i] for x in boot)
        d = [x[i] for x in drop]
        result.update(
            {
                key: avg(values)[i],
                key + "_low": b[124],
                key + "_high": b[4874],
                key + "_min": min(d),
                key + "_max": max(d),
                key + "_positive": sum(x > 0 for x in d),
            }
        )
    return result


def equal_count(ts):
    options = [x for x in ts if x["extra"]]
    count = sum(x["added"] for x in options)
    return [
        dict(
            pool=len(options),
            skip=count,
            chosen=int(all(x["added"] for x in sample)),
            dates=" ".join(x["origin"] for x in sample),
            shares=-sum(x["t_change"] for x in sample),
            net=-sum(x["t_net"] for x in sample),
        )
        for sample in combinations(options, count)
    ]


def analyse(alerts, ts, out):
    stats, shape, intervals, groups, placebo = [], [], [], [], []
    for x in alerts + ts:
        x["score"] = 1 if x["available"] else ""
    for scope, cases in [
        ("R", alerts),
        ("firstR", [x for x in alerts if x["rank"] == 1]),
        ("G", [x for x in alerts if x["G"]]),
    ]:
        for k in ("M", "U", "A", "late_A"):
            shape.append(dict(scope=scope, arm=k, **old.summary(cases, k)))
    for scope, cases in [
        ("T", ts),
        ("firstT", [x for x in ts if x["first"]]),
        ("unresolved", [x for x in ts if x["unresolved"]]),
        ("2015-20", [x for x in ts if x["origin"] < "2021"]),
        ("2021-26H1", [x for x in ts if x["origin"] >= "2021"]),
        ("complete", [x for x in ts if x["L_absorbed"] != ""]),
    ]:
        for k in ("M", "Y", "U", "A", "late_M", "late_A"):
            z = last.stats(cases, k)
            z.pop("changed")
            stats.append(dict(scope=scope, arm=k, **z))
        for ref in ("t", "M", "U"):
            intervals.append(dict(scope=scope, **paired(cases, ref)))
        placebo.extend(dict(scope=scope, **item) for item in equal_count(cases))
        for k in ("L", "E", "C"):
            for subset in ("all", "++", "+-", "-+", "--", "extra"):
                for value in ("", 0, 1):
                    part = [
                        x
                        for x in cases
                        if x["available"]
                        and (
                            subset == "all"
                            or x["signs"] == subset
                            or (subset == "extra" and x["extra"])
                        )
                        and x[k + "_absorbed"] == value
                    ]
                    if not part:
                        continue
                    z = last.describe(part)
                    z.pop("skip_Y")

                    def avg(field):
                        data = [x[field] for x in part if x[field] != ""]
                        return mean(data) if data else ""

                    groups.append(
                        dict(
                            scope=scope,
                            subset=subset,
                            sell_side=k,
                            absorbed=value,
                            **z,
                            location=avg(k + "_location"),
                            eligible=sum(x[k + "_eligible"] for x in part),
                            recovered=sum(x[k + "_recovered"] for x in part),
                            down_amount_ratio=avg("down_amount_ratio"),
                        )
                    )
    for name, rows in [
        ("groups", stats),
        ("shape", shape),
        ("uncertainty", intervals),
        ("impact", groups),
        ("matched_count", placebo),
    ]:
        emit(out, name, rows)


def account_test(h, books, subs, out, audit):
    key = (*base.prior.KEY, "arm")

    def ident(z):
        return tuple(z[k] for k in key)

    def past(name):
        return prev.read(last.HERE / "report" / f"{name}.csv")

    def check(row, ref):
        assert {k: str(v) for k, v in row.items()} == ref

    ref = {ident(z): z for z in past("accounts")}
    legs = defaultdict(list)
    for z in past("cycles"):
        legs[ident(z)].append(z)
    results = defaultdict(list)
    for window, start, end, scene, who in ref:
        if who != "H":
            continue
        a, b = h.idx[start], h.idx[end]
        recent = window == "extended" and start == base.JUL
        for arm in (*last.ARMS, *NEW):
            if arm.startswith("late") and scene != "base":
                continue
            identity = (window, start, end, scene, arm)
            fields = dict(zip(key, identity, strict=True))
            z, trades, path, _, _ = last.replay(h, books, a, b, arm, scene)
            if arm == "H":
                hold = z
            row = dict(**fields, **base.relative(z, hold))
            results["accounts"].append(row)
            rows = [dict(**fields, **t) for t in trades]
            results["cycles"] += rows
            if arm not in NEW:
                check(row, ref[identity])
                audit["anchors"] += 1
                for t, v in zip(rows, legs[identity], strict=True):
                    check(t, v)
                    audit["anchor_legs"] += 1
            elif window == "extended":
                for j, sub in subs.items():
                    if a <= j < b:
                        assert (
                            base.replay(sub[arm], a, j, "T", scene)[2]
                            == path[: j - a + 1]
                        )
                        audit["prefix"] += 1
            if recent and scene == "base":
                for j, (qty, cash, nav, wallet, pending, gap, watch, _) in enumerate(
                    path, a
                ):
                    results["recent"].append(
                        dict(
                            date=h.dates[j],
                            arm=arm,
                            shares=qty,
                            cash=cash / 100,
                            nav=nav / 100,
                            open_gap=int(gap is not None),
                            pending=("sell" if pending[1] else "buy")
                            if pending
                            else "",
                        )
                    )
            if window != "main" and not recent:
                continue
            if arm == "A" and scene == "base":
                for t in trades:
                    alt = last.replay(
                        h, books, a, b, arm, scene, omit=h.idx[t["origin"]]
                    )[0]
                    results["omit"].append(
                        dict(**fields, removed=t["origin"], **base.relative(alt, hold))
                    )
            if arm in ("M", "U", "A"):
                for capital in base.CAPS[:3]:
                    alt, orders, *_ = last.replay(
                        h, books, a, b, arm, scene, capital=capital
                    )
                    bench = base.replay(h, a, b, "H", scene, capital=capital)[0]
                    results["capital"].append(
                        dict(
                            **fields,
                            capital=capital,
                            **base.relative(alt, bench),
                            max_order=max(
                                (max(t["sold"], t["final"] or 0) for t in orders),
                                default=0,
                            ),
                            sales=" ".join(t["sale"] for t in orders),
                        )
                    )
    for name, rows in results.items():
        emit(out, name, rows)
        audit[name] = len(rows)


def run(older, d, folder, out):
    rows, meta = prev.load(older, d)
    ref = last.HERE / "report/audit.json"
    anchor = json.loads(ref.read_bytes())
    assert meta == anchor["input"]
    audit = dict(
        protocol=r.sha(HERE / "protocol.md"),
        R75=r.sha(ref),
        input=meta,
        coverage=[],
        anchors=0,
        anchor_legs=0,
        prefix=0,
        phases=[],
    )
    days, sources = old.inputs(folder, rows, meta, audit, older, d)
    assert audit["files"] == anchor["files"] and audit["coverage"] == anchor["coverage"]
    bars = prices(folder, last.load_bars(folder, sources[old.REF]))
    h = base.History(rows)
    books, flow, _, signals, details = build(h, days, bars, sources)
    out.mkdir(exist_ok=True, parents=True)
    emit(out, "features", [dict(**flow[t], **z) for t, z in signals.items()])
    emit(out, "days", details)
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

        def limit(data):
            return {k: v for k, v in data.items() if k <= day}

        sub_books, sub_flow, peer, z, _ = build(
            sub, trunc, limit(bars), {c: limit(v) for c, v in sources.items()}
        )
        assert z == limit(signals) and sub_flow == limit(flow)
        for arm, book in books.items():
            assert sub_books[arm].sig == {i: v for i, v in book.sig.items() if i <= b}
        subs[b] = sub_books
        if phase == "cut":
            continue
        alerts, ts = events(sub, trunc, sub_flow, peer, z, phase, out)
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
                impact_available=sum(x["L_absorbed"] != "" for x in ts),
                extra=sum(x["extra"] for x in ts),
                added=sum(x["added"] for x in ts),
                mature=sum(bool(x["maturity"]) for x in ts),
            )
        )
    account_test(h, books, subs, out, audit)
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print({k: v for k, v in audit.items() if k not in ("input", "coverage", "files")})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run(*map(Path, sys.argv[1:]))

"""Attribution specified after the first replay. No change to the decision stream."""

import copy
import json
import sys
from decimal import Decimal
from pathlib import Path
from study76 import last, old, prev, base, prices, build, emit


def restore(h, books, out, rows):
    tests = []
    for scene in base.e.SCENARIOS:
        if scene not in ("base", "slip7", "T2"):
            continue
        b = h.idx[base.CUT]
        for arm, other in [("A", "M"), ("U", "A")]:
            before = base.replay(books[arm], 0, b, "T", scene)[0]
            comp, _, path, *_ = base.replay(books[other], 0, b, "T", scene)
            differing = [z["origin"] for z in rows if z[arm] != z[other]]
            for name in differing + ["all"]:
                changed = copy.copy(books[arm])
                changed.sig = changed.sig.copy()
                for origin in differing if name == "all" else [name]:
                    i = h.idx[origin]
                    changed.sig[i] = books[other].sig[i]
                y, legs, curve, *_ = base.replay(changed, 0, b, "T", scene)
                match = sum(u[:3] == v[:3] for u, v in zip(path, curve, strict=True))
                if name == "all":
                    assert match == len(path) and y == comp
                tests.append(
                    dict(
                        scene=scene,
                        arm=arm,
                        compare=other,
                        restored=name,
                        change=next(
                            (t["change"] for t in legs if t["origin"] == name), ""
                        ),
                        versus_arm=y["shares"] - before["shares"],
                        net_vs_arm=round(y["nav"] - before["nav"], 2),
                        versus_compare=y["shares"] - comp["shares"],
                        net_vs_compare=round(y["nav"] - comp["nav"], 2),
                        matching_days=match,
                        total=len(path),
                    )
                )
    emit(out, "restore", tests)


def stress(h, books, days, flow, out):
    def lagged(i):
        z = flow[days[days.index(h.dates[i]) - 1]]
        return int(z["M"] or z["Epositive"] == 1)

    late = old.gated(h, {h.dates[i]: dict(X=lagged(i)) for i in h.sig})
    info = []
    omit = []
    for x in prev.read(out / "accounts.csv"):
        if x["arm"] != "U" or x["scene"] != "base":
            continue
        a, b = h.idx[x["start"]], h.idx[x["end"]]
        bench = base.replay(h, a, b, "H")[0]
        rec = base.replay(late, a, b, "T")[0]
        meta = {k: x[k] for k in base.prior.KEY}
        info.append(dict(**meta, **base.relative(rec, bench)))
        if x["window"] == "main" or (
            x["window"] == "extended" and x["start"] == base.JUL
        ):
            for z in base.replay(books["U"], a, b, "T")[1]:
                alt = base.replay(books["U"], a, b, "T", omit=h.idx[z["origin"]])[0]
                omit.append(
                    dict(**meta, removed=z["origin"], **base.relative(alt, bench))
                )
    emit(out, "late_U", info)
    emit(out, "omit_U", omit)


def burst(h, days, bars, folder, out):
    t = json.loads((folder / f"{old.REF}_daily.json").read_text(), parse_float=Decimal)
    q = {old.iso(x[1]): dict(zip(t["fields"], x, strict=True)) for x in t["items"]}
    daily = []
    for z in prev.read(out / "decisions_extended.csv"):
        day = z["origin"]
        rec = dict(
            origin=day,
            wave=z["wave"],
            first=int(z["first"]),
            peak="",
            later="",
            net="",
            following_net="",
            offset="",
            vs_reference="",
            vs_vwap="",
            t_change=int(z["t_change"]),
            t_net=float(z["t_net"]),
        )
        daily.append(rec)
        if not int(z["available"]):
            continue
        j = days.index(day)
        w = days[j - 4 : j + 1]
        peak = max(w, key=lambda t: (bars[t]["C"], t))
        if bars[peak]["C"] <= 0:
            continue
        x = q[peak]
        # Thousand yuan divided by lots of 100 shares.
        vwap = Decimal(x["amount"]) * 10 / Decimal(x["vol"])
        assert (
            Decimal(x["low"]) - Decimal(".005")
            <= vwap
            <= Decimal(x["high"]) + Decimal(".005")
        )
        adjusted = Decimal(x["close"])
        later = w[w.index(peak) + 1 :]
        for t in later:
            adjusted *= bars[t]["price"] / bars[t]["ref"]
        follow = sum(bars[t]["C"] for t in later)
        rec.update(
            peak=peak,
            later=len(later),
            net=float(bars[peak]["C"]),
            following_net=float(follow) if later else "",
            offset=int(follow + bars[peak]["C"] <= 0) if later else "",
            vs_reference=float(100 * (adjusted / Decimal(x["pre_close"]) - 1)),
            vs_vwap=float(100 * (adjusted / vwap - 1)),
        )
    emit(out, "burst", daily)
    group = []
    for scope in ("all", "first"):
        for field in ("vs_reference", "vs_vwap", "offset"):
            for val in [0, 1]:
                a = [
                    z
                    for z in daily
                    if z["origin"] <= base.CUT
                    and z["later"]
                    and (scope == "all" or z["first"])
                    and (z[field] > 0) == val
                ]
                group.append(
                    dict(
                        scope=scope,
                        field=field,
                        positive=val,
                        n=len(a),
                        win=sum(z["t_change"] > 0 for z in a),
                        loss=sum(z["t_change"] < 0 for z in a),
                        total=sum(z["t_change"] for z in a),
                        net=sum(z["t_net"] for z in a),
                    )
                )
    emit(out, "burst_groups", group)


def run(older, d, folder, out):
    rows, meta = prev.load(older, d)
    audit = dict(coverage=[])
    days, sources = old.inputs(folder, rows, meta, audit, older, d)
    assert audit["files"] == json.loads((out / "audit.json").read_text())["files"]
    bars = prices(folder, last.load_bars(folder, sources[old.REF]))
    h = base.History(rows)
    books, flow, *_ = build(h, days, bars, sources)
    restore(h, books, out, prev.read(out / "decisions_pre.csv"))
    stress(h, books, days, flow, out)
    burst(h, days, bars, folder, out)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run(*map(Path, sys.argv[1:]))

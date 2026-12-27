"""Supplementary attribution after the first R75 replay. No new trade rules."""

import json
import sys
from pathlib import Path
from study75 import old, prev, base, emit, load_bars, panel, rule, ratio


def influence(days, bars, features, out):
    daily = []
    for z in prev.read(out / "alerts_extended.csv"):
        origin = z["origin"]
        if not z["decision"] and origin < base.JUL:
            continue
        full = features[origin]
        if not full["available"]:
            continue
        j = days.index(origin)
        cur = days[j - 4 : j + 1]
        before = ratio([bars[t] for t in days[j - 9 : j - 4]], "E")
        flips = []
        for t in cur:
            rem = [bars[d] for d in cur if d != t]
            c, e = ratio(rem, "C"), ratio(rem, "E")
            m, y = int(c > 0), rule(c, e, e - before)
            flips.append((m != full["M"], y != full["Y"]))
            day = bars[t]
            daily.append(
                dict(
                    origin=origin,
                    removed=t,
                    down=int(day["down"]),
                    **{"net_" + k: float(day[k]) for k in "LEC"},
                    without_C=float(c),
                    without_E=float(e),
                    M=full["M"],
                    Y=full["Y"],
                    M_without=m,
                    Y_without=y,
                )
            )
        assert tuple(map(sum, zip(*flips))) == (full["M_flips"], full["flips"])
    emit(out, "influence", daily)


def audit_accounts(h, days, features, out):
    drivers, delayed = [], []
    accounts = prev.read(out / "accounts.csv")

    def gate(k, lag):
        return old.gated(
            h,
            {
                h.dates[i]: dict(X=features[days[days.index(h.dates[i]) - lag]][k])
                for i in h.sig
            },
        )

    books = {(k, lag): gate(k, lag) for k in "MY" for lag in range(2)}
    for z in accounts:
        if z["arm"] != "H":
            continue
        window = z["window"]
        recent = window == "extended" and z["start"] == base.JUL
        a, b = h.idx[z["start"]], h.idx[z["end"]]
        s = z["scene"]
        key = {k: z[k] for k in base.prior.KEY}
        if s == "base":
            hold = base.replay(h, a, b, "H")[0]
            for arm in "MY":
                rec, orders, *_ = base.replay(books[arm, 1], a, b, "T")
                delayed.append(
                    dict(
                        **key,
                        arm=arm,
                        **base.relative(rec, hold),
                        origins=" ".join(x["origin"] for x in orders),
                    )
                )
        if window != "main" and not recent:
            continue
        m, _, path, *_ = base.replay(books["M", 0], a, b, "T", s)
        y, trades, *_ = base.replay(books["Y", 0], a, b, "T", s)
        diff = [t for t in trades if features[t["origin"]]["M"]]
        for t in diff:
            alt, _, alt_path, *_ = base.replay(
                books["Y", 0], a, b, "T", s, omit=h.idx[t["origin"]]
            )
            same = sum(p[:3] == q[:3] for p, q in zip(path, alt_path, strict=True))
            drivers.append(
                dict(
                    **key,
                    removed=t["origin"],
                    change=t["change"],
                    Y_minus_M=y["shares"] - m["shares"],
                    net_diff=round(y["nav"] - m["nav"], 2),
                    after_omit=alt["shares"] - m["shares"],
                    match_days=same,
                    days=len(path),
                )
            )
    emit(out, "delayed_info", delayed)
    emit(out, "drivers", drivers)


def run(older, d, folder, out):
    rows, meta = prev.load(older, d)
    audit = dict(coverage=[])
    days, sources = old.inputs(folder, rows, meta, audit, older, d)
    assert audit["files"] == json.loads((out / "audit.json").read_text())["files"]
    bars = load_bars(folder, sources[old.REF])
    features = panel(days, bars, {})
    influence(days, bars, features, out)
    audit_accounts(base.History(rows), days, features, out)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run(*map(Path, sys.argv[1:]))

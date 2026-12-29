"""Post-result attribution. Never select an exit using these statistics."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data85 import MY, baseline, bounds, inputs, rules
from score83 import table
from trade85 import BASE, anchored
from trend84 import ledger


def attribution(ev, dest):
    out = dest / "report"
    paired = pd.read_csv(out / "pairs.csv", dtype={"code": str})
    summary = []
    for (s, k), g in paired.groupby(["sample", "arm"]):
        a = g.delta.sort_values(ascending=False)
        changed = a[a.abs() > 1e-10]
        summary.append(
            {
                "sample": s,
                "arm": k,
                "n": len(a),
                "better": (changed > 0).sum(),
                "worse": (changed < 0).sum(),
                "mean": a.mean(),
                "median": a.median(),
                "top5": a.head(5).sum(),
                "top10": a.head(10).sum(),
                "total": a.sum(),
                "drop5": a.iloc[5:].mean(),
                "drop10": a.iloc[10:].mean(),
                "drop20": a.iloc[20:].mean(),
            }
        )
    table(out / "concentration.csv", summary)
    panels, rows, _ = inputs(ev)
    changes = []
    decisions = []
    for code, g in panels.items():
        c, o = g.close.to_numpy(), g.open.to_numpy()
        _, stops = rules(c)
        for sample in ["MY_all", "MY_eval"] if code == MY else ["peers"]:
            lo, hi = (0, len(c)) if sample == "MY_all" else bounds(g)
            events = baseline(g, lo, hi)
            signals, _, _ = anchored(g, events, hi, {}, stops)
            # Non-overlapping intervals: today's open until next open or final close.
            r = np.log(np.r_[o[lo + 1 : hi], c[hi - 1]] / o[lo:hi])
            for rec in events:
                if rec["exit"] is None:
                    continue
                u = rec["u"]
                line = min(c[u - 5 : u])
                decisions.append(
                    {
                        "sample": sample,
                        "code": code,
                        "signal": g.dt.iat[rec["t"]],
                        "recover1": int(c[u + 1] >= line),
                    }
                )
            for l in ["X5", "X2", "X10"]:
                arm = "I_" + l
                held, stats, _ = ledger(
                    g,
                    rows if code == MY else None,
                    lo,
                    hi,
                    arm,
                    signals["I"],
                    stops[l],
                    "normal",
                )
                h = held[lo:hi].astype(int)
                assert np.isclose(np.log1p(stats["gross"]), r @ h)
                if arm == BASE:
                    base = h
                    continue
                diff = h - base
                added = diff == 1
                removed = diff == -1
                # Mean over all circular offsets of the difference in position paths.
                mean = diff.mean() * r.sum()
                actual = diff @ r
                changes.append(
                    {
                        "sample": sample,
                        "code": code,
                        "arm": arm,
                        "sessions": len(h),
                        "extra": added.sum(),
                        "skipped": removed.sum(),
                        "additional_log": r[added].sum(),
                        "foregone_log": r[removed].sum(),
                        "change": actual,
                        "exposure_reference": mean,
                        "residual": actual - mean,
                    }
                )
    table(out / "exposure.csv", changes)
    paired = paired.merge(
        pd.DataFrame(decisions),
        on=["sample", "code", "signal"],
        validate="m:1",
        how="left",
    )
    assert paired.recover1.notna().all()
    table(
        out / "first_break.csv",
        paired[paired.arm.isin([BASE, "I_X2", "I_X10"])]
        .groupby(["sample", "arm", "recover1", "decline"])
        .agg(
            n=("code", "size"),
            mean_delta=("delta", "mean"),
            median_delta=("delta", "median"),
        )
        .reset_index(),
    )


if __name__ == "__main__":
    attribution(*map(Path, sys.argv[1:]))

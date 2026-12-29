"""Post-hoc accounting on R97 closed keys. No added trade candidates."""

import sys
from pathlib import Path

import data98 as d
import numpy as np
import pandas as pd
from book98 import calls


def diagnostic(root, o):
    clock = pd.read_parquet(root / "legacy.parquet")
    trading = pd.read_parquet(root / "trades.parquet")
    closed = (
        trading.query("pool=='ORIG' and arm=='E' and scene=='normal'")
        .dropna(subset=["exit"])
        .rename(columns={"signal": "watch"})
    )
    base = clock.merge(
        closed[["code", "watch", "pnl", "peak"]],
        on=["code", "watch"],
        validate="many_to_one",
        suffixes=("", "_money"),
    )
    assert len(base) == len(clock)
    by = []
    for (node, truth), a in base.groupby(["clock", "truth"]):
        by.append(
            {
                "clock": node,
                "outcome": truth,
                "n": len(a),
                "winners": (a.pnl > 0).sum(),
                "losers": (a.pnl < 0).sum(),
                "net": a.pnl.sum() / 20,
                "long21": (a.held >= 21).sum(),
            }
        )
    d.export(o, "outcomes", by)
    fc = pd.read_parquet(root / "forecast.parquet")
    breaks = base[base.clock == "U"].copy()
    assert len(breaks) == 745
    assert (breaks.l10 < 0).sum() > 0
    veto = []
    for model in ["B", "Z", "I"]:
        acts = calls(fc, model).query("pool=='ORIG' and clock=='U'")
        a = breaks.merge(
            acts[["code", "i", "End"]], on=["code", "i"], validate="one_to_one"
        )
        assert len(a) == 745
        a["hold"] = a.End.eq(0)
        a["keep"] = a.hold & (a.l10 >= 0)
        for name, k in a.groupby("truth"):
            veto.append(
                {
                    "model": model,
                    "outcome": name,
                    "n": len(k),
                    "raw_continue": k.hold.sum(),
                    "also_x10": (k.hold & ~k.keep).sum(),
                    "allow_continue": k.keep.sum(),
                    "exit_decisions": (~k.keep).sum(),
                }
            )
    d.export(o, "exit_filter", veto)
    # Holdings at the two hand-picked turning points are not necessarily new entries.
    case = []
    for pool in ["JUL01", "JUL31"]:
        book = dict(np.load(root / (pool + ".npz")))
        for arm in d.ARMS:
            if arm + "_normal" not in book:
                continue
            for j, (l, r) in enumerate([("08-04", "09-04"), ("10-15", "11-16")], 1):
                lo, hi = "2026-" + l, "2026-" + r
                a, b = np.searchsorted(book["dates"], [lo, hi])
                w = book[arm + "_normal"][0, 1]
                sub = trading[
                    (trading.pool == pool)
                    & (trading.arm == arm)
                    & (trading.scene == "normal")
                ]
                active = sub[(sub.entry <= hi) & (sub.exit.isna() | (sub.exit > lo))]
                winning = sub[(sub.entry > lo) & (sub.entry <= hi)]
                case.append(
                    {
                        "pool": pool,
                        "arm": arm,
                        "wave": j,
                        "at_low": int(w[a] > 0),
                        "at_peak": int(w[b] > 0),
                        "involved": len(active),
                        "first_new_entry": winning.entry.min()
                        if len(winning)
                        else None,
                        "entered_net_yuan": 400000 * winning.pnl.sum(),
                    }
                )
    d.export(o, "case_positions", case)


if __name__ == "__main__":
    assert __debug__
    out = Path(sys.argv[1])
    diagnostic(out / "eval", out)

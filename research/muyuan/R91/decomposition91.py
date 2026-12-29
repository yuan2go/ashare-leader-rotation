"""Post-hoc identity on frozen probabilities. No recalibration or model choice."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data91 import MY, verify
from report83 import auc
from score83 import table


def split(y, p):
    # MSE = bias^2 + variance of the forecast error, using population variance.
    err = p - y
    return np.array([np.mean(err) ** 2, np.var(err, ddof=0)])


def horizons(dest, p):
    """Read-only explanation of short vs long horizon discrimination on Life keys."""
    e = pd.read_parquet(
        dest / "events.parquet",
        columns=["code", "i", "k", "floor_gap", "restricted", "First"],
    )
    a = p[
        p.task.str.endswith("Life")
        & p.layer.isin(["BRIDGE", "EXT59", "EXT90"])
        & p.code.ne(MY)
    ]
    a = a.dropna(subset=["target", "B", "Z"])
    a = a.merge(e, on=["code", "i", "k"], validate="1:1")
    rows = []
    for (layer, k), g in a.groupby(["layer", "k"]):
        for t in [1, 3, 5, 10, "First"]:
            b = g.dropna(subset=["First"]) if t == "First" else g
            if t == "First":
                y = b.First.eq(1)
            elif t == 10:
                y = b.target.eq(1)
            else:
                y = b.restricted > t
            rows.append(
                dict(
                    layer=layer,
                    k=k,
                    outcome=str(t),
                    n=len(y),
                    positive=y.sum(),
                    **{
                        col: auc(y.to_numpy(), b[col].to_numpy())
                        for col in ("floor_gap", "B", "Z", "Z_duration")
                    },
                )
            )
    table(dest / "sensitivity.csv", rows)


def audit(dest):
    verify(dest, "eval")
    p = pd.read_parquet(dest / "eval.parquet")
    horizons(dest, p)
    g = p[p.task.str.endswith("Long")].dropna(subset=["target", "B", "Z"])
    rows = []
    for (layer, my), s in g.groupby(["layer", g.code.eq(MY)]):
        for u, v in [(1, 3), (3, 5), (1, 5)]:
            a = s[s.k == u].merge(
                s[s.k == v],
                on=["code", "watch"],
                suffixes=("_previous", ""),
                validate="1:1",
            )
            y = a.target.to_numpy()
            assert np.array_equal(y, a.target_previous)
            for arm in ("B", "Z"):
                old = a[arm + "_previous"].to_numpy()
                new = a[arm].to_numpy()
                if not len(y):
                    continue
                first = split(y, old)
                bias, center = 100 * (first - split(y, new)) / first.sum()
                change = 100 * (1 - ((y - new) ** 2).mean() / ((y - old) ** 2).mean())
                np.testing.assert_allclose(bias + center, change, atol=1e-10)
                rows.append(
                    {
                        "layer": layer,
                        "sample": "MY" if my else "peers",
                        "arm": arm,
                        "start": u,
                        "end": v,
                        "n": len(y),
                        "realized": y.mean(),
                        "old": old.mean(),
                        "new": new.mean(),
                        "gain": change,
                        "mean_bias": bias,
                        "centered": center,
                    }
                )
    table(dest / "decomposition.csv", rows)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    audit(Path(sys.argv[1]))

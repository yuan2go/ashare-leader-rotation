"""Descriptive rankings and post-result checks of date clustering, not new primary tests."""

import sys
from pathlib import Path

import data89
import numpy as np
import pandas as pd
from data85 import END, MY, SPLIT, parent
from effects89 import KEY, read
from fit84 import verify
from report83 import auc
from score83 import draws, table


def factors(ev, dest):
    verify(dest, "eval")
    events = pd.read_parquet(dest / "events.parquet")
    rows = []
    for layer in parent.LAYERS:
        daily = pd.read_parquet(ev / "R62/v3" / (layer + ".parquet"))
        g = data89.joined(daily, events)
        for y in ["G", "T", "W"]:
            ready = g.short_ready if y == "G" else g.long_ready
            q = g[
                g.code.ne(MY) & g.i.ge(SPLIT) & (ready < END) & g[y].notna() & g.common
            ]
            for field in [
                "entry_gap",
                "pullback",
                *data89.EXTRA,
                "reclaim",
                "A",
                "large",
                "extra",
            ]:
                a = q.dropna(subset=[field])
                sign = (-1 if field == "stall" else 1) * (1 if y == "T" else -1)
                rows.append(
                    {
                        "layer": layer,
                        "task": y,
                        "field": field,
                        "sign": sign,
                        "n": len(a),
                        "auc": auc(a[y].to_numpy(), sign * a[field].to_numpy()),
                    }
                )
    table(dest / "report/ranks.csv", rows)


def cluster(dest):
    p = read(dest, "pairs").query("sample=='peers' and active==1")
    a = p[p.arm == "E"].set_index(KEY)
    result = []
    values = p.pivot(index=KEY, columns="arm", values="gross").reindex(a.index)
    tick = (
        read(dest, "risk")
        .query("sample=='peers' and active")
        .set_index(["code", "watch"])
        .dt
    )
    i = (
        parent.CAL.searchsorted(
            [tick.loc[c, t] for c, t in zip(a.index.get_level_values("code"), a.signal)]
        )
        - SPLIT
    )
    assert (i >= 0).all() and max(i) < END - SPLIT
    for arm, flag, top, bottom in [
        ("Profit", "profit", "Half", "E"),
        ("Split", "strong", "AllExtend", "Half"),
    ]:
        data = pd.DataFrame(
            {"selected": a[flag], "benefit": values[top] - values[bottom]}
        ).reset_index()
        groups = data.groupby(["code", data.entry.str[:4]])
        rate = groups.selected.transform("mean")
        centered = (data.selected - rate) * (
            data.benefit - groups.benefit.transform("mean")
        )
        assert np.isclose(
            centered.sum(),
            (values[arm] - values[bottom]).sum() - (data.benefit * rate).sum(),
        )
        score = np.zeros((END - SPLIT, 2))
        np.add.at(score, i, np.c_[centered, np.ones(len(i))])
        effect = centered.mean()
        for width in [20, 60, 120]:
            num, den = draws(score, width, len(score), 5301).T
            q = num[den > 0] / den[den > 0]
            lo, hi = 2 * effect - np.quantile(q, [0.975, 0.025])
            result.append(
                {
                    "arm": arm,
                    "width": width,
                    "n": len(i),
                    "dates": len(np.unique(i)),
                    "increment": effect,
                    "low": lo,
                    "high": hi,
                }
            )
    table(dest / "report/cluster.csv", result)


if __name__ == "__main__":
    ev, dest = map(Path, sys.argv[1:])
    factors(ev, dest)
    cluster(dest)

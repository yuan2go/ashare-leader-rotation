"""Descriptive matched comparison against the previously frozen volatility baseline."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data92 import ARMS, MY, sha, verify
from report83 import auc
from score83 import table


def compare(old, dest):
    for folder in (old, dest):
        verify(folder, "eval")
    lock = json.loads((dest / "inputs.json").read_bytes())
    assert sha(old / "events.parquet") == lock["R91_events"]
    keys = ["code", "watch", "k", "i", "layer", "task"]
    prior = pd.read_parquet(
        old / "eval.parquet", columns=keys + ["target", "ready", "B", "Z"]
    )
    present = pd.read_parquet(
        dest / "eval.parquet", columns=keys + ["target", "ready", "B", "Z"]
    )
    view = present.merge(prior, on=keys, validate="1:1", suffixes=("", "_old"))
    assert len(view) == len(present)
    np.testing.assert_allclose(view.target, view.target_old, equal_nan=True)
    np.testing.assert_allclose(view.ready, view.ready_old, equal_nan=True)
    complete = view.dropna(subset=["B", "Z", "B_old", "Z_old", "target"])
    rows = []
    for (layer, my, task), g in complete.groupby(
        ["layer", complete.code.eq(MY), "task"]
    ):
        y = g.target.to_numpy()
        fields = ["B_old", "Z_old", "B", "Z"]
        losses = {name: np.mean((y - g[name].to_numpy()) ** 2) for name in fields}
        rows.append(
            dict(
                layer=layer,
                sample="MY" if my else "peers",
                task=task,
                n=len(g),
                positive=y.sum(),
                **{"auc_" + name: auc(y, g[name].to_numpy()) for name in fields},
                **{"brier_" + name: v for name, v in losses.items()},
                control_gain=100 * (1 - losses["B"] / losses["B_old"]),
                full_gain=100 * (1 - losses["Z"] / losses["B"]),
                vs_old_full=100 * (1 - losses["Z"] / losses["Z_old"]),
            )
        )
    table(dest / "matched.csv", rows)
    predictions = pd.read_parquet(dest / "eval.parquet")
    a = predictions[predictions.code.ne(MY)].dropna(subset=["B", "Z", "target"])
    detail = []
    for (layer, task, year), g in a.groupby(["layer", "task", "year"]):
        loss = (g.Z - g.target) ** 2
        detail.append(
            dict(
                layer=layer,
                task=task,
                year=year,
                n=len(g),
                positive=g.target.sum(),
                **{
                    arm: 100 * (1 - loss.sum() / ((g[arm] - g.target) ** 2).sum())
                    for arm in ARMS
                    if arm != "Z"
                },
            )
        )
    table(dest / "annual.csv", detail)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    compare(*map(Path, sys.argv[1:]))

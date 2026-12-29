"""Paired inference, survival, and descriptive checks. Export aggregates only."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from data91 import ALL, EXT, LAYERS, MY, SPLIT, save, sha
from detail91 import dynamics, long_audit, risk, summaries
from fit84 import verify
from fit91 import components
from report83 import shifts
from score83 import infer, table
from score84 import metrics


def tests(d, dest):
    powers = (
        pd.read_csv(dest / "power.csv").set_index(["task", "layer", "metric"]).power
    )
    scores, cuts, control = [], [], []
    for task, _, a in components(d):
        rows, deleted = [], []
        for stage in (LAYERS, ("BRIDGE", *EXT)):
            with patch("score83.LAYERS", stage):
                group, dropped = infer(a)
            rows.extend(group)
            deleted.extend(dropped)
        for r in rows:
            r.pop("holm8")
            r.pop("bound95")
            r.update(
                task=task,
                arm="Z",
                power=powers.loc[task, r["layer"], r["metric"]],
                bound391=min(1, r["p"] * 391),
            )
            r["support_ok"] = r["supported_rows"] == r["rows"] and r["rows"] > 0
            r["sample_ok"] = (
                min(r["days"], r["positive"], r["negative"]) >= 100
                and min(r["industries"], r["years"]) >= 3
            )
            r["stable"] = r["min_delete"] > 0
            r["power_ok"] = r["power"] >= 0.8
            r["pit_ok"] = False
            scores.append(r)
        cuts.extend(dict(x, task=task) for x in deleted)
        for layer in ALL:
            z = shifts(a[(a.layer == layer) & a.code.ne(MY)])
            if z:
                vals = np.array([b["gain_pct"] for b in z[1:]])
                control.append(
                    {
                        "task": task,
                        "layer": layer,
                        "observed": z[0]["gain_pct"],
                        "usable": np.isfinite(vals).sum(),
                        "as_good": (vals >= z[0]["gain_pct"]).sum(),
                        "overlap": np.median([b["overlap"] for b in z[1:]]),
                    }
                )
    for block in (20, 60, 120):
        upper = 0.0
        items = sorted([r for r in scores if r["block"] == block], key=lambda r: r["p"])
        assert len(items) == 90
        for j, v in enumerate(items):
            upper = min(1, max(upper, (94 - j) * v["p"]))
            v.update(holm94=upper)
    return scores, cuts, control


def report(dest, ext):
    verify(dest, "eval")
    inputs = json.loads((dest / "inputs.json").read_bytes())
    assert all(sha(ext / k) == v for k, v in inputs["source"]["digests"].items())
    d = pd.read_parquet(dest / "eval.parquet")
    e = pd.read_parquet(dest / "events.parquet", filters=[("i", ">=", SPLIT)])
    out = dest / "report"
    results = risk(e)
    results.update(summaries(d, e))
    results.update(long_audit(d))
    results["dynamic"] = dynamics(d)
    print("paths", flush=True)
    results["tests"], results["deletions"], results["shifts"] = tests(d, dest)
    print("inference", flush=True)
    models, _, stability, calibration = metrics(d.assign(task=d.task + "Y"))
    for rows in (models, stability, calibration):
        for r in rows:
            r["task"] = r["task"][:-1]
    results.update(
        models=models,
        stability=stability,
        calibration=calibration,
        power=pd.read_csv(dest / "power.csv"),
    )
    folds = []
    for stage in ["dev", "eval"]:
        f = pd.read_csv(dest / (stage + "_folds.csv"))
        assert (f.latest < f.cut).all()
        for (layer, task, year), g in f.groupby(["layer", "task", "year"]):
            folds.append(
                {
                    "stage": stage,
                    "layer": layer,
                    "task": task,
                    "year": year,
                    "folds": len(g),
                    "n": g.test.sum(),
                    "train_min": g.train.min(),
                    "train_max": g.train.max(),
                    "cal_min": g.internal.min(),
                    "cal_max": g.internal.max(),
                    "supported": g.loc[g.support, "test"].sum(),
                    "scored": g.loc[g.calibrated, "test"].sum(),
                }
            )
    results["folds"] = folds
    out.mkdir(exist_ok=False)
    for name, rows in results.items():
        table(out / (name + ".csv"), rows)
    save(
        out / "audit.json",
        {
            "status": "DRAFT_NOT_LOCKED",
            "strict_pit": "INCONCLUSIVE",
            "natural_oos": 0,
            "inputs": inputs,
            "private": {
                k: sha(dest / k) for k in ["dev.lock", "power.lock", "eval.lock"]
            },
            "tables": {k: sha(out / (k + ".csv")) for k in results},
        },
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    report(*map(Path, sys.argv[1:]))

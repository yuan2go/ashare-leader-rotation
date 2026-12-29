"""Adapter for the registered R84 nested estimator and blocked paired inference."""

import json
import sys
from pathlib import Path

import data86
import numpy as np
import pandas as pd
from data85 import END, MY, OLD, SPLIT, START, parent, save, sha
from fit84 import TASKS, checkpower, forecast, verify
from scipy.stats import norm
from score83 import draws, pair, table
from score84 import components, metrics, tests

# The adapter only translates positions of regressors for the immutable estimator.
CONTEXT = ["breadth", "width", "gap", "location", "up", "above"]
FACTORS = ["recovered", "distance", "volume_sign", "relative"]
DISPLAY = dict(zip(parent.SHAPES, FACTORS))


def adapt(g):
    a = g.copy()
    # R62 industry means are market-relative daily log returns, before rolling.
    a["relative"] = a.r1 - (a.market_mean + a.industry_mean)
    a = a.rename(
        columns=dict(zip(CONTEXT + FACTORS, parent.FEATURES[-6:] + parent.COLS))
    )

    assert not a.columns.duplicated().any()
    return a


def fit(ev, dest, tag):
    assert tag in ("dev", "eval") and not (dest / (tag + ".lock")).exists()
    if tag == "eval":
        checkpower(dest)
    lo, hi = (START, SPLIT) if tag == "dev" else (SPLIT, END)
    locked = json.loads((dest / "inputs.json").read_bytes())
    assert locked["events"] == sha(dest / "events.parquet")
    events = pd.read_parquet(dest / "events.parquet", filters=[("i", "<", hi)])
    farm = set(
        pd.read_csv(OLD.parent / "R50/report/coverage.csv", dtype={"code": str})
        .query('group=="养殖"')
        .code
    ) | {MY}
    assert len(farm) == 6
    preds = []
    folds = []
    for layer in parent.LAYERS:
        name = "R62/v3/" + layer + ".parquet"
        assert sha(ev / name) == locked[name]
        daily = pd.read_parquet(ev / name, filters=[("i", "<", hi)])
        mapping = {}
        for year, block in daily[daily.i >= lo].groupby("year"):
            for sector, b in block.groupby("sector"):
                banned = set(
                    daily.loc[(daily.year < year) & daily.sector.eq(sector), "code"]
                )
                if MY in set(b.code):
                    banned.update(farm)
                mapping[year, sector] = banned
        g = adapt(daily.merge(events, on=["code", "i"], validate="1:1"))
        assert g.code.nunique() == 21 and np.array_equal(g.dt, parent.CAL[g.i])
        for task in TASKS:
            a = g.assign(stand=g[task[-1]])
            # T accepts all events. Keep only the registered B/Z comparison for first breaks.
            p, f = forecast(a, task[:-1] + "T", layer, lo, hi, mapping)
            if task.endswith("Y"):
                p = p.drop(
                    columns=[
                        prefix + k
                        for prefix in ("", "raw_", "gate_")
                        for k in parent.SHAPES
                    ]
                )
                p["task"] = f["task"] = task
            preds.append(p)
            folds.append(f)
            print(tag, layer, task, len(p), p.B.count(), flush=True)
    p = pd.concat(preds, ignore_index=True).sort_values(["code", "i", "layer", "task"])
    assert not p.duplicated(["code", "i", "layer", "task"]).any()
    p.to_parquet(dest / (tag + ".parquet"), index=False)
    pd.concat(folds, ignore_index=True).to_csv(
        dest / (tag + "_folds.csv"), index=False, lineterminator="\n"
    )
    save(
        dest / (tag + ".lock"),
        [
            sha(dest / k)
            for k in [
                "inputs.json",
                "events.parquet",
                tag + ".parquet",
                tag + "_folds.csv",
            ]
        ],
    )


def power(dest):
    verify(dest, "dev")
    assert not (dest / "power.lock").exists() and SPLIT - START >= 600
    d = pd.read_parquet(dest / "dev.parquet")
    rows = []
    for task, arm, frame in components(d):
        for layer in parent.LAYERS:
            x, a = pair(frame[frame.layer == layer], START, SPLIT)
            for j, name in enumerate(["brier", "recall"]):
                num, den = x[:, j].T
                sd = sim = normal = 0.0
                est = np.nan
                if den.sum() > 0:
                    est = num.sum() / den.sum()
                    noise = (num - est * den) / den.mean()
                    z = draws(noise[:, None], 60, END - SPLIT, 5303).ravel() / (
                        END - SPLIT
                    )
                    sd = z.std(ddof=1)
                    if sd > 1e-12:
                        alpha = 0.05 / 179
                        normal = norm.cdf(0.02 / sd - norm.isf(alpha))
                        sim = np.mean(z + 0.02 > np.quantile(z, 1 - alpha))
                rows.append(
                    {
                        "layer": layer,
                        "metric": name,
                        "task": task,
                        "arm": arm,
                        "calendar": len(x),
                        "days": a.i.nunique(),
                        "rows": len(a),
                        "positives": a.target.sum(),
                        "effect": 100 * est,
                        "sd": sd,
                        "normal": normal,
                        "simulation": sim,
                        "power": min(normal, sim),
                        "strict_p": 1,
                    }
                )
    table(dest / "power.csv", rows)
    save(dest / "power.lock", [sha(dest / k) for k in ["dev.lock", "power.csv"]])


def report(dest):
    verify(dest, "eval")
    out = dest / "report"
    out.mkdir()
    d = pd.read_parquet(dest / "eval.parquet")
    result = {}
    scores, result["deletions"], result["shifts"] = tests(d, dest)
    for s in scores:
        s.pop("bound123")
        s["bound179"] = min(1, s["p"] * 179)
    result["tests"] = scores
    result["models"], result["alerts"], result["stability"], result["calibration"] = (
        metrics(d)
    )
    result["power"] = pd.read_csv(dest / "power.csv")
    result["folds"] = pd.concat(
        [
            pd.read_csv(dest / (k + "_folds.csv"), dtype={"code": str})
            for k in ("dev", "eval")
        ]
    )
    for name, v in result.items():
        data = pd.DataFrame(v)
        if "arm" in data:
            data["arm"] = data.arm.replace(DISPLAY)
        table(out / (name + ".csv"), data)
    save(
        out / "audit.json",
        {
            "inputs": json.loads((dest / "inputs.json").read_bytes()),
            "private": {
                k: sha(dest / k) for k in ["dev.lock", "power.lock", "eval.lock"]
            },
            "status": "DRAFT_NOT_LOCKED",
            "natural_oos": 0,
            "strict_pit": "INCONCLUSIVE",
            "frozen": {
                k: sha(Path(k))
                for k in [
                    "engine.py",
                    "offline/engine.js",
                    "policy.json",
                    "inputs.py",
                    "offline/input.js",
                ]
            },
        },
    )


if __name__ == "__main__":
    ev, dest = map(Path, sys.argv[1:])
    data86.build(ev, dest)
    fit(ev, dest, "dev")
    power(dest)
    fit(ev, dest, "eval")
    report(dest)

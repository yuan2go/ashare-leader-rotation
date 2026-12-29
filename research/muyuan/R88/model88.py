"""Adapter for the registered R84 nested estimator and blocked paired inference."""

import json
import sys
from pathlib import Path

import data88
import numpy as np
import pandas as pd
from data85 import END, MY, OLD, SPLIT, START, parent, save, sha
from fit84 import checkpower, forecast, verify
from report83 import auc, shifts
from scipy.stats import norm
from score83 import draws, infer, pair, table
from score84 import metrics


def components(d):
    for task, part in d[~d.task.str.startswith("rich")].groupby("task"):
        yield task, "Z", part.assign(task="attempt")


def tests(d, dest):
    powers = (
        pd.read_csv(dest / "power.csv").set_index(["task", "layer", "metric"]).power
    )
    scores, cuts, control = [], [], []
    for task, _, a in components(d):
        rows, deleted = infer(a)
        for r in rows:
            r.pop("holm8")
            r.pop("bound95")
            r.update(
                task=task,
                arm="Z",
                power=powers.loc[task, r["layer"], r["metric"]],
                bound235=min(1, r["p"] * 235),
            )
            scores.append(r)
        cuts.extend(dict(x, task=task) for x in deleted)
        for layer in parent.LAYERS:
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
        assert len(items) == 24
        for j, v in enumerate(items):
            upper = min(1, max(upper, (28 - j) * v["p"]))
            v.update(holm28=upper)
    return scores, cuts, control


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
        for k, e in events.groupby("k"):
            g = daily.merge(data88.adapt(e), on=["code", "i"], validate="1:1")
            assert g.code.nunique() == 21 and np.array_equal(g.dt, parent.CAL[g.i])
            for y in ("F", "D"):
                for prefix in ("", "rich"):
                    task = f"{prefix}{y}{k}"
                    p, f = forecast(
                        g.assign(stand=g[y]), prefix + "T", layer, lo, hi, mapping
                    )
                    p = p.drop(
                        columns=[
                            pre + v
                            for pre in ("", "raw_", "gate_")
                            for v in parent.SHAPES
                        ]
                    )
                    p["task"] = f["task"] = task
                    preds.append(p)
                    folds.append(f)
        print(tag, layer, len(preds), flush=True)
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
                        alpha = 0.05 / 235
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
    result["tests"] = scores
    result["models"], result["alerts"], result["stability"], result["calibration"] = (
        metrics(d.assign(task=d.task + "Y"))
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
        if "task" in data:
            data["task"] = data.task.str.removesuffix("Y")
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


def diagnose(dest):
    events = pd.read_parquet(dest / "events.parquet")
    risk = events[events.i.between(SPLIT, END - 1)].copy()
    cols = ["F", "D", "ret", "net"]
    risk.loc[~(risk.ready < END), cols] = np.nan
    risk["sample"] = np.where(risk.code == MY, "MY", "peers")
    table(
        dest / "report/risk.csv",
        risk[
            [
                "sample",
                "code",
                "watch",
                "dt",
                "k",
                "weak",
                "strong",
                *data88.QUALITY,
                *cols,
            ]
        ],
    )
    rows = []
    for (k, sample), g in risk.dropna(subset=["F"]).groupby(["k", "sample"]):
        for y in ["F", "D"]:
            rows.append(
                dict(
                    k=k,
                    sample=sample,
                    target=y,
                    n=len(g),
                    rate=g[y].mean(),
                    **{
                        c: auc(
                            g[y].to_numpy(),
                            g[c].to_numpy() * (1 if c in ("weak", "pressure") else -1),
                        )
                        for c in data88.QUALITY
                        + ["weak", "entry_gap", "line_gap", "to_low"]
                    },
                )
            )
    table(dest / "report/ranks.csv", rows)


if __name__ == "__main__":
    ev, dest = map(Path, sys.argv[1:])
    data88.build(ev, dest)
    fit(ev, dest, "dev")
    power(dest)
    fit(ev, dest, "eval")
    report(dest)
    diagnose(dest)

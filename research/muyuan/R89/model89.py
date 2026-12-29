"""Adapter for the registered R84 nested estimator and blocked paired inference."""

import json
import sys
from pathlib import Path

import data89
import numpy as np
import pandas as pd
from data85 import END, MY, OLD, SPLIT, START, parent, save, sha
from fit84 import checkpower, verify
from fit89 import forecast
from report83 import auc, shifts
from scipy.stats import norm
from score83 import draws, infer, pair, table
from score84 import metrics


def components(d):
    for task, part in d.groupby("task"):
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
                bound263=min(1, r["p"] * 263),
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
        g = data89.joined(daily, events)
        assert g.code.nunique() == 21 and np.array_equal(g.dt, parent.CAL[g.i])
        for task in ("G", "T", "W", "richG", "richT", "richW"):
            p, f = forecast(g, task, layer, lo, hi, mapping)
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
                        alpha = 0.05 / 263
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
    out = dest / "report"
    e = pd.read_parquet(dest / "events.parquet")
    risk = e[e.i.between(SPLIT, END - 1)].copy()
    risk.loc[~(risk.short_ready < END), ["G", "r5next"]] = np.nan
    risk.loc[~(risk.long_ready < END), ["W", "T", "r15next", "policy"]] = np.nan
    risk.loc[~risk.active, ["W", "policy"]] = np.nan
    risk["sample"] = np.where(risk.code == MY, "MY", "peers")
    old = pd.read_csv(data89.PREV / "report/risk.csv", dtype={"code": str}).query(
        "k==5"
    )
    check = old.merge(risk[risk.active], on=["code", "dt", "watch"], validate="1:1")
    assert len(check) == len(old) == risk.active.sum()
    np.testing.assert_allclose(check.ret, check.r5next, atol=1e-9, equal_nan=True)
    table(
        out / "risk.csv",
        risk[
            [
                "sample",
                "code",
                "watch",
                "dt",
                "active",
                "profit",
                "strong",
                "records5",
                "acceleration",
                "stall",
                "G",
                "T",
                "W",
                "r5next",
                "r15next",
                "policy",
            ]
        ],
    )
    rows = []
    for (s, active), g in risk.groupby(["sample", "active"]):
        for field in ["all", "profit", "strong"]:
            for v, d in [("all", g)] if field == "all" else g.groupby(field):
                r = {
                    "sample": s,
                    "active": active,
                    "group": field,
                    "value": v,
                    "n": len(d),
                }
                for name in ["G", "T", "W", "r5next", "r15next", "policy"]:
                    r[name] = d[name].mean()
                    r["n_" + name] = d[name].count()
                rows.append(r)
    table(out / "strata.csv", rows)
    data = pd.read_parquet(dest / "eval.parquet")
    v = data[(data.code != MY) & data.task.str.startswith("rich")].dropna(
        subset=["target", "B", "plain"]
    )
    rows = []
    for (task, layer), g in v.groupby(["task", "layer"]):
        loss = (g[["B", "plain"]].sub(g.target, axis=0) ** 2).mean()
        rows.append(
            {
                "task": task,
                "layer": layer,
                "n": len(g),
                "plain_auc": auc(g.target.to_numpy(), g.plain.to_numpy()),
                "wide_auc": auc(g.target.to_numpy(), g.B.to_numpy()),
                "gain": 100 * (1 - loss.B / loss.plain),
            }
        )
    table(out / "wider.csv", rows)


if __name__ == "__main__":
    ev, dest = map(Path, sys.argv[1:])
    data89.build(ev, dest)
    fit(ev, dest, "dev")
    power(dest)
    fit(ev, dest, "eval")
    report(dest)
    diagnose(dest)

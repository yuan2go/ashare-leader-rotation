"""R83 blocked inference. Six comparisons per layer, two endpoints each."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data84 import END, LAYERS, MY, SPLIT, START, save, sha
from fit84 import SHAPES, TASKS, verify
from report83 import auc, measures, ratio, shifts
from scipy.stats import norm
from score83 import draws, infer, pair, table


def components(d):
    for task in ["Y", "T"]:
        for arm in ["Z"] if task == "Y" else [*SHAPES, "Z"]:
            g = d[d.task == task].copy()
            g["task"] = "attempt"
            for k in ["", "gate_"]:
                g[k + "Z"] = g[k + arm]
            yield task, arm, g


def power(dest):
    verify(dest, "dev")
    assert not (dest / "power.lock").exists()
    d = pd.read_parquet(dest / "dev.parquet")
    rows = []
    for task, arm, frame in components(d):
        for layer in LAYERS:
            x, a = pair(frame[frame.layer == layer], START, SPLIT)
            for j, name in enumerate(["brier", "recall"]):
                num, den = x[:, j].T
                sd = sim = normal = 0
                est = np.nan
                if den.sum() > 0:
                    est = num.sum() / den.sum()
                    noise = (num - est * den) / den.mean()
                    z = draws(noise[:, None], 60, END - SPLIT, 5303).ravel() / (
                        END - SPLIT
                    )
                    sd = z.std(ddof=1)
                    if sd > 1e-12:
                        alpha = 0.05 / 123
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
                        "effect": est * 100,
                        "sd": sd,
                        "normal": normal,
                        "simulation": sim,
                        "power": min(normal, sim),
                        "strict_p": 1,
                    }
                )
    table(dest / "power.csv", rows)
    save(dest / "power.lock", [sha(dest / k) for k in ["dev.lock", "power.csv"]])
    print(len(rows), "sealed", sum(r["power"] >= 0.8 for r in rows), "above threshold")


def tests(d, dest):
    scores = []
    cuts = []
    random = []
    powers = (
        pd.read_csv(dest / "power.csv")
        .set_index(["layer", "task", "arm", "metric"])
        .power
    )
    for task, arm, frame in components(d):
        rows, deleted = infer(frame)
        for row in rows:
            row.pop("holm8")
            row.pop("bound95")
            row.update(
                task=task,
                arm=arm,
                power=powers.loc[row["layer"], task, arm, row["metric"]],
            )
            scores.append(row)
        cuts.extend(dict(row, task=task, arm=arm) for row in deleted)
        for layer in LAYERS:
            z = shifts(frame[(frame.layer == layer) & frame.code.ne(MY)])
            if z:
                v = np.array([k["gain_pct"] for k in z[1:]])
                random.append(
                    {
                        "layer": layer,
                        "task": task,
                        "arm": arm,
                        "observed": z[0]["gain_pct"],
                        "usable": int(np.isfinite(v).sum()),
                        "as_good": int((v >= z[0]["gain_pct"]).sum()),
                        "overlap": np.median([k["overlap"] for k in z[1:]]),
                    }
                )
    for width in (60, 20, 120):
        upper = 0
        ordered = sorted(
            [v for v in scores if v["block"] == width], key=lambda x: x["p"]
        )
        assert len(ordered) == 24
        for j, v in enumerate(ordered):
            upper = min(1, max(upper, (28 - j) * v["p"]))
            v.update(holm28=upper, bound123=min(1, v["p"] * 123))
    return scores, cuts, random


def metrics(d):
    rows = []
    alarms = []
    stability = []
    bins = []
    for (task, layer, my), g in d.groupby(["task", "layer", d.code.eq(MY)]):
        keys = ["B", "Z"] if task.endswith("Y") else ["B", *SHAPES, "Z"]
        u = g[g.target.notna() & g.B.notna()]
        for arm in keys:
            meta = {
                "task": task,
                "layer": layer,
                "sample": "MY" if my else "peers",
                "arm": arm,
            }
            good = fp = pending = blocked = equal_b = equal_k = budget = 0
            for code, h in g.groupby("code"):
                k = measures(h, arm)
                b = measures(h, "B")
                good += k["hit"].sum()
                fp += len(k["false"])
                pending += k["alert"].sum() - len(k["indices"])
                blocked += k["blocked"]
                n = min(len(b["false"]), len(k["false"]))
                budget += n
                if n:
                    equal_b += b["hit"][: b["false"][n - 1] + 1].sum()
                    equal_k += k["hit"][: k["false"][n - 1] + 1].sum()
                for j in k["indices"]:
                    t = h.iloc[j]
                    alarms.append(
                        dict(
                            **meta,
                            code=code,
                            watch=t.watch,
                            date=t["dt"],
                            hit=int(k["hit"][j]),
                        )
                    )
            loss = (u[arm] - u.target) ** 2
            err = (u.B - u.target) ** 2
            for field in ["year", "sector"]:
                for val, q in u.groupby(field):
                    stability.append(
                        dict(
                            **meta,
                            group=field,
                            value=val,
                            n=len(q),
                            gain=100
                            * (
                                1
                                - ratio(loss.loc[q.index].sum(), err.loc[q.index].sum())
                            ),
                        )
                    )
            for bin_id, q in u.groupby(np.floor(u[arm] * 10)):
                bins.append(
                    dict(
                        **meta,
                        bin=int(bin_id),
                        n=len(q),
                        forecast=q[arm].mean(),
                        observed=q.target.mean(),
                    )
                )
            rows.append(
                dict(
                    **meta,
                    n=len(u),
                    events=u.target.sum(),
                    support=u.support.sum(),
                    hits=good,
                    miss=u.target.sum() - good,
                    false=fp,
                    blocked=blocked,
                    pending=pending,
                    equal_fp=budget,
                    equal_B=equal_b,
                    equal_arm=equal_k,
                    brier=loss.mean(),
                    gain=100 * (1 - ratio(loss.sum(), err.sum())),
                    auc=auc(u.target.to_numpy(), u[arm].to_numpy()),
                )
            )
    return rows, alarms, stability, bins


def report(dest, out):
    verify(dest, "eval")
    d = pd.read_parquet(dest / "eval.parquet").sort_values(["code", "i"])
    assert (
        set(d.task) == set(TASKS)
        and not d.duplicated(["code", "i", "layer", "task"]).any()
    )
    tables = {}
    tables["tests"], tables["deletions"], tables["shifts"] = tests(d, dest)
    tables["models"], tables["alerts"], tables["stability"], tables["calibration"] = (
        metrics(d)
    )
    tables["power"] = pd.read_csv(dest / "power.csv")
    tables["folds"] = pd.concat(
        [
            pd.read_csv(dest / (tag + "_folds.csv"), dtype={"code": str})
            for tag in ["dev", "eval"]
        ]
    )
    out.mkdir(exist_ok=True)
    for name, v in tables.items():
        table(out / (name + ".csv"), v)
    save(
        out / "audit.json",
        {
            "inputs": json.loads((dest / "inputs.json").read_bytes()),
            "private": {
                name: sha(dest / name)
                for name in ["dev.lock", "power.lock", "eval.lock"]
            },
            "status": "DRAFT_NOT_LOCKED",
            "strict_pit": "INCONCLUSIVE",
            "natural_oos": 0,
            "frozen": {
                k: sha(Path(k))
                for k in [
                    "engine.py",
                    "offline/engine.js",
                    "inputs.py",
                    "offline/input.js",
                    "policy.json",
                ]
            },
        },
    )


if __name__ == "__main__":
    if len(sys.argv) == 2:
        power(Path(sys.argv[1]))
    else:
        report(*map(Path, sys.argv[1:]))

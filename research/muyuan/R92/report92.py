"""R91 paired inference across the joint and four prespecified conditional contrasts."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from data92 import ARMS, END, MY, SPLIT, save, sha
from detail91 import dynamics, long_audit, risk, summaries
from fit84 import verify
from fit92 import ALL, EXT, LAYERS, components
from report83 import auc, measures
from score83 import infer, table
from score84 import metrics


def shift_summary(g):
    """Compute the same 843 circular offsets by counting pairs of observed dates."""
    n = END - SPLIT
    tally = np.zeros((3, n))
    for _, a in g.groupby("code"):
        i = a.i.to_numpy()
        err = (a.target - a.B).to_numpy()
        delta = (a.Z - a.B).to_numpy()
        offsets = (i[:, None] - i[None, :]).ravel() % n
        gain = 2 * err[:, None] * delta[None, :] - delta[None, :] ** 2
        tally[0] += np.bincount(offsets, minlength=n)
        tally[1] += np.bincount(offsets, weights=gain.ravel(), minlength=n)
        tally[2] += np.bincount(offsets, weights=np.repeat(err**2, len(i)), minlength=n)
    score = np.divide(
        100 * tally[1], tally[2], out=np.full(n, np.nan), where=tally[2] > 0
    )
    return {
        "observed": score[0],
        "usable": np.isfinite(score[1:]).sum(),
        "as_good": (score[1:] >= score[0]).sum(),
        "overlap": np.median(tally[0, 1:]),
    }


def paired(g):
    hits = before = fp = old_fp = budget = eq = old_eq = 0
    for _, b in g.groupby("code"):
        u, v = measures(b, "B"), measures(b, "Z")
        hits += v["hit"].sum()
        before += u["hit"].sum()
        fp += len(v["false"])
        old_fp += len(u["false"])
        n = min(len(u["false"]), len(v["false"]))
        if n:
            budget += n
            old_eq += u["hit"][: u["false"][n - 1] + 1].sum()
            eq += v["hit"][: v["false"][n - 1] + 1].sum()
    a = g.dropna(subset=["target", "B", "Z"])
    totals = []
    for arm in ("B", "Z"):
        top = 0
        size = 0
        for _, part in a.groupby("year"):
            subset = part.sort_values(
                [arm, "i", "code"], ascending=[False, True, True]
            ).head(len(part) // 10)
            top += subset.target.sum()
            size += len(subset)
        totals.append(top)
    return {
        "n": len(a),
        "events": a.target.sum(),
        "auc_base": auc(a.target.to_numpy(), a.B.to_numpy()),
        "auc_full": auc(a.target.to_numpy(), a.Z.to_numpy()),
        "brier_base": ((a.target - a.B) ** 2).mean(),
        "brier_full": ((a.target - a.Z) ** 2).mean(),
        "base_hits": before,
        "full_hits": hits,
        "base_false": old_fp,
        "full_false": fp,
        "equal_fp": budget,
        "equal_base": old_eq,
        "equal_full": eq,
        "quota": size,
        "quota_base": totals[0],
        "quota_full": totals[1],
    }


def one_task(sub):
    scores, cuts, control, comparisons = [], [], [], []
    for task, arm, a in components(sub):
        rows, deleted = [], []
        for stage in (LAYERS, ("BRIDGE", *EXT)):
            with patch("score83.LAYERS", stage):
                group, dropped = infer(a)
            rows.extend(group)
            deleted.extend(dropped)
        for r in rows:
            r.pop("holm8")
            r.pop("bound95")
            r.update(task=task, arm=arm, bound845=min(1, r["p"] * 845))
            r["support_ok"] = r["supported_rows"] == r["rows"] and r["rows"] > 0
            r["sample_ok"] = (
                min(r["days"], r["positive"], r["negative"]) >= 100
                and min(r["industries"], r["years"]) >= 3
            )
            r["stable"] = r["min_delete"] > 0
            r["pit_ok"] = False
            scores.append(r)
        cuts.extend(dict(x, task=task, arm=arm) for x in deleted)
        for layer in ALL:
            g = a[(a.layer == layer) & a.code.ne(MY)]
            meta = {"task": task, "layer": layer, "arm": arm}
            comparisons.append(dict(**meta, **paired(g)))
            control.append(
                dict(**meta, **shift_summary(g.dropna(subset=["B", "Z", "target"])))
            )
    return scores, cuts, control, comparisons


def tests(d, dest):
    powers = (
        pd.read_csv(dest / "power.csv")
        .set_index(["task", "layer", "metric", "arm"], verify_integrity=True)
        .power
    )
    with ProcessPoolExecutor(max_workers=3) as pool:
        items = list(pool.map(one_task, [g for _, g in d.groupby("task")]))
    scores, cuts, control, comparisons = (
        [row for part in items for row in part[j]] for j in range(4)
    )
    for r in scores:
        r["power"] = powers.loc[r["task"], r["layer"], r["metric"], r["arm"]]
        r["power_ok"] = r["power"] >= 0.8
    for block in (20, 60, 120):
        upper = 0.0
        ordered = sorted(
            [r for r in scores if r["block"] == block], key=lambda r: r["p"]
        )
        assert len(ordered) == 450
        for j, v in enumerate(ordered):
            upper = min(1.0, max(upper, (454 - j) * v["p"]))
            v.update(holm454=upper)
    return scores, cuts, control, comparisons


def eligibility(e, d):
    g = e[e.eligible].copy()
    g["universe"] = g.cohort.where(g.code.ne(MY), "MY")
    rows = []
    for (group, k), b in g.groupby(["universe", "k"]):
        for layer in [group] if group in EXT else ["BRIDGE", *LAYERS]:
            prefix = "fixed_" if layer == "FIXED_ONLY" else "sw_"
            seen = b[prefix + "excess"].notna()
            eligible = d[
                (d.layer == layer) & d.k.eq(k) & d.code.eq(MY).eq(group == "MY")
            ]
            frame = eligible[eligible.task.str.endswith("First")]
            counts = eligible.groupby("task").B.count()
            rows.append(
                dict(
                    group=group,
                    k=k,
                    layer=layer,
                    frozen=len(b),
                    gapped=b.continuous.eq(0).sum(),
                    lacking=(~seen & b.continuous.eq(1)).sum(),
                    peer=seen.sum(),
                    complete=len(frame),
                    securities=frame.code.nunique(),
                    sectors=frame.sector.nunique(),
                    **{u.split("_")[1]: v for u, v in counts.items()},
                )
            )
    return rows


def mechanics(e, d):
    out = []
    z = d[d.code.ne(MY) & d.layer.isin(["BRIDGE", *EXT])].dropna(
        subset=["B", "Z", "target"]
    )
    z = z.merge(
        e[["code", "i", "k", "floor_gap", "next_gap", "restricted"]],
        on=["code", "i", "k"],
        validate="m:1",
    )
    for (layer, task), g in z.groupby(["layer", "task"]):
        for h in ["target", "next", "three"] if task.endswith("Life") else ["target"]:
            y = (
                g.target.to_numpy()
                if h == "target"
                else (g.restricted > (1 if h == "next" else 3)).to_numpy()
            )
            out.append(
                dict(
                    layer=layer,
                    task=task,
                    outcome=h,
                    n=len(g),
                    positive=y.sum(),
                    **{
                        col: auc(y, g[col].to_numpy())
                        for col in ("floor_gap", "next_gap", *ARMS)
                    },
                )
            )
    return out


def report(dest, ext):
    verify(dest, "eval")
    inputs = json.loads((dest / "inputs.json").read_bytes())
    assert all(sha(ext / k) == v for k, v in inputs["source"]["digests"].items())
    d = pd.read_parquet(dest / "eval.parquet")
    e = pd.read_parquet(dest / "events.parquet", filters=[("i", ">=", SPLIT)])
    out = dest / "report"
    results = risk(e)
    results["eligibility"] = eligibility(e, d)
    results["mechanics"] = mechanics(e, d)
    results.update(summaries(d, e))
    results.update(long_audit(d))
    results["dynamic"] = dynamics(d)
    print("paths", flush=True)
    (
        results["tests"],
        results["deletions"],
        results["shifts"],
        results["comparisons"],
    ) = tests(d, dest)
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

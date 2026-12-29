"""Paired estimates and full-family inference. Holdout predictions are outside the family."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data95 import ARMS, CONTRASTS, END, MY, SPLIT, verify
from infer94 import matched, removals
from report83 import auc
from report92 import shift_summary
from score83 import table
from score95 import (
    CUM,
    DRAWS,
    HOLM,
    METRICS,
    N,
    resample,
    series,
    signals,
    weights,
)


def summaries(g, a):
    y = a.target.to_numpy()
    reports = []
    for arm in ARMS:
        p = a[arm].to_numpy()
        hit = a["hit_" + arm].to_numpy()
        fired = a["fire_" + arm].to_numpy()
        quota = top = 0
        for ix in a.groupby("year").indices.values():
            order = np.lexsort((a.code.to_numpy()[ix], a.i.to_numpy()[ix], -p[ix]))
            n = len(ix) // 10
            quota += n
            top += y[ix[order[:n]]].sum()
        reports.append(
            {
                "arm": arm,
                "n": len(y),
                "positive": y.sum(),
                "scored": g[arm].count(),
                "unscored": g[arm].isna().sum(),
                "support": a.support.sum(),
                "rate": y.mean() if len(y) else np.nan,
                "prob": p.mean() if len(y) else np.nan,
                "auc": auc(y, p),
                "brier": ((y - p) ** 2).mean() if len(y) else np.nan,
                "hits": hit.sum(),
                "false": (fired & (y == 0)).sum(),
                "pending": g.loc[g.target.isna(), "fire_" + arm].sum(),
                "quota": quota,
                "top": top,
            }
        )
    return reports


def bootstrap(data, width):
    w = weights(len(data), len(data), width, 5301)
    for k in range(0, N, 36):
        vals = data[:, k : k + 36]
        z = resample(w, vals.reshape(len(data), -1))
        for j, pair in enumerate(vals.transpose(1, 0, 2)):
            n, h = pair.sum(0)
            p = 1.0
            est = low = high = np.nan
            if h > 0:
                est = n / h
                num, den = z[2 * j : 2 * j + 2]
                good = den > 0
                if good.any():
                    noise = num[good] / den[good] - est
                    low, high = est - np.quantile(noise, [0.975, 0.025])
                    if good.all() and noise.std() > 1e-12:
                        p = (
                            1
                            + np.sum(
                                (num - 0.01 * den) / h - (est - 0.01)
                                >= est - 0.01 - 1e-12
                            )
                        ) / (DRAWS + 1)
            yield {
                "block": width,
                "effect": 100 * est,
                "low": 100 * low,
                "high": 100 * high,
                "p": p,
                "bound4477": min(1, CUM * p),
                "strict_p": 1,
                "status": "INCONCLUSIVE",
            }
        del z
        if k % 180 == 0:
            print("width", width, "at", k + len(vals[0]), flush=True)


def infer(dest):
    verify(dest, "eval")
    d = pd.read_parquet(dest / "eval.parquet")
    keys, data, groups = series(d, SPLIT, END)
    powers = pd.read_csv(dest / "power.csv")
    tests = []
    cuts = []
    models = []
    shifts = []
    equal = []
    for (layer, task), (g, a) in groups.items():
        for r in summaries(g, a):
            models.append(dict(layer=layer, task=task, sample="peers", **r))
        for ref, arm in CONTRASTS:
            equal.append(
                dict(layer=layer, task=task, ref=ref, arm=arm, **matched(a, ref, arm))
            )
            shifts.append(
                dict(
                    layer=layer,
                    task=task,
                    ref=ref,
                    arm=arm,
                    **shift_summary(a.assign(B=a[ref], Z=a[arm])),
                )
            )
    for (layer, task), g in d[d.code.eq(MY)].groupby(["layer", "task"]):
        g = signals(g)
        for r in summaries(g, g.dropna(subset=["target", *ARMS])):
            models.append(dict(layer=layer, task=task, sample="MY", **r))
    print("budgets and offsets", flush=True)
    meta = []
    for m, r in zip(keys, powers.itertuples(), strict=True):
        assert all(getattr(r, k) == v for k, v in m.items())
        _, a = groups[m["layer"], m["task"]]
        drops = removals(m, a, METRICS.index(m["metric"]))
        cuts.extend(drops)
        rem = np.min([v["remaining"] for v in drops]) if drops else np.nan
        days = a.i.nunique()
        positives = a.target.sum()
        negatives = len(a) - positives
        sectors = a.sector.nunique()
        years = a.year.nunique()
        meta.append(
            dict(
                **m,
                rows=len(a),
                positive=positives,
                negative=negatives,
                days=days,
                sectors=sectors,
                years=years,
                support=a.support.sum(),
                sample_ok=(
                    min(positives, negatives, days) >= 100 and min(sectors, years) >= 3
                ),
                support_ok=len(a) > 0 and a.support.all(),
                min_delete=rem,
                stable=rem > 0,
                power=r.power,
                power_ok=r.power >= 0.8,
                pit_ok=False,
            )
        )
    for width in (60, 20, 120):
        block = [
            dict(**m, **r) for m, r in zip(meta, bootstrap(data, width), strict=True)
        ]
        upper = 0.0
        for j, r in enumerate(sorted(block, key=lambda r: r["p"])):
            upper = min(1, max(upper, (HOLM - j) * r["p"]))
            r["holm684"] = upper
        tests.extend(block)
        print("inference", width, flush=True)
    folds = []
    for tag in ["dev", "eval"]:
        f = pd.read_csv(dest / (tag + "_folds.csv"))
        assert (f.latest < f.cut).all() and (f.last_decision + 60 < f.cut).all()
        for (layer, task, year), u in f.groupby(["layer", "task", "year"]):
            folds.append(
                {
                    "stage": tag,
                    "layer": layer,
                    "task": task,
                    "year": year,
                    "folds": len(u),
                    "n": u.test.sum(),
                    "train_min": u.train.min(),
                    "train_max": u.train.max(),
                    "inner_min": u.inner.min(),
                    "inner_max": u.inner.max(),
                    "gate_min": u.gate_n.min(),
                    "train_pos_min": u.positive.min(),
                    "inner_pos_min": u.inner_pos.min(),
                    "regular_min": u.regular.min(),
                    "scored": u.scored.sum(),
                    "supported": u.loc[u.support, "test"].sum(),
                }
            )
    folder = dest / "stats"
    folder.mkdir(exist_ok=False)
    for name, rows in {
        "tests": tests,
        "equal": equal,
        "models": models,
        "shifts": shifts,
        "deletions": cuts,
        "folds": folds,
        "power": powers,
    }.items():
        table(folder / (name + ".csv"), rows)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    infer(Path(sys.argv[1]))

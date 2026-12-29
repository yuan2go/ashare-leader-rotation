"""Historical diagnostics on locked predictions. No stock identifiers are published."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data94 import ARMS, END, MY, OLD, SPLIT, pairs, save, sha, verify
from report83 import auc
from score83 import table
from score94 import DRAWS, signals

KEYS = ["layer", "task", "code", "watch", "i"]


def check_prior(dest, old):
    lock = json.loads((dest / "inputs.json").read_bytes())
    rows = []
    for stage in ("dev", "eval"):
        f = stage + ".parquet"
        assert sha(old / f) == lock["inputs"][f]
        prior = pd.read_parquet(old / f)
        data = pd.read_parquet(dest / f)
        left = data[data.task.str.split("_").str[1].isin(["First", "Long", "Break3"])]
        right = prior[
            prior.task.str.split("_").str[1].isin(["First", "Long", "Break3"])
        ]
        c = left.merge(right, on=KEYS, suffixes=("", "_prior"), validate="1:1")
        assert len(c) == len(left) == len(right)
        for name in ("target", "ready", "support"):
            np.testing.assert_array_equal(c[name], c[name + "_prior"])
        for model in ("B", "Z"):
            for prefix in ("", "gate_"):
                x, y = c[prefix + "Free" + model], c[prefix + model]
                np.testing.assert_allclose(x, y, atol=1e-10, rtol=1e-9, equal_nan=True)
                rows.append(
                    {
                        "stage": stage,
                        "field": prefix + model,
                        "matched": len(c),
                        "scored": x.count(),
                        "maximum": (x - y).abs().max(),
                    }
                )
            np.testing.assert_array_equal(
                c["Free" + model] > c["gate_Free" + model],
                c[model] > c["gate_" + model],
            )
    return rows


def case_summary(c):
    assert len(c) == 745
    rows = []
    for moving, part in c.groupby("moving"):
        for outcome, g in [("all", part), *part.groupby("outcome")]:
            rows.append(
                {
                    "moving": moving,
                    "outcome": outcome,
                    "n": len(g),
                    "long": g.held.ge(21).sum(),
                    "lag": g.offset.median(),
                    "complete": g.higher.count(),
                    "new_high": g.higher.sum(),
                    "high_rate": g.higher.mean(),
                    "median_decline": g.drawdown.median()
                    if g.drawdown.count()
                    else np.nan,
                }
            )
    return rows


def long_calls(d):
    fixed = pairs().reset_index(drop=True)
    fixed["case"] = np.arange(1, 746)
    winner = fixed.held.ge(21)
    cases = fixed.loc[winner, ["case", "held"]].copy()
    summary = []
    view = d[(d.layer == "BRIDGE") & d.task.str.endswith("_Long") & d.code.ne(MY)]
    by_k = {}
    for k, g in view.groupby("k"):
        by_k[k] = fixed.merge(
            signals(g), on=["code", "watch"], how="left", validate="1:1"
        )
        a = by_k[k]
        known = a.target.notna()
        assert (a.target[known] == winner[known]).all() and known[winner].all()
    for arm in ARMS:
        issued = []
        pending = []
        for k, a in by_k.items():
            called = a["fire_" + arm].eq(True)
            issued.append(called)
            pending.append(called & a.target.isna())
            cases[arm + str(k)] = called[winner].astype(int)
            summary.append(
                {
                    "arm": arm,
                    "k": k,
                    "scored": a[arm].count(),
                    "mature": a.loc[a.target.notna(), arm].count(),
                    "hits": (called & winner).sum(),
                    "nonlong": (called & ~winner).sum(),
                    "false": (called & ~winner & a.target.notna()).sum(),
                    "pending": (called & a.target.isna()).sum(),
                }
            )
        union = np.logical_or.reduce(issued)
        summary.append(
            {
                "arm": arm,
                "k": 0,
                "scored": np.nan,
                "mature": np.nan,
                "hits": (union & winner).sum(),
                "nonlong": (union & ~winner).sum(),
                "false": (union & ~winner & ~np.logical_or.reduce(pending)).sum(),
                "pending": np.logical_or.reduce(pending).sum(),
            }
        )
    old = pd.read_csv(OLD / "report/long33.csv")
    for k in (1, 3, 5):
        for arm in ("B", "Z"):
            np.testing.assert_array_equal(
                old[f"{arm}{k}_alert"], cases[f"Free{arm}{k}"]
            )
    return cases, summary


def calibration(d):
    rows = []
    strata = []
    for (layer, task), v in (
        d[d.code.ne(MY)].dropna(subset=["target", *ARMS]).groupby(["layer", "task"])
    ):
        for year, g in [(0, v), *v.groupby("year")]:
            y = g.target.to_numpy()
            for arm in ARMS:
                p = g[arm].to_numpy()
                b = g["beta" + arm[-1]].to_numpy()
                rows.append(
                    {
                        "layer": layer,
                        "task": task,
                        "year": year,
                        "arm": arm,
                        "n": len(y),
                        "positive": y.sum(),
                        "rate": y.mean(),
                        "prob": p.mean(),
                        "bias_pp": 100 * (p - y).mean(),
                        "auc": auc(y, p),
                        "brier": ((p - y) ** 2).mean(),
                        "negative_free": (b < 0).sum(),
                        "unique": len(np.unique(p)),
                    }
                )
        if not task.endswith("Long"):
            continue
        # Within a single calibration map two strictly increasing maps have equal AUC.
        for arm in ARMS:
            num = den = tied = 0.0
            for _, g in v.groupby(["year", "sector", "beta" + arm[-1]]):
                y = g.target.to_numpy()
                n = y.sum() * (len(g) - y.sum())
                if not n:
                    continue
                p = g[arm].to_numpy()
                raw = g["s" + arm[-1]].to_numpy()
                val = auc(y, p)
                before = auc(y, raw)
                b = g["beta" + arm[-1]].iloc[0]
                expected = (
                    0.5
                    if arm.startswith("Mono") and b <= 0
                    else 1 - before
                    if arm.startswith("Free") and b < 0
                    else before
                )
                np.testing.assert_allclose(val, expected, atol=1e-8)
                num += n * val
                den += n
                if np.ptp(p) == 0:
                    tied += n
            strata.append(
                {
                    "layer": layer,
                    "task": task,
                    "arm": arm,
                    "pairs": den,
                    "constant_pairs": tied,
                    "auc": num / den if den else np.nan,
                }
            )
    return rows, strata


def paths(d, e):
    late = []
    mechanism = []
    for (layer, k, my), g in d[d.task.str.endswith("_Long")].groupby(
        ["layer", "k", d.code.eq(MY)]
    ):
        part = g[["code", "k", "watch"]].merge(
            e, on=["code", "k", "watch"], validate="1:1"
        )
        assert len(part) == len(g)
        key = {"layer": layer, "k": k, "sample": "MY" if my else "peers"}
        for ordinary, b in part.groupby("ordinary"):
            known = b.dropna(subset=["Late"])
            late.append(
                dict(
                    **key,
                    ordinary=ordinary,
                    eligible=len(b),
                    n=len(known),
                    early5=known.early5.sum(),
                    hit10=known.P10by20.sum(),
                    slow10=known.slow10.sum(),
                    late=known.Late.sum(),
                    hit15=known.P15by20.sum(),
                    slow15=known.slow15.sum(),
                    late15=known.Late15.sum(),
                    long=known.Long.sum(),
                    late_long=(known.Long * known.Late).sum(),
                )
            )
        matured = part.dropna(subset=["Tech"])
        mechanism.append(
            dict(
                **key,
                eligible=len(part),
                mature=len(matured),
                breaks=matured.Break3.sum(),
                tech=matured.Tech.sum(),
                damage=matured.Damage.sum(),
                other=(matured.Break3 - matured.Tech - matured.Damage).sum(),
            )
        )
    return late, mechanism


def fixed_late(e):
    z = pairs().reset_index(drop=True)
    out = []
    for k in (1, 3, 5):
        g = z.merge(e[e.k == k], on=["code", "watch"], how="left", validate="1:1")
        assert len(g) == 745
        for long, b in g.groupby(g.held >= 21):
            c = b[b.ordinary.eq(True)]
            m = c.dropna(subset=["Late"])
            out.append(
                {
                    "k": k,
                    "long": long,
                    "n": len(b),
                    "active": b.i.count(),
                    "ordinary": len(c),
                    "mature": len(m),
                    "hit10": m.P10by20.sum(),
                    "late": m.Late.sum(),
                    "late15": m.Late15.sum(),
                }
            )
    return out


def cross_year(d):
    rows = []
    z = d[d.task.str.endswith("_Long") & d.code.ne(MY)].dropna(subset=["target", *ARMS])
    for (layer, k), g in z.groupby(["layer", "k"]):
        for arm in ARMS:
            all_n = g.target.sum() * (len(g) - g.target.sum())
            if all_n == 0:
                continue
            same = good = 0.0
            for _, b in g.groupby("year"):
                n = b.target.sum() * (len(b) - b.target.sum())
                if n:
                    same += n
                    good += n * auc(b.target.to_numpy(), b[arm].to_numpy())
            total = all_n * auc(g.target.to_numpy(), g[arm].to_numpy())
            rows.append(
                {
                    "layer": layer,
                    "k": k,
                    "arm": arm,
                    "total": all_n,
                    "same": same,
                    "within": good / same if same else np.nan,
                    "between": (total - good) / (all_n - same)
                    if all_n > same
                    else np.nan,
                }
            )
    return rows


def late_audit(d, e):
    rows = []
    view = d[d.task.str.endswith("_Late") & d.code.ne(MY)]
    for (layer, k), a in view.groupby(["layer", "k"]):
        g = signals(a).merge(
            e[["code", "watch", "k", "Late15", "Long"]],
            on=["code", "watch", "k"],
            validate="1:1",
        )
        known = g.dropna(subset=["target", *ARMS])
        for arm in ARMS:
            called = known[known["fire_" + arm]]
            hit = called[called.target.eq(1)]
            rows.append(
                {
                    "layer": layer,
                    "k": k,
                    "arm": arm,
                    "mature": len(known),
                    "long": known.Long.sum(),
                    "long_alert": called.Long.sum(),
                    "late": known.target.sum(),
                    "hit": len(hit),
                    "late_long": hit.Long.sum(),
                    "late15": known.Late15.sum(),
                    "late15_alert": called.Late15.sum(),
                }
            )
    return rows


def conditional(d, e):
    """Label-only subgroup analysis, no conditioning of the published alerts."""
    z = d[d.task.str.endswith(("_Tech", "_Damage"))].merge(
        e[["code", "k", "watch", "Break3", "Tech", "Damage"]],
        on=["code", "k", "watch"],
        validate="m:1",
    )
    out = []
    for (layer, task, my), a in (
        z[z.Break3.eq(1)]
        .dropna(subset=["target", *ARMS])
        .groupby(["layer", "task", z.code.eq(MY)])
    ):
        for kind, g in [("break", a), ("resolved", a[a.Tech + a.Damage == 1])]:
            y = g.target.to_numpy()
            for arm in ARMS:
                out.append(
                    {
                        "layer": layer,
                        "task": task,
                        "sample": "MY" if my else "peers",
                        "group": kind,
                        "arm": arm,
                        "n": len(g),
                        "positive": y.sum(),
                        "auc": auc(y, g[arm].to_numpy()),
                    }
                )
    return out


def diagnostics(dest, old):
    verify(dest, "eval")
    lock = json.loads((dest / "inputs.json").read_bytes())
    assert lock["cases"] == sha(dest / "cases.csv")
    results = {
        "prior": check_prior(dest, old),
        "triggers": case_summary(pd.read_csv(dest / "cases.csv")),
    }
    d = pd.read_parquet(dest / "eval.parquet")
    e = pd.read_parquet(
        dest / "events.parquet", filters=[("i", ">=", SPLIT), ("eligible", "=", True)]
    )
    assert (d.i < END).all()
    results["long33"], results["calls"] = long_calls(d)
    results["annual"], results["within"] = calibration(d)
    results["late"], results["mechanism"] = paths(d, e)
    results["fixed745"] = fixed_late(e)
    results["conditional"] = conditional(d, e)
    results["cross_year"] = cross_year(d)
    results["late_audit"] = late_audit(d, e)
    out = dest / "details"
    out.mkdir(exist_ok=True)
    for name, data in results.items():
        table(out / (name + ".csv"), data)
    print("reconciled R93, 745 cases and 33 long trends", flush=True)


def class_support(dest):
    rows = []
    for stage in ("dev", "eval"):
        g = pd.read_csv(dest / (stage + "_folds.csv"))
        for (layer, task, year), f in g.groupby(["layer", "task", "year"]):
            rows.append(
                {
                    "stage": stage,
                    "layer": layer,
                    "task": task,
                    "year": year,
                    "train_pos_min": f.positive.min(),
                    "train_pos_max": f.positive.max(),
                    "train_neg_min": (f.train - f.positive).min(),
                    "inner_pos_min": f.inner_pos.min(),
                    "inner_pos_max": f.inner_pos.max(),
                    "inner_neg_min": (f.inner - f.inner_pos).min(),
                }
            )
    return rows


def report(dest):
    verify(dest, "eval")
    folder = dest / "report"
    folder.mkdir(exist_ok=True)
    table(folder / "class_support.csv", class_support(dest))
    for source in ["stats", "details"]:
        for p in (dest / source).glob("*.csv"):
            (folder / p.name).write_bytes(p.read_bytes())
    assert (
        len(pd.read_csv(folder / "tests.csv")) == 3780
        and len(pd.read_csv(folder / "long33.csv")) == 33
    )
    info = json.loads((dest / "inputs.json").read_bytes())
    save(
        folder / "audit.json",
        {
            "inputs": info,
            "private": {
                k: sha(dest / k) for k in ["dev.lock", "power.lock", "eval.lock"]
            },
            "draws": DRAWS,
            "tables": {p.stem: sha(p) for p in sorted(folder.glob("*.csv"))},
            "strict_pit": "INCONCLUSIVE",
            "status": "DRAFT_NOT_LOCKED",
            "natural_oos": 0,
        },
    )
    print("tables", len(list(folder.glob("*.csv"))))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    {"diagnostics": diagnostics, "report": report}[sys.argv[1]](
        *map(Path, sys.argv[2:])
    )

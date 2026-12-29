"""Paired inference, survival, and descriptive checks. Export aggregates only."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from data90 import ALL, EXT, LAYERS, MY, ROOT, SPLIT, H, save, sha
from fit84 import verify
from fit90 import components
from report83 import auc, shifts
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
                bound297=min(1, r["p"] * 297),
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
        assert len(items) == 30
        for j, v in enumerate(items):
            upper = min(1, max(upper, (34 - j) * v["p"]))
            v.update(holm34=upper)
    return scores, cuts, control


def km(g):
    prob = 1.0
    for t in range(1, 61):
        at = int((g.observed >= t).sum())
        lost = int(((g.observed == t) & (g.broken == 1)).sum())
        if at:
            prob *= 1 - lost / at
        elif prob:
            prob = np.nan
        yield {"day": t, "risk": at, "fail": lost, "survival": prob}


def ic(a, b):
    if a.nunique() < 2 or b.nunique() < 2:
        return np.nan
    return a.rank().corr(b.rank())


def diagnostic(g):
    z = g.dropna(subset=["Space"])
    v = z.s20.to_numpy()
    up = np.expm1(z.U20)
    down = -np.expm1(-z.D20)
    hit = z.Space.eq(1)
    assert (z.before20 <= z.U20).all()
    return {
        "n": len(z),
        "reached": hit.sum(),
        "before": (z.before20 >= 3 * z.s20).sum(),
        "down_then_reached": (hit & z["first"].eq(-1)).sum(),
        "after_only": (hit & (z.before20 < 3 * z.s20)).sum(),
        "sigma_ic_up": ic(z.U20, z.s20),
        "sigma_ic_down": ic(z.D20, z.s20),
        "sigma_ic_norm": ic(z.norm, z.s20),
        "sigma_auc_up": auc((up >= 0.1).to_numpy(), v),
        "sigma_auc_down": auc((down >= 0.1).to_numpy(), v),
        "sigma_auc_race": auc(z.Race.to_numpy(), v),
        "sigma_auc_space": auc(z.Space.to_numpy(), v),
        **{
            name + "_" + k: int(z[name].eq(val).sum())
            for name in ["first", "asym"]
            for k, val in zip(["up", "down", "none"], [1, -1, 0], strict=True)
        },
    }


def distribution(g, h):
    z = g.dropna(subset=[f"U{h}"])
    u = z[f"U{h}"]
    down = z[f"D{h}"]
    return {
        "h": h,
        "n": len(z),
        "censored": len(g) - len(z),
        "survive": z[f"survive{h}"].mean(),
        "up_sigma": (u / z.s20).median(),
        "down_sigma": (down / z.s20).median(),
        "pre_up50": np.expm1(z[f"before{h}"]).median(),
        **{
            name + str(q): value.quantile(q / 100)
            for q in (25, 50, 75, 90)
            for name, value in [("up", np.expm1(u)), ("down", -np.expm1(-down))]
        },
        **{"reach" + str(q): int((np.expm1(u) >= q / 100).sum()) for q in [5, 10, 15]},
        **{"fall" + str(q): int((-np.expm1(-down) >= q / 100).sum()) for q in [5, 10]},
    }


def paths(e, ext):
    raw = pd.read_parquet(ext / "bars.parquet", filters=[("i", ">=", SPLIT)])
    chosen = pd.read_parquet(ext / "sample.parquet")
    coverage = []
    for layer in EXT:
        z = e[e.cohort == layer]
        u = z[z.eligible]
        sel = set(chosen[chosen.cohort == layer].code)
        traded = raw[(raw.cohort == layer) & raw.is_suspended.eq(False)]
        st = traded.groupby("code").is_st.all()
        coverage.append(
            {
                "layer": layer,
                "selected": len(sel),
                "no_trades": len(sel - set(traded.code)),
                "all_st": int(st.sum()),
                "traded": traded.code.nunique(),
                "missing_limits": traded.up_limit.isna().sum(),
                "active_codes": z.code.nunique(),
                "active": len(z),
                "overlap": z.reason.eq("overlap").sum(),
                "state": z.reason.eq("status").sum(),
                "final_codes": u.code.nunique(),
                "sectors": u.sector.nunique(),
                "rows": len(u),
            }
        )
    orig = e[e.cohort.eq("ORIG") & e.code.ne(MY)]
    groups = {
        "ORIG": orig[orig.active],
        "early": orig[~orig.active],
        "MY": e[e.active & e.code.eq(MY)],
    }
    for layer in EXT:
        groups[layer] = e[e.eligible & e.cohort.eq(layer)]
    pairs = pd.read_csv(ROOT / "R88/report/pairs.csv", dtype={"code": str}).query(
        'sample=="peers" and arm=="E"'
    )
    kept = groups["ORIG"].merge(
        pairs[["code", "signal", "held"]],
        left_on=["code", "watch"],
        right_on=["code", "signal"],
        validate="1:1",
    )
    assert len(kept) == 469 and kept.held.min() > 5
    groups.update(
        {
            "6-10": kept[kept.held <= 10],
            "11-20": kept[kept.held.between(11, 20)],
            "21+": kept[kept.held > 20],
        }
    )
    assert [len(g) for g in groups.values() if "held" in g] == [288, 148, 33]
    return {
        "coverage": coverage,
        "survival": [dict(sample=k, **row) for k, g in groups.items() for row in km(g)],
        "horizons": [
            dict(sample=k, **distribution(g, h)) for k, g in groups.items() for h in H
        ],
        "order": [dict(sample=k, **diagnostic(g)) for k, g in groups.items()],
    }


def accuracy(d, e):
    rows = []
    strata = []
    sub = d[d.task.eq("Space")].merge(e, on=["code", "i"], validate="m:1")
    for (layer, my), z in sub.groupby(["layer", sub.code.eq(MY)]):
        for arm in ["B", "Z"]:
            meta = {"layer": layer, "sample": "MY" if my else "peers", "arm": arm}
            a = z.dropna(subset=["target", arm, arm + "50"]).copy()
            lo, mid, hi = [a[arm + str(q)] for q in [25, 50, 75]]
            est = np.expm1(mid * a.s20)
            actual = np.expm1(a.U20)
            rows.append(
                dict(
                    **meta,
                    n=len(a),
                    rank_actual=ic(est, actual),
                    rank_norm=ic(mid, a.norm),
                    score_ic=ic(a[arm], a.norm),
                    continuing_ic=ic(a[arm], a.before20 / a.s20),
                    score_ic_down=ic(a[arm], a.D20 / a.s20),
                    mae_norm=(a.norm - mid).abs().mean(),
                    mae_pp=100 * (actual - est).abs().mean(),
                    coverage=a.norm.between(lo, hi).mean(),
                    width=(hi - lo).mean(),
                )
            )
            # Retrospective descriptive thirds only. Mid-ranks keep ties together.
            a["third"] = np.ceil(a[arm].rank(pct=True) * 3).astype(int)
            for third, b in a.groupby("third"):
                strata.append(
                    dict(
                        **meta,
                        third=third,
                        n=len(b),
                        forecast=b[arm].mean(),
                        real=b.target.mean(),
                        U50=np.expm1(b.U20).median(),
                        D50=-np.expm1(-b.D20).median(),
                        norm50=b.norm.median(),
                        before=(b.before20 >= 3 * b.s20).mean(),
                        life=b.Life.mean(),
                        race=b.Race.mean(),
                        first_down=b["first"].eq(-1).mean(),
                    )
                )
    return rows, strata


def cross_target(d, e):
    """Post-hoc endpoint audit. No changes to predictions, thresholds or tests."""
    z = d.merge(e, on=["code", "i"], validate="m:1")
    z = z.dropna(subset=["B", "Z", "Space"])
    rows = []
    for (layer, task, my), a in z.groupby(["layer", "task", z.code.eq(MY)]):
        pre = (a.before20 >= 3 * a.s20).to_numpy()
        positive = a.Space.eq(1).to_numpy()
        for arm in ["B", "Z"]:
            p = a[arm].to_numpy()
            rows.append(
                {
                    "layer": layer,
                    "task": task,
                    "sample": "MY" if my else "peers",
                    "arm": arm,
                    "n": len(a),
                    "pre": pre.sum(),
                    "anytime": positive.sum(),
                    "pre_auc": auc(pre, p),
                    "pre10": (a.before20 >= np.log1p(0.10)).sum(),
                    "any10": (a.U20 >= np.log1p(0.10)).sum(),
                    "any_auc": auc(positive, p),
                    "pre_ic": ic(a[arm], a.before20 / a.s20),
                    "any_ic": ic(a[arm], a.norm),
                }
            )
    return rows


def report(dest, ext):
    verify(dest, "eval")
    inputs = json.loads((dest / "inputs.json").read_bytes())
    assert all(sha(ext / k) == v for k, v in inputs["source"]["digests"].items())
    d = pd.read_parquet(dest / "eval.parquet")
    e = pd.read_parquet(dest / "events.parquet", filters=[("i", ">=", SPLIT)])
    out = dest / "report"
    results = paths(e, ext)
    results["cross_target"] = cross_target(d, e)
    results["distance"], results["thirds"] = accuracy(d, e)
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

"""Matched landmark dynamics, competing probabilities and locked long-event attribution."""

import numpy as np
import pandas as pd
from data91 import CLOCKS, END, MY, SPLIT, pairs
from report83 import auc
from report90 import ic, km
from score83 import draws, signals


def risk(e):
    coverage = []
    stats = []
    curves = []
    e = e.assign(sample=e.cohort.where(e.code != MY, "MY"))
    for (sample, k), raw in e.groupby(["sample", "k"]):
        g = raw[raw.eligible]
        meta = {"sample": sample, "k": k}
        coverage.append(
            dict(
                **meta,
                active=len(raw),
                status=raw.reason.eq("status").sum(),
                overlap=raw.reason.eq("overlap").sum(),
                eligible=len(g),
                stocks=g.code.nunique(),
                sectors=g.sector.nunique() if sample.startswith("EXT") else np.nan,
                total_unique=e.loc[
                    e["sample"].eq(sample) & e.eligible, ["code", "watch"]
                ]
                .drop_duplicates()
                .shape[0],
            )
        )
        curve = list(km(g))
        curves.extend(dict(**meta, **z) for z in curve)
        a = g.dropna(subset=["First"])
        fail = (a.First == 0) & (a.none == 0)
        row = dict(
            **meta,
            n=len(a),
            hit=a.First.sum(),
            break_first=fail.sum(),
            none=a.none.sum(),
            full=(a.U20 >= 3 * a.s20).sum(),
            long_n=g.Long.count(),
            long=g.Long.sum(),
            life_n=g.Life.count(),
            life=g.Life.sum(),
            km_median=next((r["day"] for r in curve if r["survival"] <= 0.5), np.nan),
            full_median=np.expm1(a.U20).median(),
            before_median=np.expm1(a.before20).median(),
            before75=np.expm1(a.before20).quantile(0.75),
            **{f"survive{n}": curve[n - 1]["survival"] for n in (5, 10, 20)},
            **{f"hit{n}": (a.before20 >= np.log1p(n / 100)).sum() for n in (5, 10, 15)},
        )
        assert row["hit"] + row["break_first"] + row["none"] == len(a)
        stats.append(row)
    return {"coverage": coverage, "paths": stats, "survival": curves}


def gain(y, p, q):
    base = ((p - y) ** 2).sum()
    return 100 * (1 - ((q - y) ** 2).sum() / base) if base > 0 else np.nan


def duration(a, arm):
    pred = a[arm + "_duration"]
    return {
        "n": len(a),
        "actual": a.restricted.mean(),
        "pred": pred.mean(),
        "mae": (pred - a.restricted).abs().mean(),
        "rank": ic(pred, a.restricted),
    }


def distance(a, arm):
    lo, mid, hi = [a[arm + "_q" + str(q)] for q in (25, 50, 75)]
    obs = np.expm1(a.before20)
    pred = np.expm1(a.s20 * mid)
    rem = a[arm + "_none"]
    hit = a[arm]
    broken = 1 - hit - rem
    assert (broken >= -1e-12).all() and (rem >= 0).all()
    brier = (
        (hit - a.First) ** 2
        + (rem - a.none) ** 2
        + (broken - (1 - a.First - a.none)) ** 2
    )
    return {
        "n": len(a),
        "actual": obs.mean(),
        "pred": pred.mean(),
        "mae_pp": 100 * (pred - obs).abs().mean(),
        "coverage": a.scale.between(lo, hi).mean(),
        "rank": ic(pred, obs),
        "norm_rank": ic(mid, a.scale),
        "score_rank": ic(hit, a.scale),
        "three_brier": brier.mean(),
        "hit": hit.mean(),
        "break_first": broken.mean(),
        "none": rem.mean(),
    }


def summaries(d, e):
    dist = []
    life = []
    simple = []
    ranks = []
    key = ["code", "watch", "k"]
    z = d.merge(
        e[key + ["scale", "before20", "First", "none", "s20", "restricted"]],
        on=key,
        validate="m:1",
    )
    for (layer, my, task, k), f in z.groupby(["layer", z.code.eq(MY), "task", "k"]):
        meta = {"layer": layer, "sample": "MY" if my else "peers", "task": task, "k": k}
        a = f.dropna(subset=["B", "Z", "target"])
        for arm in ("B", "Z"):
            if task.endswith("First"):
                dist.append(dict(**meta, arm=arm, **distance(a, arm)))
                for t in [5, 10, 15]:
                    pred = a[arm + "_p" + str(t)]
                    y = (a.before20 >= np.log1p(t / 100)).astype(float)
                    simple.append(
                        dict(
                            **meta,
                            arm=arm,
                            threshold=t,
                            n=len(a),
                            events=y.sum(),
                            rate=y.mean(),
                            mean_p=pred.mean(),
                            brier=((pred - y) ** 2).mean(),
                            auc=auc(y.to_numpy(), pred.to_numpy()),
                        )
                    )
            if task.endswith("Life"):
                life.append(dict(**meta, arm=arm, **duration(a, arm)))
            top = []
            for _, b in a.groupby("year"):
                top.append(
                    b.sort_values(
                        [arm, "i", "code"], ascending=[False, True, True]
                    ).head(len(b) // 10)
                )
            chosen = pd.concat(top) if top else a
            ranks.append(
                dict(
                    **meta,
                    arm=arm,
                    n=len(a),
                    positives=a.target.sum(),
                    alerts=len(chosen),
                    hits=chosen.target.sum(),
                    precision=chosen.target.mean(),
                    base=a.target.mean(),
                )
            )
    return {"distance": dist, "duration": life, "percent": simple, "quota": ranks}


def matched(old, new, arm):
    first = old.dropna(subset=["target", arm])
    a = first.merge(
        new.dropna(subset=["target", arm]),
        on=["code", "watch"],
        validate="1:1",
        suffixes=("_old", ""),
    )
    assert np.array_equal(a.target, a.target_old) and np.array_equal(
        a.ready, a.ready_old
    )
    assert (a.i_old < a.i).all()
    y = a.target
    p = a[arm + "_old"]
    q = a[arm]
    effect = gain(y, p, q)
    low = high = np.nan
    if len(a):
        grid = np.zeros((END - SPLIT, 2))
        np.add.at(
            grid,
            a.i.to_numpy() - SPLIT,
            np.c_[(p - y) ** 2 - (q - y) ** 2, (p - y) ** 2],
        )
        num, den = draws(grid, 60, len(grid), 5301).T
        ok = den > 0
        if ok.any():
            low, high = 2 * effect - 100 * np.quantile(
                num[ok] / den[ok], [0.975, 0.025]
            )
    return {
        "arm": arm,
        "old_n": len(first),
        "old_rate": first.target.mean(),
        "old_auc": auc(first.target.to_numpy(), first[arm].to_numpy()),
        "n": len(a),
        "positive": y.sum(),
        "rate": y.mean(),
        "prior_auc": auc(y.to_numpy(), p.to_numpy()),
        "updated_auc": auc(y.to_numpy(), q.to_numpy()),
        "prior_brier": ((p - y) ** 2).mean(),
        "updated_brier": ((q - y) ** 2).mean(),
        "gain": effect,
        "low": low,
        "high": high,
        "pos_delta": (q - p)[y == 1].mean(),
        "neg_delta": (q - p)[y == 0].mean(),
    }


def dynamics(d):
    z = d[d.task.str.endswith("Long")]
    rows = []
    for (layer, my), g in z.groupby(["layer", z.code.eq(MY)]):
        for u, v in [(1, 3), (1, 5), (3, 5)]:
            for arm in ["B", "Z"]:
                rows.append(
                    dict(
                        layer=layer,
                        sample="MY" if my else "peers",
                        start=u,
                        end=v,
                        **matched(g[g.k == u], g[g.k == v], arm),
                    )
                )
    return rows


def long_audit(d):
    """Rejoin only after the full-stream false-alarm budgets have been applied."""
    history = pairs().reset_index(drop=True)
    history["case"] = np.arange(1, len(history) + 1)
    history["winner"] = history.held >= 21
    fixed = history.loc[history.winner, ["case", "held"]].copy()
    summary = []
    union = []
    z = d[
        d.task.str.endswith("Long")
        & d.code.ne(MY)
        & d.layer.isin(["BRIDGE", "FIXED_ONLY", "REVISED_PROXY"])
    ]
    for layer, stage in z.groupby("layer"):
        for arm in ("B", "Z"):
            fired = []
            for k in CLOCKS:
                raw = stage[stage.k == k].copy()
                raw["alert"] = pd.concat(
                    [
                        pd.Series(signals(g, arm)[0], index=g.index)
                        for _, g in raw.groupby("code")
                    ]
                )
                a = history.merge(raw, on=["code", "watch"], how="left", validate="1:1")
                assert len(a) == 745
                scored = a[arm].notna()
                known = a.target.notna()
                is_long = a.winner
                if layer == "BRIDGE":
                    assert is_long.sum() == 33 and known[is_long].all()
                selected = a.alert.eq(True)
                fired.append(selected.to_numpy())
                summary.append(
                    {
                        "layer": layer,
                        "arm": arm,
                        "k": k,
                        "original": len(a),
                        "in_layer": a.i.count(),
                        "scored": scored.sum(),
                        "matured": (scored & known).sum(),
                        "eligible_long": (a.i.notna() & is_long).sum(),
                        "scored_long": (scored & is_long).sum(),
                        "mismatch": (known & (is_long != a.target.eq(1))).sum(),
                        "hit": (selected & is_long).sum(),
                        "miss": (~selected & is_long).sum(),
                        "false": (selected & ~is_long).sum(),
                        "pending": (selected & ~known).sum(),
                        "avg_long": a.loc[is_long, arm].mean(),
                        "avg_other": a.loc[~is_long, arm].mean(),
                    }
                )
                if layer == "BRIDGE":
                    fixed[f"{arm}{k}"] = a.loc[is_long, arm].values
                    fixed[f"{arm}{k}_alert"] = selected[is_long].astype(int).values
            count = np.stack(fired, axis=1)
            hits = count[history.winner]
            union.append(
                {
                    "layer": layer,
                    "arm": arm,
                    "first1": hits[:, 0].sum(),
                    "first3": (hits[:, 1] & ~hits[:, 0]).sum(),
                    "first5": (hits[:, 2] & ~hits[:, :2].any(1)).sum(),
                    "repeated": (hits.sum(1) > 1).sum(),
                    "miss": (~hits.any(1)).sum(),
                    "false": count[~history.winner].any(1).sum(),
                }
            )
    return {"fixed745": summary, "long33": fixed, "union": union}

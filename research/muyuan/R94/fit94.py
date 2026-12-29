"""Re-estimate common logits once per held-out fold, then compare four fixed maps."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from data94 import ARMS, CAL, END, MY, SPLIT, TASKS, save, sha, verify
from fit93 import (
    ALL,
    BLOCKS,
    CLOCKS,
    EXT,
    KEY,
    LAYERS,
    ROOT,
    START,
    checkpower,
    enough,
    project,
    specs,
    train,
)
from scipy.optimize import brentq
from scipy.special import expit, logit

READY = {
    "Long": "readyLong",
    "First": "ready20",
    "Break3": "ready3",
    "Tech": "ready8",
    "Damage": "ready8",
    "Late": "ready20",
}


def maps(s, y):
    rate = y.mean()
    shift = brentq(
        lambda b: expit(s + b).mean() - rate,
        -100.0 - abs(s).max(),
        100.0 + abs(s).max(),
    )
    a, b = train(np.c_[np.ones(len(y)), s], y, penalty=1.0)
    return {
        "Raw": (0.0, 1.0),
        "Offset": (shift, 1.0),
        "Mono": (a, b) if b >= 0 else (logit(rate), 0.0),
        "Free": (a, b),
    }


def forecast(g, layer, lo, hi, mapping, farm):
    cols, nb, _ = specs(layer)
    use = g.common & g.sector.notna() & np.isfinite(g[cols]).all(1)
    a = g[use].copy().reset_index(drop=True)
    x = a[cols].to_numpy(float)
    full = a[cols + ["lift2", "lift3"]].to_numpy(float)
    assert np.isfinite(full).all()
    ready = {name: a[v].to_numpy() for name, v in READY.items()}
    y = {task: np.where(ready[task] < hi, a[task], np.nan) for task in TASKS}
    risk = {task: np.isfinite(y[task]) for task in TASKS}
    ordinary = a.ordinary.to_numpy(bool)
    orig = a.cohort.eq("ORIG").to_numpy()
    i, year, code = (a[v].to_numpy() for v in ["i", "year", "code"])
    cache = {}

    def raw(yy, banned, task):
        key = (yy, banned, task)
        if key not in cache:
            cut = CAL.searchsorted(str(yy) + "-01-01")
            tr = np.flatnonzero(
                orig
                & (i + 60 < cut)
                & (ready[task] < cut)
                & risk[task]
                & ~a.code.isin(banned).to_numpy()
            )
            te = np.flatnonzero(year == yy)
            scores = np.full((len(te), 2), np.nan)
            if enough(y[task][tr]) and len(te):
                assert (
                    MY not in code[tr]
                    and orig[tr].all()
                    and not set(code[tr]).intersection(banned)
                )
                z = full if task in ("Tech", "Damage") else x
                t, v = project(z[tr], z[te], nb)
                keep = (list(range(nb)), list(range(t.shape[1])))
                for j, idx in enumerate(keep):
                    w = train(np.c_[np.ones(len(t)), t[:, idx]], y[task][tr])
                    scores[:, j] = v[:, idx] @ w[1:] + w[0]
            cache[key] = tr, te, scores
        return cache[key]

    test = a.cohort.eq(layer if layer in EXT else "ORIG") & (a.i >= lo)
    groups = {}
    for (yy, sector), sub in a[test].groupby(["year", "sector"]):
        for current, block in [(None, sub)] if layer in EXT else sub.groupby("code"):
            ban = mapping.get((yy, sector), set()) | {MY}
            if current is not None:
                ban = ban | {current}
            if current == MY:
                ban = ban | farm
            groups.setdefault((yy, tuple(sorted(ban))), []).extend(block.index)
    out = []
    folds = []
    for (yy, ban), rows in groups.items():
        cut = CAL.searchsorted(str(yy) + "-01-01")
        for task in TASKS:
            chosen = np.asarray(rows)
            if task == "Late":
                chosen = chosen[ordinary[chosen]]
            if not len(chosen):
                continue
            tr, te, score = raw(yy, ban, task)
            assert set(code[chosen]).isdisjoint(code[tr]) and set(
                a.sector.iloc[chosen]
            ).isdisjoint(a.sector.iloc[tr])
            loc = np.searchsorted(te, chosen)
            assert np.array_equal(te[loc], chosen)
            hist = []
            if enough(y[task][tr]):
                for prev in np.unique(year[tr]):
                    _, ix, r = raw(prev, ban, task)
                    take = np.isin(ix, tr) & np.isfinite(r).all(1)
                    if take.any():
                        hist.append(
                            np.c_[y[task][ix[take]], r[take], ordinary[ix[take]]]
                        )
            h = np.vstack(hist) if hist else np.empty((0, 4))
            gate = h[:, 3].astype(bool) if task == "Late" else np.ones(len(h), bool)
            formal = enough(y[task][tr], 1000, 50) and enough(h[:, 0], 100, 20)
            if task == "Late":
                formal = (
                    formal
                    and enough(y[task][tr[ordinary[tr]]], 1000, 50)
                    and enough(h[gate, 0], 100, 20)
                )
            calibrated = enough(h[:, 0]) and gate.any()
            z = a.iloc[chosen][[c for c in KEY if c not in ("target", "ready")]].copy()
            z["layer"] = layer
            z["task"] = task
            z["support"] = formal
            z["target"] = y[task][chosen]
            z["ready"] = ready[task][chosen]
            params = {}
            for j, label in enumerate(("B", "Z")):
                z["s" + label] = score[loc, j] if calibrated else np.nan
                if calibrated:
                    for mode, (alpha, beta) in maps(h[:, j + 1], h[:, 0]).items():
                        arm = mode + label
                        z[arm] = expit(alpha + beta * score[loc, j])
                        z["gate_" + arm] = np.quantile(
                            expit(alpha + beta * h[gate, j + 1]), 0.9
                        )
                        if mode == "Free":
                            params["beta" + label] = beta
                else:
                    params["beta" + label] = np.nan
                    for arm in ARMS:
                        if arm.endswith(label):
                            z[arm] = z["gate_" + arm] = np.nan
                z["beta" + label] = params["beta" + label]
            out.append(z)
            folds.append(
                dict(
                    layer=layer,
                    task=task,
                    year=yy,
                    test=len(z),
                    train=len(tr),
                    positive=int(y[task][tr].sum()),
                    inner=len(h),
                    inner_pos=int(h[:, 0].sum()),
                    gate_n=gate.sum(),
                    support=formal,
                    scored=len(z) if calibrated else 0,
                    latest=ready[task][tr].max() if len(tr) else -1,
                    cut=cut,
                    **params,
                )
            )
    return pd.concat(out, ignore_index=True), pd.DataFrame(folds)


def clock(ev, dest, tag, k):
    assert tag in ("dev", "eval") and not (dest / (tag + ".lock")).exists()
    if tag == "eval":
        checkpower(dest)
    lo, hi = (START, SPLIT) if tag == "dev" else (SPLIT, END)
    lock = json.loads((dest / "inputs.json").read_bytes())
    assert lock["events"] == sha(dest / "events.parquet")
    e = pd.read_parquet(
        dest / "events.parquet",
        filters=[("i", "<", hi), ("k", "=", k), ("eligible", "=", True)],
    )
    farm = set(
        pd.read_csv(ROOT / "R50/report/coverage.csv", dtype={"code": str})
        .query('group=="养殖"')
        .code
    ) | {MY}
    assert len(farm) == 6
    preds = []
    folds = []
    for layer in ALL:
        kind = (
            "REVISED_PROXY"
            if layer in EXT
            else ("FIXED_ONLY" if layer == "BRIDGE" else layer)
        )
        name = "R62/v3/" + kind + ".parquet"
        assert sha(ev / name) == lock["upstream"]["daily"][name]
        daily = pd.read_parquet(ev / name, filters=[("i", "<", hi)])
        mapping = {}
        for year in sorted(daily.loc[daily.i >= lo, "year"].unique()):
            for sector, b in daily[daily.year < year].groupby("sector"):
                mapping[year, sector] = set(b.code)
        common = e[e.cohort == "ORIG"].drop(columns="sector")
        if layer in LAYERS:
            a = common.merge(daily, on=["code", "i"], validate="1:1")
        else:
            a = common.merge(
                daily[["code", "i", "sector", "year"]], on=["code", "i"], validate="1:1"
            )
            if layer in EXT:
                other = e[e.cohort == layer].copy()
                other["year"] = other.dt.str[:4].astype(int)
                a = pd.concat([a, other], ignore_index=True)
            a["common"] = True
        assert np.array_equal(a.dt, CAL[a.i])
        prefix = "fixed_" if layer == "FIXED_ONLY" else "sw_"
        for col in BLOCKS["Relative"]:
            a[col] = a[prefix + col]
        p, f = forecast(a, layer, lo, hi, mapping, farm)
        p["k"] = k
        f["k"] = k
        p["task"] = str(k) + "_" + p.task
        f["task"] = str(k) + "_" + f.task
        preds.append(p)
        folds.append(f)
        print(tag, k, layer, flush=True)
    return pd.concat(preds, ignore_index=True), pd.concat(folds, ignore_index=True)


def fit(ev, dest, tag):
    if tag == "eval":
        checkpower(dest)
    with ProcessPoolExecutor(max_workers=len(CLOCKS)) as pool:
        jobs = [pool.submit(clock, ev, dest, tag, k) for k in CLOCKS]
        preds, folds = zip(*(job.result() for job in jobs), strict=True)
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


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    tag = sys.argv[1]
    ev, dest = map(Path, sys.argv[2:])
    fit(ev, dest, tag)
    verify(dest, tag)

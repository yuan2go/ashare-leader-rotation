"""Annual purged industry holdouts with calibrated distributions at each update."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from data95 import (
    ALL,
    ARMS,
    CAL,
    CLOCKS,
    CTRL,
    END,
    EXT,
    EXTRA,
    HORIZON,
    LAYERS,
    MILESTONES,
    MY,
    SPLIT,
    START,
    TASKS,
    prev,
    save,
    sha,
    verify,
)
from fit93 import WIDE
from fit94 import ROOT, checkpower, enough, maps, project, train
from scipy.special import expit

KEY = ["code", "i", "watch", "year", "sector", "clock", "case", "lag", "anchor"]


def distribution(hist, pred, sigmas, space):
    edges = np.quantile(hist, [1 / 3, 2 / 3])
    at = np.searchsorted(edges, np.r_[hist, pred])
    result = np.full((len(at), 6), np.nan)
    for k in range(3):
        selected = at == k
        z = np.sort(space[selected[: len(hist)]])
        if not len(z):
            continue
        result[selected, :3] = np.expm1(
            np.quantile(z, [0.25, 0.5, 0.75]) * sigmas[selected, None]
        )
        for j, t in enumerate([5, 10, 15]):
            result[selected, 3 + j] = 1 - np.searchsorted(
                z, np.log1p(t / 100) / sigmas[selected]
            ) / len(z)
    return result


def supported(y, tr, h, ordinary):
    return all(
        enough(y[v], n, m) and enough(y[v[ordinary[v]]], n, m)
        for v, n, m in [(tr, 1000, 50), (h, 100, 20)]
    )


def forecast(g, clock_name, layer, lo, hi, mapping, farm):
    cols = CTRL + (WIDE if layer in LAYERS else []) + EXTRA
    assert len(set(cols)) == len(cols)
    nb = len(cols) - len(EXTRA)
    a = g[g.common & g.sector.notna() & np.isfinite(g[cols]).all(axis=1)].reset_index(
        drop=True
    )
    x = a[cols].to_numpy(float)
    tasks = TASKS[clock_name]
    ready = {k: a["ready" + str(HORIZON.get(k, 20))].to_numpy() for k in tasks}
    y = {k: np.where(ready[k] < hi, a[k], np.nan) for k in tasks}
    orig = a.cohort.eq("ORIG").to_numpy()
    i, year, code, sigma, ordinary = [
        a[k].to_numpy() for k in ("i", "year", "code", "s20", "ordinary")
    ]
    scales = a.space.to_numpy() / sigma
    cache = {}

    def raw(yy, ban, task):
        key = (yy, ban, task)
        if key not in cache:
            cut = CAL.searchsorted(str(yy) + "-01-01")
            tr = np.flatnonzero(
                orig
                & (i + 60 < cut)
                & (ready[task] < cut)
                & np.isfinite(y[task])
                & ~np.isin(code, ban)
            )
            te = np.flatnonzero(year == yy)
            z = np.full((len(te), 2), np.nan)
            if len(te) and enough(y[task][tr]):
                assert orig[tr].all() and MY not in set(code[tr])
                t, v = project(x[tr], x[te], nb)
                for j, last in enumerate((nb, len(cols))):
                    w = train(np.c_[np.ones(len(t)), t[:, :last]], y[task][tr])
                    z[:, j] = v[:, :last] @ w[1:] + w[0]
            cache[key] = tr, te, z
        return cache[key]

    test = a.cohort.eq(layer if layer in EXT else "ORIG") & (a.i >= lo) & ordinary
    idx = np.flatnonzero(test)
    groups = {}
    for (yy, sector), sub in a[test].groupby(["year", "sector"]):
        blocks = [(None, sub)] if layer in EXT else sub.groupby("code")
        for current, block in blocks:
            ban = mapping.get((yy, sector), set()) | {MY}
            if current is not None:
                ban = ban | {current}
            if current == MY:
                ban = ban | farm
            groups.setdefault((yy, tuple(sorted(ban))), []).extend(block.index)
    scores = {k: np.full((len(idx), len(ARMS)), np.nan) for k in tasks}
    gates = {k: np.full_like(scores[k], np.nan) for k in tasks}
    support = {k: np.zeros(len(idx), bool) for k in tasks}
    quant = np.full((len(idx), len(ARMS), 3), np.nan)
    folds = []
    for (yy, ban), rows in groups.items():
        cut = CAL.searchsorted(str(yy) + "-01-01")
        at = np.searchsorted(idx, rows)
        assert np.array_equal(idx[at], rows)
        for task in tasks:
            if task in MILESTONES:
                continue
            tr, te, z = raw(yy, ban, task)
            assert set(code[rows]).isdisjoint(code[tr]) and set(
                a.sector.iloc[rows]
            ).isdisjoint(a.sector.iloc[tr])
            before = np.full((len(a), 2), np.nan)
            if enough(y[task][tr]):
                for prior in np.unique(year[tr]):
                    _, ix, q = raw(prior, ban, task)
                    before[ix] = q
            h = tr[np.isfinite(before[tr]).all(axis=1)]
            h = h[np.argsort(year[h], kind="stable")]
            gate = ordinary[h]
            loc = np.searchsorted(te, rows)
            assert np.array_equal(te[loc], rows)
            names = [task, *MILESTONES] if task == "First" else [task]
            if enough(y[task][h]) and gate.any():
                for j, model in enumerate(("B", "Z")):
                    params = maps(before[h, j], y[task][h])
                    for mode in ("Free", "Offset"):
                        arm = ARMS.index(mode + model)
                        alpha, beta = params[mode]
                        past = expit(alpha + beta * before[h, j])
                        pred = expit(alpha + beta * z[loc, j])
                        scores[task][at, arm] = pred
                        gates[task][at, arm] = np.quantile(past[gate], 0.9)
                        if task == "First":
                            v = distribution(
                                past, pred, sigma[np.r_[h, rows]], scales[h]
                            )
                            quant[at, arm] = v[len(h) :, :3]
                            for p, name in enumerate(MILESTONES):
                                scores[name][at, arm] = v[len(h) :, 3 + p]
                                gates[name][at, arm] = np.quantile(
                                    v[: len(h), 3 + p][gate], 0.9
                                )
            for name in names:
                ok = supported(y[task], tr, h, ordinary) and supported(
                    y[name], tr, h, ordinary
                )
                support[name][at] = ok
                folds.append(
                    {
                        "layer": layer,
                        "year": yy,
                        "task": clock_name + "_" + name,
                        "test": len(at),
                        "train": len(tr),
                        "positive": int(y[name][tr].sum()),
                        "inner": len(h),
                        "inner_pos": int(y[name][h].sum()),
                        "regular": ordinary[tr].sum(),
                        "gate_n": gate.sum(),
                        "support": ok,
                        "scored": np.isfinite(scores[name][at]).all(1).sum(),
                        "latest": ready[name][tr].max() if len(tr) else -1,
                        "last_decision": i[tr].max() if len(tr) else -100,
                        "cut": cut,
                    }
                )
    frames = []
    for task in tasks:
        z = a.iloc[idx][KEY].copy()
        z["layer"] = layer
        z["task"] = clock_name + "_" + task
        z["target"] = y[task][idx]
        z["ready"] = ready[task][idx]
        z["support"] = support[task]
        if task == "First":
            z["upside"] = np.expm1(a.space.iloc[idx])
        for j, arm in enumerate(ARMS):
            z[arm] = scores[task][:, j]
            z["gate_" + arm] = gates[task][:, j]
            if task == "First":
                for k, p in enumerate(("q25", "q50", "q75")):
                    z[arm + p] = quant[:, j, k]
        frames.append(z)
    return pd.concat(frames, ignore_index=True), pd.DataFrame(folds)


def clock(ev, dest, tag, k):
    assert tag in ("dev", "eval") and not (dest / (tag + ".lock")).exists()
    if tag == "eval":
        checkpower(dest)
    lo, hi = (START, SPLIT) if tag == "dev" else (SPLIT, END)
    lock = json.loads((dest / "inputs.json").read_bytes())
    assert lock["events"] == sha(dest / "events.parquet")
    e = pd.read_parquet(
        dest / "events.parquet",
        filters=[("i", "<", hi), ("clock", "=", k), ("eligible", "=", True)],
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
            panel = ev / "R83/build/panel.parquet"
            assert (
                sha(panel)
                == "fbe90138d8a3652f3d6afe835198686d996de7061ed0738d00d177f398c7f40f"
            )
            cols = [x for x in WIDE if x not in common and x not in daily]
            context = pd.read_parquet(
                panel, columns=["code", "i", *cols], filters=[("i", "<", hi)]
            )
            a = common.merge(daily, on=["code", "i"], validate="1:1").merge(
                context, on=["code", "i"], validate="1:1"
            )
            assert len(a) == len(common)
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
        prefix = "fx_" if layer == "FIXED_ONLY" else "sw_"
        for col in [*prev.BLOCKS["Relative"], "sync", "solo"]:
            a[col] = a[prefix + col]
        p, f = forecast(a, k, layer, lo, hi, mapping, farm)
        preds.append(p)
        folds.append(f)
        print(tag, k, layer, flush=True)
    return pd.concat(preds, ignore_index=True), pd.concat(folds, ignore_index=True)


def fit(ev, dest, tag):
    if tag == "eval":
        checkpower(dest)
    with ProcessPoolExecutor(max_workers=3) as pool:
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

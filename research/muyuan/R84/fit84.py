"""R83 expanding leave-sector-out estimator adapted to a common day-five decision."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data84 import (
    CAL,
    COLS,
    END,
    FEATURES,
    LAYERS,
    MY,
    R62,
    RICH,
    SHAPES,
    SPLIT,
    START,
    save,
    sha,
)
from fit83 import enough, train
from scipy.special import expit

KEY = [
    "code",
    "i",
    "watch_i",
    "dt",
    "watch",
    "serial",
    "year",
    "sector",
    "target",
    "ready",
]
TASKS = ["T", "Y", "richT", "richY"]


def forecast(g, task, layer, lo, hi, sector_map):
    base = FEATURES + (RICH if task.startswith("rich") else [])
    arms = {"B": [], "Z": COLS}
    if task.endswith("T"):
        arms.update({name: [col] for name, col in zip(SHAPES, COLS)})
    cols = base + COLS
    used = g.common & g.sector.notna() & np.isfinite(g[cols]).all(1)
    if task.endswith("Y"):
        used &= g.stop.eq("open")
    a = g[used].copy().reset_index(drop=True)
    a["target"] = a["stand" if task.endswith("T") else "y"].where(a.ready < hi)
    # Parent label could be resolved before day five. Those rows cannot enter Y.
    if task.endswith("Y"):
        assert not a.broke.any() and not a.rose.any()
    x = a[cols].to_numpy(float)
    y = a.target.to_numpy()
    inds = {k: [cols.index(c) for c in base + v] for k, v in arms.items()}
    cache = {}

    def raw(year, banned):
        key = (year, banned)
        if key in cache:
            return cache[key]
        cut = CAL.searchsorted(str(year) + "-01-01")
        mask = (
            (a.i + 60 < cut) & (a.ready < cut) & a.target.notna() & ~a.code.isin(banned)
        )
        tr = np.flatnonzero(mask)
        te = np.flatnonzero(a.year.eq(year))
        result = np.full((len(te), len(arms)), np.nan)
        ok = enough(y[tr])
        if ok and len(te):
            assert MY not in set(a.code.iloc[tr]) and not set(a.code.iloc[tr]) & set(
                banned
            )
            t = x[tr]
            mu = t.mean(0)
            sd = t.std(0)
            sd[sd < 1e-12] = 1.0
            tx = np.clip((t - mu) / sd, -5, 5)
            vx = np.clip((x[te] - mu) / sd, -5, 5)
            for j, idx in enumerate(inds.values()):
                w = train(np.c_[np.ones(len(t)), tx[:, idx]], y[tr])
                result[:, j] = vx[:, idx] @ w[1:] + w[0]
        cache[key] = tr, te, result
        return cache[key]

    folds = []
    out = []
    for year, gy in a[a.i >= lo].groupby("year"):
        cut = CAL.searchsorted(str(year) + "-01-01")
        for sector, sub in gy.groupby("sector"):
            # Use codes known by the decision, not subsequent industry changes.
            for code, block in sub.groupby("code"):
                banned = tuple(sorted(sector_map[year, sector] | {code, MY}))
                tr, te, lp = raw(year, banned)
                assert not a.iloc[tr].sector.eq(sector).any()
                take = np.searchsorted(te, block.index)
                assert np.array_equal(te[take], block.index)
                hist = []
                if enough(y[tr]):
                    for yy in sorted(a.year.iloc[tr].unique()):
                        _, idx, score = raw(yy, banned)
                        use = np.isin(idx, tr) & np.isfinite(score).all(1)
                        if use.any():
                            hist.append(np.c_[y[idx[use]], score[use]])
                hist = np.vstack(hist) if hist else np.zeros((0, len(arms) + 1))
                cal = enough(hist[:, 0])
                formal = enough(y[tr], 1000, 50) and enough(hist[:, 0], 100, 20)
                folds.append(
                    {
                        "layer": layer,
                        "task": task,
                        "year": year,
                        "sector": sector,
                        "code": code,
                        "train": len(tr),
                        "positive": int(y[tr].sum()),
                        "internal": len(hist),
                        "internal_positive": int(hist[:, 0].sum()),
                        "test": len(block),
                        "score": enough(y[tr]),
                        "calibrated": cal,
                        "support": formal,
                        "latest": int(a.ready.iloc[tr].max()) if len(tr) else -1,
                        "cut": cut,
                    }
                )
                z = block[KEY].copy()
                z["layer"] = layer
                z["task"] = task
                z["support"] = formal
                for j, k in enumerate(arms):
                    z["raw_" + k] = lp[take, j]
                    z[k] = np.nan
                    z["gate_" + k] = np.nan
                    if cal:
                        pred = hist[:, j + 1]
                        bias, slope = train(
                            np.c_[np.ones(len(hist)), pred], hist[:, 0], penalty=1.0
                        )
                        z[k] = expit(bias + slope * lp[take, j])
                        z["gate_" + k] = np.quantile(expit(bias + slope * pred), 0.9)
                out.append(z)
    return pd.concat(out, ignore_index=True), pd.DataFrame(folds)


def verify(dest, tag):
    paths = ["inputs.json", "events.parquet", tag + ".parquet", tag + "_folds.csv"]
    assert json.loads((dest / (tag + ".lock")).read_bytes()) == [
        sha(dest / k) for k in paths
    ]
    if tag == "eval":
        checkpower(dest)


def checkpower(dest):
    verify(dest, "dev")
    assert json.loads((dest / "power.lock").read_bytes()) == [
        sha(dest / k) for k in ["dev.lock", "power.csv"]
    ]


def run(ev, dest, tag):
    assert tag in ["dev", "eval"] and not (dest / (tag + ".lock")).exists()
    if tag == "eval":
        checkpower(dest)
    lo, hi = (START, SPLIT) if tag == "dev" else (SPLIT, END)
    locked = json.loads((dest / "inputs.json").read_bytes())
    assert sha(dest / "events.parquet") == locked["events"]
    a = pd.read_parquet(dest / "events.parquet")
    a = a[a.i.lt(hi)].copy()
    a["i"] = a.i.astype(int)
    preds = []
    folds = []
    for layer in LAYERS:
        path = ev / "R62/v3" / (layer + ".parquet")
        assert sha(path) == R62["files_private"][path.name]
        g = pd.read_parquet(path, filters=[("i", "<", hi)])
        sector_map = {}
        for yr in sorted(g[g.i >= lo].year.unique()):
            for sector, block in g[g.year < yr].groupby("sector"):
                sector_map[yr, sector] = set(block.code)
            for sector in g[g.year == yr].sector.dropna().unique():
                sector_map.setdefault((yr, sector), set())
        farm = set(
            pd.read_csv("research/muyuan/R50/report/coverage.csv", dtype={"code": str})
            .query('group == "养殖"')
            .code
        )
        farm.add(MY)
        assert len(farm) == 6
        for yr, sector in list(sector_map):
            if ((g.year == yr) & g.sector.eq(sector) & g.code.eq(MY)).any():
                sector_map[yr, sector].update(farm)
        g = g.merge(a, on=["code", "i"], how="inner", validate="1:1")
        assert g.code.nunique() == 21 and np.array_equal(g.dt, CAL[g.i])
        for task in TASKS:
            p, fold = forecast(g, task, layer, lo, hi, sector_map)
            preds.append(p)
            folds.append(fold)
            print(tag, layer, task, len(p), "calibrated", p.B.count(), flush=True)
    pd.concat(preds, ignore_index=True).to_parquet(
        dest / (tag + ".parquet"), index=False
    )
    pd.concat(folds, ignore_index=True).to_csv(
        dest / (tag + "_folds.csv"), index=False, lineterminator="\n"
    )
    paths = ["inputs.json", "events.parquet", tag + ".parquet", tag + "_folds.csv"]
    save(dest / (tag + ".lock"), [sha(dest / k) for k in paths])


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])

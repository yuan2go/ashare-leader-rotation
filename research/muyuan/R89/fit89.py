"""R84 expanding estimator, with nested controls and joint additions on common keys."""

import numpy as np
import pandas as pd
from data84 import CAL, FEATURES, MY, RICH
from data89 import EXTRA, data88
from fit83 import enough, train
from fit84 import KEY
from scipy.special import expit


def forecast(g, task, layer, lo, hi, sector_map):
    base = FEATURES[:-6] + data88.CONTEXT + data88.QUALITY
    full = base + (RICH if task.startswith("rich") else [])
    arms = {"B": full, "Z": full + EXTRA}
    if task.startswith("rich"):
        arms["plain"] = base
    cols = full + EXTRA
    assert len(set(cols)) == len(cols)
    used = g.common & g.sector.notna() & np.isfinite(g[cols]).all(1)
    yname = task[-1]
    if yname == "G":
        used &= g.profit.eq(1)
    a = g[used].copy().reset_index(drop=True)
    a["ready"] = a.short_ready if yname == "G" else a.long_ready
    a["target"] = a[yname].where(a.ready < hi)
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

"""Year-forward training, purged sectors, strictly previous calibration."""

import json
import sys
from pathlib import Path

import data98 as d
import numpy as np
import pandas as pd
from scipy.special import expit

POS = {"T": "sustained", "F": "failed", "C5": "advance", "P": "pullback", "D": "damage"}
STUDIES = {
    "Price": ("B", "Z", d.BASE, d.MORE),
    "Lake": ("R", "I", d.BASE + d.MORE, d.IND),
}
MODES = ["Offset", "Free"]


def mask_map(ev, years):
    past = pd.read_parquet(
        ev / "R62/v3/REVISED_PROXY.parquet", columns=["code", "year", "sector"]
    )
    fixed = pd.read_csv(d.M / "R50/report/coverage.csv", dtype={"code": str})
    fixed = fixed.groupby("group").code.agg(set).to_dict()
    out = {}
    for yr in years:
        h = past[past.year < yr]
        out[yr] = h.dropna().groupby("sector").code.agg(set).to_dict()
    return fixed, out


def fold_ids(g, ix, fixed, banned):
    target = {}
    for (year, pool, sector, sw), part in g.loc[ix].groupby(
        ["year", "pool", "sector", "sw"], dropna=False
    ):
        avoid = {d.L.MY} | banned[year].get(sw, set())
        if pool in ["MY", "JUL01", "JUL31"]:
            avoid |= fixed["养殖"]
        elif pool == "ORIG":
            avoid |= fixed[sector]
        target.setdefault((year, tuple(sorted(avoid))), []).extend(part.index)
    return target


def fit(g, lo, hi, cal, task, study, fixed, banned):
    a = g[g.clock.eq(d.TASKS[task])].reset_index(drop=True)
    ref, arm, b, z = STUDIES[study]
    test = (a.i >= lo) & a.pool.ne("HIST")
    if study == "Lake":
        test &= ~a.pool.str.startswith("JUL")
    output = a.loc[
        test,
        [
            "pool",
            "code",
            "sector",
            "sw",
            "i",
            "stamp",
            "watch",
            "year",
            "clock",
            "j",
            "ready",
            "truth",
        ],
    ].copy()
    output["target"] = a.truth.eq(POS[task]).astype(float).where(a.ready.notna())
    output["task"] = task
    output["study"] = study
    models = [mode + k for mode in MODES for k in (ref, arm)]
    fields = ["p", "q50", "q90"]
    results = np.full((len(a), len(models), len(fields)), np.nan)
    support = np.zeros(len(a), bool)
    x = a[b + z].to_numpy(float)
    y = np.where(a.ready < hi, a.truth.eq(POS[task]).astype(float), np.nan)
    valid = np.isfinite(x).all(1)
    if study == "Lake":
        valid &= a.sw.notna().to_numpy()
    i, ready, year, code = [a[k].to_numpy() for k in ["i", "ready", "year", "code"]]
    trainset = a.pool.isin(["HIST", "ORIG"]).to_numpy() & valid & np.isfinite(y)
    groups = fold_ids(a, np.flatnonzero(test & valid), fixed, banned)
    cache = {}

    def raw(yr, ban):
        if (yr, ban) in cache:
            return cache[yr, ban]
        cut = cal.searchsorted(f"{yr}-01-01")
        tr = np.flatnonzero(
            trainset & (i + 60 < cut) & (ready < cut) & ~np.isin(code, ban)
        )
        assert d.L.MY not in code[tr] and not set(ban) & set(code[tr])
        te = np.flatnonzero((year == yr) & valid)
        pre = np.full((len(te), 2), np.nan)
        if len(te) and d.enough(y[tr]):
            u, v = d.project(x[tr], x[te], len(b))
            for j, k in enumerate([len(b), len(b + z)]):
                w = d.train(np.c_[np.ones(len(tr)), u[:, :k]], y[tr])
                pre[:, j] = v[:, :k] @ w[1:] + w[0]
        cache[yr, ban] = tr, te, pre
        return tr, te, pre

    logs = []
    for (yr, ban), rows in groups.items():
        tr, te, p = raw(yr, ban)
        assert not set(code[rows]) & set(code[tr])
        assert not set(a.sw.iloc[rows].dropna()) & set(a.sw.iloc[tr].dropna())
        inner = np.full((len(a), 2), np.nan)
        for earlier in np.unique(year[tr]):
            _, idx, past = raw(earlier, ban)
            inner[idx] = past
        h = tr[np.isfinite(inner[tr]).all(axis=1)]
        loc = np.searchsorted(te, rows)
        assert np.array_equal(te[loc], rows)
        full = d.enough(y[tr], 1000, 50) and d.enough(y[h], 100, 20)
        ok = d.enough(y[tr]) and d.enough(y[h])
        support[rows] = full
        if ok:
            for j in [0, 1]:
                params = d.maps(inner[h, j], y[h])
                for m, mode in enumerate(MODES):
                    alpha, beta = params[mode]
                    past = expit(alpha + beta * inner[h, j])
                    results[rows, 2 * m + j, 0] = expit(alpha + beta * p[loc, j])
                    results[rows, 2 * m + j, 1:] = np.quantile(past, [0.5, 0.9])
        logs.append(
            {
                "year": yr,
                "task": task,
                "study": study,
                "ban": len(ban),
                "test": len(rows),
                "n": len(tr),
                "positive": int(y[tr].sum()),
                "inner": len(h),
                "inner_pos": int(y[h].sum()),
                "enough": int(ok),
                "strict": int(full),
            }
        )
    for j, name in enumerate(models):
        for k, field in enumerate(fields):
            output[field + name] = results[output.index, j, k]
    output["full"] = support[output.index]
    return output, logs


def run(ev, o, dev):
    if not dev:
        d.verify(o)
    root = d.split(o, dev)
    cal = np.array(json.loads((root / "calendar.json").read_bytes()))
    lo, hi = d.window("ORIG", cal, dev)
    events = pd.read_parquet(root / "events.parquet")
    if not dev:
        hist = pd.read_parquet(o / "dev/events.parquet")
        events = pd.concat(
            [hist[hist.pool.isin(["ORIG", "HIST"])], events], ignore_index=True
        )
    fixed, bans = mask_map(ev, np.unique(events.year))
    scores = []
    folds = []
    for task in POS:
        for study in STUDIES:
            df, log = fit(events, lo, hi, cal, task, study, fixed, bans)
            scores.append(df)
            folds += log
        print(root.name, task, len(scores[-2]), flush=True)
    out = pd.concat(scores, ignore_index=True)
    assert not out.duplicated(["pool", "code", "i", "task", "study"]).any()
    out.to_parquet(root / "forecast.parquet", index=False)
    pd.DataFrame(folds).to_csv(root / "folds.csv", index=False, lineterminator="\n")


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ["dev", "eval"]
    run(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

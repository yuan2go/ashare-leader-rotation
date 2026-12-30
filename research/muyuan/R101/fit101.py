"""Year-forward training, purged sectors, strictly previous calibration."""

import json
import sys
from pathlib import Path

import data101 as c
import numpy as np
import pandas as pd
from data101 import d
from fit98 import fold_ids, mask_map
from scipy.special import expit

STUDIES = {
    "Price": ("B", "Z", c.BASE, c.MORE),
    "Lake": ("R", "I", c.BASE + c.MORE, d.IND),
}
MODES = ["Offset", "Free"]


def ridge(x, y, z):
    # Mean squared error + ||b||^2, centered intercept is unpenalized.
    m = x.mean(0)
    h = x - m
    slope = np.linalg.solve(h.T @ h + len(y) * np.eye(x.shape[1]), h.T @ (y - y.mean()))
    return y.mean() + (z - m) @ slope


def magnitude(x, y, z):
    win = y > 0
    gain = ridge(x[win], y[win], z).clip(min=0)
    loss = ridge(x[~win], -y[~win], z).clip(min=0)
    return np.c_[gain, loss, ridge(x, y, z)]


def fit(g, lo, hi, cal, task, study, fixed, banned):
    a = g[g.clock.eq(task)].reset_index(drop=True)
    a["ready"] = a.readyW
    a["truth"] = (a.delta > 0).astype(float).where(a.delta.notna())
    assert a.truth.notna().equals(a.ready.notna())
    gain = np.full((len(a), 5), np.nan)
    ref, arm, b, z = STUDIES[study]
    extra = ["support", "bounce", "reclaimed"] if task != "U0" else []
    if study == "Price":
        z = z + extra
    else:
        b = b + extra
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
            "delta",
            "step",
            "x_date",
        ],
    ].copy()
    output["target"] = a.truth
    output["task"] = task
    output["study"] = study
    models = [mode + k for mode in MODES for k in (ref, arm)]
    fields = ["p", "q50", "q90"]
    results = np.full((len(a), len(models), len(fields)), np.nan)
    support = np.zeros(len(a), bool)
    x = a[b + z].to_numpy(float)
    y = np.where(a.ready < hi, a.truth, np.nan)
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
            gain[rows, 0] = a.delta.iloc[tr[y[tr] == 0]].mean()
            gain[rows, 1] = a.delta.iloc[tr[y[tr] == 1]].mean()
            ut, vt = d.project(x[tr], x[rows], len(b))
            gain[rows, 2:] = magnitude(ut, a.delta.to_numpy()[tr], vt)
            assert np.isfinite(gain[rows]).all()
        if ok:
            for j in [0, 1]:
                params = d.maps(inner[h, j], y[h])
                for m, mode in enumerate(MODES):
                    alpha, beta = params[mode]
                    past = expit(alpha + beta * inner[h, j])
                    results[rows, 2 * m + j, 0] = expit(alpha + beta * p[loc, j])
                    results[rows, 2 * m + j, 1:] = np.quantile(past, [0.5, 0.9])
        low_n = low_hit = 0
        low_prob = np.nan
        if ok:
            alpha, beta = d.maps(inner[h, 1], y[h])["Offset"]
            probs = expit(alpha + beta * inner[h, 1])
            low = probs <= np.quantile(probs, 0.2)
            low_n = int(low.sum())
            low_hit = int(y[h][low].sum())
            low_prob = probs[low].mean()
        logs.append(
            {
                "year": yr,
                "task": task,
                "study": study,
                "ban": len(ban),
                "inner_low_n": low_n,
                "inner_low_hit": low_hit,
                "inner_low_prob": low_prob,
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
    output["nonpos"] = gain[output.index, 0]
    output["pos"] = gain[output.index, 1]
    output["gain"] = gain[output.index, 2]
    output["loss"] = gain[output.index, 3]
    output["direct"] = gain[output.index, 4]
    p = output["pOffset" + arm]
    output["fixed"] = p * output.pos + (1 - p) * output.nonpos
    output["ev"] = p * output.gain - (1 - p) * output.loss
    output["full"] = support[output.index]
    return output, logs


def run(ev, o, dev):
    if not dev:
        c.verify(o)
    root = d.split(o, dev)
    cal = np.array(
        json.loads((d.split(ev / "R98/v2", dev) / "calendar.json").read_bytes())
    )
    lo, hi = d.window("ORIG", cal, dev)
    events = pd.read_parquet(root / "events.parquet")
    if not dev:
        hist = pd.read_parquet(o / "dev/events.parquet")
        events = pd.concat(
            [hist[hist.pool.isin(["ORIG", "HIST"])], events], ignore_index=True
        )
    # Include all test labels in evaluation, never use future outcomes in training.
    assert dev or set(events[events.pool == "MY"].year) <= set(range(2023, 2027))
    fixed, bans = mask_map(ev, np.unique(events.year))
    scores = []
    folds = []
    for task in c.TASKS:
        for study in STUDIES:
            df, log = fit(events, lo, hi, cal, task, study, fixed, bans)
            scores.append(df)
            folds += log
        print(root.name, task, len(scores[-2]), flush=True)
    out = pd.concat(scores, ignore_index=True)
    assert not out.duplicated(["pool", "code", "i", "task", "study"]).any()
    orig = pd.read_parquet(d.split(ev / "R100/v1", dev) / "forecast.parquet").query(
        'task=="W"'
    )
    key = ["pool", "code", "i", "study"]
    fields = [
        "pOffsetB",
        "pOffsetZ",
        "pOffsetR",
        "pOffsetI",
        "pFreeB",
        "pFreeZ",
        "pFreeR",
        "pFreeI",
        "pos",
        "nonpos",
        "target",
    ]
    chk = out[out.task == "U0"].merge(
        orig, on=key, validate="1:1", suffixes=("", "_100")
    )
    assert len(chk) == len(orig) == sum(out.task == "U0")
    np.testing.assert_allclose(
        chk[fields],
        chk[[k + "_100" for k in fields]],
        rtol=0,
        atol=1e-10,
        equal_nan=True,
    )
    out.to_parquet(root / "forecast.parquet", index=False)
    pd.DataFrame(folds).to_csv(root / "folds.csv", index=False, lineterminator="\n")


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ["dev", "eval"]
    run(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

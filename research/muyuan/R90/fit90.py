"""Nested, annual leave-industry-out probabilities and training-only distance bands."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data90 import (
    ALL,
    CAL,
    END,
    EXT,
    EXTRA,
    LAYERS,
    MY,
    ROOT,
    SPLIT,
    START,
    TASKS,
    VOL,
    WIDE,
    save,
    sha,
)
from fit83 import enough, train
from fit84 import KEY, checkpower, verify
from scipy.special import expit
from scipy.stats import norm
from score83 import draws, pair, table


def standard(t, v):
    m = t.mean(0)
    s = t.std(0)
    s[s < 1e-12] = 1.0
    return (t - m) / s, (v - m) / s


def project(t, v, k):
    b, e = standard(t[:, :k], v[:, :k])
    # No evaluation rows in the nuisance fit, scaling or clipping parameters.
    x = np.c_[np.ones(len(t)), b]
    w = np.linalg.lstsq(x, t[:, k:], rcond=None)[0]
    r = t[:, k:] - x @ w
    q = v[:, k:] - np.c_[np.ones(len(v)), e] @ w
    r, q = standard(r, q)
    return np.clip(np.c_[b, r], -5, 5), np.clip(np.c_[e, q], -5, 5)


def bands(hist, forecast, u):
    thresholds = np.quantile(hist, [1 / 3, 2 / 3])
    old = np.searchsorted(thresholds, hist)
    new = np.searchsorted(thresholds, forecast)
    q = np.full((len(new), 3), np.nan)
    for group in range(3):
        if np.any(old == group):
            q[new == group] = np.quantile(u[old == group], [0.25, 0.50, 0.75])
    return q


def forecast(g, task, layer, lo, hi, mapping, farm):
    base = VOL + (WIDE if layer in LAYERS else [])
    cols = base + EXTRA
    assert len(set(cols)) == len(cols)
    used = g.common & g.sector.notna() & np.isfinite(g[cols]).all(1)
    a = g[used].copy().reset_index(drop=True)
    a["ready"] = a["ready10" if task == "Life" else "ready20"]
    a["target"] = a[task].where(a.ready < hi)
    x = a[cols].to_numpy(float)
    y = a.target.to_numpy()
    orig = a.cohort.eq("ORIG")
    cache = {}

    def raw(year, banned):
        key = (year, banned)
        if key in cache:
            return cache[key]
        cut = CAL.searchsorted(str(year) + "-01-01")
        mask = (
            orig
            & (a.i + 60 < cut)
            & (a.ready < cut)
            & a.target.notna()
            & ~a.code.isin(banned)
        )
        tr = np.flatnonzero(mask)
        te = np.flatnonzero(a.year.eq(year))
        lp = np.full((len(te), 2), np.nan)
        if enough(y[tr]) and len(te):
            assert MY not in set(a.code.iloc[tr]) and orig.iloc[tr].all()
            t, v = project(x[tr], x[te], len(base))
            for j, k in enumerate((len(base), len(cols))):
                w = train(np.c_[np.ones(len(t)), t[:, :k]], y[tr])
                lp[:, j] = v[:, :k] @ w[1:] + w[0]
        cache[key] = tr, te, lp
        return cache[key]

    def calibrate(year, banned):
        tr, te, lp = raw(year, banned)
        hist = []
        if enough(y[tr]):
            for yy in sorted(a.year.iloc[tr].unique()):
                _, idx, score = raw(yy, banned)
                use = np.isin(idx, tr) & np.isfinite(score).all(1)
                if use.any():
                    hist.append(
                        np.c_[y[idx[use]], score[use], a.norm.to_numpy()[idx[use]]]
                    )
        h = np.vstack(hist) if hist else np.zeros((0, 4))
        pred = np.full_like(lp, np.nan)
        gates = np.full(2, np.nan)
        quant = np.full((len(te), 2, 3), np.nan)
        if enough(h[:, 0]):
            for j in (0, 1):
                p = h[:, j + 1]
                bias, slope = train(np.c_[np.ones(len(h)), p], h[:, 0], penalty=1.0)
                q = expit(bias + slope * p)
                pred[:, j] = expit(bias + slope * lp[:, j])
                gates[j] = np.quantile(q, 0.9)
                if task == "Space":
                    assert np.isfinite(h[:, 3]).all()
                    quant[:, j, :] = bands(q, pred[:, j], h[:, 3])
        return tr, te, h, pred, gates, quant

    folds = []
    out = []
    fitted = {}
    test = a.cohort.eq(layer if layer in EXT else "ORIG") & a.i.ge(lo)
    for (year, sector), sub in a[test].groupby(["year", "sector"]):
        cut = CAL.searchsorted(str(year) + "-01-01")
        blocks = [(None, sub)] if layer in EXT else sub.groupby("code")
        for code, block in blocks:
            ban = mapping.get((year, sector), set()) | {MY}
            if code is not None:
                ban = ban | {code}
            if code == MY:
                ban = ban | farm
            banned = tuple(sorted(ban))
            if (year, banned) not in fitted:
                fitted[year, banned] = calibrate(year, banned)
            tr, te, h, pred, gates, quant = fitted[year, banned]
            assert not a.iloc[tr].sector.eq(sector).any()
            assert not set(block.code) & set(a.iloc[tr].code)
            take = np.searchsorted(te, block.index)
            assert np.array_equal(te[take], block.index)
            formal = enough(y[tr], 1000, 50) and enough(h[:, 0], 100, 20)
            folds.append(
                {
                    "layer": layer,
                    "task": task,
                    "year": year,
                    "sector": sector,
                    "code": code,
                    "train": len(tr),
                    "positive": int(y[tr].sum()),
                    "internal": len(h),
                    "internal_positive": int(h[:, 0].sum()),
                    "test": len(block),
                    "score": enough(y[tr]),
                    "calibrated": enough(h[:, 0]),
                    "support": formal,
                    "latest": int(a.ready.iloc[tr].max()) if len(tr) else -1,
                    "cut": cut,
                }
            )
            z = block[KEY].copy()
            z["layer"] = layer
            z["task"] = task
            z["support"] = formal
            for j, k in enumerate(["B", "Z"]):
                z[k] = pred[take, j]
                z["gate_" + k] = gates[j]
                if task == "Space":
                    for m, q in enumerate([25, 50, 75]):
                        z[k + str(q)] = quant[take, j, m]
            out.append(z)
    return pd.concat(out, ignore_index=True), pd.DataFrame(folds)


def fit(ev, dest, tag):
    assert tag in ("dev", "eval") and not (dest / (tag + ".lock")).exists()
    if tag == "eval":
        checkpower(dest)
    lo, hi = (START, SPLIT) if tag == "dev" else (SPLIT, END)
    lock = json.loads((dest / "inputs.json").read_bytes())
    assert lock["events"] == sha(dest / "events.parquet")
    e = pd.read_parquet(
        dest / "events.parquet",
        filters=[("i", "<", hi), ("active", "=", True), ("eligible", "=", True)],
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
        assert sha(ev / name) == lock["R89"]["inputs"][name]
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
        for task in TASKS:
            p, f = forecast(a, task, layer, lo, hi, mapping, farm)
            preds.append(p)
            folds.append(f)
        print(tag, layer, len(preds), flush=True)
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


def components(d):
    for task, part in d.groupby("task"):
        yield task, "Z", part.assign(task="attempt")


def power(dest):
    verify(dest, "dev")
    assert not (dest / "power.lock").exists() and SPLIT - START >= 600
    d = pd.read_parquet(dest / "dev.parquet")
    rows = []
    for task, arm, frame in components(d):
        for layer in ALL:
            x, a = pair(frame[frame.layer == layer], START, SPLIT)
            for j, name in enumerate(["brier", "recall"]):
                num, den = x[:, j].T
                sd = sim = normal = 0.0
                est = np.nan
                if den.sum() > 0:
                    est = num.sum() / den.sum()
                    noise = (num - est * den) / den.mean()
                    z = draws(noise[:, None], 60, END - SPLIT, 5303).ravel() / (
                        END - SPLIT
                    )
                    sd = z.std(ddof=1)
                    if sd > 1e-12:
                        alpha = 0.05 / 297
                        normal = norm.cdf(0.02 / sd - norm.isf(alpha))
                        sim = np.mean(z + 0.02 > np.quantile(z, 1 - alpha))
                rows.append(
                    {
                        "layer": layer,
                        "metric": name,
                        "task": task,
                        "arm": arm,
                        "calendar": len(x),
                        "days": a.i.nunique(),
                        "rows": len(a),
                        "positives": a.target.sum(),
                        "effect": 100 * est,
                        "sd": sd,
                        "normal": normal,
                        "simulation": sim,
                        "power": min(normal, sim),
                        "strict_p": 1,
                    }
                )
    table(dest / "power.csv", rows)
    save(dest / "power.lock", [sha(dest / k) for k in ["dev.lock", "power.csv"]])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    tag = sys.argv[1]
    ev, dest = map(Path, sys.argv[2:])
    fit(ev, dest, tag)
    if tag == "dev":
        power(dest)
    verify(dest, tag)

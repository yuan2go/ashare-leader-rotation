"""A rolling false-alarm cap, with separate clocks for outcomes and eligibility."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from fit82 import END, LAYERS, MY, SPLIT, START, TARGETS, save, sha
from freeze82 import verify
from scipy.stats import norm

LEADS = (1, 3, 5, 10)


def gate(score):
    valid = np.flatnonzero(np.isfinite(score))
    history = pd.Series(score[valid])
    q = history.shift(1).rolling(120, min_periods=60).quantile(0.8).to_numpy()
    warm = np.zeros(len(score), bool)
    warm[valid[np.isfinite(q)]] = True
    return valid[score[valid] > q], warm


def cap(candidates, y, budget):
    issued = []
    used = []
    spent = 0
    for i in candidates:
        if issued and i - issued[-1] < 10:
            continue
        used = [j for j in used if i - j < 242 and (i - j < 11 or y[j] != 1)]
        if len(used) >= budget:
            spent += 1
            continue
        issued.append(i)
        used.append(i)
    return np.array(issued, dtype=int), spent


def make(g, k):
    n = len(g)
    assert np.array_equal(g.i.to_numpy() - g.i.iloc[0], np.arange(n))

    def col(name):
        if k == "any":
            return np.minimum(1, (g[name + "fast"] + g[name + "slow"]).to_numpy())
        return g[name + k].to_numpy()

    y = col("y_")
    events = np.flatnonzero(col("") == 1)
    p = col("B_")
    _, warm = gate(p)
    ready = np.isfinite(y) & warm
    full = np.isfinite(p) & np.isfinite(y)
    events_ok = (
        events[[ready[max(0, i - 10) : i].any() for i in events]]
        if len(events)
        else events
    )
    return {
        "y": y,
        "events": events,
        "ev": events_ok,
        "ready": ready,
        "full": full,
        "col": col,
        "warm": warm,
    }


def lead(index, events):
    if not len(index):
        return np.zeros(len(events), int)
    ix = np.searchsorted(index, events) - 1
    z = events - index[ix]
    return np.where((ix >= 0) & (z <= 10), z, 0)


def alarms(base, arm, budget):
    p = base["col"](arm + "_")
    cand, warm = gate(p)
    assert np.array_equal(warm, base["warm"])
    y = base["y"]
    ids, blocked = cap(cand, y, budget)
    good = ids[np.isfinite(y[ids])]
    times = lead(good, base["ev"])
    assert (times > 0).sum() == np.sum(y[good])
    incorrect = ids[y[ids] != 1]
    if len(incorrect) > budget:
        assert np.all(incorrect[budget:] - incorrect[:-budget] >= 242)
    return {
        "ids": ids,
        "good": good,
        "miss": ids[y[ids] == 0],
        "times": times,
        "blocked": blocked,
        "p": p,
    }


def equal(base, a, b):
    n = min(len(a["miss"]), len(b["miss"]))

    def cut(r):
        if not n:
            return np.zeros_like(r["times"])
        return lead(r["good"][r["good"] <= r["miss"][n - 1]], base["ev"])

    return n, cut(a), cut(b)


def daily(frame, k):
    # Numerators and denominators share the market calendar, including empty days.
    panels = []
    for code, g in frame.groupby("code"):
        if code == MY:
            continue
        state = make(g, k)
        y = state["y"]
        ev = state["ev"]
        b, z = (alarms(state, v, 8) for v in ("B", "Z"))
        mat = np.zeros((len(g), 5, 2))
        ix = state["full"]
        err0 = (b["p"][ix] - y[ix]) ** 2
        mat[ix, 0, 0] = err0 - (z["p"][ix] - y[ix]) ** 2
        mat[ix, 0, 1] = err0
        for j, h in enumerate(LEADS, 1):
            mat[ev, j, 0] = (z["times"] >= h).astype(int) - (b["times"] >= h).astype(
                int
            )
            mat[ev, j, 1] = 1
        panels.append(mat)
    return np.sum(panels, axis=0)


def draws(x, block, size, seed):
    n = len(x)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n, (10000, (size + block - 1) // block))
    width = np.minimum(block, size - np.arange(0, size, block))
    sums = np.concatenate([np.zeros_like(x[:1]), x, x]).cumsum(0)
    return (sums[starts + width] - sums[starts]).sum(axis=1)


def power(folder):
    verify(folder, "dev")
    frame = pd.read_parquet(folder / "dev.parquet")
    rows = []
    for layer in LAYERS:
        for k in TARGETS:
            data = daily(frame[frame.layer == layer], k)
            assert len(data) == SPLIT - START >= 600
            den = data[:, :, 1].mean(0)
            est = data[:, :, 0].mean(0) / den
            noise = (data[:, :, 0] - est * data[:, :, 1]) / den
            sims = draws(noise, 60, END - SPLIT, 5303) / (END - SPLIT)
            for j, key in enumerate(["brier", *LEADS]):
                z = sims[:, j]
                sd = np.std(z, ddof=1)
                alpha = 0.05 / 87
                normal = norm.cdf(0.02 / sd - norm.isf(alpha)) if sd > 1e-12 else 0
                sim = np.mean(z + 0.02 > np.quantile(z, 1 - alpha)) if sd > 1e-12 else 0
                rows.append(
                    {
                        "layer": layer,
                        "event": k,
                        "metric": key,
                        "dev_days": len(data),
                        "eval_days": END - SPLIT,
                        "dev_estimate": est[j] * 100,
                        "normal": normal,
                        "simulation": sim,
                        "power": min(normal, sim),
                    }
                )
    assert not (folder / "power.lock").exists()
    pd.DataFrame(rows).to_csv(
        folder / "power.csv", index=False, float_format="%.12g", lineterminator="\n"
    )
    save(folder / "power.lock", [sha(folder / k) for k in ["dev.lock", "power.csv"]])
    print(
        len(rows),
        "power checks sealed",
        sum(z["power"] >= 0.8 for z in rows),
        "sufficient",
    )


def infer(frame, layer, k, tables):
    x = daily(frame, k)
    total = x.sum(0)
    theta = total[:, 0] / total[:, 1]
    for width in [60, 20, 120]:
        samples = draws(x, width, len(x), 5301)
        for j, name in enumerate(["brier", *LEADS]):
            num, den = samples[:, j].T
            good = den > 0
            v = theta[j]
            noise = num[good] / den[good] - v
            lo, hi = v - np.quantile(noise, [0.975, 0.025])
            # Recenter at the predeclared null; random event and loss denominators retained.
            null = (num - 0.01 * den) / total[j, 1]
            p = (
                (1 + np.sum(null - (v - 0.01) >= v - 0.01 - 1e-12)) / 10001
                if good.all() and np.std(noise) > 1e-12
                else 1
            )
            top = x[:, j, 1].argmax()
            rest = total[j] - x[top, j]
            tables["tests"].append(
                {
                    "layer": layer,
                    "event": k,
                    "metric": str(name),
                    "block": width,
                    "estimate": 100 * v,
                    "low": 100 * lo,
                    "high": 100 * hi,
                    "p": p,
                    "drop_largest": 100 * rest[0] / rest[1],
                    "strict_p": 1,
                }
            )


if __name__ == "__main__":
    power(Path(sys.argv[1]))

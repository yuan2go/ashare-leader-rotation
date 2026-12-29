"""Locked power, synchronous calendar bootstrap and alarm accounting."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data93 import ARMS, END, MY, SPLIT, save, sha, verify
from fit93 import START
from report83 import auc
from report92 import shift_summary
from scipy.stats import norm
from score83 import table

CONTRASTS = ("B", "Peak", "Raise", "Peer")
METRICS = ("brier", "recall")
N = 1680
HOLM = N + 4
CUM = HOLM + 845


def weights(n, size, b, seed):
    starts = np.random.default_rng(seed).integers(0, n, (10000, (size + b - 1) // b))
    width = np.minimum(b, size - b * np.arange(starts.shape[1]))
    # Each start adds one occurrence to every date of its circular block.
    dif = np.zeros((10000, n + 1), np.int16)
    rows = np.arange(len(starts))[:, None]
    np.add.at(dif, (rows, starts), 1)
    end = starts + width
    np.add.at(dif, (rows, end % n), -1)
    dif[:, 0] += (end // n).sum(1).astype(np.int16)
    z = dif[:, :-1].cumsum(1)
    assert (z.sum(1) == size).all() and z.min() >= 0
    return z.astype(float)


def alarms(g):
    """Clocks are independent. An immature signal consumes allowance."""
    pred = g[list(ARMS)].to_numpy()
    gates = g[["gate_" + v for v in ARMS]].to_numpy()
    hit = np.zeros(pred.shape, bool)
    fired = hit.copy()
    dates = g.i.to_numpy()
    ready = g.ready.to_numpy()
    target = g.target.to_numpy()
    active = pred > gates
    for idx in g.groupby("code").indices.values():
        assert np.all(np.diff(dates[idx]) > 0)
        for j in range(len(ARMS)):
            pending = []
            last = -1000
            for u in idx[active[idx, j]]:
                t = dates[u]
                if t - last < 10:
                    continue
                pending = [
                    v
                    for v in pending
                    if t - dates[v] < 242 and not (ready[v] < t and hit[v, j])
                ]
                if len(pending) >= 8:
                    continue
                pending.append(u)
                last = t
                fired[u, j] = True
                hit[u, j] = target[u] == 1
    return fired, hit


def signals(g):
    g = g.reset_index(drop=True)
    fired, hit = alarms(g)
    for j, arm in enumerate(ARMS):
        g["hit_" + arm] = hit[:, j].astype(int)
        g["fire_" + arm] = fired[:, j]
    return g


def arrays(a, arm):
    err = (a.target.to_numpy() - a[arm].to_numpy()) ** 2
    gain = err - (a.target.to_numpy() - a.Z.to_numpy()) ** 2
    return np.c_[gain, err, a.hit_Z - a["hit_" + arm], a.target].reshape(-1, 2, 2)


def series(d, lo, hi):
    data = []
    keys = []
    groups = {}
    for (layer, task), f in d[d.code.ne(MY)].groupby(["layer", "task"]):
        g = signals(f)
        a = g.dropna(subset=["target", *ARMS])
        assert not a.duplicated(["code", "watch"]).any()
        groups[layer, task] = (g, a)
        for arm in CONTRASTS:
            daily = np.zeros((hi - lo, 2, 2))
            np.add.at(daily, a.i.to_numpy() - lo, arrays(a, arm))
            for j, metric in enumerate(METRICS):
                keys.append(
                    {"layer": layer, "task": task, "arm": arm, "metric": metric}
                )
                data.append(daily[:, j])
    assert len(keys) == N
    return keys, np.stack(data, axis=1), groups


def power(dest):
    verify(dest, "dev")
    assert not (dest / "power.lock").exists()
    d = pd.read_parquet(dest / "dev.parquet")
    keys, data, groups = series(d, START, SPLIT)
    n = len(data)
    assert n >= 600
    size = END - SPLIT
    w = weights(n, size, 60, 5303)
    rows = []
    alpha = 0.05 / CUM
    for k in range(0, N, 60):
        num, den = data[:, k : k + 60].transpose(2, 0, 1)
        est = np.divide(
            num.sum(0), den.sum(0), out=np.zeros(num.shape[1]), where=den.sum(0) > 0
        )
        noise = (num - est * den) / np.where(den.mean(0) > 0, den.mean(0), 1)
        sims = (w @ noise) / size
        for j, z in enumerate(sims.T):
            sd = z.std(ddof=1)
            normal = sim = 0.0
            if sd > 1e-12 and den[:, j].sum() > 0:
                normal = norm.cdf(0.02 / sd - norm.isf(alpha))
                sim = np.mean(z + 0.02 > np.quantile(z, 1 - alpha))
            key = keys[k + j]
            _, a = groups[key["layer"], key["task"]]
            rows.append(
                dict(
                    **key,
                    calendar=n,
                    days=a.i.nunique(),
                    rows=len(a),
                    positives=a.target.sum(),
                    effect=100 * est[j] if den[:, j].sum() > 0 else np.nan,
                    sd=sd,
                    normal=normal,
                    simulation=sim,
                    power=min(normal, sim),
                )
            )
    table(dest / "power.csv", rows)
    save(dest / "power.lock", [sha(dest / k) for k in ["dev.lock", "power.csv"]])
    print("sealed power", len(rows), flush=True)


def summaries(g, a):
    y = a.target.to_numpy()
    out = []
    groups = a.groupby("code").indices
    for j, arm in enumerate(ARMS):
        p = a[arm].to_numpy()
        alert = a["fire_" + arm].to_numpy()
        hit = a["hit_" + arm].to_numpy()
        false = alert & (y == 0)
        zfalse = a.fire_Z.to_numpy() & (y == 0)
        shared = eq = eq_z = 0
        for idx in groups.values():
            fi = idx[false[idx]]
            zi = idx[zfalse[idx]]
            n = min(len(fi), len(zi))
            if n:
                shared += n
                eq += hit[idx[idx <= fi[n - 1]]].sum()
                eq_z += a.hit_Z.to_numpy()[idx[idx <= zi[n - 1]]].sum()
        quota = top = 0
        for idx in a.groupby("year").indices.values():
            rank = np.lexsort((a.code.to_numpy()[idx], a.i.to_numpy()[idx], -p[idx]))
            q = len(idx) // 10
            quota += q
            top += y[idx[rank[:q]]].sum()
        out.append(
            {
                "arm": arm,
                "n": len(y),
                "positive": y.sum(),
                "scored": g[arm].count(),
                "unscored": g[arm].isna().sum(),
                "support": a.support.sum(),
                "rate": y.mean() if len(y) else np.nan,
                "prob": p.mean() if len(y) else np.nan,
                "auc": auc(y, p),
                "brier": np.mean((p - y) ** 2) if len(y) else np.nan,
                "hits": hit.sum(),
                "false": false.sum(),
                "pending": g.loc[g.target.isna(), "fire_" + arm].sum(),
                "equal_fp": shared,
                "equal_base": eq,
                "equal_full": eq_z,
                "quota": quota,
                "top": top,
            }
        )
    return out


def removals(meta, a, j):
    cols = ["gain", "den"]
    v = pd.DataFrame(arrays(a, meta["arm"])[:, j], columns=cols, index=a.index)
    num, den = v.sum()
    out = []
    for key in ["sector", "year", "i"]:
        sums = v.groupby(a[key]).sum()
        if sums.empty:
            continue
        if key == "i":
            sums = sums.loc[[sums.gain.idxmax()]]
        for id_, (n, d) in sums.iterrows():
            out.append(
                dict(
                    **meta,
                    removed=key,
                    key=id_,
                    remaining=100 * (num - n) / (den - d) if den > d else np.nan,
                )
            )
    return out


def bootstrap(data, width):
    w = weights(len(data), len(data), width, 5301)
    for k in range(0, N, 40):
        vals = data[:, k : k + 40]
        draws = (w @ vals.reshape(len(data), -1)).reshape(len(w), -1, 2)
        for pair, m in zip(
            vals.transpose(1, 0, 2), draws.transpose(1, 0, 2), strict=True
        ):
            n, h = pair.sum(0)
            p = 1.0
            est = low = high = np.nan
            if h > 0:
                est = n / h
                num, den = m.T
                good = den > 0
                if good.any():
                    noise = num[good] / den[good] - est
                    low, high = est - np.quantile(noise, [0.975, 0.025])
                    if good.all() and noise.std() > 1e-12:
                        p = (
                            1
                            + np.sum(
                                (num - 0.01 * den) / h - (est - 0.01)
                                >= est - 0.01 - 1e-12
                            )
                        ) / 10001
            yield {
                "block": width,
                "effect": 100 * est,
                "low": 100 * low,
                "high": 100 * high,
                "p": p,
                "bound2529": min(1, CUM * p),
                "strict_p": 1,
                "status": "INCONCLUSIVE",
            }


def infer(dest):
    verify(dest, "eval")
    d = pd.read_parquet(dest / "eval.parquet")
    keys, data, groups = series(d, SPLIT, END)
    powers = pd.read_csv(dest / "power.csv")
    tests = []
    cuts = []
    models = []
    shifts = []
    for (layer, task), (g, a) in groups.items():
        for r in summaries(g, a):
            models.append(dict(layer=layer, task=task, sample="peers", **r))
        for arm in CONTRASTS:
            shifts.append(
                dict(
                    layer=layer, task=task, arm=arm, **shift_summary(a.assign(B=a[arm]))
                )
            )
    for (layer, task), g in d[d.code.eq(MY)].groupby(["layer", "task"]):
        g = signals(g)
        for r in summaries(g, g.dropna(subset=["target", *ARMS])):
            models.append(dict(layer=layer, task=task, sample="MY", **r))
    print("budgets and offsets", flush=True)
    meta = []
    for m, r in zip(keys, powers.itertuples(), strict=True):
        assert all(getattr(r, k) == v for k, v in m.items())
        _, a = groups[m["layer"], m["task"]]
        drops = removals(m, a, METRICS.index(m["metric"]))
        cuts.extend(drops)
        rem = np.min([v["remaining"] for v in drops]) if drops else np.nan
        days = a.i.nunique()
        positives = a.target.sum()
        negatives = len(a) - positives
        sectors = a.sector.nunique()
        years = a.year.nunique()
        meta.append(
            dict(
                **m,
                rows=len(a),
                positive=positives,
                negative=negatives,
                days=days,
                sectors=sectors,
                years=years,
                support=a.support.sum(),
                sample_ok=(
                    min(positives, negatives, days) >= 100 and min(sectors, years) >= 3
                ),
                support_ok=len(a) > 0 and a.support.all(),
                min_delete=rem,
                stable=rem > 0,
                power=r.power,
                power_ok=r.power >= 0.8,
                pit_ok=False,
            )
        )
    for width in (60, 20, 120):
        block = [
            dict(**m, **r) for m, r in zip(meta, bootstrap(data, width), strict=True)
        ]
        upper = 0.0
        for j, r in enumerate(sorted(block, key=lambda r: r["p"])):
            upper = min(1, max(upper, (HOLM - j) * r["p"]))
            r["holm1684"] = upper
        tests.extend(block)
        print("inference", width, flush=True)
    folds = []
    for tag in ["dev", "eval"]:
        f = pd.read_csv(dest / (tag + "_folds.csv"))
        assert (f.latest < f.cut).all()
        for (layer, task, year), u in f.groupby(["layer", "task", "year"]):
            folds.append(
                {
                    "stage": tag,
                    "layer": layer,
                    "task": task,
                    "year": year,
                    "folds": len(u),
                    "n": u.test.sum(),
                    "train_min": u.train.min(),
                    "train_max": u.train.max(),
                    "inner_min": u.inner.min(),
                    "inner_max": u.inner.max(),
                    "gate_min": u.gate_n.min(),
                    "scored": u.scored.sum(),
                    "supported": u.loc[u.support, "test"].sum(),
                }
            )
    folder = dest / "stats"
    folder.mkdir(exist_ok=False)
    for name, rows in {
        "tests": tests,
        "models": models,
        "shifts": shifts,
        "deletions": cuts,
        "folds": folds,
        "power": powers,
    }.items():
        table(folder / (name + ".csv"), rows)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    {"power": power, "eval": infer}[sys.argv[1]](Path(sys.argv[2]))

"""Paired net log growth, synchronized in calendar time. No resampling individual winners."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from batch97 import check, lock
from inputs97 import export, save
from ledger97 import ARMS, POOLS
from scipy.stats import norm

N = 250000


def portfolio(book, arm, scene="normal", keep=None):
    x = book[arm + "_" + scene]
    if keep is not None:
        x = x[keep]
    return x[:, 0].mean(0), (x[:, 0] * x[:, 1]).mean(0)


def match(base, target):
    nav, stock = base
    lo, hi = 0.0, 1.0
    for _ in range(50):
        u = (hi + lo) / 2
        if (u * stock / (1 + u * (nav - 1))).mean() < target:
            lo = u
        else:
            hi = u
    return 1 + u * (nav - 1), u, (u * stock / (1 + u * (nav - 1))).mean()


def levels(book, arm, scene="normal", keep=None):
    nav, stock = portfolio(book, arm, scene, keep)
    hold = portfolio(book, "Hold", scene, keep)
    target = (stock / nav).mean()
    mix, u, real = match(hold, target)
    return (
        nav,
        {"E": portfolio(book, "E", scene, keep)[0], "Hold": hold[0], "Equal": mix},
        [target, u, real],
    )


def draw(x, width, seed, count=N, size=None):
    # Same block start sequence as R94. Use prefix sums to include the short final block.
    rng = np.random.default_rng(seed)
    n = len(x)
    if size is None:
        size = n
    lengths = np.minimum(width, size - np.arange(0, size, width))
    acc = np.vstack([np.zeros(x.shape[1]), np.cumsum(np.concatenate([x, x]), axis=0)])
    blocks = {b: acc[b : b + n] - acc[:n] for b in np.unique(lengths)}
    result = np.zeros((count, x.shape[1]))
    for start in range(0, count, 4096):
        part = result[start : start + 4096]
        ids = rng.integers(0, n, (len(part), len(lengths)))
        for i, b in enumerate(lengths):
            part += blocks[b][ids[:, i]]
    return result


def holm(p):
    idx = np.argsort(p)
    adj = np.ones(len(idx))
    adj[idx] = np.minimum(
        1, np.maximum.accumulate(np.array(p)[idx] * (88 - np.arange(len(idx))))
    )
    return adj


def data(o, dev):
    root = o / ("dev" if dev else "eval")
    members = pd.read_parquet(root / "members.parquet")
    labels = []
    cols = []
    for pool in POOLS:
        book = dict(np.load(root / (pool + ".npz")))
        sec = members.loc[members.pool == pool, "sector"].to_numpy()
        years = np.array([s[:4] for s in book["dates"]])
        for arm in ARMS[1:-1]:
            nav, refs, weights = levels(book, arm)
            removed = []
            if not dev and pool != "MY":
                for group in np.unique(sec):
                    n, r, _ = levels(book, arm, keep=(sec != group))
                    removed.append(
                        {k: 100 * np.log(n[-1] / v[-1]) for k, v in r.items()}
                    )
            for name, ref in refs.items():
                a = 100 * np.diff(np.log(nav / ref), prepend=0)
                label = {"pool": pool, "arm": arm, "baseline": name}
                if not dev:
                    label.update(
                        exposure_error=abs(weights[2] - weights[0])
                        if name == "Equal"
                        else 0,
                        drop_day=a.sum() - a.max(),
                        drop_year=min(a[years != y].sum() for y in np.unique(years)),
                        drop_sector=min((z[name] for z in removed), default=np.nan),
                    )
                cols.append(a)
                labels.append(label)
    assert len(labels) == 84
    return pd.DataFrame(labels), np.array(cols).T


def study(o, dev):
    if not dev:
        check(o)
    labels, x = data(o, dev)
    assert len(x) == (728 if dev else 843)
    if dev:
        noise = draw(x - x.mean(0), 60, 5303, size=843)
        sd = noise.std(axis=0, ddof=1)
        assert (sd > 0).all()
        alpha = 0.05 / 5169
        boundary = np.quantile(noise, 1 - alpha, axis=0, method="higher")
        labels["sd"] = sd
        labels["normal"] = norm.sf(norm.isf(alpha) - 2 / sd)
        labels["sim"] = np.mean(noise + 2 > boundary, axis=0)
        labels["power"] = labels[["normal", "sim"]].min(axis=1)
        labels["design_ok"] = (labels.power >= 0.8).astype(int)
        export(o, "power", labels)
        save(o / "report/lock.json", lock(o))
        print("development locked", labels.power.max(), labels.design_ok.sum())
        return
    power = pd.read_csv(o / "report/power.csv")
    labels = labels.merge(
        power[["pool", "arm", "baseline", "power"]],
        validate="one_to_one",
        on=["pool", "arm", "baseline"],
        how="left",
    )
    ans = []
    for width in [60, 20, 120]:
        y = draw(x, width, 5301)
        obs = x.sum(0)
        noise = y - obs
        q = np.quantile(noise, [0.025, 0.975], axis=0)
        raw = (1 + (noise >= obs - 1).sum(0)) / (1 + N)
        results = labels.assign(
            width=width,
            effect=obs,
            lower=obs - q[1],
            upper=obs - q[0],
            diagnostic_p=raw,
            diagnostic_holm=holm(raw),
            formal_p=1,
            formal_holm=1,
            status="INCONCLUSIVE",
        )
        ans.append(results)
        print(width, "min exploratory Holm", results.diagnostic_holm.min(), flush=True)
        del y, noise
    export(o, "inference", pd.concat(ans))


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ("dev", "eval")
    study(Path(sys.argv[2]), sys.argv[1] == "dev")

"""Calendar-aligned streams, shared block draws and pre-evaluation power."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data96 import ARMS, CONTRASTS, END, MY, SPLIT, START, save, sha, verify
from scipy.stats import norm
from score83 import table
from score94 import arrays, resample, weights
from score95 import signals

N = 600
HOLM = N + 4
CUM = 4477 + HOLM
DRAWS = 250_000
METRICS = ("brier", "recall")


def series(d, lo, hi):
    data = []
    keys = []
    groups = {}
    for (layer, task), f in d[d.code.ne(MY)].groupby(["layer", "task"]):
        g = signals(f)
        a = g.dropna(subset=["target", *ARMS])
        assert not a.duplicated(["code", "watch"]).any()
        groups[layer, task] = (g, a)
        for ref, arm in CONTRASTS:
            daily = np.zeros((hi - lo, 2, 2))
            np.add.at(daily, a.i.to_numpy() - lo, arrays(a, ref, arm))
            for j, metric in enumerate(METRICS):
                keys.append(
                    {
                        "layer": layer,
                        "task": task,
                        "ref": ref,
                        "arm": arm,
                        "metric": metric,
                    }
                )
                data.append(daily[:, j])
    assert len(keys) == N, (len(keys), sorted(groups))
    return keys, np.stack(data, axis=1), groups


def power(dest):
    verify(dest, "dev")
    assert not (dest / "power.lock").exists()
    d = pd.read_parquet(dest / "dev.parquet")
    keys, data, groups = series(d, START, SPLIT)
    del d
    n = len(data)
    assert n >= 600
    size = END - SPLIT
    w = weights(n, size, 60, 5303)
    alpha = 0.05 / CUM
    rows = []
    for k in range(0, N, 64):
        num, den = data[:, k : k + 64].transpose(2, 0, 1)
        est = np.divide(
            num.sum(0), den.sum(0), out=np.zeros(num.shape[1]), where=den.sum(0) > 0
        )
        noise = (num - est * den) / np.where(den.mean(0) > 0, den.mean(0), 1)
        sims = resample(w, noise)
        for j, draw in enumerate(sims):
            z = draw / size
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
        del sims
        if k % 320 == 0:
            print("power", len(rows), flush=True)
    table(dest / "power.csv", rows)
    save(dest / "power.lock", [sha(dest / k) for k in ["dev.lock", "power.csv"]])
    print("sealed power", len(rows), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    power(Path(sys.argv[1]))

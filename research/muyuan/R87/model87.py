"""R86 estimator with R87 clocks, target definitions and cumulative multiplicity."""

import sys
from pathlib import Path

import data87
import numpy as np
import pandas as pd
from data85 import END, SPLIT, START, parent, save, sha
from fit84 import verify
from model86 import fit, report
from scipy.stats import norm
from score83 import draws, pair, table
from score84 import components


def power(dest):
    verify(dest, "dev")
    assert not (dest / "power.lock").exists() and SPLIT - START >= 600
    d = pd.read_parquet(dest / "dev.parquet")
    rows = []
    for task, arm, frame in components(d):
        for layer in parent.LAYERS:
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
                        alpha = 0.05 / 207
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


def run(ev, dest):
    data87.build(ev, dest)
    fit(ev, dest, "dev")
    power(dest)
    fit(ev, dest, "eval")
    report(dest)
    # Preserve the inherited historical comparisons and apply this round's family size.
    path = dest / "report/tests.csv"
    out = pd.read_csv(path).drop(columns="bound179")
    out["bound207"] = np.minimum(1, 207 * out.p)
    table(path, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

"""Fixed false-alarm accounting and R82 synchronous block inference."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data83 import END, LAYERS, MY, SPLIT, START, save, sha
from fit83 import verify
from scipy.stats import norm
from score82 import draws


def signals(g, k):
    # Caller supplies every calendar-eligible prediction including censored ones.
    i = g.i.to_numpy()
    ready = g.ready.to_numpy()
    y = g.target.to_numpy()
    assert (np.diff(i) > 0).all()
    alert = np.zeros(len(i), bool)
    hit = np.zeros(len(i), bool)
    pending = []
    used = set()
    last = -1000
    blocked = 0
    time = g.task.iloc[0].startswith("clock")
    ids = g.event.to_numpy() if time else i
    for j in np.flatnonzero((g[k] > g["gate_" + k]).to_numpy()):
        t = i[j]
        pending = [
            q for q in pending if t - i[q] < 242 and not (ready[q] < t and hit[q])
        ]
        if t - last < 10 or len(pending) >= 8:
            blocked += 1
            continue
        last = t
        pending.append(j)
        alert[j] = True
        if y[j] == 1 and ids[j] not in used:
            hit[j] = True
            used.add(ids[j])
    return alert, hit, blocked


def issued(g, k):
    _alert, hit, _ = signals(g, k)
    return pd.Series(hit.astype(int), index=g.index)


def pair(g, lo, hi):
    a = g[g.code.ne(MY) & g.B.notna() & g.task.eq("attempt")].copy()
    x = np.zeros((hi - lo, 2, 2))
    if a.empty:
        return x, a
    for k in ["B", "Z"]:
        a[k + "hit"] = pd.concat([issued(part, k) for _, part in a.groupby("code")])
    a = a[a.target.notna()].copy()
    a["error"] = (a.target - a.B) ** 2
    a["gain"] = a.error - (a.target - a.Z) ** 2
    a["net"] = a.Zhit - a.Bhit
    np.add.at(
        x,
        a.i.to_numpy() - lo,
        a[["gain", "error", "net", "target"]].to_numpy().reshape(-1, 2, 2),
    )
    return x, a


def table(path, rows):
    pd.DataFrame(rows).to_csv(
        path, index=False, lineterminator="\n", float_format="%.10g"
    )


def power(dest):
    verify(dest, "dev")
    assert not (dest / "power.lock").exists()
    d = pd.read_parquet(dest / "dev.parquet")
    rows = []
    for layer in LAYERS:
        x, a = pair(d[d.layer == layer], START, SPLIT)
        for j, name in enumerate(["brier", "recall"]):
            num, den = x[:, j].T
            sd = sim = normal = 0
            est = np.nan
            if den.sum() > 0:
                est = num.sum() / den.sum()
                noise = (num - est * den) / den.mean()
                z = draws(noise[:, None], 60, END - SPLIT, 5303).ravel() / (END - SPLIT)
                sd = z.std(ddof=1)
                if sd > 1e-12:
                    alpha = 0.05 / 95
                    normal = norm.cdf(0.02 / sd - norm.isf(alpha))
                    sim = np.mean(z + 0.02 > np.quantile(z, 1 - alpha))
            rows.append(
                {
                    "layer": layer,
                    "metric": name,
                    "calendar": len(x),
                    "days": a.i.nunique(),
                    "rows": len(a),
                    "positives": a.target.sum(),
                    "effect": est * 100,
                    "sd": sd,
                    "normal": normal,
                    "simulation": sim,
                    "power": min(normal, sim),
                    "strict_p": 1,
                }
            )
    table(dest / "power.csv", rows)
    save(dest / "power.lock", [sha(dest / k) for k in ["dev.lock", "power.csv"]])
    print((dest / "power.csv").read_text())


def infer(d):
    rows = []
    cuts = []
    for layer in LAYERS:
        x, a = pair(d[d.layer == layer], SPLIT, END)
        for j, name in enumerate(["brier", "recall"]):
            n, h = x[:, j].sum(0)
            est = n / h if h else np.nan
            k = "gain" if j == 0 else "net"
            den = "error" if j == 0 else "target"
            drops = []
            if len(a):
                for col in ["sector", "year", "i"]:
                    part = a.groupby(col)[[k, den]].sum()
                    if col == "i":
                        part = part.loc[[part[k].idxmax()]]
                    for key, (q, b) in part.iterrows():
                        v = (n - q) / (h - b) if h > b else np.nan
                        drops.append(v)
                        cuts.append(
                            {
                                "layer": layer,
                                "metric": name,
                                "removed": col,
                                "key": key,
                                "remaining": 100 * v,
                            }
                        )
            for width in [60, 20, 120]:
                lo = hi = np.nan
                p = 1.0
                if h > 0:
                    num, div = draws(x[:, j], width, len(x), 5301).T
                    good = div > 0
                    noise = num[good] / div[good] - est
                    lo, hi = est - np.quantile(noise, [0.975, 0.025])
                    if good.all() and noise.std() > 1e-12:
                        p = (
                            1
                            + np.sum(
                                (num - 0.01 * div) / h - (est - 0.01)
                                >= est - 0.01 - 1e-12
                            )
                        ) / 10001
                rows.append(
                    {
                        "layer": layer,
                        "metric": name,
                        "block": width,
                        "rows": len(a),
                        "days": a.i.nunique(),
                        "positive": a.target.sum(),
                        "negative": len(a) - a.target.sum(),
                        "industries": a.sector.nunique(),
                        "years": a.year.nunique(),
                        "supported_rows": a.support.sum(),
                        "effect": 100 * est,
                        "low": lo * 100,
                        "high": hi * 100,
                        "p": p,
                        "min_delete": 100 * min(drops, default=np.nan),
                        "strict_p": 1,
                        "status": "INCONCLUSIVE",
                    }
                )
    for width in [60, 20, 120]:
        prev = 0
        for j, r in enumerate(
            sorted((r for r in rows if r["block"] == width), key=lambda r: r["p"])
        ):
            prev = min(1, max(prev, (8 - j) * r["p"]))
            r.update(holm8=prev, bound95=min(1, 95 * r["p"]))
    return rows, cuts


if __name__ == "__main__":
    power(Path(sys.argv[1]))

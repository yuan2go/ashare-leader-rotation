"""Block inference and risk-standardized attribution. Synthetic paths never issue orders."""

from statistics import NormalDist

import numpy as np
import pandas as pd
from book81 import CAP, metrics
from source81 import MY, signals


def starts(n, k):
    return np.random.default_rng(81).integers(n, size=(5000, (n + k - 1) // k))


def test(name, k, theta, rep, floor):
    z = rep - theta
    valid = np.isfinite(z)
    d = z[valid]
    p = (1 + np.sum(d >= theta - floor)) / (len(z) + 1) if valid.all() else 1
    lo, hi = theta - np.quantile(d, [0.975, 0.025]) if len(d) else (None, None)
    return {
        "name": name,
        "block": k,
        "estimate": theta,
        "threshold": floor,
        "lo": lo,
        "hi": hi,
        "usable": int(valid.sum()),
        "p": p,
        "mde80": floor
        + np.std(d) * (NormalDist().inv_cdf(1 - 0.05 / 67) + NormalDist().inv_cdf(0.8))
        if len(d)
        else None,
    }


def adjust(tables):
    for k in [120, 60, 20]:
        tests = sorted(
            [t for t in tables["tests"] if t["block"] == k], key=lambda z: z["p"]
        )
        assert len(tests) == 7
        p = 0
        for i, z in enumerate(tests):
            p = min(1, max(p, z["p"] * (7 - i)))
            z.update(holm=p, bonf67=min(1, z["p"] * 67), strict_p=1)


def auc(h):
    # columns for positives, then negatives, ordered by ascending score
    pos, neg = np.split(h, 2, axis=-1)
    den = pos.sum(-1) * neg.sum(-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return (pos * (neg.cumsum(-1) - neg / 2)).sum(-1) / den


def ranks(a):
    return auc(a[..., :8]), auc(a[..., 8:])


def aggregate(dates, m, y, x, n):
    out = np.zeros((n, 12), dtype=np.int64)
    np.add.at(out, (dates, 4 * (1 - y) + x), 1)
    np.add.at(out, (dates, 8 + 2 * (1 - y) + m), 1)
    return out


def classify(panel, cal, tables):
    groups = {}
    n = len(cal)
    for code, g in panel.groupby("code"):
        assert g.i.is_monotonic_increasing and g.i.is_unique
        c = g.close.to_numpy()
        groups[code] = (c, signals(c), g.i.to_numpy(), g.sector.iloc[0])
    for horizon, loss in [(20, 0.10), (60, 0.15), (120, 0.20)]:
        data = {}
        below = {}
        for code, (c, s, idx, sector) in groups.items():
            x = s["X"]
            y = (c[horizon:] <= c[:-horizon] * (1 - loss)).astype(int)
            i = np.arange(79, len(y))
            m = s["M"].astype(int)
            data[code] = aggregate(idx[i], m[i], y[i], x[i], n)
            j = i[m[i] > 0]
            below[code] = aggregate(idx[j], m[j], y[j], x[j], n)
            onset = np.flatnonzero((x == 3) & (np.r_[0, x[:-1]] != 3))
            cross = np.flatnonzero((y == 1) & (np.r_[0, y[:-1]] == 0)) + horizon
            accepted = []
            for u in cross:
                if u < 100 or (accepted and u - accepted[-1] <= horizon):
                    continue
                accepted.append(u)
            state = False
            defensive = []
            for sell, exit_now in zip(x == 3, s["repaired"]):
                state = sell or (state and not exit_now)
                defensive.append(state)
            lead = [u - max(onset[onset < u], default=-1000) for u in accepted]
            valid = onset[onset + horizon < len(c)]
            tables["incidents"].append(
                {
                    "code": code,
                    "sector": sector,
                    "h": horizon,
                    "events": len(accepted),
                    "years": len({cal[idx[u]][:4] for u in accepted}),
                    "prior20": sum(l <= 20 for l in lead),
                    "prior_L": sum(int(defensive[u - 1]) for u in accepted),
                    "prior_close": sum(int(x[u - 1] == 3) for u in accepted),
                    "alerts": len(valid),
                    "false_end": int((y[valid] == 0).sum()),
                    "pending": len(onset) - len(valid),
                    "missing": horizon,
                    "warmup": 79,
                }
            )
            for u, l in zip(accepted, lead):
                tables["crossings"].append(
                    {
                        "code": code,
                        "h": horizon,
                        "date": cal[idx[u]],
                        "alert_lead": l if l <= 20 else None,
                        "prior": int(x[u - 1] == 3),
                        "prior_L": int(defensive[u - 1]),
                    }
                )
        pool = [v for v in groups if v != MY]
        total = sum(data[v] for v in pool)

        def emit(label, arr, horizon=horizon):
            a = arr.sum(0)
            full, simple = ranks(a)
            tables["direction"].append(
                {
                    "h": horizon,
                    "group": label,
                    "n": a[:8].sum(),
                    "positive": a[:4].sum(),
                    "risk_n": a[3] + a[7],
                    "risk_positive": a[3],
                    "auc": full,
                    "ma": simple,
                    "gain": full - simple,
                }
            )

        emit("pool", total)
        emit("below_pool", sum(below[v] for v in pool))
        emit("below_MY", below[MY])
        for v in sorted(groups):
            emit(v, data[v])
        for sector in sorted({groups[v][-1] for v in pool}):
            a = sum(data[v] for v in pool if groups[v][-1] == sector)
            emit(sector, a)
            emit("omit_" + sector, total - a)
        years = np.array([d[:4] for d in cal])
        for year in np.unique(years):
            emit(year, total[years == year])
            emit("omit_" + year, total[years != year])
        f, b = ranks(total.sum(0))
        seq = np.vstack([np.zeros(12), total, total]).cumsum(0)
        for k in (120, 60, 20):
            st = starts(n, k)
            lengths = np.minimum(k, n - np.arange(0, n, k))
            r = (seq[st + lengths] - seq[st]).sum(1)
            af, ab = ranks(r)
            tables["tests"].append(test("auc" + str(horizon), k, f - b, af - ab, 0))
        # Shift all names on the same market calendar, preserving empty positions.
        # Score only pairs where both the source and destination were eligible.
        xmat = np.full((n, len(pool)), -1, dtype=int)
        ymat = xmat.copy()
        for j, v in enumerate(pool):
            valid = data[v][:, :8].sum(1) > 0
            xmat[valid, j] = data[v][valid, :8].argmax(1) % 4
            ymat[valid, j] = data[v][valid, :4].sum(1)

        # Lag contingency tables via circular cross-correlations.
        def shifted(col, width, ymat=ymat):
            ok = col >= 0
            out = []
            for y in [1, 0]:
                ft = np.fft.rfft(ymat == y, axis=0)
                for val in range(width):
                    fv = np.fft.rfft((col == val) & ok, axis=0)
                    out.append(np.rint(np.fft.irfft((ft * fv.conj()).sum(1), n=n)))
            return np.array(out).T

        mmat = xmat.copy()
        for j, v in enumerate(pool):
            valid = xmat[:, j] >= 0
            mmat[valid, j] = data[v][valid, 8:].argmax(1) % 2
        r = np.column_stack([shifted(xmat, 4), shifted(mmat, 2)])
        np.testing.assert_array_equal(r[0], total.sum(0))
        ra, rb = ranks(r)
        tables["shifts"].append(
            {
                "stat": "auc" + str(horizon),
                "observed": f - b,
                "offsets": n - 1,
                "tail": np.mean((ra - rb)[1:] >= f - b),
                "min_n": r[1:, :8].sum(1).min(),
            }
        )


def project(w, hv):
    x = np.column_stack([np.ones(len(w)), hv])
    res = w - x @ np.linalg.lstsq(x, w, rcond=None)[0]
    scale = 0.15 / max(0.15, abs(res).max())
    z = 0.8 + scale * res
    assert abs(z.mean(0) - 0.8).max() < 1e-9 and abs((z - 0.8).T @ hv).max() < 1e-8
    return z, scale


def factors(rows):
    op = np.array([float(x["open"]) for x in rows])
    close = np.array([float(x["px"]) for x in rows])
    # Each next opening earns any ex-date cash and split; last interval ends at the close.
    ret = (
        np.r_[
            (
                (1 + np.array([x["bonus"] for x in rows[1:]], float)) * op[1:]
                + np.array([x["div"] for x in rows[1:]], float)
            )
            / op[:-1],
            float(rows[-1]["close"]) / op[-1],
        ]
        - 1
    )
    hv = pd.Series(np.log(close)).diff().rolling(60).std().shift().fillna(0).values
    return ret, hv


def bootstrap(r, tables):
    n = len(r)
    for k in [120, 60, 20]:
        ids = starts(n, k)
        out = []
        for i in range(0, len(ids), 64):
            idx = (ids[i : i + 64, :, None] + np.arange(k)).reshape(
                -1, ids.shape[1] * k
            )[:, :n] % n
            batch = r[idx]
            m = batch.mean(1) * 24200
            dd = np.array(
                [
                    metrics(
                        np.c_[
                            np.ones(len(batch)), np.cumprod(1 + batch[:, :, j], axis=1)
                        ]
                    )
                    for j in range(3)
                ]
            ).T
            out.append(np.c_[m[:, 0, None] - m[:, 1:], dd[:, 1:] - dd[:, 0, None]])
        res = np.vstack(out)
        for j, label in enumerate(["F", "I"], 1):
            dr = 24200 * (r[:, 0] - r[:, j]).mean()
            dd = metrics(np.r_[1, np.cumprod(1 + r[:, j])]) - metrics(
                np.r_[1, np.cumprod(1 + r[:, 0])]
            )
            tables["tests"].extend(
                [
                    test("return_" + label, k, dr, res[:, j - 1], 1),
                    test("dd_" + label, k, dd, res[:, j + 1], 1),
                ]
            )


def match(rows, books, tag, scene, tables):
    names = list(books) + ["F"]
    w = np.array([x[:, 0] for x in books.values()]).T
    cost = np.array([x[:, 1] for x in books.values()]).mean(0)
    r, hv = factors(rows)
    dates = np.array([v["date"] for v in rows])
    years = np.array([v[:4] for v in dates])
    masks = {"all": np.ones(len(rows), bool)}
    if tag == "main":
        crisis = (dates >= "2021-02-19") & (dates <= "2023-10-20")
        masks.update(
            early=years < "2021",
            late=years >= "2021",
            crisis=crisis,
            omit_crisis=~crisis,
        )
        for year in np.unique(years):
            masks[year] = years == year
            masks["omit_" + year] = years != year
    for section, mask in masks.items():
        for kind in ["hv", "mean"] if section == "all" else ["hv"]:
            z, scale = project(
                w[mask], hv[mask] if kind == "hv" else np.zeros(mask.sum())
            )
            z = np.column_stack([z, np.full(mask.sum(), 0.8)])
            rates = z * r[mask, None] - cost[mask, None]
            np.testing.assert_allclose(
                (z * r[mask, None] - rates).sum(0), cost[mask].sum(), rtol=0, atol=1e-9
            )
            path = np.vstack([np.ones(len(names)), np.cumprod(1 + rates, axis=0)])
            dd = metrics(path.T)
            terminal = path[-1] * CAP
            price = float(rows[np.where(mask)[0][-1]]["close"])
            for j, name in enumerate(names):
                tables["matched"].append(
                    {
                        "period": tag,
                        "scene": scene,
                        "section": section,
                        "projection": kind,
                        "arm": name,
                        "n": len(z),
                        "scale": scale,
                        "avg": 100 * z[:, j].mean(),
                        "cost_bp": 1e4 * cost[mask].sum(),
                        "nav": terminal[j],
                        "dd": dd[j],
                        "annual": rates[:, j].mean() * 24200,
                        "equiv_vs_F": (terminal[j] - terminal[-1]) / price,
                    }
                )
            if (tag, section, kind, scene) != ("main", "all", "hv", "base"):
                continue
            # Additional currency-cost sensitivity. Fixed identical yuan charges per interval.
            charge = np.array([v[:, 2] for v in books.values()]).mean(0) / 100
            values = np.full((len(z) + 1, len(names)), float(CAP))
            for day, fee in enumerate(charge):
                values[day + 1] = (values[day] - fee) * (1 + z[day] * r[day])
            assert values.min() > 0
            for j, name in enumerate(names):
                tables["nominal"].append(
                    {
                        "arm": name,
                        "avg": 100 * z[:, j].mean(),
                        "fees": charge.sum(),
                        "nav": values[-1, j],
                        "dd": metrics(values[:, j]),
                        "equiv_vs_F": (values[-1, j] - values[-1, -1]) / price,
                    }
                )
            indices = [names.index(v) for v in ("L", "F", "I")]
            bootstrap(rates[:, indices], tables)
            shifts = []
            for k in range(1, len(z)):
                alt = np.roll(z[:, indices], k, axis=0) * r[:, None] - cost[:, None]
                shifts.append(
                    np.r_[
                        alt.mean(0) * 24200,
                        metrics(
                            np.column_stack([np.ones(3), np.cumprod(1 + alt.T, axis=1)])
                        ),
                    ]
                )
            shifts = np.array(shifts)
            for j in (1, 2):
                for stat, obs, sim in [
                    (
                        "return",
                        24200 * (rates[:, indices[0]] - rates[:, indices[j]]).mean(),
                        shifts[:, 0] - shifts[:, j],
                    ),
                    (
                        "dd",
                        dd[indices[j]] - dd[indices[0]],
                        shifts[:, 3 + j] - shifts[:, 3],
                    ),
                ]:
                    tables["shifts"].append(
                        {
                            "stat": stat + "_" + names[indices[j]],
                            "observed": obs,
                            "offsets": len(sim),
                            "tail": np.mean(sim >= obs),
                            "min_n": len(z),
                        }
                    )

"""Exposure matching is ex post only. No function here feeds a signal."""

import math

import numpy as np
from scipy.optimize import minimize

METRICS = (
    "shares",
    "nav",
    "loss",
    "severe",
    "actual_pct",
    "max_short",
    "max_pct",
    "fees",
)
N = 5000


def col(rows, k):
    return np.array([z[k] for z in rows], dtype=float)


def strata(days):
    return (days[:, None] == np.unique(days)[None, :]).astype(float)


def probabilities(counts, x, group):
    """Exact conditional permutation marginal on each resampled opportunity."""
    totals = counts @ group
    mass = (counts * x) @ group
    return np.divide(mass, totals, out=np.zeros_like(mass), where=totals > 0) @ group.T


def balance(days, price, x):
    # B and Q differ by exactly 2500 shares. All four constraints reduce to A @ (p - x)=0.
    mat = np.vstack((np.ones(len(x)), days, price, price * days))
    mat = mat / np.linalg.norm(mat, axis=1)[:, None]
    _, singular, v = np.linalg.svd(mat, full_matrices=False)
    a = v[singular > 1e-10]
    y = np.full_like(x, x.mean())
    p = y + a.T @ (a @ (x - y))
    if p.min() < -1e-10 or p.max() > 1 + 1e-10:
        res = minimize(
            lambda u: 0.5 * np.sum((u - y) ** 2),
            x,
            jac=lambda u: u - y,
            bounds=[(0, 1)] * len(x),
            method="SLSQP",
            constraints={
                "type": "eq",
                "fun": lambda u: a @ (u - x),
                "jac": lambda u: a,
            },
            options={"ftol": 1e-12, "maxiter": 500},
        )
        assert res.success, res.message
        p = res.x
    p = np.clip(p, 0, 1)
    assert np.max(abs(mat @ (p - x))) < 1e-8
    return p


def weighted_tail(values, weights):
    order = values.argsort()
    q = math.ceil(len(values) / 20)
    used = np.minimum(q, np.cumsum(weights[order]))
    return np.diff(np.r_[0, used]) @ values[order] / q


def auc(score, label, counts):
    levels = np.unique(score)
    g = (score[:, None] == levels).astype(float)
    pos = (counts * label) @ g
    neg = (counts * (1 - label)) @ g
    wins = np.sum(pos * (neg.cumsum(axis=1) - neg * 0.5), axis=1)
    pairs = pos.sum(axis=1) * neg.sum(axis=1)
    return np.divide(wins, pairs, out=np.full_like(wins, np.nan), where=pairs > 0)


def samples(rows):
    n = len(rows)
    z = np.eye(n)
    year = np.array([x["origin"][:4] for x in rows])
    y = (year[:, None] == np.unique(year)[None, :]).astype(float)
    rng = np.random.default_rng(80)
    return np.vstack(
        [
            np.ones(n),
            1 - z,
            rng.multinomial(n, [1 / n] * n, N),
            rng.multinomial(y.shape[1], [1 / y.shape[1]] * y.shape[1], N) @ y.T,
        ]
    )


def infer(name, v, n, null):
    obs = v[0]
    data = {"metric": name, "estimate": obs, "null": null}
    for part, x in (
        ("leave", v[1 : n + 1]),
        ("wave", v[n + 1 : n + 1 + N]),
        ("year", v[n + 1 + N :]),
    ):
        valid = x[np.isfinite(x)]
        data[part + "_valid"] = len(valid)
        if not len(valid):
            continue
        lo, hi = (
            (min(valid), max(valid))
            if part == "leave"
            else np.quantile(valid, [0.025, 0.975])
        )
        data[part + "_lo"] = lo
        data[part + "_hi"] = hi
        if part != "leave":
            data[part + "_p"] = (
                (1 + np.count_nonzero(valid - obs >= obs - null - 1e-10)) / (N + 1)
                if len(valid) == N
                else 1.0
            )
    return data


def holm(tests):
    assert len(tests) == 5
    last = 0
    for i, r in enumerate(sorted(tests, key=lambda t: t["wave_p"])):
        last = max(last, min(1.0, r["wave_p"] * (5 - i)))
        r["holm"] = last


def weights(rows, mode="D"):
    x = col(rows, mode)
    return ((x >= 2) | (x == 1.5)).astype(float)


def two(rows, k):
    return col(rows, "B_" + k), col(rows, "Q_" + k)


def measure(rows, p):
    d = col(rows, "days")
    px = col(rows, "basis") / 100
    sold = 2500 * (1 + p)
    z = {
        "n": len(rows),
        "sold": sold.sum(),
        "share_days": sold @ d,
        "amount": sold @ px,
        "amount_days": sold @ (px * d),
        "mixed": int(((p > 1e-7) & (p < 1 - 1e-7)).sum()),
    }
    for k in METRICS:
        b, q = two(rows, k)
        v = p * b + (1 - p) * q
        z[k] = v.sum() if k in ("shares", "nav", "fees") else v.mean()
        if k == "shares":
            z["tail"] = weighted_tail(np.r_[b, q], np.r_[p, 1 - p])
            z["deep"] = v @ col(rows, "deep")
            z["worst"] = np.r_[b, q][np.r_[p, 1 - p] > 1e-7].min()
            z["positive"] = p @ (b > 0) + (1 - p) @ (q > 0)
            z["negative"] = p @ (b < 0) + (1 - p) @ (q < 0)
    return z


def permutation(rows, group, x):
    rng = np.random.default_rng(80)
    mix = np.zeros((N, len(x)))
    for g in group.T:
        idx = np.where(g)[0]
        mix[:, idx] = rng.permuted(np.tile(x[idx], (N, 1)), axis=1)
    assert np.all(mix @ group == x @ group)
    for k in ("shares", "nav"):
        b, q = two(rows, k)
        v = mix @ (b - q) + q.sum()
        real = x @ (b - q) + q.sum()
        yield {
            "metric": k,
            "observed": real,
            "mean": v.mean(),
            "lo": np.quantile(v, 0.025),
            "hi": np.quantile(v, 0.975),
            "p": (1 + int(np.sum(v >= real - 1e-7))) / (N + 1),
        }


def analyze(rows, scene, tables):
    n = len(rows)
    assert n == len({t["wave"] for t in rows}) == 86
    d = col(rows, "days")
    g = strata(d)
    x = weights(rows)
    cnt = samples(rows)
    mass = probabilities(cnt, x, g)
    p = mass[0]
    alt = balance(d, col(rows, "basis"), x)
    for row, actual, q, v in zip(rows, x, p, alt, strict=True):
        row.update(full=int(actual), M=q, N=v)
    tests = []
    for k, sgn in (("deep", 1), ("fast", -1), ("B_severe", -1)):
        label = col(rows, k)
        score = col(rows, "D") * sgn
        tests.append(infer(k, auc(score, label, cnt), n, 0.5))
        for mode in ("D", "price", "fund", "late", "clean"):
            z = auc(col(rows, mode) * sgn, label, cnt[:1])[0]
            tables["auc"].append(
                {
                    "scene": scene,
                    "mode": mode,
                    "label": k,
                    "n": int(label.sum()),
                    "auc": z,
                }
            )
    for k in ("shares", "nav"):
        b, q = two(rows, k)
        result = ((x - mass) * cnt) @ (b - q) / cnt.sum(axis=1)
        tests.append(infer(k, result, n, 0))
    if scene == "base":
        holm(tests)
    tables["tests"].extend(dict(scene=scene, **z) for z in tests)
    tables["permutation"].extend(
        dict(scene=scene, **z) for z in permutation(rows, g, x)
    )
    for arm, v in {"B": np.ones(n), "Q": np.zeros(n), "D": x, "M": p, "N": alt}.items():
        z = measure(rows, v)
        if arm == "D":
            actual = z
        if arm in ("M", "N"):
            for name in (
                ("sold", "share_days")
                if arm == "M"
                else ("sold", "share_days", "amount", "amount_days")
            ):
                assert abs(z[name] - actual[name]) < 0.005
        tables["exposure"].append(dict(scene=scene, arm=arm, **z))
    for mode in ("D", "price", "fund", "late", "clean"):
        choice = weights(rows, mode)
        pm = probabilities(cnt[:1], choice, g)[0]
        for arm, v in (("rule", choice), ("matched", pm)):
            tables["sensitivity"].append(
                dict(scene=scene, mode=mode, arm=arm, **measure(rows, v))
            )
    for name, ls in (
        ("early", [z for z in rows if z["origin"] < "2021"]),
        ("later", [z for z in rows if z["origin"] >= "2021"]),
    ):
        freq = weights(ls)
        days = col(ls, "days")
        wm = probabilities(np.ones((1, len(ls))), freq, strata(days))[0]
        wn = balance(days, col(ls, "basis"), freq)
        for arm, v in (("D", freq), ("M", wm), ("N", wn)):
            tables["periods"].append(
                dict(scene=scene, period=name, arm=arm, **measure(ls, v))
            )
    for i, z in enumerate(rows):
        ix = np.arange(n) != i
        keep = [r for r, t in zip(rows, ix) if t]
        pn = balance(d[ix], col(rows, "basis")[ix], x[ix])
        entry = {"scene": scene, "removed": z["wave"]}
        for k in ("shares", "nav"):
            b, q = two(keep, k)
            entry["M_" + k] = (x[ix] - mass[i + 1, ix]) @ (b - q)
            entry["N_" + k] = (x[ix] - pn) @ (b - q)
        tables["leave"].append(entry)
    groups = {str(k): [v for v in rows if v["D"] == k] for k in (0, 1, 1.5, 2, 3)}
    for year in sorted({z["origin"][:4] for z in rows}):
        groups[year] = [z for z in rows if z["origin"][:4] == year]
    groups.update(
        early=[v for v in rows if v["origin"] < "2021"],
        later=[v for v in rows if v["origin"] >= "2021"],
        rebound=[v for v in rows if v["full"] == 0],
        continuation=[v for v in rows if v["full"] == 1],
        all=rows,
    )
    for name, ls in groups.items():
        if not ls:
            continue
        size = len(ls)
        rec = {"scene": scene, "group": name, "n": size}
        for k in ("deep", "fast", "B_severe"):
            rec[k] = int(col(ls, k).sum())
        for k in ("up5", "up10", "up20", "down5", "down10", "down20"):
            rec[k] = col(ls, k).mean()
        for k in ("shares", "nav"):
            b, q = two(ls, k)
            for tag, v in (
                ("D", col(ls, "full")),
                ("M", col(ls, "M")),
                ("N", col(ls, "N")),
            ):
                rec[tag + "_" + k] = v @ (b - q) + q.sum()
        tables["groups"].append(rec)

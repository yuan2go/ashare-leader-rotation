"""Reconstruct all R86 opportunities, including rejected/pending and never-reset episodes."""

import numpy as np
import pandas as pd
from data85 import END, SPLIT
from data87 import MY, R86, baseline, bounds, levels, next_cross
from report83 import auc
from score83 import draws, table

HORIZONS = (3, 5, 10)


def construct(panels, out):
    lookup = (
        pd.read_csv(R86.parent / "R50/report/coverage.csv", dtype={"code": str})
        .set_index("code")
        .group
    )
    opens = pd.DataFrame(
        {k: v.set_index("dt").open for k, v in panels.items() if k != MY}
    )
    rows = []
    fixed = []
    for code, g in panels.items():
        my = code == MY
        sector = lookup[code] if not my else "养殖"
        others = [k for k in opens if k != code and lookup[k] == sector]
        assert len(others) == (5 if my else 4)
        c, o = g.close.to_numpy(), g.open.to_numpy()
        for sample in ["MY_eval", "MY_all"] if my else ["peers"]:
            lo, hi = (0, len(c)) if sample == "MY_all" else bounds(g)
            seq = baseline(g, lo, hi)
            for j, b in enumerate(seq):
                u = b["u"]
                if b["exit"] is None:
                    continue
                d, a = u + 1, u + 2
                nt = seq[j + 1]["t"] if j + 1 < len(seq) else hi
                line = min(c[u - 5 : u])
                z, drop = levels(c, d)
                status = (
                    "ordinary"
                    if nt <= d
                    else "tail"
                    if a >= hi
                    else "blocked"
                    if g.blocked.iat[a]
                    else "eligible"
                )
                header = {
                    "sample": sample,
                    "code": code,
                    "sector": sector,
                    "day": g.dt.iat[u],
                    "decision": g.dt.iat[d],
                    "i": g.i.iat[d],
                    "year": g.dt.iat[u][:4],
                    "chosen": int(c[d] >= line),
                    "gap": 1 - np.exp(z),
                    "roll": drop,
                    "status": status,
                }
                row = header.copy()
                rows.append(row)
                if status != "eligible":
                    continue
                x = min(nt + 1, u + 21, hi)
                reset = nt < u + 20 and nt + 1 < hi
                terminal = o[x] if x < hi else c[hi - 1]
                row.update(
                    span=x - a,
                    reset=int(reset),
                    log_change=np.log(terminal / o[a]),
                    entry=g.dt.iat[a],
                )
                if reset:
                    assert nt >= a and c[nt] > max(c[nt - 10 : nt])
                    # Split a same-day hit at the entry open, never at the pre-entry close.
                    pivot = c[nt - 1] if nt > a else o[a]
                    row.update(
                        pre=np.log(pivot / o[a]),
                        trigger=np.log(c[nt] / pivot),
                        overnight=np.log(terminal / c[nt]),
                        above_original=int(c[nt] > max(c[d - 9 : d + 1])),
                    )
                for h in HORIZONS:
                    y = a + h
                    rec = {
                        **header,
                        "h": h,
                        "entry": g.dt.iat[a],
                        "mature": int(y < hi),
                    }
                    fixed.append(rec)
                    if y >= hi:
                        continue
                    r = np.log(o[y] / o[a])
                    rec.update(
                        end=g.dt.iat[y],
                        ret=r,
                        hit=int(next_cross(c, a, y) is not None),
                        below=int(min(c[a:y]) < line),
                        sell_blocked=int(not g.can_sell.iat[y]),
                    )
                    for slip in [2, 7]:
                        tax = 10 if g.dt.iat[y] < "2023-08-28" else 5
                        rec["net" + str(slip)] = r + np.log(
                            (1 - slip / 10000)
                            * (1 - (2.5 + tax) / 10000)
                            / ((1 + slip / 10000) * (1 + 2.5 / 10000))
                        )
                    if g.dt.iat[a] in opens.index and g.dt.iat[y] in opens.index:
                        peers = np.log(
                            opens.loc[g.dt.iat[y], others]
                            / opens.loc[g.dt.iat[a], others]
                        )
                        rec["donors"] = peers.count()
                        if peers.notna().all():
                            rec["excess"] = r - peers.mean()
    frame = pd.DataFrame(rows)
    eligible = frame[frame.status == "eligible"].copy()
    old = pd.read_csv(R86 / "report/intervals.csv", dtype={"code": str})
    chk = eligible.merge(old, on=["sample", "code", "day"], validate="1:1")
    assert len(chk) == len(eligible) == len(old)
    for key in ["chosen", "reset", "span", "log_change"]:
        np.testing.assert_allclose(chk[key + "_x"], chk[key + "_y"], atol=1e-9)
    a = eligible[eligible["sample"] == "peers"]
    assert len(frame[frame["sample"] == "peers"]) == 745 and len(a) == 723
    assert a.chosen.sum() == 172 and (a[a.chosen == 1].log_change > 0).sum() == 131
    table(out / "universe.csv", frame)
    fixed = pd.DataFrame(fixed)
    table(out / "fixed.csv", fixed)
    return eligible, fixed


def describe(a, f, out):
    stats = []
    decomp = []
    for sample, d in a.groupby("sample"):
        for (chosen, reset), b in d.groupby(["chosen", "reset"]):
            stats.append(
                {
                    "sample": sample,
                    "chosen": chosen,
                    "reset": reset,
                    "n": len(b),
                    "positive": b.log_change.gt(0).sum(),
                    "mean": b.log_change.mean(),
                    "median": b.log_change.median(),
                    "span": b.span.mean(),
                    "total": b.log_change.sum(),
                    **{
                        k: b[k].mean()
                        for k in ("pre", "trigger", "overnight", "above_original")
                    },
                }
            )
        values = []
        for k in (0, 1):
            q = d[d.chosen == k]
            p = q.reset.mean()
            w = q.log_change.gt(0).groupby(q.reset).mean().reindex([0, 1])
            values.append((p, w))
        (p0, w0), (p1, w1) = values
        mix = (p1 - p0) * ((w0[1] - w0[0]) + (w1[1] - w1[0])) / 2
        within = np.dot([1 - (p1 + p0) / 2, (p1 + p0) / 2], w1 - w0)
        decomp.append(
            {"sample": sample, "mix": mix, "within": within, "gap": mix + within}
        )
    table(out / "reset.csv", stats)
    table(out / "decomposition.csv", decomp)
    summary = []
    for (s, h), b in f.groupby(["sample", "h"]):
        for field in ["all", "year", "sector"]:
            for val, d in [("all", b)] if field == "all" else b.groupby(field):
                for k, v in d.groupby("chosen"):
                    z = v[v.mature == 1]
                    summary.append(
                        {
                            "sample": s,
                            "h": h,
                            "field": field,
                            "value": val,
                            "chosen": k,
                            "n": len(z),
                            "missing": len(v) - len(z),
                            "ret": z.ret.mean(),
                            "positive": z.ret.gt(0).sum(),
                            "median": z.ret.median(),
                            "hit": z.hit.mean(),
                            "below": z.below.mean(),
                            "excess": z.excess.mean(),
                            "donors_ok": z.excess.count(),
                            "cost2": z.net2.mean(),
                            "cost7": z.net7.mean(),
                            "blocked": z.sell_blocked.sum(),
                            "drop10": z.ret.sort_values().iloc[:-10].mean()
                            if len(z) > 10
                            else np.nan,
                        }
                    )
    table(out / "summary.csv", summary)


def paired(g, metric, condition):
    # Randomly draw the same number of events per observed stratum, including the actual ones.
    rng = np.random.default_rng(8701)
    random = np.zeros(10000)
    groups = ["code", "year"]
    if condition != "base":
        groups.append(condition)
    support = n = 0
    total = expected = 0.0
    scores = np.zeros((END - SPLIT, 2))
    for _, z in g.dropna(subset=[metric]).groupby(groups):
        n1 = int(z.chosen.sum())
        if not n1:
            continue
        if condition != "base" and n1 == len(z):
            continue
        if n1 < len(z):
            support += n1
        n += n1
        v = z[metric].to_numpy()
        flag = z.chosen.to_numpy()
        ix = np.argpartition(rng.random((len(random), len(z))), n1 - 1, axis=1)[:, :n1]
        random += v[ix].sum(1)
        total += v @ flag
        expected += v.mean() * n1
        # Exact centered numerator for the realized selected-minus-stratum-mean contrast.
        if z["sample"].iloc[0] == "peers":
            np.add.at(
                scores,
                z.i.to_numpy() - SPLIT,
                np.c_[(flag - flag.mean()) * (v - v.mean()), flag],
            )
    if not n:
        return {"n": 0}
    effect = (total - expected) / n
    result = {
        "n": n,
        "overlap": support,
        "observed": total / n,
        "expected": expected / n,
        "difference": effect,
        "p": (1 + (random >= total - 1e-12).sum()) / 10001,
        "low": np.quantile(random / n, 0.025),
        "high": np.quantile(random / n, 0.975),
    }
    if g["sample"].iloc[0] == "peers":
        assert np.isclose(scores[:, 0].sum(), total - expected)
        for b in (20, 60, 120):
            x, y = draws(scores, b, len(scores), 5301).T
            ok = y > 0
            low, high = 2 * effect - np.quantile(x[ok] / y[ok], [0.975, 0.025])
            result["lo" + str(b)] = low
            result["hi" + str(b)] = high
    return result


def contrasts(a, f, out):
    results = []
    ranks = []
    for sample, g in a.groupby("sample"):
        for cond in ["base", "span"]:
            results.append(
                dict(
                    sample=sample,
                    h=0,
                    metric="log_change",
                    control=cond,
                    **paired(g, "log_change", cond),
                )
            )
    for (sample, h), g in f[f.mature == 1].groupby(["sample", "h"]):
        g = g.copy()
        g["bin"] = np.searchsorted([0.02, 0.05], g.gap)
        g["win"] = g.ret.gt(0).astype(float)
        for y in ("win", "hit"):
            for score in ["gap", "chosen", "roll"]:
                ranks.append(
                    {
                        "sample": sample,
                        "h": h,
                        "outcome": y,
                        "score": score,
                        "n": len(g),
                        "auc": auc(
                            g[y].to_numpy(),
                            g[score].to_numpy() * (-1 if score == "gap" else 1),
                        ),
                    }
                )
        for metric in ["ret", "win", "hit", "excess", "net2"]:
            for cond in ["base", "bin"]:
                results.append(
                    dict(
                        sample=sample,
                        h=h,
                        metric=metric,
                        control=cond,
                        **paired(g, metric, cond),
                    )
                )
    table(out / "contrasts.csv", results)
    table(out / "ranks.csv", ranks)

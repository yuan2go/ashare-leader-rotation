"""R101. Joint family for incremental forecasts and binary exit policies."""

import sys
from pathlib import Path

import data101 as c
import numpy as np
import pandas as pd
from core99 import alarms, delete, equal_hit, independent, resample, roll, weights
from data101 import d
from fit101 import MODES, STUDIES
from scipy.stats import norm


def forecasts(root, lo, hi, dev):
    scores = pd.read_parquet(root / "forecast.parquet")
    scores = scores[scores.pool.isin(d.POOLS)]
    metrics = []
    tags = []
    pairs = []
    for (pool, study, task), q in scores.groupby(["pool", "study", "task"]):
        ref, new, *_ = STUDIES[study]
        q = q.sort_values(["i", "code"]).reset_index(drop=True)
        for mode in MODES:
            names = [mode + ref, mode + new]
            valid = (
                q[["p" + name for name in names]].notna().all(axis=1) & q.target.notna()
            )
            g = q[valid].reset_index(drop=True)
            assert not g.duplicated(["code", "i"]).any()
            y = g.target.to_numpy()
            alarm = [alarms(q, name)[valid.to_numpy()] for name in names]
            pos = y.sum()
            keys = {"pool": pool, "study": study, "task": task, "mode": mode}
            err = [(g["p" + name].to_numpy() - y) ** 2 for name in names]
            if not dev:
                budget = min(int(t[y == 0].sum()) for t in alarm)
                for k, name in enumerate(names):
                    trigger = alarm[k]
                    top = (
                        g.groupby("year")["p" + name].rank(pct=True, method="first")
                        > 0.9
                    )
                    metrics.append(
                        dict(
                            **keys,
                            model=name,
                            all_n=len(q),
                            mature=q.target.notna().sum(),
                            scored=len(g),
                            positives=int(pos),
                            support=g.full.sum(),
                            base_rate=y.mean() if len(g) else np.nan,
                            brier=err[k].mean() if len(g) else np.nan,
                            alerts=trigger.sum(),
                            false_n=trigger[y == 0].sum(),
                            hits=trigger[y == 1].sum(),
                            recall=trigger[y == 1].sum() / pos if pos else np.nan,
                            false_budget=budget,
                            equal_hits=equal_hit(y, trigger, budget),
                            decile_rate=y[top].mean() if top.any() else np.nan,
                            phase_p=roll(g, trigger, lo, hi - lo) if len(g) else np.nan,
                        )
                    )
                independent_n = independent(g)
            for measure, nu, de in [
                ("Brier", err[0] - err[1], err[0]),
                ("Recall", (alarm[1].astype(int) - alarm[0]) * y, y),
            ]:
                daily = np.zeros((hi - lo, 2))
                np.add.at(daily, g.i.to_numpy() - lo, np.c_[nu, de])
                tag = dict(**keys, metric=measure, arm=new, baseline=ref)
                if not dev:
                    j = (daily[:, 0]).argmax()
                    den = de.sum() - daily[j, 1]
                    tag.update(
                        rows=len(g),
                        days=g.i.nunique(),
                        positive=int(pos),
                        negative=len(g) - int(pos),
                        independent=independent_n,
                        sectors=g.sector.nunique(),
                        years=g.year.nunique(),
                        all_supported=int(
                            g.full.all() and len(g) == q.target.notna().sum()
                        ),
                        drop_day=100 * (nu.sum() - daily[j, 0]) / den
                        if den > 0
                        else np.nan,
                        drop_year=delete(nu, de, g.year),
                        drop_sector=delete(nu, de, g.sector),
                    )
                tags.append(tag)
                pairs.append(daily)
    assert len(tags) == 128
    return tags, pairs, metrics


def amounts(root, lo, hi, dev):
    scores = pd.read_parquet(root / "forecast.parquet")
    scores = scores[scores.pool.isin(d.POOLS)]
    tags = []
    pairs = []
    metrics = []
    for (pool, study, task), q in scores.groupby(["pool", "study", "task"]):
        g = (
            q.dropna(subset=["delta", "ev", "direct", "fixed"])
            .sort_values(["i", "code"])
            .reset_index(drop=True)
        )
        pos = int(g.target.sum())
        keys = {"pool": pool, "study": study, "task": task, "mode": "Payoff"}
        valid = g.target == 1
        for name, mask, y, a, b in [
            ("Gain", valid, g.delta, g.pos, g.gain),
            ("Loss", ~valid, -g.delta, -g.nonpos, g.loss),
            ("EV", g.target.notna(), g.delta, g.fixed, g.ev),
            ("Direct", g.target.notna(), g.delta, g.fixed, g.direct),
        ]:
            sub = g[mask]
            y, base, model = [x[mask].to_numpy() for x in [y, a, b]]
            de = (base - y) ** 2
            nu = de - (model - y) ** 2
            daily = np.zeros((hi - lo, 2))
            np.add.at(daily, sub.i.to_numpy() - lo, np.c_[nu, de])
            tag = dict(
                **keys,
                metric="MSE",
                arm=name,
                baseline="ClassMean" if name in ["Gain", "Loss"] else "FixedEV",
            )
            if not dev:
                j = daily[:, 0].argmax()
                den = de.sum() - daily[j, 1]
                tag.update(
                    rows=len(sub),
                    days=sub.i.nunique(),
                    positive=pos,
                    negative=len(g) - pos,
                    independent=independent(g),
                    sectors=sub.sector.nunique(),
                    years=sub.year.nunique(),
                    all_supported=int(
                        g.full.all() and len(g) == q.target.notna().sum()
                    ),
                    drop_day=100 * (nu.sum() - daily[j, 0]) / den
                    if den > 0
                    else np.nan,
                    drop_year=delete(nu, de, sub.year),
                    drop_sector=delete(nu, de, sub.sector),
                )

                def mean(arr):
                    return np.mean(arr) if len(arr) else np.nan

                metrics.append(
                    dict(
                        **keys,
                        name=name,
                        scored=len(g),
                        n=len(y),
                        actual=mean(y),
                        control=mean(base),
                        predicted=mean(model),
                        mae=mean(abs(model - y)),
                        control_mae=mean(abs(base - y)),
                        mse=mean((model - y) ** 2),
                        control_mse=mean(de),
                        improvement=nu.sum() / de.sum() if de.sum() > 0 else np.nan,
                    )
                )
            tags.append(tag)
            pairs.append(daily)
    assert len(tags) == 128
    return tags, pairs, metrics


def levels(book, arm, keep=None):
    v, refs, w = d.levels(book, arm, keep=keep)
    for k in ["K7", "Early", "Path"]:
        if k != arm:
            vals = book[k + "_normal"][:, 0]
            refs[k] = (vals if keep is None else vals[keep]).mean(axis=0)
    return v, refs, w


def economy(root, dev):
    people = pd.read_parquet(root / "members.parquet")
    if not dev:
        orders = pd.read_parquet(root / "trades.parquet").query('scene=="normal"')
    labels = []
    values = []
    for pool in d.POOLS:
        book = dict(np.load(root / (pool + ".npz")))
        sectors = people.loc[people.pool == pool, "sector"].to_numpy()
        years = np.array([x[:4] for x in book["dates"]])
        for arm in c.NEW:
            nav, refs, _wt = levels(book, arm)
            without = []
            if not dev:
                sample = orders[(orders.pool == pool) & (orders.arm == arm)].dropna(
                    subset=["exit"]
                )
                if pool != "MY":
                    for sec in np.unique(sectors):
                        v, r, _ = levels(book, arm, keep=sectors != sec)
                        without.append(
                            {k: 100 * np.log(v[-1] / a[-1]) for k, a in r.items()}
                        )
            for k, a in refs.items():
                x = np.diff(np.log(nav / a), prepend=0.0)
                tag = {
                    "pool": pool,
                    "study": "Trading",
                    "task": "Net",
                    "mode": "normal",
                    "metric": "Log",
                    "arm": arm,
                    "baseline": k,
                }
                if not dev:
                    tag.update(
                        rows=len(sample),
                        days=sample.signal.nunique(),
                        positive=(sample.pnl > 0).sum(),
                        negative=(sample.pnl < 0).sum(),
                        independent=(sample.pnl > 0).sum(),
                        years=len(set(years)),
                        sectors=len(set(sectors)),
                        all_supported=0,
                        drop_day=100 * (x.sum() - x.max()),
                        drop_year=min(100 * x[years != y].sum() for y in set(years)),
                        drop_sector=min((r[k] for r in without), default=np.nan),
                    )
                values.append(np.c_[x, np.repeat(1 / len(x), len(x))])
                labels.append(tag)
    assert len(labels) == 168
    return labels, values


def holm(p):
    ix = np.argsort(p)
    adj = np.ones(len(p))
    adj[ix] = np.minimum(
        1, np.maximum.accumulate(np.array(p)[ix] * (c.FAMILY - np.arange(len(ix))))
    )
    return adj


def sample(tags, arr, width, dev):
    n = len(arr)
    size = d.L.END - d.L.SPLIT
    w = weights(n, size, width, 5303 if dev else 5301)
    rows = []
    for start in range(0, len(tags), 32):
        part = arr[:, start : start + 32, :]
        top, base = part.transpose(2, 0, 1)
        est = np.divide(
            top.sum(0), base.sum(0), out=np.zeros(top.shape[1]), where=base.sum(0) > 0
        )
        if dev:
            # Growth is a sum over the target horizon; ratios use the R96 influence curve.
            influence = (top - est * base) / np.where(base.mean(0) > 0, base.mean(0), 1)
            for j, tag in enumerate(tags[start : start + 32]):
                if tag["metric"] == "Log":
                    influence[:, j] *= size / n
            sims = resample(w, influence)
        else:
            a, b = resample(w, top), resample(w, base)
        for j, tag in enumerate(tags[start : start + 32]):
            theta = est[j]
            if dev:
                noise = sims[j] / size
                sd = noise.std(ddof=1)
                alpha = 0.05 / c.CUM
                p = q = 0.0
                if sd > 1e-12 and base[:, j].sum() > 0:
                    p = norm.sf(norm.isf(alpha) - 0.02 / sd)
                    q = np.mean(
                        noise + 0.02 > np.quantile(noise, 1 - alpha, method="higher")
                    )
                rows.append(
                    dict(
                        **tag,
                        sd=sd,
                        normal=p,
                        simulation=q,
                        power=min(p, q),
                        pass_power=int(min(p, q) >= 0.8),
                    )
                )
            else:
                live = b[j] > 0
                bad = int((~live).sum())
                noise = a[j][live] / b[j][live] - theta
                pval = (1 + bad + np.count_nonzero(noise >= theta - 0.01)) / (
                    c.DRAWS + 1
                )
                z = (
                    np.quantile(noise, [0.025, 0.975])
                    if len(noise)
                    else [np.nan, np.nan]
                )
                rows.append(
                    dict(
                        **tag,
                        width=width,
                        empty=bad,
                        effect=100 * theta if base[:, j].sum() else np.nan,
                        lower=100 * (theta - z[1]),
                        upper=100 * (theta - z[0]),
                        diagnostic_p=pval,
                        formal_p=1.0,
                        formal_holm=1.0,
                        status="INCONCLUSIVE",
                    )
                )
    frame = pd.DataFrame(rows)
    if not dev:
        frame["diagnostic_holm"] = holm(frame.diagnostic_p.to_numpy())
    return frame


def run(o, dev):
    if not dev:
        c.verify(o)
    root = d.split(o, dev)
    lo, hi = d.window("ORIG", None, dev)
    tags, pairs, scores = forecasts(root, lo, hi, dev)
    names, cash = economy(root, dev)
    at, ap, amplitude = amounts(root, lo, hi, dev)
    tags += at
    pairs += ap
    tags += names
    arr = np.stack(pairs + cash, axis=1)
    assert len(tags) == 424 and len(arr) >= 600
    if dev:
        assert not (o / "report/lock.json").exists()
        power = sample(tags, arr, 60, True)
        d.export(o, "power", power)
        d.save(o / "report/lock.json", c.manifest(o))
        print("dev locked", power.pass_power.sum(), "of", len(power), flush=True)
    else:
        d.export(o, "scores", scores)
        d.export(o, "amplitude", amplitude)
        power = pd.read_csv(o / "report/power.csv")
        out = []
        for b in [60, 20, 120]:
            f = sample(tags, arr, b, False)
            assert (f[power.columns[:7]] == power.iloc[:, :7]).all().all()
            f["power"] = power.power
            out.append(f)
            print(b, "min diagnostic Holm", f.diagnostic_holm.min(), flush=True)
        d.export(o, "inference", pd.concat(out))


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ("dev", "eval")
    run(Path(sys.argv[2]), sys.argv[1] == "dev")

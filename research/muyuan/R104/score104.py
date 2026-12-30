"""R104. Synchronous market-day blocks on paired single-name effects, never on pooled wealth."""

import sys
from pathlib import Path

import data104 as c
import numpy as np
import pandas as pd
from core99 import alarms, delete, equal_hit, independent, resample, roll, weights
from data104 import d
from fit104 import MODES, STUDIES
from scipy.stats import norm


def forecasts(root, lo, hi, dev):
    scores = pd.read_parquet(root / "forecast.parquet")
    scores = scores[scores.pool.isin(d.POOLS)]
    metrics = []
    tags = []
    pairs = []
    for (pool, study, task, h), q in scores.groupby(
        ["pool", "study", "task", "horizon"]
    ):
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
            keys = {"pool": pool, "study": study + h, "task": task, "mode": mode}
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
                independent_n = independent(g) if len(g) else 0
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
                        drop_year=delete(nu, de, g.year) if len(g) else np.nan,
                        drop_sector=delete(nu, de, g.sector) if len(g) else np.nan,
                    )
                tags.append(tag)
                pairs.append(daily)
    assert len(tags) == 320
    return tags, pairs, metrics


def match(h, stock, target):
    lo = np.zeros(len(h))
    hi = lo + 1
    for _ in range(48):
        m = ((lo + hi) / 2)[:, None]
        v = (m * stock / (1 + m * (h - 1))).mean(1)
        lo = np.where(v < target, m[:, 0], lo)
        hi = np.where(v >= target, m[:, 0], hi)
    scale = (lo + hi) * 0.5
    return 1 + scale[:, None] * (h - 1), scale


def econ(root, dev):
    people = pd.read_parquet(root / "members.parquet")
    orders = pd.read_parquet(root / "trades.parquet").query('scene=="normal"')
    seg = pd.read_parquet(root / "segments.parquet")
    labels = []
    values = []
    equal = []
    for pool in d.POOLS:
        with np.load(root / (pool + ".npz")) as f:
            dates = f["dates"]
            n = len(dates)
            if pool.startswith("EXT"):
                for arm in c.NEW:
                    for k in [*c.ANCHORS, "Equal", "Major"]:
                        iscap = k == "Major"
                        tag = {
                            "pool": pool,
                            "study": "Trading",
                            "task": "Major" if iscap else "Net",
                            "mode": "normal",
                            "metric": "Capture" if iscap else "Log",
                            "arm": arm,
                            "baseline": "K7" if iscap else k,
                        }
                        labels.append(tag)
                        values.append(np.zeros((n, 2)))
                continue
            names = people[people.pool == pool]
            ids = dict(zip(names.code, range(len(names))))
            sectors = names.sector.to_numpy()
            years = np.array([s[:4] for s in dates])
            curves = {k: f[k + "_normal"] for k in c.ARMS}
            ref = {k: curves[k][:, 0] for k in c.ANCHORS}
            h = ref["Hold"]
            stock = h * curves["Hold"][:, 1]
            major = seg[
                (seg.pool == pool) & (seg.width >= np.log1p(0.2) - 1e-12)
            ].copy()
            ix = major.code.map(ids).to_numpy(int)
            l = major.start.to_numpy(int)
            b = major.end.to_numpy(int)
            t = major.known.to_numpy(int)
            weights_w = (
                major.width.to_numpy()
                / major.groupby("code").width.transform("sum").to_numpy()
            )
            for arm in c.NEW:
                subset = orders[(orders.pool == pool) & (orders.arm == arm)].dropna(
                    subset=["exit"]
                )
                nav = curves[arm][:, 0]
                exposure = curves[arm][:, 1].mean(1)
                mix, scale = match(h, stock, exposure)
                real = (scale[:, None] * stock / mix).mean(1)
                for j, code in enumerate(names.code):
                    equal.append(
                        {
                            "pool": pool,
                            "arm": arm,
                            "code": code,
                            "scale": scale[j],
                            "real": real[j],
                            "target": exposure[j],
                        }
                    )
                for k, z in {**ref, "Equal": mix}.items():
                    lr = np.log(nav / z)
                    unit = np.diff(lr, axis=1, prepend=0.0)
                    x = unit.mean(0)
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
                            rows=len(subset),
                            days=subset.signal.nunique(),
                            positive=sum(subset.pnl > 0),
                            negative=sum(subset.pnl < 0),
                            independent=sum(subset.pnl > 0),
                            years=len(set(years)),
                            sectors=len(set(sectors)),
                            all_supported=0,
                            drop_day=100 * (x.sum() - x.max()),
                            drop_year=min(
                                100 * x[years != y].sum() for y in set(years)
                            ),
                            drop_sector=delete(
                                lr[:, -1], np.ones(len(sectors)), sectors
                            ),
                        )
                    values.append(np.c_[x, np.full(n, 1 / n)])
                    labels.append(tag)
                # Each stock has total mass one; assign realized legs to confirmation dates.
                relative = np.log(nav / ref["K7"])
                diff = relative[ix, b] - relative[ix, l]
                contrib = diff / major.groupby("code").width.transform("sum").to_numpy()
                mat = np.zeros((n, 2))
                np.add.at(mat, t, np.c_[contrib, weights_w])
                tag = {
                    "pool": pool,
                    "study": "Trading",
                    "task": "Major",
                    "mode": "normal",
                    "metric": "Capture",
                    "arm": arm,
                    "baseline": "K7",
                }
                if not dev:
                    best = mat[:, 0].argmax()
                    den = mat[:, 1].sum() - mat[best, 1]
                    tag.update(
                        rows=len(t),
                        days=len(set(t)),
                        positive=sum(diff > 0),
                        negative=sum(diff < 0),
                        independent=sum(diff > 0),
                        years=len(set(years[t])),
                        sectors=major.sector.nunique(),
                        all_supported=0,
                        drop_day=100 * (mat[:, 0].sum() - mat[best, 0]) / den
                        if den > 1e-12
                        else np.nan,
                        drop_year=delete(contrib, weights_w, years[t]),
                        drop_sector=delete(contrib, weights_w, major.sector),
                    )
                values.append(mat)
                labels.append(tag)
    pd.DataFrame(equal).to_parquet(root / "equal.parquet", index=False)
    assert len(values) == 320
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
                        status="NO_MINUTE"
                        if tag["pool"].startswith("EXT")
                        else "INCONCLUSIVE",
                    )
                )
    frame = pd.DataFrame(rows)
    if dev:
        frame.loc[
            frame.pool.str.startswith("EXT"), ["sd", "normal", "simulation", "power"]
        ] = np.nan
    if not dev:
        frame["diagnostic_holm"] = holm(frame.diagnostic_p.to_numpy())
    return frame


def run(o, dev):
    if not dev:
        c.verify(o)
    root = d.split(o, dev)
    lo, hi = d.window("ORIG", None, dev)
    tags, pairs, scores = forecasts(root, lo, hi, dev)
    names, cash = econ(root, dev)
    tags += names
    arr = np.stack(pairs + cash, axis=1)
    assert len(tags) == 640 and len(arr) >= 600
    if dev:
        assert not (o / "report/lock.json").exists()
        power = sample(tags, arr, 60, True)
        d.export(o, "power", power)
        d.save(o / "report/lock.json", c.manifest(o))
        print("dev locked", power.pass_power.sum(), "of", len(power), flush=True)
    else:
        d.export(o, "scores", scores)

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

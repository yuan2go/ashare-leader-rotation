"""Link opportunity outcomes to the frozen R99 wave and continuous trade ledger."""

import data100 as c
import numpy as np
import pandas as pd
from data100 import d


def ratio(a, b):
    return a / b if b > 0 else np.nan


def concentration(g):
    x = g.delta.dropna().sort_values(ascending=False)
    n = int(np.ceil(len(x) * 0.05))
    return {
        "trim_n": n,
        "best5_share": ratio(x.iloc[:n].sum(), x.clip(lower=0).sum())
        if len(x)
        else np.nan,
        "remaining": x.iloc[n:].mean(),
        "win_mean": x[x > 0].mean(),
        "loss_mean": x[x <= 0].mean(),
    }


def stats(q):
    g = q[q.delta.notna()]
    win = g.delta > 0
    profit = g.early > 0
    fail = profit & (g.late < 0)
    return {
        "n": len(q),
        "paired": len(g),
        "pending": len(q) - len(g),
        "wait_better": win.sum(),
        "ties": sum(g.delta == 0),
        "wait_rate": win.mean(),
        "mean": g.delta.mean(),
        "median": g.delta.median(),
        "upper": g.delta.quantile(0.9),
        "positive": g.delta.clip(lower=0).sum(),
        "negative": g.delta.clip(upper=0).sum(),
        "new_high": g.new_high.sum(),
        "lockable": profit.sum(),
        "to_loss": fail.sum(),
        "immediate": g.early.mean(),
        "deferred": g.late.mean(),
        "delayed": sum(g.sale5 == g.sale7),
        "mature": q.space.count(),
        "mean_space": q.space.mean(),
        "hit5": sum(q.space >= 0.05 - 1e-12),
        "hit10": sum(q.space >= 0.1 - 1e-12),
        "hit15": sum(q.space >= 0.15 - 1e-12),
    }


def analyze(root):
    events = pd.read_parquet(root / "events.parquet").query('pool!="HIST"')
    prior = (
        root.parents[2] / "R99/v1" / ("library" if root.name == "eval" else "planning")
    )
    keys = ["pool", "code", "entry"]
    tx = pd.read_parquet(prior / "matched.parquet").query('arm=="K7"')
    seg = pd.read_parquet(prior / "opportunities.parquet").query('kind=="auto"')
    key = ["pool", "code", "serial"]
    tx = tx.merge(
        seg[key + ["band", "low", "high"]], how="left", on=key, validate="m:1"
    )
    assert tx.band.isna().equals(tx.serial == 0)
    tx["band"] = tx.band.fillna("outside")
    k = events.query('clock=="K"')
    f = k[k.scheduled & k.filled].merge(
        tx[keys + ["serial", "band", "low", "high"]], on=keys, validate="1:1"
    )
    assert len(f) == len(tx)
    u = events.query('clock=="U"')
    f = f.merge(
        u[keys + ["space", "ready"]].rename(
            columns={"space": "remaining", "ready": "readyU"}
        ),
        on=keys,
        how="left",
        validate="1:1",
    )
    assert (f.order == "X_first").sum() == len(u)
    accounts = pd.read_parquet(root / "trades.parquet").query('scene=="normal"')
    choices = pd.read_parquet(root / "choices.parquet")
    identity = ["pool", "code", "watch"]
    matched = []
    for arm in ["K7", *c.NEW]:
        z = f[~f.pool.str.startswith("JUL")].copy() if arm == "Peer" else f.copy()
        was = z.order == "X_first"
        if arm in ("Early", "K7"):
            z["wait"] = ~was if arm == "Early" else True
            z["estimated"] = z["p"] = np.nan
        else:
            cols = identity + [
                "wait",
                "estimated",
                "p",
                "pos",
                "nonpos",
                "full",
                "stamp",
            ]
            z = z.merge(
                choices[choices.arm == arm][cols].rename(columns={"stamp": "decision"}),
                on=identity,
                how="left",
                validate="1:1",
            )
            was = z.order == "X_first"
            assert z.wait.notna().equals(was)
            assert (z.loc[was, "x_date"] == z.loc[was, "decision"]).all()
            z["wait"] = z.wait.ne(False)
        z["arm"] = arm
        z["selected"] = z.late.where(z.wait, z.early)
        z["chosen_exit"] = z.sale7.where(z.wait, z.sale5)
        act = accounts[accounts.arm == arm].copy()
        act["prior"] = 1 + act.groupby(["pool", "code"]).pnl.cumsum() - act.pnl
        act["actual_return"] = act.pnl / act.prior
        z = z.merge(
            act[keys + ["exit", "held", "pnl", "peak", "actual_return"]],
            on=keys,
            validate="1:1",
        )
        assert len(z) == len(act) and z.chosen_exit.fillna("").equals(z.exit.fillna(""))
        test = z[(z.code != d.L.MY) & z.exit.notna()]
        np.testing.assert_allclose(test.selected, test.actual_return, rtol=0, atol=2e-9)
        matched.append(z)
    return pd.concat(matched, ignore_index=True), k, u, accounts


def summarize(o):
    root = o / "eval"
    t, k, u, _accounts = analyze(root)
    t.to_parquet(root / "paired.parquet", index=False)
    by = []
    routes = []
    stages = []
    cohorts = []
    gates = []
    impact = []
    calibration = []
    conversion = []
    # Descriptive decomposition. Do not refit exits or select on these strata.
    for pool, z in u.dropna(subset=["space", "delta"]).groupby("pool"):
        conversion.append(
            dict(
                pool=pool,
                common=len(z),
                new_peak=sum(z.new_high == 1),
                new_peak_no_gain=sum((z.new_high == 1) & (z.delta <= 0)),
                **{f"hit{j}": sum(z.space >= j / 100 - 1e-12) for j in (5, 10, 15)},
                **{
                    f"no_gain{j}": sum((z.space >= j / 100 - 1e-12) & (z.delta <= 0))
                    for j in (5, 10, 15)
                },
            )
        )
    for (pool, arm, wait), q in t.dropna(subset=["delta", "p"]).groupby(
        ["pool", "arm", "wait"]
    ):
        x = q.delta
        calibration.append(
            {
                "pool": pool,
                "arm": arm,
                "wait": wait,
                "n": len(x),
                "chance": q.p.mean(),
                "frequency": (x > 0).mean(),
                "pos_mean": q.pos.mean(),
                "pos_actual": x[x > 0].mean(),
                "other_mean": q.nonpos.mean(),
                "other_actual": x[x <= 0].mean(),
                "forecast": q.estimated.mean(),
                "observed": x.mean(),
            }
        )
    d.export(o, "conversion", conversion)
    d.export(o, "calibration", calibration)
    sizes = pd.read_parquet(root / "members.parquet").groupby("pool").size()
    for pool, q in t[t.arm == "K7"].groupby("pool"):
        a = k[k.pool == pool]
        b = u[u.pool == pool]
        routes.append(
            dict(
                pool=pool,
                signals=len(a),
                blocked_or_end=sum(~a.filled),
                filled=sum(a.filled),
                skipped=sum(a.filled & ~a.scheduled),
                bought=len(q),
                **{
                    v: sum(q.order == v)
                    for v in ["D_first", "same", "X_first", "unbroken"]
                },
                closed=q.late.count(),
            )
        )
        for clock, p in [("K", a), ("U", b)]:
            g = p[p.space.notna()]
            stages.append(
                dict(
                    pool=pool,
                    clock=clock,
                    n=len(p),
                    mature=len(g),
                    avg=g.space.mean(),
                    median=g.space.median(),
                    q90=g.space.quantile(0.9),
                    **{
                        "hit" + str(j): sum(g.space >= j / 100 - 1e-12)
                        for j in [5, 10, 15]
                    },
                )
            )
        for band, z in [("all", q), *q.groupby("band")]:
            g = z[z.order == "X_first"].copy()
            g["space"] = g.remaining
            by.append(dict(pool=pool, band=band, **stats(g), **concentration(g)))
    for (pool, arm), q in t.groupby(["pool", "arm"]):
        for band, z in [("all", q), *q.groupby("band")]:
            both = z[z.late.notna() & z.selected.notna()]
            live = both[both.order == "X_first"]
            reduce = live.shared_peak - live.selected
            ref = live.shared_peak - live.late
            cohorts.append(
                {
                    "pool": pool,
                    "arm": arm,
                    "band": band,
                    "buys": len(z),
                    "closed": z.exit.count(),
                    "paired": len(both),
                    "decisions": len(live),
                    "wins": sum(both.selected > 0),
                    "late_sum": both.late.sum(),
                    "policy_sum": both.selected.sum(),
                    "gain": (both.selected - both.late).sum(),
                    "retention": ratio(both.selected.sum(), both.late.sum()),
                    "giveback": reduce.mean(),
                    "original_giveback": ref.mean(),
                    "saved": (ref - reduce).mean(),
                    "flipped": sum((live.early > 0) & (live.selected < 0)),
                    "contribution": z.pnl.sum() / sizes[pool],
                    "open_gain": z.loc[z.exit.isna(), "pnl"].sum() / sizes[pool],
                }
            )
        sub = q[q.order == "X_first"]
        for period, z in [("all", sub), *sub.groupby(sub.x_date.str[:4])]:
            r = z.dropna(subset=["delta"])
            scored = r[r.estimated.notna()]
            ok = r.wait == (r.delta > 0)
            impact.append(
                {
                    "pool": pool,
                    "arm": arm,
                    "period": period,
                    "opportunities": len(z),
                    "done": len(r),
                    "scored": len(scored),
                    "waits": r.wait.sum(),
                    "better": sum(r.delta > 0),
                    "correct": ok.sum(),
                    "accuracy": ok.mean(),
                    "missed": sum(~r.wait & (r.delta > 0)),
                    "bad_wait": sum(r.wait & (r.delta < 0)),
                    "cost_missed": r.loc[~r.wait, "delta"].clip(lower=0).sum(),
                    "cost_wait": -r.loc[r.wait, "delta"].clip(upper=0).sum(),
                    "locked": -r.loc[~r.wait, "delta"].clip(upper=0).sum(),
                    "upside": r.loc[r.wait, "delta"].clip(lower=0).sum(),
                    "gain_over7": (r.selected - r.late).mean(),
                    "gain_over_early": (r.selected - r.early).mean(),
                    "expected": scored.estimated.mean(),
                    "observed": scored.delta.mean(),
                    "mae": (scored.estimated - scored.delta).abs().mean(),
                    "wait_impact": r.loc[r.wait, "delta"].mean(),
                    "sell_impact": r.loc[~r.wait, "delta"].mean(),
                }
            )
    frame = pd.DataFrame(cohorts)
    for (pool, arm), q in frame.groupby(["pool", "arm"]):
        if arm == "K7":
            continue
        z = q.set_index("band")
        med = z.loc["15_20"] if "15_20" in z.index else None
        big = z.loc["20plus"] if "20plus" in z.index else None
        gain = med.gain if med is not None and med.paired else np.nan
        saved = med.saved if med is not None else np.nan
        ratio_big = big.retention if big is not None else np.nan
        gates.append(
            {
                "pool": pool,
                "arm": arm,
                "medium_sum_gain": gain,
                "medium_saved": saved,
                "big_retention": ratio_big,
                "condition": "unknown"
                if not np.isfinite([gain, saved, ratio_big]).all()
                else "met"
                if gain > 0 and saved > 0 and ratio_big >= 0.9
                else "miss",
            }
        )
    for name, x in [
        ("routes", routes),
        ("space", stages),
        ("wait", by),
        ("bands", frame),
        ("conditions", gates),
        ("decisions", impact),
    ]:
        d.export(o, name, x)
    for k in ["keys", "folds"]:
        d.export(
            o, "buy_alignment" if k == "keys" else k, pd.read_csv(root / (k + ".csv"))
        )
    f = t[t.pool.str.startswith("JUL")].copy()
    d.export(
        o,
        "case_choices",
        f[
            [
                "pool",
                "arm",
                "watch",
                "entry",
                "order",
                "x_date",
                "d_date",
                "sale5",
                "sale7",
                "early",
                "late",
                "delta",
                "space",
                "remaining",
                "new_high",
                "runup",
                "draw",
                "p",
                "pos",
                "nonpos",
                "estimated",
                "wait",
                "chosen_exit",
                "selected",
                "actual_return",
            ]
        ],
    )
    preds = pd.read_parquet(root / "forecast.parquet")
    v = preds[preds.pool.str.startswith("JUL")]
    d.export(
        o,
        "case_probabilities",
        v[
            [
                "pool",
                "watch",
                "stamp",
                "task",
                "target",
                "pOffsetB",
                "pOffsetZ",
                "pFreeB",
                "pFreeZ",
                "full",
            ]
        ],
    )
    rows = []
    for (pool, task, study), g in preds.groupby(["pool", "task", "study"]):
        for k in "BZ" if study == "Price" else "RI":
            q = g.dropna(subset=["target", "pOffset" + k]).sort_values(
                ["pOffset" + k, "i", "code"]
            )
            for j, p in enumerate(np.array_split(np.arange(len(q)), 5), 1):
                r = q.iloc[p]
                rows.append(
                    {
                        "pool": pool,
                        "task": task,
                        "model": k,
                        "fifth": j,
                        "n": len(r),
                        "forecast": r["pOffset" + k].mean(),
                        "rate": r.target.mean(),
                    }
                )
    d.export(o, "quintiles", rows)

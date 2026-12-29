"""Separate shared-opportunity classifications from executed account returns."""

import json
import sys
from pathlib import Path

import data98 as d
import numpy as np
import pandas as pd
from book98 import calls
from fit98 import MODES, POS


def div(x, y):
    return x / y if y else np.nan


def counts(g, task):
    actual = g.truth.eq(POS[task])
    mature = g.truth.ne("pending")
    available = mature & g.choice.notna()
    pos = actual & available
    pick = g.choice.eq(1) & available
    neg = available & ~actual
    mixed = g.truth.eq("mixed") & available
    tp = (pick & pos).sum()
    fp = (pick & neg).sum()
    tn = (~pick & neg).sum()
    rec = div(tp, pos.sum())
    spe = div(tn, neg.sum())
    clear = available & ~mixed
    return {
        "events": len(g),
        "pending": (~mature).sum(),
        "eligible": available.sum(),
        "unscored": (mature & ~available).sum(),
        "true": pos.sum(),
        "mixed": mixed.sum(),
        "prevalence": div(pos.sum(), available.sum()),
        "selected": pick.sum(),
        "hit": tp,
        "miss": pos.sum() - tp,
        "false": fp,
        "selected_mixed": (pick & mixed).sum(),
        "precision": div(tp, pick.sum()),
        "recall": rec,
        "specificity": spe,
        "accuracy": div(tp + tn, available.sum()),
        "balanced": (rec + spe) / 2,
        "decisive": clear.sum(),
        "decisive_accuracy": div(tp + tn - (mixed & ~pick).sum(), clear.sum()),
        "decisive_precision": div(tp, (pick & clear).sum()),
    }


def inspect(root, o):
    fc = pd.read_parquet(root / "forecast.parquet")
    events = pd.read_parquet(root / "events.parquet")
    legacy = pd.read_parquet(root / "legacy.parquet")
    deals = pd.read_parquet(root / "trades.parquet")
    prior = (
        deals.query("arm=='E' and scene=='normal' and pool=='ORIG'")
        .dropna(subset=["exit"])
        .rename(columns={"signal": "watch"})
    )
    ledger = legacy.merge(
        prior[["code", "watch", "pnl"]], on=["code", "watch"], validate="many_to_one"
    )
    assert ledger.case.nunique() == 745
    selected = pd.concat([events, ledger.assign(pool="Closed745")], ignore_index=True)
    rows = []
    cases = []
    costs = []
    part = []
    for mode in MODES:
        for model in ["B", "Z", "R", "I"]:
            f = calls(fc, model, mode)
            full = pd.concat([f, f[f.pool == "ORIG"].assign(pool="Closed745")])
            q = selected.merge(
                full,
                on=["pool", "code", "i", "j", "clock"],
                how="left",
                validate="one_to_one",
            )
            if model in "IR":
                q = q[~q.pool.str.startswith("JUL")]
            for task, node in d.TASKS.items():
                a = q[q.clock.eq(node)].copy()
                p = {"T": "Start", "F": "Start", "C5": "Stay", "P": "End", "D": "End"}[
                    task
                ]
                a["choice"] = 1 - a[p] if task in ("F", "P") else a[p]
                for pool, g in a.groupby("pool"):
                    key = {"pool": pool, "model": model, "task": task, "mode": mode}
                    rows.append(dict(**key, **counts(g, task)))
                    if mode != "Offset":
                        continue
                    if pool in d.POOLS and model in "ZI":
                        for field in ["sector", "year"]:
                            for k, x in g.groupby(field):
                                part.append(
                                    dict(
                                        **key, grouping=field, name=k, **counts(x, task)
                                    )
                                )
                    if pool.startswith("JUL"):
                        for x in g.itertuples():
                            cases.append(
                                dict(
                                    **key,
                                    signal=x.watch,
                                    day=x.stamp,
                                    outcome=x.truth,
                                    posterior=getattr(x, task),
                                    choice=x.choice,
                                )
                            )
                    if pool == "Closed745" and task in ("T", "C5", "D"):
                        for (truth, choice), r in g.groupby(
                            ["truth", "choice"], dropna=False
                        ):
                            costs.append(
                                dict(
                                    **key,
                                    outcome=truth,
                                    choice=choice,
                                    n=len(r),
                                    long21=(r.held > 20).sum(),
                                    profit=r.pnl.clip(lower=0).sum() / 20,
                                    loss=r.pnl.clip(upper=0).sum() / 20,
                                    net=r.pnl.sum() / 20,
                                )
                            )
    for name, table in [
        ("accuracy", rows),
        ("by_group", part),
        ("decisions", cases),
        ("selection", costs),
    ]:
        d.export(o, name, table)


def collect(o):
    d.verify(o)
    root = o / "eval"

    def read(k):
        return pd.read_parquet(root / (k + ".parquet"))

    inspect(root, o)
    from audit98 import diagnostic

    diagnostic(root, o)
    trades = read("trades")
    members = read("members")
    stocks = read("accounts")
    waves = read("waves")
    summary = []
    profit = []
    bands = []
    years = []
    industries = []
    rotation = []
    bridge = []
    for pool in [*d.POOLS, "JUL01", "JUL31"]:
        book = dict(np.load(root / (pool + ".npz")))
        sectors = members.loc[members.pool == pool, "sector"].to_numpy()
        n = len(sectors)
        dates = book["dates"]
        calendar = np.array([x[:4] for x in dates])
        case = pool.startswith("JUL")
        for arm in d.ARMS:
            if arm + "_normal" not in book:
                continue
            key = {"pool": pool, "arm": arm}
            for scene in d.L.SCENES:
                nav, refs, (avg, _u, real) = d.levels(book, arm, scene)
                a = stocks[
                    (stocks.pool == pool)
                    & (stocks.arm == arm)
                    & (stocks.scene == scene)
                ]
                assert len(a) == n and np.allclose(nav[-1] - 1, a.net.mean())
                assert abs(avg - real) < 1e-9
                summary.append(
                    dict(
                        **key,
                        scene=scene,
                        days=len(dates),
                        names=n,
                        net=nav[-1] - 1,
                        dd=d.dd(nav),
                        gross=a.gross.mean(),
                        exposure=avg,
                        hold_gap=nav[-1] - refs["Hold"][-1],
                        vs_E=nav[-1] - refs["E"][-1],
                        equal=refs["Equal"][-1] - 1,
                        equal_dd=d.dd(refs["Equal"]),
                        equal_gap=nav[-1] - refs["Equal"][-1],
                        matched=real,
                        direct_cost=a.cost.mean(),
                        blocks=a.blocked.sum(),
                        fills=a.fills.sum(),
                        fees_yuan=a.fees.sum() if n == 1 else None,
                        stale_n=(a.stale > 0).sum(),
                        zero_terminal=nav[-1] - 1 - a.stale.mean(),
                    )
                )
            nav, refs, _ = d.levels(book, arm)
            for year in np.unique(calendar):
                mask = calendar == year

                def change(v, mask=mask):
                    return np.expm1(np.diff(np.log(v), prepend=0)[mask].sum())

                years.append(
                    dict(
                        **key,
                        year=year,
                        net=change(nav),
                        **{k: change(v) for k, v in refs.items()},
                    )
                )
            for group in np.unique(sectors):
                v, r, _ = d.levels(book, arm, keep=sectors == group)
                industries.append(
                    dict(
                        **key,
                        sector=group,
                        names=(sectors == group).sum(),
                        net=v[-1] - 1,
                        dd=d.dd(v),
                        **{k: y[-1] - 1 for k, y in r.items()},
                    )
                )
            base = trades[
                (trades.pool == pool) & (trades.arm == arm) & (trades.scene == "normal")
            ]
            z = d.metrics(base)
            assert (
                abs((z["gain"] + z["loss"] + z["open_gain"]) / n - (nav[-1] - 1)) < 1e-9
            )
            for k in ["gain", "loss", "peak", "short_loss", "open_gain"]:
                z[k] /= n
            cls = base.dropna(subset=["exit"])
            cold = cls[(cls.peak == 0) & (cls.pnl < 0)]
            flip = cls[(cls.peak > 0) & (cls.pnl < 0)]
            profit.append(
                dict(
                    **key,
                    **z,
                    cold=len(cold),
                    cold_loss=cold.pnl.sum() / n,
                    flip=len(flip),
                    flip_loss=flip.pnl.sum() / n,
                )
            )
            w = waves[(waves.pool == pool) & (waves.arm == arm)]
            for band, subset in [
                ("all", w[w.kind == "auto"]),
                ("20plus", w[(w.kind == "auto") & (w.move >= 0.2 - 1e-12)]),
                ("case", w[w.kind != "auto"]),
            ]:
                if band == "case" and not case:
                    continue
                stats = d.wave_stats(subset)
                stats["contrib"] /= n
                bands.append(
                    dict(
                        **key,
                        band=band,
                        **stats,
                        outside=nav[-1] - 1 - stats["contrib"],
                    )
                )
            y = d.shifts(book[arm + "_normal"], book["prices"])
            rotation.append(
                dict(
                    **key,
                    rolls=len(y) - 1,
                    actual=y[0],
                    median=np.median(y[1:]),
                    q95=np.quantile(y[1:], 0.95),
                    rank_p=(1 + sum(y[1:] >= y[0] - 1e-12)) / len(y),
                )
            )
            if case:
                z = w[w.kind != "auto"].sort_values("low")
                assert len(z) == 2
                it = np.searchsorted(dates, z[["low", "high"]].to_numpy().ravel())
                changes = np.diff(np.r_[1.0, nav[it], nav[-1]])
                assert np.allclose(changes[[1, 3]], z.account)
                bridge.append(
                    dict(
                        **key,
                        **dict(
                            zip(
                                ["before", "rise1", "between", "rise2", "after"],
                                changes * 400000,
                            )
                        ),
                        total=(nav[-1] - 1) * 400000,
                        ending=nav[-1] * 400000,
                    )
                )
    deals = (
        trades[trades.pool.str.startswith("JUL") & (trades.scene == "normal")]
        .drop(columns=["code", "scene", "trim"])
        .copy()
    )
    deals["pnl_yuan"] = deals.pop("pnl") * 400000
    deals["peak_yuan"] = deals.pop("peak") * 400000
    case_waves = waves[waves.kind != "auto"].drop(columns=["code", "scene"])
    folds = pd.read_csv(root / "folds.csv")
    coverage = (
        members.groupby("pool")
        .agg(
            names=("code", "size"),
            active_days=("valid", "sum"),
            empty=("valid", lambda s: (s == 0).sum()),
            ended=("ended", "sum"),
            industries=("sector", "nunique"),
        )
        .reset_index()
    )
    for name, records in {
        "summary": summary,
        "profit": profit,
        "waves": bands,
        "annual": years,
        "industry": industries,
        "phase": rotation,
        "bridge": bridge,
        "segments": case_waves,
        "case_deals": deals,
        "folds": folds,
        "coverage": coverage,
    }.items():
        d.export(o, name, records)
    for name, fields in [
        ("summary", ["net", "dd", "exposure", "equal"]),
        ("bridge", ["total", "ending"]),
        ("waves", ["capture", "middle", "waves"]),
    ]:
        a = pd.read_csv(o / "report" / (name + ".csv"))
        b = pd.read_csv(d.M / "R97/report" / (name + ".csv"))
        on = ["pool", "arm"] + ({"summary": ["scene"], "waves": ["band"]}.get(name, []))
        z = a.merge(b, on=on, validate="one_to_one", suffixes=("_new", "_old"))
        assert set(z.arm) == {"E", "Wide", "Hold"}
        for col in fields:
            np.testing.assert_allclose(
                z[col + "_new"], z[col + "_old"], rtol=0, atol=1e-10, equal_nan=True
            )
    audit = json.loads((root / "input.json").read_bytes())
    audit.update(
        draws=d.N,
        family=d.FAMILY,
        cumulative=d.CUM,
        status="DRAFT_NOT_LOCKED",
        formal="INCONCLUSIVE",
        natural_oos=0,
        legacy=745,
        private={x.name: d.sha(x) for x in sorted(root.iterdir())},
        aggregates={x.name: d.sha(x) for x in sorted((o / "report").glob("*.csv"))},
    )
    d.save(o / "report/audit.json", audit)
    print("Reconciled", len(summary), "accounts", len(trades), "trades in all scenes")


if __name__ == "__main__":
    assert __debug__
    collect(Path(sys.argv[1]))

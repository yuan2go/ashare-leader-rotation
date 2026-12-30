"""R99 account checks and aggregate-only disclosures."""

import json
import sys
from pathlib import Path

import core99 as c
import numpy as np
import pandas as pd
from core99 import d
from review99 import summarize


def collect(o):
    c.verify(o)
    root = o / "eval"

    def read(k):
        return pd.read_parquet(root / (k + ".parquet"))

    summarize(o)
    trades = read("trades")
    members = read("members")
    stocks = read("accounts")
    waves = pd.read_parquet(o / "library/waves.parquet")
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
        for arm in c.ARMS:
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
        "coverage": coverage,
    }.items():
        d.export(o, name, records)
    for name, fields in [
        ("summary", ["net", "dd", "exposure", "equal"]),
        ("bridge", ["total", "ending"]),
        ("waves", ["capture", "middle", "waves"]),
    ]:
        a = pd.read_csv(o / "report" / (name + ".csv"))
        b = pd.read_csv(d.M / "R98/report" / (name + ".csv"))
        on = ["pool", "arm"] + ({"summary": ["scene"], "waves": ["band"]}.get(name, []))
        z = a.merge(b, on=on, validate="one_to_one", suffixes=("_new", "_old"))
        assert set(z.arm) == (
            {"E", "Wide", "Path", "Hold"}
            if name == "bridge"
            else {"E", "Wide", "Path", "Industry", "Hold"}
        )
        for col in fields:
            np.testing.assert_allclose(
                z[col + "_new"], z[col + "_old"], rtol=0, atol=1e-10, equal_nan=True
            )
    audit = json.loads((root / "identity.json").read_bytes())
    audit.update(
        draws=c.DRAWS,
        family=c.FAMILY,
        cumulative=c.CUM,
        status="DRAFT_NOT_LOCKED",
        formal="INCONCLUSIVE",
        natural_oos=0,
        legacy=745,
        planning={x.name: d.sha(x) for x in sorted((o / "planning").iterdir())},
        library={x.name: d.sha(x) for x in sorted((o / "library").iterdir())},
        dev_lock=d.sha(o / "report/lock.json"),
        private={x.name: d.sha(x) for x in sorted(root.iterdir())},
        aggregates={x.name: d.sha(x) for x in sorted((o / "report").glob("*.csv"))},
    )
    d.save(o / "report/audit.json", audit)
    print("Reconciled", len(summary), "accounts", len(trades), "trades in all scenes")


if __name__ == "__main__":
    assert __debug__
    collect(Path(sys.argv[1]))

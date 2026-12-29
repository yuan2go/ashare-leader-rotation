"""Aggregate reports, event bridge and synchronized circular timing placebo."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from infer97 import check, levels
from inputs97 import CAP, export, save, sha
from ledger97 import ARMS, POOLS


def dd(nav):
    return (nav / np.maximum.accumulate(nav).clip(min=1) - 1).min()


def shifts(x, prices):
    # Exactly the same roll for all securities, and for both legs of each day.
    pre = np.roll(x[:, 1], 1, axis=1)
    pre[:, 0] = 0
    positions = np.stack([pre, x[:, 2]], axis=1)
    n = positions.shape[-1]
    spectrum = np.fft.rfft(prices) * np.conj(np.fft.rfft(positions))
    y = np.fft.irfft(spectrum.mean(axis=0).sum(axis=0), n=n)
    assert abs(y[0] - (positions * prices).sum() / len(x)) < 1e-10
    assert abs(y[1] - (np.roll(positions, 1, axis=-1) * prices).sum() / len(x)) < 1e-10
    return y


def metrics(d):
    z = d.dropna(subset=["exit"])
    p = z.pnl
    return {
        "closed": len(z),
        "winners": (p > 0).sum(),
        "losers": (p < 0).sum(),
        "win_rate": (p > 0).mean(),
        "open_n": len(d) - len(z),
        "signal_days": z.signal.nunique(),
        "lag": d.lag.mean(),
        "gain": p.clip(lower=0).sum(),
        "loss": p.clip(upper=0).sum(),
        "open_gain": d.loc[d.exit.isna(), "pnl"].sum(),
        "peak": z.peak.sum(),
        "realization": p.clip(lower=0).sum() / z.peak.sum()
        if z.peak.sum() > 0
        else None,
        "short_loss": p[(z.held <= 5) & (p < 0)].sum(),
        "short_bad": ((z.held <= 5) & (p < 0)).sum(),
        "median_days": z.held.median(),
    }


def wave_stats(w):
    width = w.width.sum()
    return {
        "waves": len(w),
        "recognition": w.known.mean(),
        "participation": w.hit.mean(),
        "missed": (w.hit == 0).sum(),
        "carried": w.carried.mean(),
        "late": w.late.mean(),
        "entry_miss": w[w.hit == 1].late.mean(),
        "capture": (w.signed * w.width).sum() / width if width else None,
        "middle": w.cover.mean(),
        "early_cost": w.off.clip(lower=0).mean(),
        "away": w.off.mean(),
        "contrib": w.account.sum(),
    }


def main(o):
    check(o)
    root = o / "eval"

    def table(k):
        return pd.read_parquet(root / (k + ".parquet"))

    members = table("members")
    stocks = table("stocks")
    trades = table("trades")
    waves = table("waves")
    signals = table("decisions")
    orig = table("original")
    assert len(orig) == 745
    wt = waves[waves.kind == "auto"]
    totals = []
    slices = []
    swings = []
    annual = []
    random = []
    bridge = []
    special = []
    industry = []
    for pool in POOLS + ["LONG", "JUL01", "JUL31"]:
        book = dict(np.load(root / (pool + ".npz")))
        sectors = members.loc[members.pool == pool, "sector"].to_numpy()
        n = len(sectors)
        dates = book["dates"]
        years = np.array([s[:4] for s in dates])
        for arm in ARMS:
            if arm + "_normal" not in book:
                continue
            key = {"pool": pool, "arm": arm}
            for scene in ["normal", "slip7", "delay"]:
                nav, refs, (avg, u, real) = levels(book, arm, scene)
                a = stocks[
                    (stocks.pool == pool)
                    & (stocks.arm == arm)
                    & (stocks.scene == scene)
                ]
                assert len(a) == n and np.allclose(nav[-1] - 1, a.net.mean())
                totals.append(
                    dict(
                        **key,
                        scene=scene,
                        days=len(dates),
                        names=n,
                        net=nav[-1] - 1,
                        dd=dd(nav),
                        gross=a.gross.mean(),
                        exposure=avg,
                        hold_gap=nav[-1] - refs["Hold"][-1],
                        vs_E=nav[-1] - refs["E"][-1],
                        equal=refs["Equal"][-1] - 1,
                        equal_dd=dd(refs["Equal"]),
                        equal_gap=nav[-1] - refs["Equal"][-1],
                        mix=u,
                        matched=real,
                        direct_cost=a.cost.mean(),
                        blocks=a.blocks.sum(),
                        fills=a.fills.sum(),
                        fees_yuan=a.fees.sum() if n == 1 else None,
                        stale_n=(a.stale > 0).sum(),
                        zero_terminal=nav[-1] - 1 - a.stale.mean(),
                    )
                )
            nav, refs, _ = levels(book, arm)
            for year in np.unique(years):
                mask = years == year

                def change(v, mask=mask):
                    return np.expm1(np.diff(np.log(v), prepend=0)[mask].sum())

                annual.append(
                    dict(
                        **key,
                        year=year,
                        net=change(nav),
                        **{k: change(v) for k, v in refs.items()},
                    )
                )
            for group in np.unique(sectors):
                v, r, _ = levels(book, arm, keep=sectors == group)
                industry.append(
                    dict(
                        **key,
                        sector=group,
                        names=(sectors == group).sum(),
                        net=v[-1] - 1,
                        dd=dd(v),
                        **{k: y[-1] - 1 for k, y in r.items()},
                    )
                )
            base = trades[
                (trades.pool == pool) & (trades.arm == arm) & (trades.scene == "normal")
            ]
            z = metrics(base)
            assert (
                abs((z["gain"] + z["loss"] + z["open_gain"]) / n - (nav[-1] - 1)) < 1e-9
            )
            sig = signals[(signals.pool == pool) & (signals.arm == arm)]
            for k in ["gain", "loss", "peak", "short_loss", "open_gain"]:
                z[k] /= n
            slices.append(
                dict(**key, signals=len(sig), decisions=sig.stamp.nunique(), **z)
            )
            w = wt[(wt.pool == pool) & (wt.arm == arm)]
            for name, sel in [
                ("all", w),
                ("7_15", w[w.move < 0.15 - 1e-12]),
                ("15_20", w[(w.move >= 0.15 - 1e-12) & (w.move < 0.2 - 1e-12)]),
                ("20plus", w[w.move >= 0.2 - 1e-12]),
            ]:
                rows = wave_stats(sel)
                rows["contrib"] /= n
                swings.append(dict(**key, band=name, **rows))
            y = shifts(book[arm + "_normal"], book["prices"])
            random.append(
                dict(
                    **key,
                    rolls=len(y) - 1,
                    actual=y[0],
                    median=np.median(y[1:]),
                    q95=np.quantile(y[1:], 0.95),
                    rank_p=(1 + sum(y[1:] >= y[0] - 1e-12)) / len(y),
                )
            )
            if pool.startswith("JUL"):
                z = waves[
                    (waves.pool == pool) & (waves.arm == arm) & (waves.kind != "auto")
                ].sort_values("low")
                assert len(z) == 2
                special.extend(z.drop(columns=["code", "sector"]).to_dict("records"))
                gain1, gain2 = z.account.to_numpy()
                loc = {v: i for i, v in enumerate(dates)}
                low1, low2 = [loc[t] for t in z.low]
                high1, high2 = [loc[t] for t in z.high]
                changes = np.diff(
                    [1.0, nav[low1], nav[high1], nav[low2], nav[high2], nav[-1]]
                )
                assert np.allclose(changes[[1, 3]], [gain1, gain2])
                bridge.append(
                    dict(
                        **key,
                        **dict(
                            zip(
                                ["before", "rise1", "between", "rise2", "after"],
                                changes * CAP / 100,
                            )
                        ),
                        total=(nav[-1] - 1) * CAP / 100,
                        ending=nav[-1] * CAP / 100,
                    )
                )
    case = (
        trades[trades.pool.str.startswith("JUL") & (trades.scene == "normal")]
        .drop(columns=["code", "sector", "scene"])
        .copy()
    )
    case["pnl_yuan"] = case.pop("pnl") * CAP / 100
    case["peak_yuan"] = case.pop("peak") * CAP / 100
    groups = []
    for k, q in [
        ("1_5", orig[orig.held <= 5]),
        ("6_10", orig[orig.held.between(6, 10)]),
        ("11_20", orig[orig.held.between(11, 20)]),
        ("21plus", orig[orig.held > 20]),
    ] + [(k, orig[orig[k]]) for k in ["D0", "D3", "D5"]]:
        z = metrics(q)
        for f in ["gain", "loss", "peak", "short_loss", "open_gain"]:
            z[f] /= 20
        groups.append(dict(group=k, **z))
    assert [g["closed"] for g in groups] == [276, 288, 148, 33, 170, 98, 68]
    # Descriptive bridge added after the prespecified comparisons. Changes
    # in start-capital units add across both names and disjoint time intervals.
    slices_df = pd.DataFrame(slices)
    curve = pd.DataFrame(swings)
    detail = []
    for row in pd.DataFrame(totals).query("scene=='normal'").itertuples():
        pool, arm = row.pool, row.arm
        df = curve[(curve.pool == pool) & (curve.arm == arm)].set_index("band")
        big = df.loc["20plus", "contrib"]
        smaller = df.loc["7_15", "contrib"] + df.loc["15_20", "contrib"]
        assert abs(big + smaller - df.loc["all", "contrib"]) < 1e-9
        if pool.startswith("JUL"):
            big = sum(
                x["account"] for x in special if x["pool"] == pool and x["arm"] == arm
            )
            smaller = 0.0
        rest = row.net - big - smaller
        q = trades[
            (trades.pool == pool)
            & (trades.arm == arm)
            & (trades.scene == "normal")
            & trades.exit.notna()
        ]
        cold = q[(q.peak == 0) & (q.pnl < 0)]
        flip = q[(q.peak > 0) & (q.pnl < 0)]
        lose = q[q.pnl < 0]
        assert len(lose) == len(cold) + len(flip)
        detail.append(
            {
                "pool": pool,
                "arm": arm,
                "rise": big,
                "other_rise": smaller,
                "outside": rest,
                "net": row.net,
                "never_positive": len(cold),
                "never_loss": cold.pnl.sum() / row.names,
                "lost_profit": len(flip),
                "reversed_loss": flip.pnl.sum() / row.names,
                "late_loss": lose[lose.held > 5].pnl.sum() / row.names,
            }
        )
    attribution = pd.DataFrame(detail)
    for col in ["rise", "other_rise", "outside", "net"]:
        attribution["delta_" + col] = attribution[col] - attribution.pool.map(
            attribution[attribution.arm == "E"].set_index("pool")[col]
        )
    np.testing.assert_allclose(
        attribution.delta_rise
        + attribution.delta_other_rise
        + attribution.delta_outside,
        attribution.delta_net,
        atol=1e-10,
    )
    np.testing.assert_allclose(
        attribution.never_loss + attribution.reversed_loss, slices_df.loss, atol=1e-10
    )
    for name, data in {
        "attribution": attribution,
        "summary": totals,
        "profit": slices,
        "waves": swings,
        "annual": annual,
        "industry": industry,
        "phase": random,
        "bridge": bridge,
        "segments": special,
        "case_deals": case,
        "legacy": groups,
    }.items():
        export(o, name, data)
    audit = json.loads((root / "audit.json").read_bytes())
    audit.update(
        draws=250000,
        family=88,
        cumulative=5169,
        status="DRAFT_NOT_LOCKED",
        natural_oos=0,
        formal="INCONCLUSIVE",
        original=745,
        private={x.name: sha(x) for x in sorted(root.iterdir())},
        aggregate={x.name: sha(x) for x in sorted((o / "report").glob("*.csv"))},
    )
    save(o / "report/audit.json", audit)
    print("account reconciliation completed", len(totals), len(trades), len(swings))


if __name__ == "__main__":
    assert __debug__
    main(Path(sys.argv[1]))

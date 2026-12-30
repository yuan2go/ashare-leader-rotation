"""Opportunity diagnostics, including misses, failed entries and the legacy 745."""

import core99 as c
import numpy as np
import pandas as pd
from core99 import d


def ratio(a, b):
    return a / b if b else np.nan


def agreement(q, ref, label):
    g = q.dropna(subset=[ref, "T", "Touch", "Body"])
    y = g[ref] > 0
    flag = g[label] == 1
    tp = (flag & y).sum()
    fp = (flag & ~y).sum()
    fn = (~flag & y).sum()
    tn = (~flag & ~y).sum()
    recall = ratio(tp, tp + fn)
    return {
        "reference": ref,
        "label": label,
        "total": len(q),
        "paired": len(g),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": ratio(tp, tp + fp),
        "recall": recall,
        "accuracy": ratio(tp + tn, len(g)),
        "balanced": (recall + ratio(tn, tn + fp)) / 2,
        "missed_gain_share": ratio(g.loc[~flag & y, ref].sum(), g.loc[y, ref].sum()),
        "mean_selected": g.loc[flag, ref].mean(),
        "mean_excluded": g.loc[~flag, ref].mean(),
        "long_mature": sum(g.held >= 21),
        "long_found": sum((g.held >= 21) & flag),
    }


def summarize(o):
    root = o / "eval"
    label = pd.read_parquet(root / "labels.parquet")
    old = label[label.case.notna()]
    assert len(old) == 745 and sum(old.held >= 21) == 33
    groups = [("Legacy", old), *label[label.clock == "E"].groupby("pool")]
    score = []
    by = []
    counts = []
    for name, q in groups:
        for ref in c.REF:
            for k in ["T", "Touch", "Body"]:
                score.append(dict(pool=name, **agreement(q, ref, k)))
        for truth, g in q.groupby("truth"):
            v = g.dropna(subset=["Body", "E"])
            for cat, p in [
                ("all", v),
                ("no_touch", v[v.Touch == 0]),
                ("brief", v[(v.Touch == 1) & (v.Body == 0)]),
                ("body", v[v.Body == 1]),
            ]:
                by.append(
                    {
                        "pool": name,
                        "truth": truth,
                        "kind": cat,
                        "total": len(g),
                        "paired": len(p),
                        "positive": sum(p.E > 0),
                        "mean_E": p.E.mean(),
                        "mean_Fixed20": p.Fixed20.mean(),
                        "mean_Trail7": p.Trail7.mean(),
                        "long": sum(p.held >= 21),
                    }
                )
    for (pool, clock), q in label.groupby(["pool", "clock"]):
        counts.append(
            {
                "pool": pool,
                "clock": clock,
                "issued": len(q),
                "filled": q.available.sum(),
                "no_fill": (~q.available).sum(),
                "pending": (q.available & q.Body.isna()).sum(),
                "mature": q.Body.count(),
                "touch": q.Touch.sum(),
                "body": q.Body.sum(),
                "no_touch": (q.Touch == 0).sum(),
                "closed20": q.Fixed20.count(),
                "closed7": q.Trail7.count(),
                "closedE": q.E.count(),
            }
        )
    d.export(o, "alignment", score)
    d.export(o, "cross", by)
    d.export(o, "clocks", counts)
    d.export(
        o,
        "case_labels",
        label[label.pool.str.startswith("JUL")].drop(
            columns=["sector", "code", "i", "year", "t", "held", "case"]
        ),
    )
    history = pd.read_parquet(root / "history.parquet")
    edges = pd.read_parquet(root / "boundary.parquet")
    assert edges.code.nunique() == len(edges) == 281 and edges.waves.sum() == len(
        history
    )
    catalogs = []
    strata = []
    stages = []
    partition = []
    cohorts = []
    paired = []
    for pool, q in edges.groupby("pool"):
        f = history[history.pool == pool]
        catalogs.append(
            dict(
                pool=pool,
                names=len(q),
                first=q["first"].min(),
                last=q["last"].max(),
                sessions=q.sessions.sum(),
                waves=len(f),
                empty=sum(q.waves == 0),
                no_turn=sum(q["tail"] == "no_confirmed_turn"),
                truncated=sum(q["head"] == "left_truncated"),
                unconfirmed_peak=sum(q["tail"] == "rising_unconfirmed_peak"),
                seeking_low=sum(q["tail"] == "seeking_low"),
                peer=f.excess.count(),
                **{z: sum(f.band == z) for z in c.BANDS},
            )
        )
    d.export(o, "catalog", catalogs)
    for view in ["history", "planning", "library"]:
        if view == "history":
            f = history
        else:
            f = pd.read_parquet(o / view / "opportunities.parquet").query(
                'kind=="auto"'
            )
            waves = pd.read_parquet(o / view / "waves.parquet").query('kind=="auto"')
            attr = pd.read_parquet(o / view / "attribution.parquet")
            deals = pd.read_parquet(o / view / "matched.parquet")
            # Descriptive attribution by first entry. Do not count a re-entry as a new wave.
            paths = deals.merge(
                f[["pool", "code", "serial", "band"]],
                how="left",
                on=["pool", "code", "serial"],
                validate="m:1",
            )
            assert paths.band.isna().equals(paths.serial == 0)
            paths["band"] = paths.band.fillna("outside")
            sizes = attr.groupby("pool").code.nunique()
            for (pool, arm, band), block in paths.groupby(["pool", "arm", "band"]):
                closed = block[block.exit.notna()]
                n = sizes[pool]
                cohorts.append(
                    {
                        "view": view,
                        "pool": pool,
                        "arm": arm,
                        "band": band,
                        "entries": len(block),
                        "closed": len(closed),
                        "positive": sum(closed.pnl > 0),
                        "win_rate": (closed.pnl > 0).mean(),
                        "peak": closed.peak.sum() / n,
                        "realization": ratio(
                            closed.pnl.clip(lower=0).sum(), closed.peak.sum()
                        ),
                        "open_gain": block[block.exit.isna()].pnl.sum() / n,
                        "net": block.pnl.sum() / n,
                    }
                )
            # Same K, same buy date. Compare win flags rather than unequal reinvested amounts.
            common = paths[paths.arm == "K5"].merge(
                paths[paths.arm == "K7"],
                on=["pool", "code", "signal", "entry", "band"],
                suffixes=("5", "7"),
                validate="1:1",
            )
            for (pool, band), block in common.groupby(["pool", "band"]):
                q = block.dropna(subset=["exit5", "exit7"])
                ok5 = q.pnl5 > 0
                ok7 = q.pnl7 > 0
                paired.append(
                    {
                        "view": view,
                        "pool": pool,
                        "band": band,
                        "paired": len(block),
                        "closed": len(q),
                        "both": (ok5 & ok7).sum(),
                        "only5": (ok5 & ~ok7).sum(),
                        "only7": (~ok5 & ok7).sum(),
                        "neither": (~ok5 & ~ok7).sum(),
                        "same_exit": (q.exit5 == q.exit7).sum(),
                    }
                )
            for (pool, arm), z in attr.groupby(["pool", "arm"]):
                tx = deals[(deals.pool == pool) & (deals.arm == arm)]
                inside = tx.serial > 0
                assert abs(tx.pnl.sum() - z.total.sum()) < 1e-8
                partition.append(
                    {
                        "view": view,
                        "pool": pool,
                        "arm": arm,
                        "n": len(z),
                        "head": z.initial.mean(),
                        "rise": z.rise.mean(),
                        "post": z.post.mean(),
                        "open_tail": z.open_tail.mean(),
                        "net": z.total.mean(),
                        "entries": inside.sum(),
                        "inside": tx.loc[inside, "pnl"].sum() / len(z),
                        "others": (~inside).sum(),
                        "outside": tx.loc[~inside, "pnl"].sum() / len(z),
                    }
                )
            for (pool, arm), q in waves.groupby(["pool", "arm"]):
                for field in ["band", "length", "pull", "relation"]:
                    for band, g in split(q, field):
                        stats = d.wave_stats(g)
                        stats.pop("contrib")
                        stages.append(
                            dict(
                                view=view,
                                pool=pool,
                                arm=arm,
                                field=field,
                                band=band,
                                **stats,
                                signal=g.signal.notna().mean(),
                                delay=g.delay.mean(),
                                lag=g.lag.mean(),
                                reentry=(g.reentry > 0).mean(),
                                early=(g.early > 0).mean(),
                                at_peak=g.at_peak.mean(),
                                sold_after=g.after_exit.count(),
                                peak_to_exit=g.peak_to_exit.mean(),
                            )
                        )
        for pool, q in f.groupby("pool"):
            for field in ["band", "length", "pull", "relation"]:
                for band, g in split(q, field):
                    meta = {
                        "view": view,
                        "pool": pool,
                        "field": field,
                        "band": band,
                        "waves": len(g),
                        "median": g.move.median(),
                        "days": g.days.median(),
                        "confirm": g.to_confirm.median(),
                        "peak_confirm": g.from_peak.median(),
                        "speed": g.per_day.median(),
                        "pullback": g.mdd.median(),
                        "peer": g.excess.count(),
                        "relative": g.excess.median() if g.excess.count() else np.nan,
                    }
                    if view != "history":
                        for clock in ["E", "K"]:
                            ok = g[clock + "_in_wave"]
                            active = g[ok & (g[clock + "_gate"] == "mature")]
                            meta.update(
                                {
                                    clock + "_" + k: v
                                    for k, v in {
                                        "filled": ok.sum(),
                                        "pending": sum(
                                            ok & (g[clock + "_gate"] == "pending")
                                        ),
                                        "n": len(active),
                                        "touch": active[clock + "_Touch"].sum(),
                                        "body": active[clock + "_Body"].sum(),
                                        "won20": sum(active[clock + "_Fixed20"] > 0),
                                        "closed20": active[clock + "_Fixed20"].count(),
                                        "won7": sum(active[clock + "_Trail7"] > 0),
                                        "closed7": active[clock + "_Trail7"].count(),
                                    }.items()
                                }
                            )
                            if clock == "E":
                                meta.update(
                                    T=active.E_T.sum(),
                                    won=sum(active.E_E > 0),
                                    closed=active.E_E.count(),
                                )
                    strata.append(meta)
    d.export(o, "entry_bands", cohorts)
    d.export(o, "paired_K", paired)
    d.export(o, "distribution", strata)
    d.export(o, "stages", stages)
    d.export(o, "partition", partition)


def split(q, field):
    if field == "relation":
        return q.groupby(
            np.select(
                [q.excess.isna(), q.industry_log <= 0, q.excess > 0],
                ["unknown", "peer_nonpositive", "both_lead"],
                default="both_lag",
            )
        )
    return q.groupby(field)

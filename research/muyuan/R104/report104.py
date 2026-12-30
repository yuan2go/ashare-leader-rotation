"""Single-security diagnostics. Only distributions, checksums and requested MY examples are public."""

import json
import sys
from pathlib import Path

import data104 as c
import numpy as np
import pandas as pd
from attribute102 import KEY, read
from data104 import d


def bands(z):
    rows = []
    for key, g in z.groupby(KEY, sort=False):
        med = g[g.band == "15_20"]
        big = g[g.band == "20plus"]
        u = med[med.decision]
        saved = u.delta.mean() if len(u) else np.nan
        total = med.delta.sum() if len(med) else np.nan
        retention = (
            big.policy.sum() / big.late.sum() if big.late.sum() > 1e-12 else np.nan
        )
        gate = (
            "unknown"
            if not np.isfinite([saved, total, retention]).all()
            else (
                "met"
                if saved > 1e-12 and total > 1e-12 and retention >= 0.90
                else "miss"
            )
        )
        rows.append(
            dict(
                **dict(zip(KEY, key)),
                medium_n=len(med),
                decision_n=len(u),
                saved=saved,
                medium_gain=total,
                big_n=len(big),
                retention=retention,
                band_gate=gate,
            )
        )
    return pd.DataFrame(rows)


def screen(root):
    z = read(root, "single")
    assert z.match_error.abs().max() < 1e-10
    k = KEY[:2] + ["scene"]
    for arm in ["K7", "E", "Early", "Path", "Direct", "Wait1", "Wait3"]:
        v = z.loc[z.arm == arm, k + ["net", "dd", "major_capture"]]
        z = z.merge(
            v.rename(
                columns={x: arm + "_" + x for x in ["net", "dd", "major_capture"]}
            ),
            on=k,
            validate="m:1",
        )
    ref = z[
        [
            "hold",
            "equal",
            "E_net",
            "K7_net",
            "Early_net",
            "Path_net",
            "Direct_net",
            "Wait1_net",
            "Wait3_net",
        ]
    ].max(axis=1)
    z["vs_best_log"] = 100 * np.log((1 + z.net) / (1 + ref))
    z["log_k"] = 100 * np.log((1 + z.net) / (1 + z.k7))
    z["cap_diff"] = z.major_capture - z.K7_major_capture
    z["dd_diff"] = z.dd - z.K7_dd
    a = z[z.scene == "normal"].copy()
    for sc in ["slip7", "delay"]:
        cols = ["net", "dd", "log_k", "vs_best_log"]
        a = a.merge(
            z.loc[z.scene == sc, KEY + cols].rename(
                columns={x: sc + "_" + x for x in cols}
            ),
            on=KEY,
            validate="1:1",
        )
    a = a.merge(bands(read(root, "matched")), on=KEY, how="left", validate="1:1")
    a.band_gate = a.band_gate.fillna("unknown")
    a["eligible"] = (a.valid > 0) & a.major_capture.notna()
    a["three"] = (
        ((a.cap_diff > 0.01) & (a.log_k > 1) & (a.net > 0) & (a.dd_diff >= -1e-12))
        .astype(float)
        .where(a.eligible)
    )
    a["screen"] = (
        (
            (a.three == 1)
            & (a.vs_best_log > 1)
            & (a.dd >= a.E_dd - 1e-12)
            & (a.slip7_vs_best_log > 0)
            & (a.delay_vs_best_log > 0)
            & (a.slip7_net > 0)
            & (a.delay_net > 0)
            & (a.band_gate == "met")
        )
        .astype(float)
        .where(a.eligible & a.band_gate.ne("unknown") & a.arm.isin(c.NEW))
    )
    return a


def summary(o, a):
    rows = []
    bridge = []
    activity = []
    tx = read(o / "eval", "deals")
    for (pool, arm), tr in tx.groupby(["pool", "arm"]):
        for label, part in [("all", tr)]:
            h = part[part.exit.notna()]
            activity.append(
                {
                    "pool": pool,
                    "arm": arm,
                    "scope": label,
                    "total": len(part),
                    "open_n": len(part) - len(h),
                    "closed": len(h),
                    "win": (h.ret > 0).sum(),
                    "loss": (h.ret < 0).sum(),
                    "above20": (h.ret >= 0.2).sum(),
                    "median": h.ret.median() if len(h) else np.nan,
                    "mean_win": h.loc[h.ret > 0, "ret"].mean(),
                    "mean_loss": h.loc[h.ret < 0, "ret"].mean(),
                }
            )
    d.export(o, "activity", activity)
    for (pool, arm), z in a.groupby(["pool", "arm"]):
        g = z[z.valid > 0]

        def med(k, g=g):
            v = g[k].dropna()
            return v.median() if len(v) else np.nan

        row = {
            "pool": pool,
            "arm": arm,
            "kept": len(z),
            "valid": len(g),
            "ended": g.ended.sum(),
            "eligible": g.eligible.sum(),
            "positive": (g.net > 0).sum(),
            "above_hold": (g.vs_hold > 1e-12).sum(),
            "above_equal": (g.vs_equal > 1e-12).sum(),
            "above_k7": (g.vs_k7 > 1e-12).sum(),
            "cap_better": (g.cap_diff > 0.01).sum(),
            "shallower": (g.dd_diff > 1e-12).sum(),
            "three": g.three.sum(),
            "band_met": g.band_gate.eq("met").sum(),
            "screen_known": g.screen.notna().sum(),
            "screened": g.screen.sum(min_count=1),
            "stale_held": (g.zero_terminal < g.net - 1e-9).sum(),
            "entry_met": g.entry_gate.eq("met").sum(),
            "open_n": g.open_n.sum(),
        }
        for k in [
            "net",
            "dd",
            "vs_hold",
            "vs_equal",
            "vs_k7",
            "exposure",
            "realized",
            "major_capture",
            "all_capture",
            "cap_diff",
            "dd_diff",
            "cost",
            "slip7_net",
            "delay_net",
            "zero_terminal",
        ]:
            row[k + "_median"] = med(k)
        rows.append(row)
        z1 = {
            "pool": pool,
            "arm": arm,
            "major": g.major_count.sum(),
            "entered": g.major_participated.sum(),
            "known": g.major_recognized.sum(),
            "exited": g.major_exited.sum(),
            "back_in": g.major_back_in.sum(),
            "three_loss": (g.streak >= 3).sum(),
            "unrecovered": (g.back.isna() & (g.dd < 0)).sum(),
            "multi": (g.losers >= 2).sum(),
            "intraday_worse": (g.intraday < g.gap).sum(),
            "outside_loss": (g.outside < 0).sum(),
        }
        for k in [
            "major_before",
            "major_flat_between",
            "major_after",
            "major_absent",
            "major_fee_log",
            "major_basis",
            "major_capture",
            "major_held",
        ]:
            z1[k + "_stock_mean"] = g[k].mean()
        for k in [
            "gap",
            "intraday",
            "fee_log",
            "basis",
            "worst",
            "worst_day",
            "worst_share",
            "streak",
            "losers",
            "legs",
            "sessions",
            "outside",
            "wave_gain",
            "loss",
            "gain",
            "open_gain",
            "lag",
        ]:
            z1[k + "_median"] = med(k)
        bridge.append(z1)
    d.export(o, "stocks", rows)
    d.export(o, "bridge", bridge)
    out = a[a.pool.str.startswith("JUL")]
    d.export(
        o,
        "cases",
        out[
            [
                "pool",
                "arm",
                "net",
                "dd",
                "hold",
                "vs_hold",
                "vs_equal",
                "closed",
                "open_n",
                "realized",
                "exposure",
                "cost",
                "slip7_net",
                "delay_net",
            ]
        ],
    )
    t = read(o / "eval", "deals")
    t = t[t.pool.str.startswith("JUL")].copy()
    t["yuan"] = (400000 * t.pnl).round(2)
    d.export(
        o,
        "case_deals",
        t[["pool", "arm", "signal", "entry", "exit", "held", "ret", "yuan"]],
    )
    w = read(o / "eval", "legs")
    w = w[w.kind.isin(["wave1", "wave2"])]
    d.export(
        o,
        "case_waves",
        w[
            [
                "pool",
                "arm",
                "kind",
                "low",
                "high",
                "move",
                "signed",
                "before",
                "flat_between",
                "after",
                "absent",
                "fee_log",
                "netlog",
                "early_exit",
            ]
        ],
    )


def periods(o, a):
    """Explanatory partition added after inference. No change to scores, gates or orders."""
    valid = a.valid > 0
    a["total_log"] = np.log1p(a.net).where(valid)
    a["major_log"] = (a.major_width * a.major_capture).fillna(0).where(valid)
    a["minor_log"] = (a.all_width * a.all_capture).fillna(0).where(valid) - a.major_log
    a["other_log"] = a.total_log - a.major_log - a.minor_log
    rows = []
    for pool, g in a[valid].groupby("pool"):
        b = g.set_index(["arm", "code"])[
            ["total_log", "major_log", "minor_log", "other_log"]
        ]
        for arm in ["K7", "Early", *c.NEW]:
            if arm not in b.index.levels[0]:
                continue
            ref = "Hold" if arm == "K7" else "K7"
            z = 100 * (b.loc[arm] - b.loc[ref])
            rows.append(
                dict(
                    pool=pool,
                    arm=arm,
                    reference=ref,
                    n=len(z),
                    **z.mean().to_dict(),
                    ahead=(z.total_log > 1e-10).sum(),
                    better_outside=(z.other_log > 1e-10).sum(),
                )
            )
    d.export(o, "periods", rows)


def opportunity(g):
    # Same starting principal per original opportunity, including zero on a deliberate pass.
    original = g.late.to_numpy()
    newer = g.policy.to_numpy()
    known = np.isfinite(newer)
    played = g.accepted.to_numpy()
    winner = original >= 0.20
    lost = original < 0
    prior = original[known]
    new = newer[known]
    net = new - prior
    avoided = np.minimum(new, 0) - np.minimum(prior, 0)
    upside = np.maximum(new, 0) - np.maximum(prior, 0)
    assert abs(net.sum() - avoided.sum() - upside.sum()) < 1e-9
    baseline = -np.minimum(prior, 0).sum()
    savings = avoided.sum()
    hold = winner & known
    retained = (
        newer[hold].sum() / original[hold].sum()
        if hold.any() and (winner == hold).all()
        else np.nan
    )
    retained_n = ((newer >= 0.2) & winner).sum()
    eligible = known.all() and winner.any() and lost.any()
    passed = (
        eligible
        and (new < 0).sum() < lost.sum()
        and savings > 1e-10
        and retained_n >= 0.90 * winner.sum()
        and retained >= 0.90
    )
    common = g.common.to_numpy()
    both = known & np.isfinite(common)
    take = both & played
    pass_pnl = -original[both & ~played].sum()
    price_effect = (common[take] - original[take]).sum()
    exit_effect = (newer[take] - common[take]).sum()
    assert abs(pass_pnl + price_effect + exit_effect - net.sum()) < 1e-9
    return {
        "kept": take.sum(),
        "rejected": pass_pnl,
        "wait_cost": price_effect,
        "kept_at_orig": original[take].mean() if take.any() else np.nan,
        "kept_delayed": newer[take].mean() if take.any() else np.nan,
        "n": len(g),
        "decided": known.sum(),
        "pending": (~known).sum(),
        "baseline_loss": lost.sum(),
        "pass_loss": (lost & known & ~played).sum(),
        "turn_positive": (lost & played & (newer >= 0)).sum(),
        "remain_loss": (lost & (newer < 0)).sum(),
        "new_loss": (~lost & (newer < 0)).sum(),
        "loss_n": (new < 0).sum(),
        "base_loss_amount": baseline,
        "loss_saved": avoided.clip(min=0).sum(),
        "loss_added": -avoided.clip(max=0).sum(),
        "loss_improvement": savings,
        "upside_added": upside.clip(min=0).sum(),
        "upside_missed": -upside.clip(max=0).sum(),
        "skipped_gain": original[(original > 0) & ~played & known].sum(),
        "profit_change": net.sum(),
        "big_winners": winner.sum(),
        "big_join": (winner & played).sum(),
        "big_keep": retained_n,
        "big_created": ((newer >= 0.20) & ~winner).sum(),
        "big_profit_ratio": retained,
        "gate": "met" if passed else "miss" if eligible else "unknown",
        "common_n": both.sum(),
        "entry_effect": (common[both] - original[both]).sum(),
        "exit_effect": (newer[both] - common[both]).sum(),
        "later_exit": (g.exit.fillna("") > g.original_exit.fillna("")).sum(),
        "earlier_exit": (
            (g.exit.fillna("") < g.original_exit.fillna("")) & g.exit.notna()
        ).sum(),
    }


def phase(g):
    # Same normalized circular offset for all names. Rotate the abstentions, never prices.
    offsets = np.arange(1, 1000) / 1000
    cash = np.zeros(999)
    hits = cash.copy()
    winners = cash.copy()
    real = loss = large = 0
    for _, rows in g.sort_values("watch").groupby("code"):
        n = len(rows)
        veto = (
            ~rows.accepted
            & rows.reason.isin(
                ["expired", "no_advance", "ineligible", "inefficient", "unrecovered"]
            )
        ).to_numpy()
        if not veto.any():
            continue
        z = rows.late.to_numpy()
        idx = (np.arange(n) - np.floor(offsets[:, None] * n).astype(int)) % n
        rotated = veto[idx]
        cash -= rotated @ z
        hits += rotated.astype(int) @ (z < 0)
        winners += rotated.astype(int) @ (z >= 0.20)
        real -= z[veto].sum()
        loss += (z[veto] < 0).sum()
        large += (z[veto] >= 0.2).sum()
    return {
        "veto_loss": loss,
        "veto_big": large,
        "avoided": real,
        "median_lost": np.median(hits),
        "median_big": np.median(winners),
        "median_avoided": np.median(cash),
        "q95": np.quantile(cash, 0.95),
        "rank_p": (1 + (cash >= real - 1e-12).sum()) / 1000,
    }


def details(o, a):
    root = o / "eval"
    mat = read(root, "matched")
    full = read(root, "decisions")
    rows = []
    rolls = []
    groups = []
    stage = []
    progress = []
    for (pool, arm), g in mat.groupby(["pool", "arm"]):
        rows.append(dict(pool=pool, arm=arm, **opportunity(g)))
        if arm != "K7":
            rolls.append(dict(pool=pool, arm=arm, **phase(g)))
        for band, b in g.groupby("band"):
            u = b[b.decision]
            groups.append(
                {
                    "pool": pool,
                    "arm": arm,
                    "band": band,
                    "n": len(b),
                    "pending": b.policy.isna().sum(),
                    "accepted": b.accepted.sum(),
                    "U": len(u),
                    "update": u.delta.mean(),
                    "gain": b.delta.sum(min_count=len(b)),
                    "original": b.late.sum(),
                    "policy": b.policy.sum(min_count=len(b)),
                    "retention": b.policy.sum() / b.late.sum()
                    if b.late.sum() > 1e-12 and b.policy.notna().all()
                    else np.nan,
                }
            )
        if arm == "K7":
            prev = np.select(
                [g.previous == 0, g.loss_count == 0, g.loss_count == 1],
                ["initial", "after_nonloss", "after_one_loss"],
                default="after_2plus",
            )
            for tag, h in g.groupby(prev):
                stage.append(
                    {
                        "pool": pool,
                        "prior": tag,
                        "n": len(h),
                        "losses": (h.late < 0).sum(),
                        "rate": (h.late < 0).mean(),
                        "mean": h.late.mean(),
                        "median": h.late.median(),
                        "big": (h.late >= 0.2).sum(),
                        "big_rate": (h.late >= 0.2).mean(),
                        "space_n": h.space.notna().sum(),
                        "mean_space": h.space.mean(),
                    }
                )
            for v in (0.05, 0.1, 0.15):
                h = g[g.space >= v]
                progress.append(
                    {
                        "pool": pool,
                        "threshold": v,
                        "known": g.space.notna().sum(),
                        "reach": len(h),
                        "remain": (h.late >= v).sum(),
                        "losses": (h.late < 0).sum(),
                        "big": (h.late >= 0.20).sum(),
                        "mean_final": h.late.mean(),
                    }
                )
    d.export(o, "outcomes", rows)
    d.export(o, "shift", rolls)
    yearly = []
    for (pool, arm, year), g in mat.groupby(["pool", "arm", "year"]):
        yearly.append(dict(pool=pool, arm=arm, year=year, **opportunity(g)))
    d.export(o, "by_year", yearly)
    d.export(o, "roundtrips", groups)
    d.export(o, "history", stage)
    d.export(o, "space", progress)
    d.export(
        o,
        "disposition",
        full.groupby(["pool", "arm", "reason"])
        .agg(
            n=("watch", "size"),
            mature=("late", "count"),
            original_loss=("late", lambda x: (x < 0).sum()),
            original_big=("late", lambda x: (x >= 0.2).sum()),
        )
        .reset_index(),
    )
    d.export(
        o,
        "case_entries",
        full[full.pool.str.startswith("JUL")][
            [
                "pool",
                "arm",
                "watch",
                "reason",
                "entry",
                "exit",
                "late",
                "policy",
                "common",
                "delta",
            ]
        ],
    )
    part = []
    for key, g in mat.groupby(KEY):
        part.append(dict(**dict(zip(KEY, key)), **opportunity(g)))
    info = pd.DataFrame(part).rename(columns={"gate": "entry_gate"})
    z = a.merge(info, on=KEY, how="left", validate="1:1")
    z.entry_gate = z.entry_gate.fillna("unknown")
    z.loc[z.pending > 0, "band_gate"] = "unknown"
    z["screen"] = z.screen.where(z.entry_gate != "unknown") * z.entry_gate.eq("met")
    return z


def diagnostics(o):
    root = o / "eval"
    f = read(root, "forecast")
    rows = []
    for (pool, study, task, h), frame in f.groupby(
        ["pool", "study", "task", "horizon"]
    ):
        col = "OffsetZ" if study == "Price" else "OffsetI"
        g = frame[frame.target.notna()]
        valid = g["p" + col].notna() & g["q90" + col].notna()
        high = valid & (g["p" + col] > g["q90" + col])
        for tag, mask in [
            ("scored", valid),
            ("high", high),
            ("lower_half", valid & (g["p" + col] <= g["q50" + col])),
            ("not_high", valid & ~high),
            ("unscored", ~valid),
        ]:
            z = g[mask]
            rows.append(
                {
                    "pool": pool,
                    "study": study + h,
                    "task": task,
                    "segment": tag,
                    "all_n": len(frame),
                    "mature": len(g),
                    "n": len(z),
                    "positives": z.target.sum(),
                    "rate": z.target.mean(),
                    "predicted": z["p" + col].mean(),
                    "real": z.payoff.mean(),
                    "winner_mean": z.loc[z.target == 1, "payoff"].mean(),
                }
            )
    d.export(o, "tails", rows)
    for k in ["keys", "folds"]:
        d.export(
            o, "entry_alignment" if k == "keys" else k, pd.read_csv(root / (k + ".csv"))
        )


def timings(o):
    root = o / "eval"
    ref = read(root, "matched")
    costs = []
    streaks = []
    factors = []
    for (pool, arm), g in ref.groupby(["pool", "arm"]):
        for streak, z in g.groupby(g.loss_count.clip(upper=2)):
            streaks.append(
                dict(pool=pool, arm=arm, prior_losses=streak, **opportunity(z))
            )
        if arm not in c.NEW:
            continue
        for base in ["K7", "Wait1", "Wait3", "Clock" + arm[-2:]]:
            x = ref[(ref.pool == pool) & (ref.arm == base) & ref.accepted]
            b = g[g.accepted].merge(
                x, on=["pool", "code", "watch"], suffixes=("", "_b"), validate="1:1"
            )
            assert (b.original_entry == b.original_entry_b).all()
            diff = (1 + b.premium) / (1 + b.premium_b) - 1
            costs.append(
                {
                    "pool": pool,
                    "arm": arm,
                    "baseline": base,
                    "both": len(b),
                    "entered": g.accepted.sum(),
                    "reference": len(x),
                    "cheaper": (diff < -1e-10).sum(),
                    "relative": diff.mean(),
                    "median": diff.median(),
                    "premium": b.premium.mean(),
                    "base_premium": b.premium_b.mean(),
                    "at_same_exit": (b.common - b.common_b).mean(),
                    "final": (b.policy - b.policy_b).mean(),
                }
            )
    events = read(root, "events")
    for (pool, h), g in events[events.status.eq("OK") & events.late.notna()].groupby(
        ["pool", "horizon"]
    ):
        for prior, t in [("all", g), ("2plus", g[g.loss_count >= 2])]:
            rise = t.rise.eq(True)
            efficient = t.eff_v > 0
            for k, mask in [
                ("no_rise", ~rise),
                ("rise", rise),
                ("rise_weak", rise & ~efficient),
                ("rise_efficient", rise & efficient),
                ("unresolved", rise & efficient & t.repair.eq(0)),
                ("repaired", rise & efficient & t.repair.eq(1) & t.red.eq(1)),
                ("no_red", rise & efficient & t.red.eq(0)),
                ("quality", rise & efficient & t.repair.eq(1)),
            ]:
                z = t[mask]
                factors.append(
                    {
                        "pool": pool,
                        "horizon": h,
                        "prior": prior,
                        "stage": k,
                        "n": len(z),
                        "loss": (z.late < 0).sum(),
                        "loss_rate": (z.late < 0).mean(),
                        "winner": (z.late >= 0.2).sum(),
                        "original": z.late.mean(),
                        "space": z.space.mean(),
                        "locked": (~z.tradable.eq(True)).sum(),
                    }
                )
    d.export(o, "costs", costs)
    d.export(o, "streaks", streaks)
    d.export(o, "factors", factors)
    d.export(
        o,
        "coverage",
        pd.concat(
            [
                pd.read_csv(o / view / "coverage.csv").assign(view=view)
                for view in ("dev", "eval")
            ]
        ),
    )


def main(o):
    c.verify(o)
    root = o / "eval"
    inference = pd.read_csv(o / "report/inference.csv")
    assert len(inference) == 3 * (c.FAMILY - 4) and inference.formal_p.eq(1).all()
    timings(o)
    a = details(o, screen(root))
    # Post-hoc audits only. Keep the registered estimates and trading rules intact.
    origin = a[(a.pool == "ORIG") & a.arm.isin(c.NEW)]
    industry = []
    for (arm, sector), s in origin.groupby(["arm", "sector"]):
        remaining = origin[(origin.arm == arm) & (origin.sector != sector)]
        industry.append(
            {
                "arm": arm,
                "sector": sector,
                "n": len(s),
                "mean_log_diff": s.log_k.mean(),
                "remaining_log_diff": remaining.log_k.mean(),
                "above_k7": (s.log_k > 0).sum(),
                "capture_difference": s.cap_diff.mean(),
            }
        )
    d.export(o, "industries", industry)
    winners = []
    paired = read(root, "matched")
    for (pool, arm), s in paired[paired.arm.isin(c.NEW)].groupby(["pool", "arm"]):
        w = s[s.late >= 0.20]
        for reason, sub in w.groupby("reason"):
            winners.append(
                {
                    "pool": pool,
                    "arm": arm,
                    "reason": reason,
                    "n": len(sub),
                    "kept": (sub.policy >= 0.20).sum(),
                    "below_by_price": (
                        sub.accepted & (sub.common < 0.2) & (sub.policy < 0.2)
                    ).sum(),
                    "below_by_exit": ((sub.common >= 0.2) & (sub.policy < 0.2)).sum(),
                    "original": sub.late.sum(),
                    "same_exit": sub.common.sum(min_count=len(sub)),
                    "realized": sub.policy.sum(min_count=len(sub)),
                }
            )
    d.export(o, "winners", winners)
    periods(o, a)
    a.to_parquet(root / "reviews.parquet", index=False)
    summary(o, a)
    diagnostics(o)
    z = json.loads((root / "identity.json").read_bytes())
    z.update(
        status="INCONCLUSIVE",
        protocol_state="DRAFT_NOT_LOCKED",
        new_natural_oos=0,
        planned=c.FAMILY,
        registered=c.FAMILY - 4,
        estimated=int(inference[inference.width == 60].effect.notna().sum()),
        formal_pass=0,
        dev_lock=c.sha(o / "report/lock.json"),
        private={p.name: c.sha(p) for p in sorted(root.iterdir())},
        aggregates={
            p.name: c.sha(p)
            for p in sorted((o / "report").iterdir())
            if p.name != "audit.json"
        },
    )
    d.save(o / "report/audit.json", z)
    print(
        "single accounts",
        len(a),
        "privacy-safe outputs",
        len(z["aggregates"]),
        "audit",
        c.sha(o / "report/audit.json"),
    )


if __name__ == "__main__":
    assert __debug__
    main(Path(sys.argv[1]))

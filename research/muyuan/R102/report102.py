"""Single-security diagnostics. Only distributions, checksums and requested MY examples are public."""

import json
import sys
from pathlib import Path

import data102 as c
import numpy as np
import pandas as pd
from attribute102 import KEY, read
from data102 import d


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
    for arm in ["K7", "E", "Early", "Path", "Direct"]:
        v = z.loc[z.arm == arm, k + ["net", "dd", "major_capture"]]
        z = z.merge(
            v.rename(
                columns={x: arm + "_" + x for x in ["net", "dd", "major_capture"]}
            ),
            on=k,
            validate="m:1",
        )
    ref = z[
        ["hold", "equal", "E_net", "K7_net", "Early_net", "Path_net", "Direct_net"]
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
        for label, part in [("all", tr), ("repurchase", tr[tr.added])]:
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
            "rebuys": g.rebuys.sum(),
            "profitable_rebuys": g.rebuy_wins.sum(),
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
                "rebuys",
                "rebuy_gain",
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
        t[["pool", "arm", "signal", "entry", "exit", "held", "ret", "yuan", "added"]],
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
                "rebuys",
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


def diagnostics(o):
    root = o / "eval"
    t = read(root, "matched")
    rows = []
    for (pool, arm, band), r in t.groupby(["pool", "arm", "band"]):
        g = r[r.decision]
        h = g[g.reentered]
        rows.append(
            {
                "pool": pool,
                "arm": arm,
                "band": band,
                "n": len(r),
                "decisions": len(g),
                "K7_sum": r.late.sum(),
                "policy_sum": r.policy.sum(),
                "retention": r.policy.sum() / r.late.sum()
                if r.late.sum() > 1e-12
                else np.nan,
                "update": g.delta.mean(),
                "vs_early": g.vs_early.mean(),
                "better": (g.delta > 1e-12).sum(),
                "worse": (g.delta < -1e-12).sum(),
                "reentered": len(h),
                "repeated_loss": h.repeated_loss.sum(),
                "reentry_better_than_early": (h.vs_early > 1e-12).sum(),
                "reentry_vs_early": h.vs_early.mean(),
                "reentry_vs_K7": h.delta.mean(),
            }
        )
    d.export(o, "roundtrips", rows)
    f = read(root, "forecast")
    rows = []
    for (pool, study, task), frame in f.groupby(["pool", "study", "task"]):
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
                    "study": study,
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
    v = read(root, "choices")
    keys = ["pool", "code", "watch", "arm"]
    u = (
        v[v.task == "U10"][keys + ["vote"]]
        .rename(columns={"vote": "u"})
        .merge(
            v[v.task == "K20"][keys + ["vote"]].rename(columns={"vote": "k"}),
            on=keys,
            how="left",
            validate="1:1",
        )
    )
    u["action"] = np.select(
        [(u.u == 1) | (u.k == 1), u.u.isna() & u.k.isna()],
        ["protect", "missing_keep"],
        default="sell",
    )
    u = u.merge(
        f[(f.study == "Price") & (f.task == "U10")][
            ["pool", "code", "watch", "payoff", "target"]
        ],
        on=["pool", "code", "watch"],
        validate="m:1",
    )
    d.export(
        o,
        "votes",
        u.groupby(["pool", "arm", "action"])
        .agg(
            n=("watch", "size"),
            mature=("payoff", "count"),
            positive=("target", "sum"),
            mean_delta=("payoff", "mean"),
        )
        .reset_index(),
    )
    for k in ["keys", "folds"]:
        d.export(
            o, "entry_alignment" if k == "keys" else k, pd.read_csv(root / (k + ".csv"))
        )


def main(o):
    c.verify(o)
    root = o / "eval"
    a = screen(root)
    periods(o, a)
    a.to_parquet(root / "reviews.parquet", index=False)
    summary(o, a)
    diagnostics(o)
    z = json.loads((root / "identity.json").read_bytes())
    z.update(
        status="INCONCLUSIVE",
        protocol_state="DRAFT_NOT_LOCKED",
        new_natural_oos=0,
        planned=292,
        computed=288,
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

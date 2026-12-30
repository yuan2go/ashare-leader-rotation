"""Match every locked entry and separately evaluate the counterfactuals at each close."""

import data101 as c
import numpy as np
import pandas as pd
from data101 import d

KEY = ["pool", "code", "watch"]


def ratio(a, b):
    return a / b if b > 0 else np.nan


def predictions(o):
    root = o / "eval"
    events = pd.read_parquet(root / "events.parquet")
    scores = pd.read_parquet(root / "forecast.parquet")
    scores["p"] = scores.pOffsetZ.fillna(scores.pOffsetI)
    scores["breakeven"] = scores.loss / (scores.gain + scores.loss).replace(0, np.nan)
    scores["old_cut"] = -scores.nonpos / (scores.pos - scores.nonpos)
    q = scores.merge(
        events[
            KEY
            + [
                "stamp",
                "above",
                "reclaimed",
                "early",
                "late",
                "space",
                "adverse",
                "bounce",
                "support",
                "sale",
                "sale7",
            ]
        ],
        on=KEY + ["stamp"],
        validate="m:1",
    )
    q.to_parquet(root / "updates.parquet", index=False)
    case = q[q.pool.str.startswith("JUL")]
    d.export(
        o,
        "case_forecast",
        case[
            [
                "pool",
                "watch",
                "stamp",
                "step",
                "above",
                "reclaimed",
                "support",
                "bounce",
                "p",
                "pos",
                "nonpos",
                "gain",
                "loss",
                "old_cut",
                "breakeven",
                "fixed",
                "ev",
                "direct",
                "early",
                "late",
                "delta",
                "space",
                "adverse",
                "full",
            ]
        ],
    )
    summary = []
    out = []
    for (pool, task, study), f in q.groupby(["pool", "task", "study"]):
        g = f.dropna(subset=["delta", "p"]).sort_values(["p", "i", "code"])
        groups = [("all", g), ("sell", g[g.ev <= 0]), ("hold", g[g.ev > 0])]
        groups += [
            (f"Q{j}", g.iloc[rows])
            for j, rows in enumerate(np.array_split(np.arange(len(g)), 5), 1)
        ]
        for bucket, t in groups:
            win = t.delta > 0
            summary.append(
                {
                    "pool": pool,
                    "task": task,
                    "study": study,
                    "bucket": bucket,
                    "n": len(t),
                    "wins": win.sum(),
                    "p": t.p.mean(),
                    "actual": win.mean(),
                    "gain": t.gain.mean(),
                    "hit_gain": t.loc[win, "gain"].mean(),
                    "real_gain": t.loc[win, "delta"].mean(),
                    "loss": t.loss.mean(),
                    "hit_loss": t.loc[~win, "loss"].mean(),
                    "real_loss": -t.loc[~win, "delta"].mean(),
                    "old": t.fixed.mean(),
                    "ev": t.ev.mean(),
                    "direct": t.direct.mean(),
                    "truth": t.delta.mean(),
                    "sign_accuracy": ((t.ev > 0) == win).mean(),
                    "mae": (t.ev - t.delta).abs().mean(),
                    "underpowered": sum(~t.full),
                }
            )
    d.export(o, "calibration", summary)
    for (pool, step), f in events.groupby(["pool", "step"]):
        g = f.dropna(subset=["delta"])
        h = f.dropna(subset=["space"])
        out.append(
            dict(
                pool=pool,
                step=step,
                alive=len(f),
                recovered=f.reclaimed.sum(),
                above=f.above.sum(),
                mature=len(g),
                positive=sum(g.delta > 0),
                mean=g.delta.mean(),
                median=g.delta.median(),
                loss=-g.loc[g.delta <= 0, "delta"].mean(),
                gain=g.loc[g.delta > 0, "delta"].mean(),
                window=len(h),
                peak=h.space.mean(),
                adverse=h.adverse.mean(),
                **{f"up{k}": sum(h.space >= k / 100 - 1e-12) for k in [5, 10, 15]},
                **{f"down{k}": sum(h.adverse >= k / 100 - 1e-12) for k in [5, 10, 15]},
            )
        )
    d.export(o, "update_distribution", out)
    return events, q


def match(o, events, q):
    root = o / "eval"
    anchor = pd.read_parquet(o.parents[1] / "R100/v1/eval/paired.parquet")
    names = [
        "pool",
        "code",
        "sector",
        "watch",
        "entry",
        "serial",
        "band",
        "low",
        "high",
        "order",
        "x_date",
        "d_date",
        "sale5",
        "sale7",
        "early",
        "late",
        "delta",
        "shared_peak",
        "space",
        "remaining",
    ]
    base = anchor[anchor.arm == "K7"][names]
    reference = anchor[anchor.arm == "Path"][KEY + ["selected", "chosen_exit", "wait"]]
    tx = pd.read_parquet(root / "trades.parquet").query('scene=="normal"')
    choices = pd.read_parquet(root / "choices.parquet")
    action = choices[~choices.wait].sort_values("j").drop_duplicates(KEY + ["arm"])
    paths = {
        key: g.sort_values("step").to_dict("records")
        for key, g in events.groupby(KEY, sort=False)
    }
    seen = events[events.above == 1].groupby(KEY).step.min().rename("first_back")
    base = base.merge(seen, on=KEY, how="left", validate="1:1")
    base = base.merge(
        reference.rename(
            columns={
                "selected": "path",
                "chosen_exit": "path_date",
                "wait": "path_wait",
            }
        ),
        on=KEY,
        validate="1:1",
    )
    scores = q[q.step == 0].set_index(KEY + ["study"])
    exits = {
        tuple(x[k] for k in KEY + ["arm"]): x["step"] for x in action.to_dict("records")
    }
    assert len(paths) == sum(base.order == "X_first")
    paired = []
    for arm in ["Early", "K7", "Path", *c.NEW]:
        z = base[~base.pool.str.startswith("JUL")] if arm == "Lake" else base
        records = []
        for r in z.to_dict("records"):
            key = tuple(r[k] for k in KEY)
            seq = paths.get(key, [])
            how = "shared"
            step = None
            if seq:
                if arm == "Early":
                    step = 0
                elif arm == "Path":
                    step = None if r["path_wait"] else 0
                elif arm == "K7":
                    pass
                elif arm in ["R1", "R2", "R3"]:
                    h = int(arm[1])
                    if r["first_back"] <= h:
                        how = "recovered"
                    elif len(seq) > h:
                        step = h
                        how = "timeout"
                    else:
                        how = "D_first" if pd.notna(r["d_date"]) else "censored"
                else:
                    step = exits.get(key + (arm,))
                if how == "shared":
                    how = "D" if step is None else "sell"
            point = seq[int(step)] if step is not None else None
            records.append(
                {
                    "arm": arm,
                    "trigger": how,
                    "sell_step": step,
                    "signal_exit": point["stamp"] if point else r["d_date"],
                    "chosen_exit": point["sale"] if point else r["sale7"],
                    "selected": point["early"] if point else r["late"],
                }
            )
        frame = pd.concat([z.reset_index(drop=True), pd.DataFrame(records)], axis=1)
        # Include the original decision forecast even when the policy subsequently changes.
        if arm in ["Dynamic", "Refresh", "Direct", "Lake", "Path"]:
            use = scores.xs("Lake" if arm == "Lake" else "Price", level="study")
            frame = frame.merge(
                use[["p", "ev", "gain", "loss", "direct", "fixed", "breakeven"]],
                on=KEY,
                how="left",
                validate="1:1",
            )
        act = tx[tx.arm == arm].copy()
        act["capital"] = 1 + act.groupby(["pool", "code"]).pnl.cumsum() - act.pnl
        act["actual_return"] = act.pnl / act.capital
        k = ["pool", "code", "entry"]
        frame = frame.merge(
            act[k + ["exit", "held", "pnl", "peak", "actual_return"]],
            on=k,
            validate="1:1",
        )
        assert len(frame) == len(act) == len(z)
        assert frame.exit.fillna("").equals(frame.chosen_exit.fillna("")), arm
        test = frame[(frame.code != d.L.MY) & frame.exit.notna()]
        np.testing.assert_allclose(test.selected, test.actual_return, rtol=0, atol=2e-9)
        frame["sell_step"] = pd.to_numeric(frame.sell_step).astype(float)
        paired.append(frame)
    t = pd.concat(paired, ignore_index=True)
    t.to_parquet(root / "paired.parquet", index=False)
    return t


def summarize(o):
    root = o / "eval"
    events, q = predictions(o)
    t = match(o, events, q)
    sizes = pd.read_parquet(root / "members.parquet").groupby("pool").size()
    cohorts = []
    gates = []
    impact = []
    recovery = []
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

        f = q[q.order == "X_first"]
        for period, z in [("all", f), *f.groupby(f.x_date.str[:4])]:
            both = z.dropna(subset=["delta", "selected"])
            gap = both.selected - both.early
            rel = both.selected - both.late
            locked = both.early > 0
            impact.append(
                dict(
                    pool=pool,
                    arm=arm,
                    period=period,
                    n=len(z),
                    paired=len(both),
                    pending=len(z) - len(both),
                    **{"day" + str(i): sum(both.sell_step == i) for i in range(4)},
                    waitD=both.sell_step.isna().sum(),
                    vs_early=gap.mean(),
                    vs_7=rel.mean(),
                    vs_path=(both.selected - both.path).mean(),
                    locked=locked.sum(),
                    flip=sum(locked & (both.selected < 0)),
                    saved=rel.clip(lower=0).sum(),
                    missed=-rel.clip(upper=0).sum(),
                    missed_early=-gap.clip(upper=0).sum(),
                    extra_early=gap.clip(lower=0).sum(),
                    beats_early=sum(gap > 0),
                    beats_7=sum(rel > 0),
                )
            )
        if arm in ["R1", "R2", "R3"]:
            for group, z in [("all", f), *f.groupby("trigger")]:
                both = z.dropna(subset=["selected", "delta"])
                gap = both.selected - both.early
                recovery.append(
                    {
                        "pool": pool,
                        "arm": arm,
                        "outcome": group,
                        "n": len(z),
                        "paired": len(both),
                        "positive": sum(gap > 0),
                        "advantage": gap.mean(),
                        "median": gap.median(),
                        "vs_7": (both.selected - both.late).mean(),
                        "capture": gap.clip(lower=0).sum(),
                        "waiting_cost": -gap.clip(upper=0).sum(),
                        "flip": sum((both.early > 0) & (both.selected < 0)),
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

    for name, records in [
        ("decisions", impact),
        ("bands", frame),
        ("conditions", gates),
        ("recovery", recovery),
    ]:
        d.export(o, name, records)
    for name in ["keys", "folds"]:
        d.export(
            o,
            "buy_alignment" if name == "keys" else name,
            pd.read_csv(root / (name + ".csv")),
        )
    case = t[t.pool.str.startswith("JUL")]
    d.export(
        o,
        "case_choices",
        case[
            [
                "pool",
                "arm",
                "entry",
                "x_date",
                "d_date",
                "first_back",
                "trigger",
                "sell_step",
                "signal_exit",
                "exit",
                "early",
                "selected",
                "late",
                "actual_return",
                "pnl",
            ]
        ],
    )

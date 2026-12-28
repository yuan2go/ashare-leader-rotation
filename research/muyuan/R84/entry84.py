"""Paired entry clocks. No trade means a zero opportunity return, not a dropped row."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data84 import END, MY, RULES, SPLIT, compile_events, read_inputs, sha
from fit84 import verify
from score83 import table


def paths(panels, ev):
    records = []
    for x in ev.to_dict("records"):
        code = x["code"]
        my = code == MY
        g = panels[code]
        s = int(x["s"])
        c = g.close.to_numpy()
        o = g.open.to_numpy()
        low = c[int(x["low"])]
        flag = x["watch_i"] >= SPLIT and x["watch_i"] < END
        if not (my or flag):
            continue
        cut = len(g) if my else int(g.i.searchsorted(END))
        mature = s + 20 < cut
        base = o[s + 1] if s + 1 < cut else np.nan
        for k in RULES:
            delay = x[k]
            signal = int(s + delay) if pd.notna(delay) else None
            horizon = {"I": 0, "W1": 1, "W3": 3}.get(k, 5)
            # At a boundary no future reason is disclosed.
            reason = "no_pattern"
            if s + horizon >= cut:
                reason = "censored"
            if pd.notna(x["ended"]) and x["ended"] <= horizon and x["ended"] + s < cut:
                reason = x["stop"]
            if signal is not None and signal < cut:
                reason = "ordered"
                if signal + 1 >= cut:
                    reason = "censored"
            else:
                signal = None
            entry = signal + 1 if reason == "ordered" else None
            blocked = bool(g.loc[entry, "blocked"]) if entry is not None else False
            if blocked:
                reason = "blocked"
            filled = entry is not None and not blocked
            row = {
                "code": code,
                "serial": x["serial"],
                "watch": x["watch"],
                "anchor": x["anchor"],
                "year": x["watch"][:4],
                "eval_period": flag and x["ready"] < END,
                "rule": k,
                "signal": g.loc[signal, "dt"] if signal is not None else "",
                "delay": signal - s if signal is not None else np.nan,
                "reason": reason,
                "retest": g.loc[int(s + x["dip"]), "dt"]
                if pd.notna(x["dip"]) and s + x["dip"] < cut
                else "",
                "order": entry is not None,
                "filled": filled,
                "entry": g.loc[entry, "dt"] if filled else "",
                "original": x["confirm"] if my else np.nan,
                "y": x["y"] if mature else np.nan,
                "persist": x["persist"] if mature else np.nan,
                "mature": mature,
                "jump": (g.i.iloc[entry] - g.i.iloc[signal] > 1) if filled else False,
            }
            if mature:
                for n in [10, 20]:
                    start = c[s + n] / base - 1
                    gross = c[s + n] / o[entry] - 1 if entry is not None else 0.0
                    end = gross if filled else 0.0
                    row.update(
                        {
                            "base" + str(n): start,
                            "raw" + str(n): gross,
                            "ret" + str(n): end,
                            "cost" + str(n): max(start - end, 0.0),
                            "saved" + str(n): max(end - start, 0.0),
                        }
                    )
                row["wait_peak"] = max(
                    0.0,
                    max(
                        c[s + 1 : entry]
                        if filled and entry > s + 1
                        else ([base] if filled else c[s + 1 : s + 21])
                    )
                    / base
                    - 1,
                )
                row["wait_gap"] = o[entry] / base - 1 if filled else np.nan
                if filled:
                    known = min(low, min(c[s:entry]))
                    row["open_break"] = int(o[entry] < low)
                    row["break_low"] = int(min(c[entry : s + 21]) < low)
                    row["break_new"] = int(min(c[entry : s + 21]) < known)
                    if entry + 19 < cut:
                        row["fixed_end"] = g.i.iloc[entry + 19]
                        row["break_equal"] = int(min(c[entry : entry + 20]) < low)
                        row["equal_ret"] = c[entry + 19] / o[entry] - 1
            records.append(row)
    return pd.DataFrame(records)


def stats(g, key):
    assert g.mature.all() and g.watch.notna().all()
    yes = g[g.filled]
    no = g[~g.filled]
    miss = no.base20.clip(lower=0).sum()
    skip = -no.base20.clip(upper=0).sum()
    z = {
        "n": len(g),
        "orders": g.order.sum(),
        "buys": len(yes),
        "blocked": (g.reason == "blocked").sum(),
        "rose": (g.reason == "rose").sum(),
        "broke": (g.reason == "broke").sum(),
        "no_pattern": (g.reason == "no_pattern").sum(),
        "true": g[key].sum(),
        "false": g[key].eq(0).sum(),
        "true_buy": yes[key].sum(),
        "false_buy": yes[key].eq(0).sum(),
        "skipped_false": no[key].eq(0).sum(),
        "missed_true": no[key].eq(1).sum(),
        "missed_persistent": no.persist.eq(1).sum(),
        "base": g.base20.mean(),
        "raw": g.raw20.mean(),
        "ret10": g.ret10.mean(),
        "ret20": g.ret20.mean(),
        "paid10": g.cost10.mean(),
        "avoided10": g.saved10.mean(),
        "paid": g.cost20.mean(),
        "avoided": g.saved20.mean(),
        "missed_gain": miss / len(g),
        "skipped_loss": skip / len(g),
        "late_cost": yes.cost20.sum() / len(g),
        "late_save": yes.saved20.sum() / len(g),
        "mean_wait_peak": g.wait_peak.mean(),
        "mean_wait_open": yes.wait_gap.mean(),
        "gaps": yes.open_break.sum(),
        "suspend_wait": yes.jump.sum(),
        "again": yes.break_low.sum(),
        "risk": yes.break_low.mean(),
        "new_low": yes.break_new.sum(),
        "risk_new": yes.break_new.mean(),
        "equal_n": yes.break_equal.count(),
        "equal_break": yes.break_equal.sum(),
        "equal_risk": yes.break_equal.mean(),
        "fixed20": yes.equal_ret.mean(),
        "conditional": yes.ret20.mean(),
        "delta": g.ret20.mean() - g.base20.mean(),
    }
    assert np.isclose(z["delta"], z["avoided"] - z["paid"])
    return z


def summarize(p):
    summaries = []
    stability = []
    matched = []
    same = []
    for label, sel in [
        ("MY_all", p.code.eq(MY)),
        ("MY_eval", p.code.eq(MY) & p.eval_period),
        ("peers", p.code.ne(MY) & p.eval_period),
    ]:
        key = "original" if label == "MY_all" else "y"
        a = p[sel & p.mature].copy()
        if label != "MY_all":
            a.loc[a.fixed_end.ge(END), ["equal_ret", "break_equal"]] = np.nan
        for k, g in a.groupby("rule", sort=False):
            summaries.append(dict(sample=label, rule=k, **stats(g, key)))
            # Stratified immediate-entry placebo, fixed year and code quotas.
            rng = np.random.default_rng(8401)
            sims = np.zeros(10000)
            for _, h in g.groupby(["code", "year"]):
                n = int(h.filled.sum())
                if not n:
                    continue
                vals = h.base20.to_numpy()
                if n == len(h):
                    sims += vals.sum()
                else:
                    draw = np.argpartition(
                        rng.random((len(sims), len(h))), n - 1, axis=1
                    )[:, :n]
                    sims += vals[draw].sum(1)
            sims /= len(g)
            matched.append(
                {
                    "sample": label,
                    "rule": k,
                    "n": len(g),
                    "selected": g.filled.sum(),
                    "observed": g.ret20.mean(),
                    "immediate_selected": g.loc[g.filled, "base20"].sum() / len(g),
                    "mean": sims.mean(),
                    "lo": np.quantile(sims, 0.025),
                    "hi": np.quantile(sims, 0.975),
                }
            )
            for field in ["year", "industry"]:
                for name, block in g.groupby(field):
                    stability.append(
                        {
                            "sample": label,
                            "rule": k,
                            "group": field,
                            "level": name,
                            "n": len(block),
                            "buys": block.filled.sum(),
                            "risk": block.break_low.mean(),
                            "delta": (block.ret20 - block.base20).mean(),
                        }
                    )
            if k in ("W1", "W3"):
                b = g[g.order]
                same.append(
                    {
                        "sample": label,
                        "rule": k,
                        "common": len(b),
                        "filled": b.filled.sum(),
                        "immediate": b.base20.mean(),
                        "delay": b.ret20.mean(),
                        "paired_delta": (b.ret20 - b.base20).mean(),
                        "pending_true": b[key].sum(),
                        "pending_false": b[key].eq(0).sum(),
                    }
                )
    return summaries, stability, matched, same


def run(ev, dest, out):
    verify(dest, "eval")
    assert (
        sha(dest / "events.parquet")
        == json.loads((dest / "inputs.json").read_bytes())["events"]
    )
    panels, rows = read_inputs(ev)
    events = pd.read_parquet(dest / "events.parquet")
    pd.testing.assert_frame_equal(events, compile_events(panels), check_exact=True)
    p = paths(panels, events)
    groups = (
        pd.read_csv("research/muyuan/R50/report/coverage.csv", dtype={"code": str})
        .set_index("code")
        .group
    )
    p["industry"] = p.code.map(groups)
    assert p.industry.notna().all()
    data = summarize(p)
    out.mkdir(exist_ok=True)
    for name, records in zip(["timing", "groups", "random", "waiting"], data):
        table(out / (name + ".csv"), records)
    my = p[p.code == MY].copy()
    assert len(my) == 140 * len(RULES)
    table(out / "cases.csv", my)
    table(
        out / "decisions.csv",
        p[p.code != MY][
            ["code", "watch", "rule", "signal", "reason", "entry", "mature", "jump"]
        ],
    )
    table(
        out / "all140.csv",
        [
            {
                "rule": k,
                "observations": len(g),
                "mature": g.mature.sum(),
                "true": int(g.original.sum()),
                "false": int((g.original == 0).sum()),
                "excluded_false": int((~g.filled & g.original.eq(0)).sum()),
                "missed_true": int((~g.filled & g.original.eq(1)).sum()),
                "bought": int(g.filled.sum()),
                "bought_true": int((g.filled & g.original.eq(1)).sum()),
                "bought_false": int((g.filled & g.original.eq(0)).sum()),
            }
            for k, g in my.groupby("rule", sort=False)
        ],
    )
    from match84 import elapsed

    elapsed(panels, events, out)
    from cash84 import accounts

    accounts(rows, events[events.code == MY], out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

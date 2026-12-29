"""Paired counterfactuals for exactly the R84 entries. Never compound event returns."""

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data85 import MY, OLD, baseline, bounds, inputs, label, rules
from fit84 import verify
from score83 import table
from trend84 import SCENES, ledger, middle, swings

ENTRIES = ["I", "W1", "C1", "W3", "C3", "W5", "C5"]
EXITS = ["X5", "X2", "X10"]
BASE = "I_X5"


def trigger(c, t, entry, stop, end):
    d = t + (0 if entry == "I" else int(entry[-1]))
    if d >= end:
        return None, "pending"
    if any(j in stop for j in range(t + 1, d + 1)):
        return None, "breach"
    if entry.startswith("C") and min(c[t + 1 : d + 1]) <= max(c[t - 10 : t]):
        return None, "lost_high"
    return d, "signal"


def mark(g, order, reason, stop, end):
    j = order + 1 if order is not None else end
    if j >= end or g.blocked.iat[j]:
        return {
            "action": reason if order is None else "pending" if j >= end else "blocked",
            "buy": None,
            "sell": None,
            "ret": 0.0,
            "runup": 0.0,
            "back": np.nan,
        }
    x = next((k + 1 for k in range(j, end) if k in stop), end)
    while x < end and not g.can_sell.iat[x]:
        x += 1
    start = g.open.iat[j]
    final = g.open.iat[x] if x < end else g.close.iat[end - 1]
    top = max(start, g.close.iloc[j:x].max())
    return {
        "action": "closed" if x < end else "open",
        "buy": g.dt.iat[j],
        "sell": g.dt.iat[x] if x < end else None,
        "ret": final / start - 1,
        "runup": top / start - 1,
        "back": max(0, 1 - final / top),
    }


def anchored(g, events, end, meta, stops):
    c, o = g.close.to_numpy(), g.open.to_numpy()
    pairs = []
    info = []
    signals = {k: set() for k in ENTRIES}
    for r in events:
        t, u = r["t"], r["u"]
        tags = dict(
            **meta,
            signal=g.dt.iat[t],
            year=g.dt.iat[t][:4],
            break_day=g.dt.iat[u] if u is not None else None,
            truth=label(c, o, t, t, "T", end),
            decline=label(c, o, t, u, "Y", end),
        )
        decisions = {k: trigger(c, t, k, stops["X5"], end) for k in ENTRIES}
        for k, (day, _) in decisions.items():
            if day is not None:
                signals[k].add(day)
        status = (
            "closed"
            if r["exit"] is not None
            else "open"
            if r["entry"] is not None
            else "pending"
            if t + 1 == end
            else "blocked"
        )
        tests = {}
        for wait in [1, 3, 5]:
            tests["holds" + str(wait)] = (
                int(min(c[t + 1 : t + wait + 1]) > max(c[t - 10 : t]))
                if t + wait < end
                else np.nan
            )
        info.append(dict(**tags, status=status, **tests))
        if status != "closed":
            continue
        original = o[r["exit"]] / o[r["entry"]] - 1
        for k, l in itertools.product(ENTRIES, EXITS):
            val = mark(g, *decisions[k], stops[l], end)
            diff = val["ret"] - original
            pairs.append(
                dict(
                    **tags,
                    arm=k + "_" + l,
                    original=original,
                    **val,
                    delta=diff,
                    miss=max(0, -diff),
                    save=max(0, diff),
                )
            )
    return signals, info, pairs


def stat(d):
    fill = d.buy.notna()
    return {
        "n": len(d),
        "buys": fill.sum(),
        "marked": d.action.eq("open").sum(),
        "wins": (d.ret > 0).sum(),
        "losses": (d.ret < 0).sum(),
        "base": d.original.mean(),
        "gross": d.ret.mean(),
        "delta": d.delta.mean(),
        "miss": d.miss.mean(),
        "save": d.save.mean(),
        "skip_gain": d.miss.where(~fill, 0.0).mean(),
        "skip_loss": d.save.where(~fill, 0.0).mean(),
        "skipped_wins": ((~fill) & (d.original > 0)).sum(),
        "skipped_losses": ((~fill) & (d.original < 0)).sum(),
        "giveback": d.back.mean(),
        "realized": d.ret.sum() / d.runup.sum() if d.runup.sum() else np.nan,
    }


def summaries(a, events, accounts, paths, closed, out):
    for name, d in [
        ("opportunities", events),
        ("pairs", a),
        ("accounts", accounts),
        ("waves", paths),
        ("trades", closed),
    ]:
        table(out / (name + ".csv"), d)
    parts = []
    for (s, k), d in a.groupby(["sample", "arm"]):
        parts.append(dict(sample=s, arm=k, field="all", value="all", **stat(d)))
        for field in ["industry", "year", "truth", "decline"]:
            for v, f in d.groupby(field):
                parts.append(dict(sample=s, arm=k, field=field, value=v, **stat(f)))
    table(out / "paired.csv", parts)
    cross = []
    for s, d in events[events.status == "closed"].groupby("sample"):
        for step in [1, 3, 5]:
            for held, f in d.groupby("holds" + str(step)):
                counts = f.truth.value_counts()
                cross.append(
                    dict(
                        sample=s,
                        day=step,
                        held=held,
                        n=len(f),
                        **{
                            k: counts.get(k, 0)
                            for k in ["sustained", "mixed", "failed", "pending"]
                        },
                    )
                )
    table(out / "confirmation.csv", cross)
    result = []
    for (s, k), d in accounts[accounts.scene == "normal"].groupby(["sample", "arm"]):
        for group in ["all"] + (list(d.industry.unique()) if s == "peers" else []):
            h = d if group == "all" else d[d.industry == group]
            waves = paths[
                (paths["sample"] == s) & (paths.arm == k) & paths.code.isin(h.code)
            ]
            trades = closed[
                (closed["sample"] == s)
                & (closed.arm == k)
                & closed.code.isin(h.code)
                & (closed.scene == "normal")
            ]
            big = waves[waves.rise >= 0.2 - 1e-12]
            result.append(
                {
                    "sample": s,
                    "arm": k,
                    "group": group,
                    "stocks": len(h),
                    "gross": h.gross.mean(),
                    "mean_dd": h.gross_dd.mean(),
                    "worst_dd": h.gross_dd.min(),
                    "invested": h.invested.mean(),
                    "trades": len(trades),
                    "losses": (trades.gross < 0).sum(),
                    "open": h.open.sum(),
                    "realized": trades.gross.sum() / trades.runup.sum()
                    if trades.runup.sum()
                    else np.nan,
                    "giveback": trades.giveback.mean(),
                    "waves": len(waves),
                    "cover": waves.cover.mean(),
                    "big": len(big),
                    "big_cover": big.cover.mean(),
                    "half": (big.cover >= 0.5).sum(),
                    "signed_share": np.average(big.signed, weights=big.width)
                    if len(big)
                    else np.nan,
                    "equity": h.equity.mean(),
                    "net": h.net.mean(),
                    "dd": h.dd.mean(),
                }
            )
    table(out / "summary.csv", result)


def audit(a, accounts, paths, closed, legacy):
    old = pd.read_csv(OLD / "report/trend_trades.csv", dtype={"code": str}).query(
        "arm=='B10' and scene=='normal'"
    )
    x = a[a.arm == BASE]
    assert len(x[x["sample"] == "peers"]) == 745 and np.allclose(x.ret, x.original)

    def match(new, old, key, cols):
        z = new.merge(old, on=key, validate="1:1", suffixes=("_new", "_old"))
        assert len(z) == len(new) == len(old)
        for col in cols:
            np.testing.assert_allclose(
                z[col + "_new"], z[col + "_old"], rtol=1e-8, atol=1e-9, equal_nan=True
            )

    key = ["sample", "code"]
    match(
        x.rename(columns={"buy": "entry", "sell": "exit", "ret": "gross"}),
        old,
        key + ["entry", "exit"],
        ["gross"],
    )
    match(
        closed.query("arm==@BASE and scene=='normal'"),
        old,
        key + ["entry", "exit"],
        ["gross", "giveback", "held", "net"],
    )
    ref = pd.read_csv(OLD / "report/trend_accounts.csv", dtype={"code": str}).query(
        "arm=='B10'"
    )
    keys = ["gross", "gross_dd", "open", "equity", "dd", "invested", "closed"]
    match(
        accounts.query("arm==@BASE and scene!='delay'"),
        ref[ref.scene != "delay"],
        key + ["scene"],
        keys,
    )
    match(
        legacy,
        ref,
        key + ["scene"],
        ["gross", "gross_dd", "open", "equity", "dd", "invested", "closed"],
    )
    for t in pd.read_csv(OLD / "report/middle.csv").query("arm=='B10'").itertuples():
        w = paths[(paths["sample"] == t.sample) & (paths.arm == BASE)]
        if t.group == "big":
            w = w[w.rise >= 0.2 - 1e-12]
        assert (
            len(w) == t.waves
            and np.isclose(w.cover.mean(), t.mean_cover)
            and np.isclose(np.average(w.signed, weights=w.width), t.signed_share)
        )


def run(ev, dest):
    verify(dest, "eval")
    out = dest / "report"
    panels, rows, locked = inputs(ev)
    lock = json.loads((dest / "inputs.json").read_bytes())
    assert all(lock[k] == v for k, v in locked.items())
    industries = (
        pd.read_csv(OLD.parent / "R50/report/coverage.csv", dtype={"code": str})
        .set_index("code")
        .group
    )
    accounts, closed, paths, pairs, events = [], [], [], [], []
    legacy = []
    for code, g in panels.items():
        c, o = g.close.to_numpy(), g.open.to_numpy()
        my = code == MY
        all_breakouts, stops = rules(c)
        for sample in ["MY_all", "MY_eval"] if my else ["peers"]:
            begin, end = (0, len(c)) if sample == "MY_all" else bounds(g)
            meta = {"sample": sample, "code": code, "industry": industries[code]}
            # R84 re-evaluates flatness on its delayed path, R85 holds opportunities fixed.
            for scene in SCENES if my else ["normal"]:
                _, stats, _ = ledger(
                    g,
                    rows if my else None,
                    begin,
                    end,
                    "B10",
                    all_breakouts,
                    stops["X5"],
                    scene,
                )
                legacy.append(dict(**meta, scene=scene, **stats))
            original = baseline(g, begin, end)
            signals, info, p = anchored(g, original, end, meta, stops)
            pairs.extend(p)
            events.extend(info)
            turns = swings(c[:end])
            for arm in ["HOLD"] + [k + "_" + l for k in ENTRIES for l in EXITS]:
                k, l = arm.split("_") if arm != "HOLD" else ("I", "X5")
                for scene in SCENES if my else ["normal"]:
                    held, stats, trades = ledger(
                        g,
                        rows if my else None,
                        begin,
                        end,
                        arm,
                        signals[k],
                        stops[l],
                        scene,
                    )
                    tag = dict(**meta, arm=arm, scene=scene)
                    accounts.append(dict(**tag, **stats))
                    for z in trades:
                        start, finish = np.searchsorted(
                            g.dt.to_numpy(), [z["entry"], z["exit"]]
                        )
                        runup = max(0, c[start:finish].max() / o[start] - 1)
                        closed.append(dict(**tag, **z, runup=runup))
                    if scene != "normal":
                        continue
                    for (a, _, kind), (b, final, _) in itertools.pairwise(turns):
                        if kind != "low" or a < begin or final >= end:
                            continue
                        w, cov, share = middle(c, o, held, a, b)
                        paths.append(
                            dict(
                                **meta,
                                arm=arm,
                                low=g.dt.iat[a],
                                high=g.dt.iat[b],
                                rise=c[b] / c[a] - 1,
                                width=w,
                                cover=cov,
                                signed=share,
                            )
                        )
    a, events, accounts, paths, closed = map(
        pd.DataFrame, [pairs, events, accounts, paths, closed]
    )
    legacy = pd.DataFrame(legacy)
    audit(a, accounts, paths, closed, legacy)
    table(out / "legacy.csv", legacy)
    summaries(a, events, accounts, paths, closed, out)
    print(len(a), "paired rows", len(accounts), "accounts", len(paths), "waves x arms")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

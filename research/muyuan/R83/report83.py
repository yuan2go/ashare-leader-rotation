"""Public aggregates and derived dates only. Private scores stay outside git."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data83 import END, LAYERS, MY, SPLIT, START, TRACK, save, sha
from fit83 import ARMS, enough, train, verify
from scipy.special import logit
from score83 import infer, signals, table


def auc(y, x):
    pos = y == 1
    n = int(pos.sum())
    return (
        (pd.Series(x).rank().to_numpy()[pos].sum() - n * (n + 1) / 2)
        / (n * (len(y) - n))
        if 0 < n < len(y)
        else np.nan
    )


def compare(g, fields, base):
    records = []
    for col in fields:
        a = g[[col, "outcome"]].dropna()
        t = a.loc[a.outcome == 1, col]
        f = a.loc[a.outcome == 0, col]
        records.append(
            dict(
                **base,
                factor=col,
                n_true=len(t),
                n_false=len(f),
                mean_true=t.mean(),
                mean_false=f.mean(),
                median_true=t.median(),
                median_false=f.median(),
                auc=auc(a.outcome.to_numpy(), a[col]),
            )
        )
    return records


def describe(panel, tables, d):
    a = panel[panel.code == MY].reset_index(drop=True)
    ev = a[a.attempt == 1].copy()
    ev["outcome"] = ev.confirm
    ev["watch"] = ev.dt
    ev["anchor"] = a.dt.iloc[ev["at"].astype(int)].to_numpy()
    ev["settle"] = a.dt.iloc[ev.resolved.astype(int)].to_numpy()
    ev["delay"] = ev.index - ev["at"]
    ev["wait"] = ev.resolved - ev.index
    ev["after"] = np.where(
        ev.y.isna(),
        "censored",
        np.where(ev.y == 1, "hit", np.where(ev.wait > 20, "timeout", "break")),
    )
    ev["minute"] = ev.A.notna()
    ev["flow"] = ev.large.notna()
    ev["period"] = np.select(
        [ev.i < START, ev.i < SPLIT, ev.i < END],
        ["early", "dev", "eval"],
        default="later",
    )
    for k in ["FIXED_ONLY", "REVISED_PROXY"]:
        g = d[(d.layer == k) & (d.code == MY) & d.task.eq("attempt")].set_index(
            "i", drop=False
        )
        for key in ["B", "Z", "J"]:
            alarm = signals(g, key)[0] if len(g) else []
            ev[k + "_" + key] = ev.i.map(
                pd.Series(
                    np.where(
                        g[key].isna(), "uncalibrated", np.where(alarm, "alarm", "quiet")
                    ),
                    index=g.index,
                )
            ).fillna("outside")
    tables["cases"] = ev[
        [
            "serial",
            "period",
            "anchor",
            "watch",
            "delay",
            "bounce",
            "settle",
            "wait",
            "confirm",
            "after",
            "persist",
            "r10_open",
            "r20_open",
            "worst",
            "minute",
            "flow",
            *[c for c in ev if c.startswith(LAYERS)],
        ]
    ]
    paths = []
    for (group, status), g in ev.groupby(["outcome", "after"]):
        paths.append(
            {
                "true": int(group),
                "status": status,
                "n": len(g),
                "delay": g.delay.median(),
                "wait": g.wait.median(),
                "up10": (g.r10_open > 0).sum(),
                "up20": (g.r20_open > 0).sum(),
                "both": ((g.r10_open > 0) & (g.r20_open > 0)).sum(),
                "persist": g.persist.sum(),
                "n20": g.r20_open.count(),
                "r10": g.r10_open.mean(),
                "r20": g.r20_open.mean(),
                "worst": g.worst.mean(),
            }
        )
    tables["paths"] = paths
    comp = []
    for j in [-5, -3, -1, 0, 1, 3, 5, "watch"]:
        idx = ev.index if j == "watch" else ev["at"].to_numpy(int) + j
        q = a.reindex(idx).reset_index(drop=True)
        q["outcome"] = ev.confirm.to_numpy()
        comp += compare(q, TRACK, {"sample": "MY_all", "offset": j})
        if j != "watch" and j >= 0:
            comp += compare(
                q[np.asarray(idx) < ev.resolved.to_numpy()],
                TRACK,
                {"sample": "MY_unresolved", "offset": j},
            )
    for label, g in [
        ("MY_complete", ev.dropna(subset=TRACK)),
        ("MY_dev", ev[ev.period == "dev"]),
        ("MY_eval", ev[ev.period == "eval"]),
    ]:
        comp += compare(g, TRACK, {"sample": label, "offset": "watch"})
    v = panel[
        (panel.code != MY)
        & panel.attempt.eq(1)
        & panel.i.ge(SPLIT)
        & panel.y_end.lt(END)
    ].copy()
    v["outcome"] = v.y
    comp += compare(v, TRACK, {"sample": "peers_Y20", "offset": "watch"})
    tables["factors"] = comp


def measures(g, key):
    a = g[key].to_numpy()
    ok = g.target.notna().to_numpy() & np.isfinite(a)
    alert, hit, blocked = signals(g, key)
    indices = np.where(ok & alert)[0]
    false = indices[~hit[indices]]
    return {
        "ok": ok,
        "indices": indices,
        "false": false,
        "hit": hit,
        "alert": alert,
        "blocked": blocked,
    }


def ratio(x, y):
    return x / y if y else np.nan


def evaluation(group, arms):
    summary = []
    cal = []
    matched = []
    alarms = []
    stability = []
    clock = group.task.iloc[0].startswith("clock")
    available = group[group.B.notna() & group.target.notna()]
    if available.empty:
        return summary, cal, matched, alarms, stability
    ref = ((available.B - available.target) ** 2).mean()
    for key in arms:
        b = available[key].to_numpy()
        y = available.target.to_numpy()
        assert np.isfinite(b).all()
        loss = np.mean((b - y) ** 2)
        bias, slope = (
            train(
                np.c_[np.ones(len(b)), logit(np.clip(b, 1e-8, 1 - 1e-8))],
                y,
                penalty=0.00001,
            )
            if enough(y)
            else [np.nan] * 2
        )
        for q, h in available.groupby(np.floor(available[key] * 10)):
            cal.append(
                {
                    "arm": key,
                    "bin": int(q),
                    "n": len(h),
                    "mean": h[key].mean(),
                    "observed": h.target.mean(),
                }
            )
        hits = fp = pending = blocked = total = good_b = good_k = budget = early = (
            at
        ) = late = persist = npath = 0
        r10 = []
        r20 = []
        for code, g in group.groupby("code"):
            a = measures(g, key)
            z = measures(g, "B")
            n = min(len(a["false"]), len(z["false"]))
            budget += n

            def equal(obj, n=n):
                return int(obj["hit"][: obj["false"][n - 1] + 1].sum()) if n else 0

            good_b += equal(z)
            good_k += equal(a)
            idx = a["indices"]
            ids = np.flatnonzero(a["hit"])
            hits += len(ids)
            fp += len(a["false"])
            pending += int(a["alert"].sum() - len(idx))
            blocked += a["blocked"]
            pos = g[a["ok"] & g.target.eq(1)]
            total += pos.event.nunique() if clock else len(pos)
            if clock:
                v = g.iloc[ids]
                delta = v.i - v.event
                early += (delta < 0).sum()
                at += (delta == 0).sum()
                late += (delta > 0).sum()
                assert delta.abs().le(3).all()
            else:
                path = g.iloc[idx]
                persist += int(path.persist.sum())
                npath += path.persist.count()
                r10.extend(path.r10_open.dropna())
                r20.extend(path.r20_open.dropna())
            for j in idx:
                row = g.iloc[j]
                alarms.append(
                    {
                        "code": code,
                        "arm": key,
                        "date": row["dt"],
                        "hit": int(a["hit"][j]),
                        "offset": int(row.i - row.event)
                        if clock and a["hit"][j]
                        else np.nan,
                        "event_i": int(row.event) if clock and a["hit"][j] else np.nan,
                    }
                )
        summary.append(
            {
                "arm": key,
                "n": len(y),
                "positive_rows": y.sum(),
                "events": total,
                "hits": hits,
                "miss": total - hits,
                "false": fp,
                "pending": pending,
                "blocked": blocked,
                "early": early,
                "on": at,
                "late": late,
                "precision": ratio(hits, hits + fp),
                "recall": ratio(hits, total),
                "brier": loss,
                "gain_pct": 100 * (1 - loss / ref),
                "auc": auc(y, b),
                "intercept": bias,
                "slope": slope,
                "persistent": persist,
                "paths": npath,
                "r10": np.mean(r10) if r10 else np.nan,
                "r20": np.mean(r20) if r20 else np.nan,
            }
        )
        matched.append(
            {"arm": key, "false": budget, "base": good_b, "candidate": good_k}
        )
        for col in ["year", "sector"]:
            for v, h in available.groupby(col):
                base = np.mean((h.B - h.target) ** 2)
                gain = 100 * (1 - np.mean((h[key] - h.target) ** 2) / base)
                stability.append(
                    {
                        "arm": key,
                        "group": col,
                        "value": v,
                        "n": len(h),
                        "gain_pct": gain,
                    }
                )
    return summary, cal, matched, alarms, stability


def shifts(g):
    # Synchronous shifts of every stock's incremental residual correction relative to the dated price baseline.
    a = g[g.target.notna() & g.B.notna()]
    if a.empty:
        return []

    def grid(x):
        return (
            a.assign(v=x)
            .pivot(index="i", columns="code", values="v")
            .reindex(range(SPLIT, END))
            .fillna(0)
            .to_numpy()
        )

    mask = grid(1).astype(bool)
    delta = grid(a.Z - a.B)
    residual = grid(a.target - a.B)
    # Shift by common market days, including days with no observation. Report overlap.
    rows = []
    for j in range(END - SPLIT):
        use = mask & np.roll(mask, j, axis=0)
        e = residual[use]
        q = np.roll(delta, j, axis=0)[use]
        rows.append(
            {
                "offset": j,
                "overlap": len(q),
                "gain_pct": 100 * ratio(np.sum(2 * e * q - q * q), np.sum(e * e)),
            }
        )
    return rows


def report(dest, out):
    verify(dest, "eval")
    out.mkdir(parents=True, exist_ok=True)
    assert not list(out.iterdir())
    p = pd.read_parquet(dest / "panel.parquet")
    d = pd.read_parquet(dest / "eval.parquet").sort_values(["code", "i"])
    assert not d.duplicated(["code", "i", "layer", "task"]).any()
    dfs = {}
    describe(p, dfs, d)
    dfs["tests"], dfs["deletions"] = infer(d)
    dfs["power"] = pd.read_csv(dest / "power.csv")
    dfs["folds"] = pd.concat(
        [
            pd.read_csv(dest / (s + "_folds.csv"), dtype={"code": str})
            for s in ["dev", "eval"]
        ]
    )
    dfs["coverage"] = []
    # Full denominator only requires realized waves, no score availability.
    for code, g in p.groupby("code"):
        f = g[g.i.ge(SPLIT) & g.i.lt(END)]
        mat = f[f.near_end.lt(END)]
        bottom = mat[mat.bottom.eq(1) & mat.pre_age.le(60)]
        dfs["coverage"].append(
            {
                "code": code,
                "original": len(g),
                "minute": g.A.count(),
                "money": g.large.count(),
                "eval": len(f),
                "attempts": f.attempt.sum(),
                "mature": f.y_end.lt(END).sum(),
                "direct": f.direct.sum(),
                "confirmed": (
                    (f.bottom == 1) & (f.index + f.pre_age <= f.index[-1])
                ).sum(),
                "clock_den": len(bottom),
                "clock_dates": ",".join(str(x) for x in bottom.i),
            }
        )
    dfs["shifts"] = []
    for (layer, task, my), g in d.groupby(["layer", "task", d.code == MY]):
        label = {"layer": layer, "task": task, "sample": "MY" if my else "peers"}
        arms = ["B", "D", "S"] if task.endswith("wide") else list(ARMS)
        results = evaluation(g, arms)
        for name, rows in zip(
            ["summary", "calibration", "paired", "alerts", "stability"], results
        ):
            if not rows:
                continue
            dfs.setdefault(name, []).extend([{**label, **r} for r in rows])
        if task in ["attempt", "clock"] and not my:
            dfs["shifts"].extend([{**label, **r} for r in shifts(g)])
    hit = pd.DataFrame(dfs["alerts"])
    cover = pd.DataFrame(dfs["coverage"])
    bottom_sets = {
        r.code: {int(k) for k in r.clock_dates.split(",") if k}
        for r in cover.itertuples()
    }
    dfs["coverage"] = cover.drop(columns="clock_dates")
    for row in dfs["summary"]:
        scope = {k for k in bottom_sets if (k == MY) == (row["sample"] == "MY")}
        if row["task"].startswith("clock"):
            chosen = hit[
                (hit.layer == row["layer"])
                & (hit.task == row["task"])
                & (hit.arm == row["arm"])
                & (hit.hit == 1)
                & hit.code.isin(scope)
            ]
            row["full"] = sum(len(bottom_sets[k]) for k in scope)
            row["full_hits"] = sum(
                int(t.event_i in bottom_sets[t.code]) for t in chosen.itertuples()
            )
        else:
            all_attempts = p[p.code.isin(scope) & p.i.ge(SPLIT) & p.y_end.lt(END)]
            row["full"] = int(all_attempts.y.sum())
            row["full_hits"] = row["hits"]
    for k, v in dfs.items():
        table(out / (k + ".csv"), v)
    save(
        out / "audit.json",
        {
            "inputs": json.loads((dest / "inputs.json").read_bytes()),
            "private": {
                name: sha(dest / name)
                for name in ["dev.lock", "power.lock", "eval.lock"]
            },
            "status": "DRAFT_NOT_LOCKED",
            "strict": "INCONCLUSIVE",
            "natural_oos": 0,
            "stocks": 21,
            "eval_calendar": END - SPLIT,
            "engines": {
                s: sha(Path(s))
                for s in [
                    "engine.py",
                    "offline/engine.js",
                    "policy.json",
                    "inputs.py",
                    "offline/input.js",
                ]
            },
        },
    )
    print("wrote", len(dfs), "tables")


if __name__ == "__main__":
    report(*map(Path, sys.argv[1:]))

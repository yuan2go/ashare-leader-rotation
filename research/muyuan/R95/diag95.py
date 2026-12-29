"""Cohort accounting and price-only costs on fixed post-anchor deadlines."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data95 import MY, SPLIT, pairs, sha
from score83 import table

GOALS = (5, 10, 15)
IDS = ["code", "watch", "kind"]


def summarize_wait(g):
    x = np.expm1(g.initial.to_numpy())
    y = np.expm1(g.after.fillna(0).to_numpy())
    seen = g.seen.to_numpy()
    out = {
        "n": len(g),
        "seen": int(seen.sum()),
        "wait_days": g.days.median() if seen.any() else np.nan,
        "missed": int((~seen).sum()),
        "price": 100 * g.drift.mean(),
        "before": 100 * np.expm1(g.before[seen]).mean(),
        "original": 100 * x.mean(),
        "paired_original": 100 * x[seen].mean() if seen.any() else np.nan,
        "paired_after": 100 * y[seen].mean() if seen.any() else np.nan,
        "paired_loss": 100 * np.maximum(x[seen] - y[seen], 0).mean()
        if seen.any()
        else np.nan,
        "loss": 100 * np.maximum(x - y, 0).mean(),
        "gain": 100 * np.maximum(y - x, 0).mean(),
    }
    for p in GOALS:
        q = np.log1p(p / 100)
        reach = g.initial >= q
        kept = g.after >= q
        out.update(
            {
                f"hit{p}": reach.sum(),
                f"early{p}": (reach & g.seen & (g.before >= q)).sum(),
                f"no{p}": (reach & ~g.seen).sum(),
                f"lost{p}": (reach & g.seen & ~kept).sum(),
                f"kept{p}": (reach & kept).sum(),
                f"new{p}": (~reach & kept).sum(),
            }
        )
    return out


def delayed(z, w):
    start = z[z.clock.isin(["D0", "U0"]) & z.space.notna()]
    v = w.merge(
        start[IDS + ["pool", "S", "Late", "long", "moving", "space", "R", "D"]],
        on=IDS,
        validate="m:1",
    )
    np.testing.assert_allclose(v.initial, v.space)
    out = []
    for (pool, name), a in v.groupby(["pool", "wait"]):
        groups = {"all": a}
        if name in ("DS", "D3"):
            groups["late"] = a[a.Late == 1]
            if pool == "ORIG":
                groups["long"] = a[a.long]
        else:
            groups["lift"] = a[a.moving == 1]
            groups["old"] = a[a.moving == 0]
        for group, g in groups.items():
            if len(g):
                out.append(
                    {"pool": pool, "wait": name, "group": group, **summarize_wait(g)}
                )
    return out


def breaks(z):
    out = []
    for pool, g in z[z.clock == "U0"].groupby("pool"):
        all_groups = {
            "all": g,
            "lift": g[g.moving == 1],
            "old": g[g.moving == 0],
            "reclaim": g[g.reclaimed == 1],
            "R": g[g.R == 1],
            "D": g[g.D == 1],
            "other": g[g.R + g.D == 0],
            "no_R": g[g.R == 0],
            "no_reclaim": g[g.reclaimed == 0],
        }
        for name, m in all_groups.items():
            if not len(m):
                continue
            out.append(
                {
                    "pool": pool,
                    "group": name,
                    "n": len(m),
                    "known5": m.R.count(),
                    "recover": m.R.sum(),
                    "damage": m.D.sum(),
                    "known10": m.H.count(),
                    "higher": m.H.sum(),
                    "lower": m.L.sum(),
                    "high_rate": m.H.mean(),
                    "low_rate": m.L.mean(),
                    "known20": m.P5.count(),
                    "hit5": m.P5.sum(),
                    "hit10": m.P10.sum(),
                    "hit15": m.P15.sum(),
                    "median": 100 * np.expm1(m.space.median())
                    if m.space.count()
                    else np.nan,
                }
            )
    return out


def launches(z):
    out = []
    for pool, g in z[z.clock == "D0"].groupby("pool"):
        for name, a in {
            "all": g,
            "restart": g[g.S == 1],
            "no_restart": g[g.S == 0],
            "third": g[g.survived.eq(1)],
            "late": g[g.Late == 1],
            "long": g[g.long],
        }.items():
            if not len(a):
                continue
            b = a[a.Late.notna()]
            out.append(
                {
                    "pool": pool,
                    "group": name,
                    "n": len(a),
                    "known5": a.S.count(),
                    "restart": a.S.sum(),
                    "known20": len(b),
                    "hit5": b.P5.sum(),
                    "hit10": b.P10.sum(),
                    "hit15": b.P15.sum(),
                    "late": b.Late.sum(),
                    "long": b.long.sum() if pool == "ORIG" else np.nan,
                    "late_long": (b.Late * b.long).sum() if pool == "ORIG" else np.nan,
                }
            )
    return out


def decomposition(z):
    """Post hoc subdivision, outside the testing family. No additional fit."""
    rows = []
    u = z[(z.clock == "U5") & z.H.notna() & z.gap_peak.notna()]
    for (pool, recovered, above), a in u.groupby(["pool", "R", u.gap_peak > 0]):
        rows.append(
            {
                "pool": pool,
                "recovered": int(recovered),
                "above_peak": bool(above),
                "n": len(a),
                "higher": a.H.sum(),
                "lower": a.L.sum(),
                "hit10": a.P10.sum(),
                "mature20": a.P10.count(),
            }
        )
    return rows


def diagnose(dest):
    info = json.loads((dest / "inputs.json").read_bytes())
    for k in ("events", "waits"):
        assert info[k] == sha(dest / (k + ".parquet"))
    e = pd.read_parquet(
        dest / "events.parquet", filters=[("i", ">=", SPLIT), ("ordinary", "=", True)]
    )
    e["pool"] = np.where(e.code == MY, "MY", e.cohort)
    e["long"] = e.case.isin(np.flatnonzero(pairs().held.to_numpy() >= 21) + 1)
    counts = []
    for (pool, clock), a in e.groupby(["pool", "clock"]):
        g = a[a.eligible]
        counts.append(
            {
                "pool": pool,
                "clock": clock,
                "total": len(a),
                "eligible": len(g),
                "symbols": g.code.nunique(),
                "mature20": g.space.count(),
                "fixed": (g.case > 0).sum() if pool == "ORIG" else np.nan,
                "fixed_mature": g[g.case > 0].space.count()
                if pool == "ORIG"
                else np.nan,
            }
        )
    # The fixed comparison is ex post. The forecasts are never selected by this flag.
    z = e[e.eligible & ((e.pool != "ORIG") | (e.case > 0))].copy()
    assert len(z[(z.pool == "ORIG") & (z.clock == "U0")]) == 745
    assert z[(z.pool == "ORIG") & (z.clock == "D0")].space.count() == 170
    w = pd.read_parquet(dest / "waits.parquet")
    values = {
        "coverage": counts,
        "state": decomposition(z),
        "breaks": breaks(z),
        "starts": launches(z),
        "wait": delayed(z, w),
    }
    out = dest / "details"
    out.mkdir(exist_ok=True)
    for name, rows in values.items():
        table(out / (name + ".csv"), rows)
    print("fixed and prices checked", len(w), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    diagnose(Path(sys.argv[1]))

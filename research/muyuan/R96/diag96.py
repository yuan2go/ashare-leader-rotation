"""Fixed-cohort diagnostics in unadjusted counts and adjusted price space."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data96 import IDS, MY, SPLIT, pairs, sha
from score83 import table

GOALS = (5, 10, 15)


def fixed(dest):
    info = json.loads((dest / "inputs.json").read_bytes())
    assert sha(dest / "events.parquet") == info["events"]
    a = pd.read_parquet(
        dest / "events.parquet", filters=[("i", ">=", SPLIT), ("ordinary", "=", True)]
    )
    a["pool"] = np.where(a.code == MY, "MY", a.cohort)
    a["winner"] = a.case.isin(np.flatnonzero(pairs().held.to_numpy() >= 21) + 1)
    a = a[(a.pool != "ORIG") | a.case.gt(0)].copy()
    assert a[a.pool.eq("ORIG") & a.clock.eq("D3")].space.count() == 98
    return a


def peak(g):
    hit = g[g.High.eq(1)]
    after = hit.post.dropna()
    below = g[g.at_old.eq(0)]
    return {
        "n": len(g),
        "at_old": g.at_old.sum(),
        "above": g.above.sum(),
        "below": len(below),
        "returned": below.Touch.sum(),
        "cleared": below.Over.sum(),
        "touch": g.Touch.sum(),
        "over": g.Over.sum(),
        "high": len(hit),
        "new5": g.New5.sum(),
        "over_median": 100 * g.over_gain.median(),
        "increment_median": 100 * g.fresh_gain.median(),
        "jump_median": 100 * hit.leap.median(),
        "lag_median": hit.first_lag.median(),
        "no_next": len(hit) - len(after),
        "next": len(after),
        "after_median": 100 * np.expm1(after.median()) if len(after) else np.nan,
        **{"after" + str(p): (after >= np.log1p(p / 100)).sum() for p in GOALS},
    }


def race(g, clock, p, prefix):
    q = np.log1p(p / 100)
    win = g[prefix + "space"] >= q
    risk = ~win & g[prefix + "risk"].eq(1)
    cut = ~win & g[prefix + "cut"].eq(1)
    timeout = ~(win | risk | cut)
    if not prefix:
        assert np.array_equal(
            np.select([win, risk, cut], ["up", "risk", "X5"], default="timeout"),
            g["order" + str(p)],
        )
    return {
        "clock": clock,
        "window": "equal15" if prefix else "anchor20",
        "target": p,
        "n": len(g),
        "full": (g[prefix + "full"] >= q).sum(),
        "up": win.sum(),
        "risk": risk.sum(),
        "X5": cut.sum(),
        "timeout": timeout.sum(),
        "after_risk": (risk & (g[prefix + "full"] >= q)).sum(),
    }


def waiting(a):
    out = []
    for kind in ("D", "U"):
        start = a[(a.clock == kind + "3") & a.eligible & a.space.notna()]
        finish = a[(a.clock == kind + "5") & a.space.notna()]
        both = start.merge(
            finish, on=IDS, how="left", suffixes=("", "_5"), validate="1:1"
        )
        assert np.array_equal(both.alive5, both.i_5.notna())
        for pool, base in both.groupby("pool"):
            groups = {"all": base}
            if pool == "ORIG" and kind == "D":
                groups["long"] = base[base.winner]
            for group, x in groups.items():
                unavailable = x.i_5.notna() & ~x.eligible_5.eq(True)
                g = x[~unavailable]
                if not len(g):
                    continue
                ok = g.i_5.notna()
                for title, prefix in [("anchor20", ""), ("equal15", "equal_")]:
                    for col in ("full", "space"):
                        one = g[prefix + col]
                        two = g[prefix + col + "_5"]
                        early = np.expm1(one)
                        late = np.expm1(two.fillna(0))
                        r = {
                            "pool": pool,
                            "kind": kind,
                            "group": group,
                            "window": title,
                            "basis": "price" if col == "full" else "safe",
                            "n": len(g),
                            "status_missing": unavailable.sum(),
                            "left": ok.sum(),
                            "not_alive": (~ok).sum(),
                            "opening": 100 * g.drift.mean(),
                            "during": 100 * np.expm1(g.during).mean(),
                            "initial": 100 * early.mean(),
                            "late": 100 * late.mean(),
                            "loss": 100 * (early - late).clip(lower=0).mean(),
                            "gain": 100 * (late - early).clip(lower=0).mean(),
                            "paired_loss": 100
                            * (early[ok] - late[ok]).clip(lower=0).mean(),
                        }
                        for p in GOALS:
                            q = np.log1p(p / 100)
                            before = one >= q
                            after = two >= q
                            for name, num in {
                                "start": before,
                                "miss": before & ~ok,
                                "lost": before & ok & ~after,
                                "keep": before & after,
                                "new": ~before & after,
                                "end": after,
                            }.items():
                                r[name + str(p)] = num.sum()
                            if col == "space":
                                r["risk3_" + str(p)] = (
                                    ~before & g[prefix + "risk"].eq(1)
                                ).sum()
                                r["risk5_" + str(p)] = (
                                    ~after & g[prefix + "risk_5"].eq(1)
                                ).sum()
                        out.append(r)
    return out


def diagnostics(dest):
    a = fixed(dest)
    coverage = []
    peaks = []
    races = []
    for (pool, clock), part in a.groupby(["pool", "clock"]):
        avail = part[part.eligible]
        full = avail[avail.space.notna()]
        coverage.append(
            {
                "pool": pool,
                "clock": clock,
                "observed": len(part),
                "eligible": len(avail),
                "stocks": avail.code.nunique(),
                "long_ready": avail.Long.count(),
                "long_hits": avail.Long.sum(),
                "mature": len(full),
                "long_fixed": full.Long.sum() if clock.startswith("D") else np.nan,
                "initial_median": 100 * np.expm1(full.full.median())
                if len(full)
                else np.nan,
                "safe_median": 100 * np.expm1(full.space.median())
                if len(full)
                else np.nan,
            }
        )
        if clock == "D0":
            continue
        groups = {"all": full}
        if pool == "ORIG" and clock.startswith("D"):
            groups.update(long=full[full.winner], shorter=full[~full.winner])
        for group, g in groups.items():
            if not len(g):
                continue
            peaks.append({"pool": pool, "clock": clock, "group": group, **peak(g)})
            for p in GOALS:
                for prefix in ("", "equal_"):
                    races.append(
                        {"pool": pool, "group": group, **race(g, clock, p, prefix)}
                    )
    out = dest / "details"
    out.mkdir(exist_ok=True)
    for name, rows in {
        "coverage": coverage,
        "peaks": peaks,
        "races": races,
        "waiting": waiting(a),
    }.items():
        table(out / (name + ".csv"), rows)
    print("confirmed fixed cohorts and matched windows", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    diagnostics(Path(sys.argv[1]))

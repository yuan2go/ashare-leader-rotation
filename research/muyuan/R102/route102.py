"""Pair extra trades with the original round trip. Rebuild the 30 December close separately."""

import json
import sys
from pathlib import Path

import data102 as c
import numpy as np
import pandas as pd
from attribute102 import read, records
from book102 import policy
from data102 import d


def independent(rows, legs, dt):
    if not rows:
        return np.prod([1 + x["ret"] for x in legs]) - 1
    r = d.old.r78
    cash = 40000000
    for t in legs:
        a, b = np.searchsorted(dt, [t["entry"], t["exit"]])
        qty = r.e.can_buy(r.e.open_price(rows[a], False, 2), cash, dt[a])
        cash += r.fill(rows[a], qty, False, 2)[0]
        for j in range(a + 1, b + 1):
            cash += r.e.rounded(qty * rows[j]["div"] * 100)
            qty = r.increase(qty, rows[j]["bonus"])
        cash += r.fill(rows[b], qty, True, 2)[0]
    return cash / 40000000 - 1


def intervals(g, lo, shadow):
    dt = g.dt.to_numpy()
    close = g.close.to_numpy()
    eligible = g.eligible.to_numpy()
    buys = [j for j, z in shadow.items() if z[0] == 1]
    sells = [j for j, z in shadow.items() if z[0] == 0]
    can = g.can_sell.to_numpy()
    for v in sells:
        a = buys[np.searchsorted(buys, v) - 1] + 1
        peak = max(g.open.iat[a], close[a : v + 1].max())
        b = next((j for j in range(v + 1, len(g)) if can[j]), None)
        if b is None:
            continue
        upcoming = next((j for j in buys if j >= b), len(g))
        hit = next(
            (
                j
                for j in range(b, min(b + 20, len(g)))
                if eligible[j] and close[j] > peak
            ),
            None,
        )
        if hit is None:
            cause = "short" if b + 20 > len(g) else "no_high"
        elif hit < upcoming:
            cause = "before_K"
        elif hit == upcoming:
            cause = "same_K"
        else:
            cause = "after_K"
        yield {
            "sale": dt[b],
            "new": dt[hit] if hit is not None else None,
            "upcoming": dt[upcoming] if upcoming < len(g) else None,
            "order": cause,
        }


def route(ev, o):
    c.verify(o)
    root = o / "eval"
    pri = read(ev / "R101/v1/eval", "paired").query("arm=='K7'")
    lookup = {(z.pool, z.code, z.entry): z for z in pri.itertuples()}
    deals = records(read(root, "deals"))
    keys = []
    windows = []
    extra = []
    for g, rows, lo, cal, a in c.source(ev, False):
        pool, code = g.pool.iat[0], g.code.iat[0]
        key = {"pool": pool, "code": code}
        _, _, shadow = c.clocks(g, lo)
        dt = g.dt.to_numpy()
        windows.extend({**key, **z} for z in intervals(g, lo, shadow))
        original = deals.get((pool, code, "K7"), [])
        for arm in ["K7", "Early", "Direct", "Path", *c.NEW]:
            if pool.startswith("JUL") and arm == "Lake":
                continue
            current = deals.get((pool, code, arm), [])
            paired = [x for x in current if not x["added"]]
            if arm == "After" and [x["entry"] for x in current] != [
                x["entry"] for x in original
            ]:
                # Incompatible entry sets stay explicitly unknown.
                continue
            assert [x["entry"] for x in paired] == [x["entry"] for x in original]
            expanded = {}
            for leg in current:
                if not leg["added"]:
                    entry = leg["entry"]
                    expanded[entry] = []
                expanded[entry].append(leg)
            for t in original:
                r = lookup[pool, code, t["entry"]]
                seq = expanded[t["entry"]]
                assert len(seq) <= 2
                if pd.isna(t["exit"]):
                    continue
                assert all(pd.notna(x["exit"]) and x["exit"] <= t["exit"] for x in seq)
                value = independent(rows, seq, dt)
                if arm in ["After", "K7"]:
                    assert abs(value - r.late) < 1e-8
                if arm == "Early":
                    assert abs(value - r.early) < 1e-8
                keys.append(
                    dict(
                        **key,
                        arm=arm,
                        entry=r.entry,
                        exit=t["exit"],
                        band=r.band,
                        decision=r.order == "X_first",
                        reentered=len(seq) == 2,
                        late=r.late,
                        early=r.early,
                        policy=value,
                        delta=value - r.late,
                        vs_early=value - r.early,
                        repeated_loss=len(seq) > 1 and all(x["pnl"] < 0 for x in seq),
                    )
                )
        if pool.startswith("JUL"):
            extra += extend(ev, root, pool, g, rows, lo)
    assert len(pri) == len(lookup)
    pd.DataFrame(keys).to_parquet(root / "matched.parquet", index=False)
    z = pd.DataFrame(windows)
    z.to_parquet(root / "windows.parquet", index=False)
    d.export(o, "timing", z.groupby(["pool", "order"]).size().reset_index(name="count"))
    d.export(o, "extension", extra)
    print("verified", len(keys), "matched exits and", len(z), "post-D windows")


def extend(ev, root, pool, g, rows, lo):
    folder = ev / "R101/Single-20261230/source"
    checks = {
        "live/rt_k.json": "a916138950fbbb4683ab0bd006933c575326757b63b3d2af55fa1ace3dcab2f2",
        "raw/adj_factor.json": "8034443be87eddf13c5165e16e4bfa3bda679508470a5a839fccbb0bd09c6a17",
        "raw/stk_limit.json": "45441aea82d5bc3a982419d85dc37f3aa868bf792bbecacc38f09df0f04a1fdd",
    }

    def load(k):
        assert c.sha(folder / k) == checks[k]
        return json.loads((folder / k).read_bytes())["rows"]

    z = load("live/rt_k.json")[0]
    assert (
        z["trade_time"] == "2026-12-30 15:00:00"
        and z["ts_code"] == "002714.SZ"
        and float(z["pre_close"]) == rows[-1]["close"]
    )
    assert len({r["adj_factor"] for r in load("raw/adj_factor.json")}) == 1
    lim = next(s for s in load("raw/stk_limit.json") if s["trade_date"] == "20261230")
    op, cl = float(z["open"]), float(z["close"])
    assert float(lim["down_limit"]) < op < float(lim["up_limit"])
    _sig, x, shadow = c.clocks(g, lo)
    new = g.iloc[-1].copy()
    mult = rows[-1]["px"] / rows[-1]["close"]
    day = {
        "date": "2026-12-30",
        "open": op,
        "close": cl,
        "op": op * mult,
        "px": cl * mult,
        "upper": float(lim["up_limit"]),
        "lower": float(lim["down_limit"]),
        "bonus": 0.0,
        "div": 0.0,
    }
    for k, v in {
        "dt": day["date"],
        "open": day["op"],
        "close": day["px"],
        "i": new.i + 1,
        "blocked": False,
        "can_sell": True,
    }.items():
        new[k] = v
    more = pd.concat([g, pd.DataFrame([new])], ignore_index=True)
    f = read(root, "choices")
    v = f[(f.pool == pool) & (f.arm == "Shield")]
    plans = {"K7": shadow, "Hold": {lo - 1: (1.0, "hold")}}
    from book100 import policy as first

    plans["Early"] = first(g, lo, shadow, x, "Early", {})
    for arm in c.NEW:
        if arm != "Lake":
            plans[arm] = policy(g, lo, shadow, x, arm, dict(zip(v.j, v.vote)))
    out = []
    with np.load(root / (pool + ".npz")) as b:
        for arm, orders in plans.items():
            _, _, _, (_, _, nav), _ = d.ledger.trace(
                more, rows + [day], lo, len(more), orders, "normal"
            )
            np.testing.assert_allclose(
                b[arm + "_normal"][0, 0], nav[lo:-1], rtol=0, atol=1e-12
            )
            out.append(
                {
                    "pool": pool,
                    "arm": arm,
                    "cutoff": "2026-12-30",
                    "valuation": "closing_snapshot",
                    "net": nav[-1] - 1,
                    "ending": 400000 * nav[-1],
                    "dd": d.dd(nav[lo:]),
                }
            )
    return out


if __name__ == "__main__":
    assert __debug__
    route(*map(Path, sys.argv[1:]))

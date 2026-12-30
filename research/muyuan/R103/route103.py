"""Compare accepted, delayed and forgone entries against the original gross opportunity set."""

import json
import sys
from pathlib import Path

import data103 as c
import numpy as np
import pandas as pd
from attribute102 import read, records
from book103 import choose
from data100 import grid
from data103 import d


def route(ev, o):
    c.verify(o)
    root = o / "eval"
    actions = records(read(root, "actions"))
    t = read(root, "deals")
    deals = records(t)
    original = read(root, "events")
    by_k = {(r.pool, r.code, r.t): r for r in original.itertuples()}
    pri = read(ev / "R102/v1/eval", "matched").query("arm=='K7'")
    pairing = {(r.pool, r.code, r.entry): r for r in pri.itertuples()}
    assert len(by_k) == len(original) and len(pairing) == len(pri)
    out = []
    extra = []
    for g, rows, lo, cal, start in c.source(ev, False):
        pool, code = g.pool.iat[0], g.code.iat[0]
        dt = g.dt.to_numpy()
        _, _, shadow = c.clocks(g, lo)
        ref = {v["signal"]: v for v in deals.get((pool, code, "K7"), [])}
        for arm in ["K7", *c.NEW]:
            if arm == "Lake" and pool.startswith("JUL"):
                continue
            key = pool, code, arm
            tx = {v["signal"]: v for v in deals.get(key, [])}
            if arm == "K7":
                seq = [
                    {"watch": dt[j], "signal": dt[j], "reason": "order", "t": j}
                    for j, order in shadow.items()
                    if order[0] == 1
                ]
            else:
                seq = actions.get(key, [])
            total = 0
            check_skip = False
            for rec in seq:
                k = by_k[pool, code, rec["t"]]
                v = tx.get(rec["signal"])
                r = ref.get(rec["watch"])
                assert bool(r) == k.filled and k.stamp == rec["watch"]
                if r:
                    assert k.entry == r["entry"] and (
                        k.sale7 == r["exit"] or pd.isna(k.sale7) and pd.isna(r["exit"])
                    )
                z = pairing.get((pool, code, k.entry))
                if z:
                    assert abs(k.late - z.late) < 1e-9
                assert (z is not None) == pd.notna(k.late)
                if arm == "Skip":
                    assert check_skip == (rec["reason"] == "skip_loss")
                    check_skip = False
                if v:
                    assert k.filled and v["entry"] > rec["signal"] >= k.stamp
                    total += 1
                    if arm == "Skip" and pd.notna(v["exit"]):
                        check_skip = v["pnl"] < 0
                    if not arm.startswith("Wait"):
                        assert v["entry"] == r["entry"] and v["exit"] == r["exit"]
                reason = rec["reason"]
                if reason == "order":
                    if v:
                        reason = "filled"
                    else:
                        reason = "pending" if rec["signal"] == dt[-1] else "blocked"
                if v and pd.notna(v["exit"]):
                    a = int(np.searchsorted(dt, v["entry"]))
                    b = int(np.searchsorted(dt, v["exit"]))
                    original_b = int(np.searchsorted(dt, k.sale7)) if z else b
                    values = grid(g, rows, a, max(b, original_b) + 1)
                    value = values[b]
                    if not rows:
                        assert abs(value - v["ret"]) < 1e-9
                    if not arm.startswith("Wait"):
                        assert abs(value - k.late) < 1e-9
                elif v or reason in ("pending", "censored"):
                    value = np.nan
                else:
                    value = 0.0
                same = 0.0 if not v and pd.notna(value) else np.nan
                if z and v:
                    assert v["entry"] < k.sale7
                    a0, b0 = np.searchsorted(dt, [v["entry"], k.sale7])
                    same = grid(g, rows, a0, b0 + 1)[b0]
                    assert np.isfinite(same)
                out.append(
                    {
                        "pool": pool,
                        "code": code,
                        "arm": arm,
                        "sector": k.sector,
                        "watch": k.stamp,
                        "year": k.year,
                        "t": k.t,
                        "reason": reason,
                        "signal": rec["signal"],
                        "entry": v["entry"] if v else None,
                        "exit": v["exit"] if v else None,
                        "original_entry": k.entry,
                        "original_exit": k.sale7,
                        "original_fill": k.filled,
                        "accepted": bool(v),
                        "late": k.late,
                        "policy": value,
                        "common": same,
                        "delta": value - k.late,
                        "actual": v["pnl"] if v else 0.0,
                        "lag": np.searchsorted(dt, v["entry"]) - k.t if v else np.nan,
                        "decision": k.order == "X_first",
                        "band": z.band if z else None,
                        "previous": k.has_sale,
                        "prior": k.prior_ret,
                        "loss_count": k.loss_count,
                        "space": k.space,
                    }
                )
            assert total == len(tx)
        if pool.startswith("JUL"):
            extra += extend(ev, root, pool, g, rows, lo)
    ledger = pd.DataFrame(out)
    assert not ledger.duplicated(["pool", "code", "watch", "arm"]).any()
    assert len(ledger[ledger.arm == "K7"]) == len(original)
    mature = ledger[ledger.late.notna()]
    assert len(mature[mature.arm == "K7"]) == len(pri)
    ledger.to_parquet(root / "decisions.parquet", index=False)
    mature.to_parquet(root / "matched.parquet", index=False)
    d.export(o, "extension", extra)
    print(
        "all entry decisions",
        len(ledger),
        "baselines mature",
        len(pri),
        "anchored comparisons",
        len(mature),
    )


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
    v = f[(f.pool == pool) & (f.arm == "Price")]
    plans = {"K7": shadow, "Hold": {lo - 1: (1.0, "hold")}}
    from book100 import policy as first

    plans["Early"] = first(g, lo, shadow, x, "Early", {})
    for arm in c.NEW:
        if arm != "Lake":
            plans[arm] = choose(g, rows, lo, shadow, x, arm, dict(zip(v.j, v.vote)))[0]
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

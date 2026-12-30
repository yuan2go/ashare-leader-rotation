"""Compare accepted, delayed and forgone entries against the original gross opportunity set."""

import json
import sys
from pathlib import Path

import data104 as c
import numpy as np
import pandas as pd
from attribute102 import read, records
from book104 import choose, reprice
from data100 import grid
from data104 import d


def route(ev, o):
    c.verify(o)
    root = o / "eval"
    actions = records(read(root, "actions"))
    t = read(root, "deals")
    deals = records(t)
    panel = read(root, "events")
    original = panel[panel.horizon == "30"]
    old = (
        read(ev / "R103/v1/eval", "decisions")
        .query("arm in ['K7','Wait1','Wait3']")
        .copy()
    )
    frozen = records(old)
    times = {
        k: {s.t: s for s in g.itertuples()}
        for k, g in panel.groupby(["pool", "code", "horizon"])
    }
    by_k = {(r.pool, r.code, r.t): r for r in original.itertuples()}
    pri = read(ev / "R102/v1/eval", "matched").query("arm=='K7'")
    pairing = {(r.pool, r.code, r.entry): r for r in pri.itertuples()}
    assert len(by_k) == len(original) and len(pairing) == len(pri)
    out = []
    extra = []
    for g, rows, lo, cal, start in c.source(ev, False):
        pool, code = g.pool.iat[0], g.code.iat[0]
        dt = g.dt.to_numpy()
        _, _, _shadow = c.clocks(g, lo)
        ref = {v["signal"]: v for v in deals.get((pool, code, "K7"), [])}
        for arm in ["K7", "Wait1", "Wait3", *c.NEW]:
            if arm in c.NEW and pool.startswith("EXT"):
                continue
            key = pool, code, arm
            tx = {v["signal"]: v for v in deals.get(key, [])}
            if arm not in c.NEW:
                for rec in frozen.get(key, []):
                    prem = np.nan
                    if rec["accepted"]:
                        idx = np.searchsorted(dt, rec["entry"])
                        prem = g.open.iat[idx] / g.open.iat[rec["t"] + 1] - 1
                    out.append(
                        dict(**rec, premium=prem, confirm=None, execution="09:30")
                    )
                continue
            seq = actions.get(key, [])
            px, days = reprice(g, rows, seq)
            total = 0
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
                if v:
                    assert (
                        k.filled
                        and v["entry"] == r["entry"] == rec["day"]
                        and rec["signal"] == k.stamp
                    )
                    total += 1
                reason = rec["reason"]
                if reason == "NO_FILL":
                    reason = "pending" if k.t == len(g) - 1 else "original_block"
                if reason == "order":
                    if v:
                        reason = "filled"
                    else:
                        reason = "pending" if rec["signal"] == dt[-1] else "blocked"
                if v and pd.notna(v["exit"]):
                    a = int(np.searchsorted(dt, v["entry"]))
                    b = int(np.searchsorted(dt, v["exit"]))
                    original_b = int(np.searchsorted(dt, k.sale7)) if z else b
                    values = grid(px, days, a, max(b, original_b) + 1)
                    value = values[b]
                    if not rows:
                        assert abs(value - v["ret"]) < 1e-9

                elif v or reason in ("pending", "censored"):
                    value = np.nan
                else:
                    value = 0.0
                same = 0.0 if not v and pd.notna(value) else np.nan
                if z and v:
                    assert v["entry"] < k.sale7
                    a0, b0 = np.searchsorted(dt, [v["entry"], k.sale7])
                    same = grid(px, days, a0, b0 + 1)[b0]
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
                        "premium": rec["premium"] if v else np.nan,
                        "confirm": rec["confirm"],
                        "execution": rec["execution"],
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
            extra += extend(ev, root, pool, g, rows, lo, times)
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


def extend(ev, root, pool, g, rows, lo, times):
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
    past = pd.read_csv(ev / "R103/v1/report/extension.csv")
    out = past[(past.pool == pool) & past.arm.isin(c.ANCHORS)].to_dict("records")
    with np.load(root / (pool + ".npz")) as b:
        for arm in c.NEW:
            orders, actions = choose(
                g, rows, lo, shadow, x, arm, times[pool, d.L.MY, arm[-2:]]
            )
            px, days = reprice(more, rows + [day], actions)
            _, _, _, (_, _, nav), _ = d.ledger.trace(
                px, days, lo, len(px), orders, "normal"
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

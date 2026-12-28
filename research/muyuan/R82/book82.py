"""The legacy simulator determines orders. Only a new alert calendar is supplied."""

from types import SimpleNamespace

import numpy as np
from book81 import CAP, SCENES, execute, flows, stats
from fit82 import CAL, LAYERS, MY, phase
from score82 import make
from source81 import read, roll, s
from stats81 import match


def alert_plan(pack, alerts):
    h = pack.h
    index = {h.idx[t] for t in alerts}
    return SimpleNamespace(
        rows=pack.plans["B"].rows,
        sig={i: {"G": True, "strong": False, "peak": i} for i in index},
        dates=h.dates,
        idx=h.idx,
    )


def check_leg(h, leg, last, slip):
    a = h.idx[leg["sale"]]
    b = h.idx[leg["cover"]] if leg["cover"] else last
    gap = leg["sold"]
    wallet = round(100 * leg["carry"]) + round(100 * leg["proceeds"])
    owned = leg["start_qty"] - gap
    ref = leg["start_qty"]
    loss = pct = div = 0
    for i in range(a + 1, b + 1):
        x = h.rows[i]
        div += s.e.rounded(owned * x["div"] * 100) - s.e.rounded(ref * x["div"] * 100)
        owned, ref = (s.increase(q, x["bonus"]) for q in (owned, ref))
        gap = ref - owned
        if s.e.fillable(x, False):
            possible = s.e.can_buy(s.e.open_price(x, False, slip), wallet, x["date"])
            loss = max(loss, gap - possible)
            pct = max(pct, 100 * (gap - possible) / gap)
    change = leg["change"]
    extra = None
    if leg["cover"]:
        assert possible - gap == change and leg["origin"] < leg["sale"] < leg["cover"]
        extra = round(
            (div + change * s.e.rounded(h.rows[b]["close"] * 100)) / 100
            + leg["remaining"]
            - leg["carry"],
            2,
        )
    return {
        "change": change,
        "cover": leg["cover"],
        "severe": int(-10 * change > gap) if leg["cover"] else None,
        "max_short": loss,
        "max_pct": pct,
        "signal": leg["origin"],
        "sale": leg["sale"],
        "sold": leg["sold"],
        "days": leg["days"],
        "why": leg["why"],
        "vs_hold_at_cover": extra,
    }


def suite(pack, scores, sig, plans, a, b, period, scene, cap, tables):
    h = pack.h
    hold = None
    key = {
        "period": period,
        "scene": scene,
        "capital": cap,
        "start": h.dates[a],
        "end": h.dates[b],
    }
    books = {}
    paths = {}
    for arm in ["hold", "U", "D", "L", *plans]:
        meta = key | {"arm": arm}
        if arm == "L":
            path, legs, pending = execute(h, sig, a, b, arm, scene, cap)
        elif arm in ("hold", "U", "D"):
            orders = (
                []
                if arm == "hold"
                else s.replay(
                    pack.plans["U" if arm == "U" else "B"],
                    a,
                    b,
                    "U",
                    scene,
                    capital=cap,
                )[1]
            )
            _, aux, path = roll(h, a, b, scene, cap, orders, arm, scores)
            pending = ""
            legs = [v | {"max_short": None, "max_pct": None} for v in aux]
        else:
            rec, orders, past, _ = s.replay(plans[arm], a, b, "U", scene, capital=cap)
            path = [v[:4] for v in past]
            assert roll(h, a, b, scene, cap, orders, "B", scores)[2] == path
            pending = "sell" if rec["pending_sell"] else "buy" if past[-1][4] else ""
            legs = [check_leg(h, v, b, s.timing(scene)[0]) for v in orders]
            if period in ("dev", "eval") and cap == CAP:
                tables["cycles"].extend(meta | v for v in legs)
                if scene == "base" and arm == "Z":
                    for leg in legs:
                        alt = s.replay(
                            plans[arm],
                            a,
                            b,
                            "U",
                            scene,
                            capital=cap,
                            omit=h.idx[leg["signal"]],
                        )[0]
                        tables["omit"].append(
                            {
                                "period": period,
                                "signal": leg["signal"],
                                "delta": alt["shares"] - hold["qty"],
                                "net": alt["nav"] - hold["nav"],
                                "gap": alt["open_gap"],
                            }
                        )
        res = stats(h, a, path, legs, cap, pending)
        paths[arm] = path
        books[arm] = flows(h, a, b, path, cap, scene)
        if arm == "hold":
            hold = res
        res.update(
            delta=res["qty"] - hold["qty"],
            net=res["nav"] - hold["nav"],
            friction=books[arm][:, 2].sum() / 100,
            wallet=path[-1][3] / 100,
        )
        res["double"] = int(res["delta"] > 0 and res["net"] > 0 and not res["open_gap"])
        tables["accounts"].append(meta | res)
        if period not in ("dev", "eval") or cap != CAP or arm == "hold":
            continue
        gap = books[arm] - books["hold"]
        moves = np.r_[0, np.diff([float(x["px"]) for x in h.rows[a : b + 1]])]
        down, up, flat = [
            gap[mask, 3].sum() for mask in [moves < 0, moves > 0, moves == 0]
        ]
        cost = gap[:, 2].sum()
        assert down + up + flat - cost == path[-1][2] - paths["hold"][-1][2]
        tables["attribution"].append(
            meta
            | {
                "avoided": down / 100,
                "missed": -up / 100,
                "flat": flat / 100,
                "incremental_cost": cost / 100,
                "net": res["net"],
            }
        )
    if period in ("dev", "eval") and cap == CAP:
        match(h.rows[a : b + 1], books, period, scene, tables)


def books(pack, scores, sig, frames, tables):
    h = pack.h
    waves = read(81, "waves")
    assert len(waves) == 136 and sum(int(v["fixed"]) for v in waves) == 86
    records = [
        {
            k: x[k]
            for k in [
                "wave",
                "peak_asof",
                "turned",
                "R",
                "fixed",
                "sale",
                "deep",
                "fast",
                "role",
            ]
        }
        | {"coverage": "outside"}
        for x in waves
    ]
    for tag, frame in frames.items():
        g = frame[(frame.layer == LAYERS[0]) & (frame.code == MY)].reset_index(
            drop=True
        )
        state = make(g, "any")
        lo, hi = phase(tag)
        a, b = h.idx[CAL[lo]], h.idx[CAL[hi - 1]]
        alerts = {
            arm: [
                v["date"]
                for v in tables["alerts"]
                if v["layer"] == LAYERS[0]
                and v["phase"] == tag
                and v["code"] == MY
                and v["event"] == "any"
                and v["arm"] == arm
            ]
            for arm in ["B", "Z", "P"]
        }
        plans = {arm: alert_plan(pack, items) for arm, items in alerts.items()}
        for rec in records:
            t = rec["turned"]
            if not t or not CAL[lo] <= t <= CAL[hi - 1]:
                continue
            i = CAL.searchsorted(t) - lo
            left = max(0, i - 10)
            ready = state["warm"][left:i]
            eligible = bool(ready.any())
            rec["coverage"] = tag if eligible else "no_warm"
            if not eligible:
                continue
            rec["window_days"] = int(ready.sum())
            for arm, days in alerts.items():
                prior = [d for d in days if CAL[lo + left] <= d < t]
                rec[arm + "_lead"] = i + lo - CAL.searchsorted(prior[0]) if prior else 0
                rec[arm + "_on_turn"] = int(t in days)
        for scene in SCENES:
            suite(pack, scores, sig, plans, a, b, tag, scene, CAP, tables)
            if scene in ("base", "T2", "slip7"):
                for cap in (CAP // 2, 2 * CAP):
                    suite(pack, scores, sig, plans, a, b, tag, scene, cap, tables)
                for yr in sorted(g.year.unique()):
                    idx = g.loc[g.year == yr, "i"]
                    suite(
                        pack,
                        scores,
                        sig,
                        plans,
                        h.idx[CAL[idx.min()]],
                        h.idx[CAL[idx.max()]],
                        str(yr),
                        scene,
                        CAP,
                        tables,
                    )
    tables["waves"] = records

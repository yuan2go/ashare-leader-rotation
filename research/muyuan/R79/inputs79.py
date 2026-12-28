"""R79 private inputs and frozen replay anchors; run from repo root with Python 3.11."""

import json
import sys
from collections import Counter
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from lake79 import sha

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R78"))
import study78 as s

CUT, JUL = s.base.CUT, s.base.JUL
END = "2026-12-28"


def read(n, name):
    return s.prev.read(HERE.parent / f"R{n}/report/{name}.csv")


def iso(t):
    return date.fromisoformat(t).isoformat()


def raw_tables(folder, audit):
    data = {}
    for api in (
        "trade_cal",
        "daily",
        "adj_factor",
        "stk_limit",
        "suspend_d",
        "moneyflow",
    ):
        data[api] = {}
        for tag in ("early", "later"):
            f = folder / f"{api}_{tag}.json"
            obj = json.loads(f.read_bytes())
            assert obj["api"] == api
            audit["raw"][f.name] = {
                "sha256": sha(f),
                "count": len(obj["rows"]),
                "retrieved": obj["retrieved"],
            }
            for v in obj["rows"]:
                if api == "trade_cal":
                    t = iso(v["cal_date"])
                else:
                    assert v["ts_code"] == "002714.SZ"
                    t = iso(v["trade_date"])
                    if api == "suspend_d" and v["suspend_type"] != "S":
                        continue
                assert t not in data[api]
                data[api][t] = v
    return data


def load(folder):
    audit = {"protocol": sha(HERE / "protocol.md"), "raw": {}, "locks": {}}
    tab = raw_tables(folder / "raw", audit)
    lake = json.loads((folder / "lake.json").read_bytes())
    audit["lake"] = lake["specs"]
    audit["extract"] = sha(folder / "lake.json")
    cal = sorted(t for t, v in tab["trade_cal"].items() if int(v["is_open"]))
    daily, flows, factors = (tab[k] for k in ["daily", "moneyflow", "adj_factor"])
    assert cal[-1] == END and len(cal) == 2913
    assert set(cal) == set(factors) == set(tab["stk_limit"])
    assert set(cal) - set(tab["suspend_d"]) == set(daily) == set(flows)
    assert (
        sorted(tab["suspend_d"])
        == json.loads((s.HERE / "report/audit.json").read_bytes())["input"][
            "suspensions"
        ]
    )
    paths = [
        Path(f"data/{x}.csv") for x in ["calendar", "actions", "verified/legacy_002714"]
    ]
    for file in paths + [
        s.HERE / "report/accounts.csv",
        s.HERE / "report/cycles.csv",
        s.last.HERE / "report/features.csv",
        s.last.HERE / "report/alerts_extended.csv",
    ]:
        audit["locks"][file.as_posix().split("research/muyuan/")[-1]] = sha(file)
    legacy = {v["date"]: v for v in s.prev.read(paths[2])}
    assert list(legacy) == [x["date"] for x in s.prev.read(paths[0])] == cal[:2887]
    assert [k for k, x in legacy.items() if int(x["tradable"])] == sorted(daily)[:2862]
    acts = {v["ex_date"]: v for v in s.prev.read(paths[1]) if v["code"] == "002714"}
    assert len(acts) == 13 and acts.keys() <= daily.keys()
    stats = Counter()
    rows, bars, bad = [], {}, set()
    mult = 1.0
    for i, t in enumerate(cal):
        if t in lake["bars"]:
            assert bool(lake["bars"][t]["is_suspended"]) == (t not in daily)
        if t not in daily:
            continue
        x = daily[t]
        o, hi, lo, c, amount, ref, vol = [
            float(x[k])
            for k in ["open", "high", "low", "close", "amount", "pre_close", "vol"]
        ]
        lim = tab["stk_limit"][t]
        up, down = [float(lim[k]) for k in ("up_limit", "down_limit")]
        assert down <= lo <= min(c, o) <= max(c, o) <= hi <= up
        assert min(amount, vol) > 0 and down < ref < up
        if t in legacy:
            assert [o, hi, lo, c] == [
                float(legacy[t][k]) for k in ["open", "high", "low", "close"]
            ]
            stats["ALR_prices"] += 1
        if "2016-01-04" <= t <= "2026-11-30":
            z = lake["bars"][t]
            assert [o, hi, lo, c, ref] == [
                z[k] for k in ["open", "high", "low", "close", "pre_close"]
            ]
            assert (
                abs(amount * 1000 - z["amount"]) <= 1 and abs(vol * 100 - z["vol"]) <= 1
            )
            stats["lake_prices"] += 1
        div = bonus = 0.0
        if t in acts:
            a = acts[t]
            div, bonus = float(a["cash_per_share"]), float(a["bonus_per_share"])
            assert a["announce_date"] < t == a["pay_date"] and (
                not bonus or a["share_date"] == t
            )
            mult *= rows[-1]["close"] / ref
        if rows:
            prev = rows[-1]
            assert abs((prev["close"] - div) / (1 + bonus) - ref) <= (
                0.015 if t in acts else 0.005
            )
            assert (
                D(factors[t]["adj_factor"]) != D(factors[prev["date"]]["adj_factor"])
            ) == (t in acts)
            if t in legacy:
                v = float(legacy[t]["ref"])
                if ref != v:
                    assert t in acts and ref == round(v, 2) and abs(ref - v) < 0.005
                    stats["rounded_ref"] += 1
        rows.append(
            {
                "date": t,
                "open": o,
                "close": c,
                "low": D(x["low"]),
                "reference": D(x["pre_close"]),
                "amount": amount * 1000,
                "opened": True,
                "upper": up,
                "lower": down,
                "op": o * mult,
                "px": c * mult,
                "div": div,
                "bonus": bonus,
            }
        )
        flow = flows[t]
        if "2016-01-04" <= t <= "2026-11-27":
            z = lake["flows"][t]
            assert all(
                D(str(z[k])) == D(v)
                for k, v in flow.items()
                if k.endswith(("_amount", "_vol"))
            )
            assert z["first_tradable_session"] == cal[i + 1]
            stats["lake_flow_16_fields"] += 1
        money = {k: D(v) for k, v in flow.items() if k.endswith("_amount")}
        assert len(money) == 8 and min(money.values()) >= 0
        off = abs(sum(money.values()) * 5 / D(x["amount"]) - 1) > D(".01")
        void = any(
            not (money["buy_" + q + "_amount"] + money["sell_" + q + "_amount"])
            for q in ("lg", "elg")
        )
        stats["amount_off"] += int(off)
        stats["empty_size"] += int(void)
        if off or void:
            bad.add(t)
        L, E = (
            money["buy_" + q + "_amount"] - money["sell_" + q + "_amount"]
            for q in ("lg", "elg")
        )
        bars[t] = {"date": t, "L": L, "E": E, "C": L + E}
    panel = s.last.panel(cal, bars)
    for q in read(77, "features"):
        for key in ("available", "U", "late_U", "net", "L_net", "E_net"):
            assert str(panel[q["date"]][key]) == q[key], (q["date"], key)
        stats["R77_feature_keys"] += 1
    for r in rows:
        t = r["date"]
        r.update(U=panel[t]["U"], late_U=panel[t]["late_U"], net=bars[t]["C"])
    audit.update(
        counts=dict(stats),
        market_days=len(cal),
        traded=len(rows),
        suspensions=len(cal) - len(rows),
        actions=len(acts),
        quarantined=len(bad),
    )
    return rows, cal, bars, bad, audit

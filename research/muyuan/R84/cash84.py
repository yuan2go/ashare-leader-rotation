"""Separate 400,000 CNY simulation using the existing integer-cent research primitives."""

import numpy as np
import pandas as pd
from data84 import RULES
from inputs79 import s as r78
from score83 import table

CAP = 40_000_000
SCENES = {"normal": (2, 0), "slip7": (7, 0), "delay": (2, 1)}


def book(rows, calls, rule, scene, serial=False):
    slip, lag = SCENES[scene]
    e = r78.e
    cash = peak = CAP
    hold = fees = divs = blocked = skipped = 0
    dd = 0.0
    pending = exit_at = trade = None
    records = []
    for i, x in enumerate(rows):
        if hold:
            credit = e.rounded(100 * hold * x["div"])
            cash += credit
            divs += credit
            hold = r78.increase(hold, x["bonus"])
            if i >= exit_at:
                if e.fillable(x, True):
                    net, fee = r78.fill(x, hold, True, slip)
                    cash += net
                    fees += fee
                    trade.update(
                        exit=x["date"],
                        state="closed",
                        net=cash / CAP - 1 if serial else cash / trade["capital"] - 1,
                        exit_fee=fee,
                    )
                    hold = 0
                    trade = None
                else:
                    blocked += 1
        if pending is not None and pending[0] == i:
            _, s, key = pending
            pending = None
            assert not hold
            if not e.fillable(x, False):
                blocked += 1
                records.append({"serial": key, "state": "blocked", "net": 0.0})
            else:
                hold = e.can_buy(e.open_price(x, False, slip), cash, x["date"])
                assert hold > 0 and hold % 100 == 0
                flow, fee = r78.fill(x, hold, False, slip)
                trade = {
                    "serial": key,
                    "state": "open",
                    "entry": x["date"],
                    "capital": cash,
                    "entry_fee": fee,
                }
                records.append(trade)
                cash += flow
                fees += fee
                exit_at = s + 21 + lag
                assert cash >= 0 and exit_at > i
        value = cash + hold * e.rounded(100 * x["close"])
        peak = max(peak, value)
        dd = min(dd, value / peak - 1)
        for s, key in calls.get(i, []):
            if hold or pending is not None:
                skipped += 1
                continue
            pending = (i + 1 + lag, s, key)
    assert pending is None
    if trade is not None:
        trade["mark"] = value / trade["capital"] - 1
    summary = {
        "rule": rule,
        "scene": scene,
        "closed": sum(r["state"] == "closed" for r in records),
        "ignored": skipped,
        "blocked": blocked,
        "open": int(bool(hold)),
        "fees": fees / 100,
        "dividend": divs / 100,
        "end": value / 100,
        "drawdown": dd,
    }
    return summary, records


def accounts(rows, events, out):
    sums = []
    ledger = []
    continuous = []
    history = []
    for scene, (_, lag) in SCENES.items():
        for rule in RULES:
            calls = {}
            series = []
            for x in events.sort_values("s").to_dict("records"):
                key = int(x["serial"])
                s = x["s"]
                mature = s + 21 + lag < len(rows)
                r = {
                    "scene": scene,
                    "rule": rule,
                    "serial": key,
                    "watch": x["watch"],
                    "mature": mature,
                    "state": "no_trade",
                    "net": 0.0,
                }
                if pd.notna(x[rule]):
                    sig = s + int(x[rule])
                    calls.setdefault(sig, []).append((s, key))
                    _, records = book(
                        rows[s:], {sig - s: [(0, key)]}, rule, scene, True
                    )
                    assert len(records) == 1
                    rec = records[0]
                    if rec["state"] == "open":
                        r["net"] = np.nan
                    r.update({k: v for k, v in rec.items() if k != "capital"})
                ledger.append(r)
                if mature:
                    series.append(r)
            a = pd.DataFrame(series)
            ok = a.net.notna()
            sums.append(
                {
                    "scene": scene,
                    "rule": rule,
                    "n": len(a),
                    "closed": a.state.eq("closed").sum(),
                    "blocked": a.state.eq("blocked").sum(),
                    "open": a.state.eq("open").sum(),
                    "mean_net": a.net.mean(),
                    "trade_net": a.loc[a.state.eq("closed"), "net"].mean(),
                    "wins": a.net.gt(0).sum(),
                    "unsettled": 140 - ok.sum(),
                }
            )
            summary, records = book(rows, calls, rule, scene)
            history.extend(
                dict(
                    scene=scene,
                    rule=rule,
                    **{k: v for k, v in r.items() if k != "capital"},
                )
                for r in records
            )
            continuous.append(summary)
    table(out / "account.csv", continuous)
    table(out / "costs.csv", sums)
    table(out / "trades.csv", ledger)
    table(out / "continuous.csv", history)

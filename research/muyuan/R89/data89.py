"""Rebuild B10 entries before testing day-five eligibility. No filtering by realized duration."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "R88"
sys.path.insert(0, str(PREV))
import data88
from data85 import START, baseline, bounds, features, rules, save, sha

EXTRA = ["records5", "acceleration", "stall", "sector_return_gap"]


def inputs(ev):
    panels, days, locks = data88.inputs(ev)
    locks["R88_protocol"] = locks.pop("protocol")
    doc = HERE / "protocol.md"
    locks["protocol"] = sha(doc)
    assert (
        locks["protocol"]
        == "dae3c4304895ef352eebfed2e4685249b34acbe5eadf1743ba00cf36dd8048ae"
    )
    for name in ["accounts", "risk", "pairs"]:
        v = sha(PREV / "report" / (name + ".csv"))
        assert v in doc.read_text("utf8")
        locks["R88/" + name] = v
    return panels, days, locks


def additions(c, o, amount, t):
    d = t + 5
    x = np.r_[o[t + 1], c[t + 1 : d + 1]]
    move = np.diff(np.log(x))
    high = x[1:] > np.maximum.accumulate(x[:-1])
    vol = np.array(
        [amount[j] > np.mean(amount[j - 20 : j]) for j in range(t + 1, d + 1)]
    )
    return {
        "records5": high.mean(),
        "acceleration": move[3:].mean() - move[:3].mean(),
        "stall": (vol & ~high).mean(),
        "profit": int(x[-1] > x[0]),
    }


def sell_value(g, j):
    fee = 4.5 + (10 if g.dt.iat[j] < "2023-08-28" else 5)
    return g.open.iat[j] * (1 - fee / 10000)


def outcomes(g, c, o, t, stops):
    d = t + 5
    a = d + 1
    p = o[t + 1]
    peak = max(c[t + 1 : d + 1])
    z = {
        k: np.nan
        for k in [
            "G",
            "T",
            "W",
            "short_ready",
            "long_ready",
            "r5next",
            "r15next",
            "policy",
        ]
    }
    if a + 5 < len(c):
        z.update(short_ready=g.i.iat[a + 5], r5next=np.log(o[a + 5] / o[a]))
        if c[d] > p:
            z["G"] = float(o[a + 5] < min(o[a], (c[d] + p) / 2))
    if a + 15 < len(c):
        exit_at = next((i + 1 for i in range(a, a + 15) if i in stops), a + 15)
        later = np.log(sell_value(g, exit_at) / sell_value(g, a))
        z.update(
            long_ready=g.i.iat[a + 15],
            T=float(o[a + 5] > o[a] and o[a + 15] > max(o[a], peak)),
            W=float(later < 0),
            r15next=np.log(o[a + 15] / o[a]),
            policy=later,
        )
    return z


def build(ev, dest):
    dest.mkdir(parents=True, exist_ok=False)
    panels, _, lock = inputs(ev)
    records = []
    for code, g in panels.items():
        c, o, amount = [g[v].to_numpy(float) for v in ("close", "open", "amount")]
        x = features(g)
        lo, hi = bounds(g)
        dev = g.i.searchsorted(START)
        stops = rules(c)[1]["X5"]
        for begin, end in [(0, dev), (dev, lo), (lo, hi)]:
            for b in baseline(g, begin, end, begin == lo):
                t = b["t"]
                d = t + 5
                if b["entry"] is None or d >= end:
                    continue
                active = b["u"] is None or b["u"] > d
                z = x.iloc[d].to_dict()
                z.update(data88.quality(c, o, amount, t, 5))
                z.update(additions(c, o, amount, t))
                z.update(outcomes(g, c, o, t, stops))
                records.append(
                    dict(
                        code=code,
                        active=active,
                        watch=g.dt.iat[t],
                        watch_i=g.i.iat[t],
                        dt=g.dt.iat[d],
                        i=g.i.iat[d],
                        serial=t,
                        **z,
                    )
                )
    e = pd.DataFrame(records)
    assert not e.duplicated(["code", "i"]).any()
    e.to_parquet(dest / "events.parquet", index=False)
    save(dest / "inputs.json", {**lock, "events": sha(dest / "events.parquet")})


def joined(daily, events):
    daily = daily.sort_values(["code", "i"])
    peers = daily.market_mean + daily.industry_mean
    daily["sector_5"] = peers.groupby(daily.code).transform(
        lambda x: x.rolling(5).sum()
    )
    g = daily.merge(events[events.active], on=["code", "i"], validate="1:1")
    g["sector_return_gap"] = (g.r5 - g.sector_5).where(g.i - g.watch_i == 5)
    return g

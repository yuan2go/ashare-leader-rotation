"""One account per stock. Original B10 entries reset the prior episode."""

import itertools
import json
import sys
from pathlib import Path

import data86
import numpy as np
import pandas as pd
from cash84 import CAP, SCENES, r78
from event86 import ARMS, compare, observations, plan
from fit84 import verify
from score83 import table
from trend84 import swings


def schedule(c, events, arm, begin, end, stops):
    if arm == "HOLD":
        return {begin - 1: (1.0, "hold")}
    orders = {}
    for k, r in enumerate(events):
        t, u = r["t"], r["u"]
        limit = events[k + 1]["t"] if k + 1 < len(events) else end
        orders[t] = (1.0, "enter")
        if arm in ("E", "X10"):
            for j in range(t + 1, limit):
                if j in stops["X10" if arm == "X10" else "X5"]:
                    orders[j] = (0.0, "exit10" if arm == "X10" else "break")
            continue
        if u is None:
            continue
        for j, target in plan(c, u, arm, limit):
            assert t < j < limit
            orders[j] = (
                target,
                "restore" if target == 1 else "expiry" if j == u + 20 else "break",
            )
    return orders


def replay(g, rows, begin, end, orders, scene):
    c, o = g.close.to_numpy(), g.open.to_numpy()
    e = r78.e
    slip, lag = SCENES[scene]
    qty = fees = 0
    cash = CAP
    best = CAP
    net_dd = 0.0
    units = 0.0
    free = 1.0
    gross_peak = 1.0
    gross_dd = 0.0
    pending = None
    events = []
    blocked = 0
    weights = np.zeros(len(c))
    after_open = np.zeros(len(c))
    nav = np.ones(len(c))
    last = 1.0
    turnover = 0.0
    for j in range(begin, end):
        day = rows[j] if rows else None
        if day and qty:
            cash += e.rounded(qty * day["div"] * 100)
            qty = r78.increase(qty, day["bonus"])
        if pending is None and j - 1 in orders:
            target, reason = orders[j - 1]
            if (target == 1 and free > 1e-12) or (target < 1 and units > 0):
                pending = (j + lag, j - 1, target, reason)
        pre = free + units * o[j]
        if pending and j >= pending[0]:
            _, dec, target, reason = pending
            sell = target < 1
            if (not sell and g.blocked.iat[j]) or (sell and not g.can_sell.iat[j]):
                blocked += 1
                if not sell:
                    pending = None
            else:
                pending = None
                n = fee = 0
                if day:
                    n = (
                        (qty if target == 0 else (qty // 200) * 100)
                        if sell
                        else e.can_buy(
                            e.open_price(day, False, slip), cash, day["date"]
                        )
                    )
                    if n:
                        change, fee = r78.fill(day, n, sell, slip)
                        cash += change
                        fees += fee
                        qty += -n if sell else n
                        assert cash >= 0 and qty >= 0
                # Separate fractional gross path, independent of the integer cash ledger.
                delta = -units * (1 - target) if sell else free / o[j]
                units += delta
                free = free - delta * o[j] if sell else 0.0
                turnover += abs(delta) * o[j] / pre
                events.append(
                    {
                        "decision": g.dt.iat[dec] if dec >= begin else "initial",
                        "date": g.dt.iat[j],
                        "reason": reason,
                        "target": target,
                        "qty": n if day else None,
                        "fee": fee / 100 if day else None,
                    }
                )
        after_open[j] = units * o[j] / pre
        last = nav[j] = free + units * c[j]
        weights[j] = units * c[j] / last
        gross_peak = max(gross_peak, last)
        gross_dd = min(gross_dd, last / gross_peak - 1)
        if day:
            value = cash + qty * e.rounded(100 * day["close"])
            best = max(best, value)
            net_dd = min(net_dd, value / best - 1)
    stats = {
        "trades": len(events),
        "turnover": turnover,
        "blocks": blocked,
        "exposure": weights[begin:end].mean(),
        "gross": last - 1,
        "gross_dd": gross_dd,
        "equity": value / 100 if rows else None,
        "net": value / CAP - 1 if rows else None,
        "dd": net_dd if rows else None,
        "fees": fees / 100 if rows else None,
        "restores": sum(z["reason"] == "restore" for z in events),
        "end_weight": weights[end - 1],
    }
    return stats, events, (weights, after_open, nav)


def middle(c, o, path, a, b):
    weights, after, nav = path
    width = np.log(c[b] / c[a])
    high = part = 0.0
    for i in range(a + 1, b + 1):
        h = np.log(c[i] / c[a])
        left = max(high, 0.2 * width)
        right = min(h, 0.8 * width)
        if right > left:
            gap = np.clip(np.log(o[i] / c[a]), left, right)
            part += weights[i - 1] * (gap - left) + after[i] * (right - gap)
        high = max(high, h)
    return {
        "width": width,
        "cover": part / (0.6 * width),
        "signed": np.log(nav[b] / nav[a]) / width,
    }


def audit(accounts):
    reference = pd.read_csv(data86.PRIOR / "report/accounts.csv", dtype={"code": str})
    for arm, old in [("E", "I_X5"), ("X10", "I_X10"), ("HOLD", "HOLD")]:
        a = accounts[accounts.arm == arm]
        b = reference[reference.arm == old]
        x = a.merge(
            b, on=["sample", "code", "scene"], suffixes=("_new", "_old"), validate="1:1"
        )
        assert len(x) == len(a) == len(b)
        for k in ["gross", "gross_dd", "equity", "net", "dd", "fees"]:
            np.testing.assert_allclose(
                x[k + "_new"],
                x[k + "_old"],
                equal_nan=True,
                rtol=1e-8,
                atol=1e-9,
                err_msg=arm + k,
            )


def run(ev, dest):
    verify(dest, "eval")
    out = dest / "report"
    panels, rows, lock = data86.inputs(ev)
    prior = json.loads((dest / "inputs.json").read_bytes())
    assert all(prior[k] == v for k, v in lock.items())
    industry = (
        pd.read_csv(
            data86.PRIOR.parent / "R50/report/coverage.csv", dtype={"code": str}
        )
        .set_index("code")
        .group
    )
    accounts = []
    trades = []
    waves = []
    pairs = []
    for code, g in panels.items():
        my = code == data86.prev.MY
        c, o = g.close.to_numpy(), g.open.to_numpy()
        stops = data86.prev.rules(c)[1]
        for sample in ["MY_all", "MY_eval"] if my else ["peers"]:
            begin, end = (0, len(c)) if sample == "MY_all" else data86.prev.bounds(g)
            meta = {"sample": sample, "code": code, "industry": industry[code]}
            events = data86.prev.baseline(g, begin, end)
            pairs.extend(observations(meta, g, events, end))
            turns = swings(c[:end])
            for arm in [*ARMS, "X10", "HOLD"]:
                orders = schedule(c, events, arm, begin, end, stops)
                for scene in SCENES if my else ["normal"]:
                    stats, fills, path = replay(
                        g, rows if my else None, begin, end, orders, scene
                    )
                    tag = dict(**meta, arm=arm, scene=scene)
                    accounts.append(dict(**tag, **stats))
                    trades.extend(dict(**tag, **x) for x in fills)
                    if scene != "normal":
                        continue
                    for (a, _, kind), (b, _, _) in itertools.pairwise(turns):
                        if kind == "low" and a >= begin:
                            waves.append(
                                dict(
                                    **meta,
                                    arm=arm,
                                    low=g.dt.iat[a],
                                    high=g.dt.iat[b],
                                    rise=c[b] / c[a] - 1,
                                    **middle(c, o, path, a, b),
                                )
                            )
    compare(pairs, out)
    ac = pd.DataFrame(accounts)
    w = pd.DataFrame(waves)
    audit(ac)
    table(out / "accounts.csv", ac)
    table(out / "fills.csv", trades)
    table(out / "waves.csv", w)
    normal = ac[ac.scene == "normal"].copy()
    wide = normal.pivot(index=["sample", "code"], columns="arm", values="gross")
    exposure = normal.pivot(index=["sample", "code"], columns="arm", values="exposure")
    log_delta = np.log1p(wide).sub(np.log1p(wide.E), axis=0)
    ref = exposure.sub(exposure.E, axis=0).mul(np.log1p(wide.HOLD), axis=0)
    tmp = pd.concat(
        [
            v.stack().rename(k)
            for k, v in [
                ("change", log_delta),
                ("duration", ref),
                ("residual", log_delta - ref),
            ]
        ],
        axis=1,
    ).reset_index()
    table(out / "exposure.csv", tmp)
    normal = normal.merge(tmp, on=["sample", "code", "arm"], validate="1:1")
    summary = []
    for (sample, arm), block in normal.groupby(["sample", "arm"]):
        for group in ["all"] + (
            list(block.industry.unique()) if sample == "peers" else []
        ):
            d = block if group == "all" else block[block.industry == group]
            v = w[(w["sample"] == sample) & (w.arm == arm) & w.code.isin(d.code)]
            big = v[v.rise >= 0.2 - 1e-12]
            summary.append(
                dict(
                    sample=sample,
                    arm=arm,
                    group=group,
                    n=len(d),
                    waves=len(v),
                    big=len(big),
                    cover=v.cover.mean(),
                    big_cover=big.cover.mean(),
                    half=(big.cover >= 0.5).sum(),
                    signed=np.average(big.signed, weights=big.width)
                    if len(big)
                    else np.nan,
                    worst_dd=d.gross_dd.min(),
                    positive=(d.residual > 1e-10).sum(),
                    **d[
                        [
                            "exposure",
                            "turnover",
                            "gross",
                            "gross_dd",
                            "net",
                            "dd",
                            "fees",
                            "equity",
                            "change",
                            "duration",
                            "residual",
                            "trades",
                            "restores",
                        ]
                    ]
                    .mean()
                    .to_dict(),
                )
            )
    table(out / "summary.csv", summary)
    print(len(accounts), "accounts", len(waves), "wave-rows", len(trades), "fills")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

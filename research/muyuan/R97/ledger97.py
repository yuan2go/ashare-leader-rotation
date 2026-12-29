"""Close decisions and next-open execution, with independent fill-level P&L accounting."""

import itertools

import numpy as np
from inputs97 import CAP, L, middle, r78

ARMS = ["E", "Fast", "Wait", "Peer", "Wide", "Step", "Guard", "Mix", "Hold"]
POOLS = ["ORIG", "EXT59", "EXT90", "MY"]


def masks(g, lo, hi):
    s = g.close
    lag = s.shift()
    hi10 = lag.rolling(10).max()
    b = s > hi10
    x5 = s < lag.rolling(5).min()
    x10 = s < lag.rolling(10).min()
    eligible = (g.eligible & (g.index >= max(lo, 19)) & (g.index < hi)).to_numpy()
    fast = s > lag.rolling(5).max()
    wait = (
        b.shift(3, fill_value=False)
        & (s > hi10.shift(3))
        & (x5.rolling(3).sum() == 0)
        & (g.index >= max(19, lo) + 3)
        & g.eligible.shift(3, fill_value=False)
    )
    signals = {
        k: np.asarray(v) & eligible
        for k, v in [
            ("E", b),
            ("Fast", fast),
            ("Wait", wait),
            ("Peer", b & (g.industry > 0)),
        ]
    }
    for k in ["Wide", "Step", "Guard", "Mix"]:
        signals[k] = signals["Fast" if k == "Mix" else "E"]
    signals["Hold"] = np.zeros(len(g), bool)
    return signals, x5.to_numpy(), x10.to_numpy()


def plans(g, lo, hi, arm, buy, x5, x10):
    if arm == "Hold":
        return {j - 1: (1.0, "hold") for j in range(lo, hi)}
    c, o, block, sell = [
        g[k].to_numpy() for k in ["close", "open", "blocked", "can_sell"]
    ]
    orders = {}
    active = half = False
    pending = None
    for j in range(lo, hi):
        if pending:
            target, _reason = pending
            if target == 1:
                if not block[j]:
                    active = True
                    high = entry = o[j]
                pending = None
            elif sell[j]:
                half = active = target != 0
                pending = None
            else:
                continue
        if not active:
            if buy[j]:
                pending = orders[j] = (1.0, "enter")
            elif x5[j] and arm == "E":
                # Repeat an existing E exit during delay stress, until the next cycle.
                orders[j] = (0.0, "break")
            continue
        high = max(high, c[j])
        if arm in ["Wide", "Step", "Mix"]:
            if x10[j]:
                pending = (0.0, "wide")
            elif arm != "Wide" and x5[j] and not half:
                pending = (0.5, "trim")
        elif x5[j]:
            pending = (0.0, "break")
        elif arm == "Guard" and high > entry and c[j] <= (high + entry) / 2:
            pending = (0.0, "protect")
        if pending:
            orders[j] = pending
    return orders


def single_position(g, lo, hi, orders, lag):
    # R87 allows restoration. A delayed full exit may be lost while a trim is
    # pending. Suppress overlapping entries and repeated trims in that case.
    state = 0.0
    pending = None
    out = {}
    for j in range(lo, hi):
        if pending is None and j - 1 in orders:
            target, reason = orders[j - 1]
            if (target == 1 and state == 0) or target < state:
                pending = j + lag, target
                out[j - 1] = (target, reason)
        if pending and j >= pending[0]:
            target = pending[1]
            if target == 1:
                if not g.blocked.iat[j]:
                    state = 1.0
            elif not g.can_sell.iat[j]:
                continue
            else:
                state = target
            pending = None
    return out


def trace(g, rows, lo, hi, orders, scene):
    """Reconstruct NAV from the R87 primitive. Multiplicative proportional drag for non-MY."""
    if scene == "delay" and any(z[0] == 0.5 for z in orders.values()):
        orders = single_position(g, lo, hi, orders, L.SCENES[scene][1])
    stats, events, (w, after, gross) = L.replay(g, rows, lo, hi, orders, scene)
    dt = g.dt.to_numpy()
    o = g.open.to_numpy()
    rate = L.SCENES[scene][0]
    loc = {x: j for j, x in enumerate(dt)}
    e = r78.e
    nav = gross.copy()
    drag = np.ones(len(g))
    cash = CAP
    qty = 0
    cuts = {loc[t["date"]]: t for t in events}
    assert len(cuts) == len(events)
    cost = 0.0
    fee_sum = 0
    if rows:
        for j in range(lo, hi):
            day = rows[j]
            if qty:
                cash += e.rounded(qty * day["div"] * 100)
                qty = r78.increase(qty, day["bonus"])
            if j in cuts:
                t = cuts[j]
                n = int(t["qty"])
                target = t["target"]
                sell = target < 1
                price = e.open_price(day, sell, rate)
                assert n > 0 and n == (
                    (qty if target == 0 else qty // 200 * 100)
                    if sell
                    else e.can_buy(price, cash, dt[j])
                )
                fee = sum(e.fee(price, n, sell, dt[j]))
                assert fee == round(t["fee"] * 100)
                fee_sum += fee
                impact = (
                    (price - e.rounded(day["open"] * 100)) * n * (-1 if sell else 1)
                )
                cost += (fee + impact) / CAP
                t["slippage"] = impact / 100
                cash += n * price * (1 if sell else -1) - fee
                qty += n * (-1 if sell else 1)
                assert min(cash, qty) >= 0
            op = qty * e.rounded(day["open"] * 100)
            close = qty * e.rounded(day["close"] * 100)
            after[j] = op / (cash + op)
            w[j] = close / (cash + close)
            nav[j] = (cash + close) / CAP
        assert fee_sum == round(stats["fees"] * 100)
    else:
        for j, t in cuts.items():
            sell = t["target"] < 1
            prev = w[j - 1] if j > lo else 0.0
            ratio = o[j] / g.close.iat[j - 1] if j > lo else 1.0
            pre_w = prev * ratio / (1 - prev + prev * ratio)
            tax = (10 if dt[j] < "2023-08-28" else 5) if sell else 0
            drag[j] = 1 - abs(pre_w - after[j]) * (2.5 + rate + tax) / 1e4
        nav *= np.cumprod(drag)
        cost = sum(
            nav[j]
            * (1 / drag[j] - 1)
            * ((gross[j - 1] if j > lo else 1.0) / gross[j])
            * (1 + (w[j - 1] if j > lo else 0.0) * (o[j] / g.close.iat[j - 1] - 1))
            for j in cuts
        )
    assert abs(nav[hi - 1] - 1 - stats["net" if rows else "proxy"]) < 2e-9
    deals = []
    active = None
    for j, t in cuts.items():
        dec = loc[t["decision"]] if t["decision"] != "initial" else lo - 1
        assert dec < j
        if t["target"] == 1:
            assert active is None, (scene, active, t)
            active = {
                "signal": t["decision"],
                "entry": dt[j],
                "lag": j - dec,
                "trim": None,
            }
            start = j
            prior = nav[j - 1] if j > lo else 1.0
        elif t["target"] == 0.5:
            assert active
            active["trim"] = dt[j]
        else:
            assert active
            deals.append(
                dict(
                    **active,
                    exit=dt[j],
                    held=j - start,
                    pnl=nav[j] - prior,
                    peak=max(0.0, nav[start : j + 1].max() - prior),
                )
            )
            active = None
    if active:
        deals.append(
            dict(
                **active,
                exit=None,
                held=hi - start,
                pnl=nav[hi - 1] - prior,
                peak=max(0.0, nav[start:hi].max() - prior),
            )
        )
    assert abs(sum(d["pnl"] for d in deals) - (nav[hi - 1] - 1)) < 1e-9
    return stats, events, deals, (w, after, nav), cost


def waves(g, lo, hi):
    turns = L.swings(g.close.to_numpy()[:hi])
    return [
        (a, b, "auto")
        for (a, _, kind), (b, _, _) in itertools.pairwise(turns)
        if kind == "low" and a >= lo
    ]


def score(g, segments, signals, path):
    w, after, nav = path
    dt, c, o = [g[k].to_numpy() for k in ["dt", "close", "open"]]
    result = []
    for a, b, kind in segments:
        record = middle(c, o, path, a, b)
        pre = w[a:b]
        post = after[a + 1 : b + 1]
        active = np.flatnonzero((pre > 0) | (post > 0))
        hit = bool(len(active))
        first = (
            0.0
            if w[a] > 0
            else (o[a + 1 + active[0]] / c[a] - 1 if hit else c[b] / c[a] - 1)
        )
        # Price move missed while flat after a full exit through next entry or peak.
        off = 0.0
        for j in np.flatnonzero((pre > 0) & (post == 0)) + a + 1:
            resume = np.flatnonzero(after[j + 1 : b + 1] > 0)
            back = o[j + 1 + resume[0]] if len(resume) else c[b]
            off += np.log(back / o[j])
        result.append(
            dict(
                **record,
                kind=kind,
                low=dt[a],
                high=dt[b],
                known=int(w[a] > 0 or signals[a:b].any()),
                hit=int(hit),
                carried=int(w[a] > 0),
                late=first,
                off=off,
                move=c[b] / c[a] - 1,
                earned=nav[b] / nav[a] - 1,
                account=nav[b] - nav[a],
            )
        )
    return result

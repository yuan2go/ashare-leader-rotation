"""R77: cash-flow persistence at the alert, precommitted floor at confirmation."""

import json
import math
import random
import sys
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
from itertools import accumulate
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R76"))
import study76 as past  # noqa: E402

prev, base, r, emit, old = past.prev, past.base, past.r, past.emit, past.old
e, fill, increase = base.e, base.prior.fill, base.prior.increase
ARMS = ("T", "A", "U", "F", "O", "D")
SCENES = ("base", "slip7", "T2")


def track(seed, steps):
    balances = list(accumulate(steps, initial=seed))[1:]
    return dict(
        remaining=float(seed + sum(steps)),
        first_empty=next((i for i, x in enumerate(balances, 1) if x <= 0), "")
        if seed > 0
        else "",
        burn=float(-100 * sum(steps) / seed) if seed > 0 and steps else "",
        speed=float(-100 * sum(steps) / seed / len(steps))
        if seed > 0 and steps
        else "",
    )


def persistent(prior, steps):
    return (
        sum(x > 0 for x in prior) >= 3
        and sum(prior) > 0
        and min(accumulate(steps, initial=sum(prior))) > 0
    )


def feature(w):
    known = len(w) == 10 and all(w)
    z = dict(
        available=int(known),
        U=0,
        F=0,
        added=0,
        flips="",
        prior_days="",
        days="",
        prior="",
        net="",
        remaining="",
        first_empty="",
        burn="",
        speed="",
        burst="",
        amount="",
        later="",
        refills="",
        post_net="",
        post_empty="",
        post_burn="",
        post_speed="",
    )
    if not known:
        return z
    values = [x["C"] for x in w]
    a, b = values[:5], values[5:]
    extra = [x["E"] for x in w[-5:]]

    def decide(v, y):
        u = int(sum(v[-5:]) > 0 or sum(y) > 0)
        return u, int(u or persistent(v[:5], v[5:]))

    u, f = decide(values, extra)
    flips = 0
    for j in range(10):
        v = values.copy()
        v[j] = 0
        y = extra.copy()
        if j >= 5:
            y[j - 5] = 0
        flips += decide(v, y)[1] != f
    z.update(
        U=u,
        F=f,
        added=f - u,
        flips=flips,
        prior_days=sum(x > 0 for x in a),
        days=sum(x > 0 for x in b),
        prior=float(sum(a)),
        net=float(sum(b)),
        **track(sum(a), b),
    )
    if max(b) > 0:
        j = b.index(max(b))
        later = b[j + 1 :]
        t = track(b[j], later)
        z.update(
            burst=w[j + 5]["date"],
            amount=float(b[j]),
            later=len(later),
            refills=sum(x > 0 for x in later),
            post_net=float(sum(later)),
            post_empty=t["first_empty"],
            post_burn=t["burn"],
            post_speed=t["speed"],
        )
    return z


def panel(days, bars):
    out = {}
    for i, d in enumerate(days):
        w = [bars.get(day) for day in days[max(0, i - 9) : i + 1]]
        z = feature(w)
        for k in ("L", "E"):
            for key, v in feature(
                [dict(x, C=x[k]) for x in w] if z["available"] else []
            ).items():
                if key not in ("available", "U", "F", "added", "flips"):
                    z[k + "_" + key] = v
        z["late_F"] = out[days[i - 1]]["F"] if i else 0
        z["late_U"] = out[days[i - 1]]["U"] if i else 0
        out[d] = z
    return out


def floor_cents(rows, k, s):
    price = Fraction(rows[k]["low"])
    for j in range(k + 1, s + 1):
        price *= Fraction(rows[j]["reference"]) / Fraction(str(rows[j - 1]["close"]))
    return math.ceil(100 * price)


def auction(rows, k, s, slip):
    x = rows[s]
    minimum = floor_cents(rows, k, s)
    bid = e.open_price(x, True, slip)
    return dict(
        sale=x["date"],
        floor=minimum / 100,
        opening=x["open"],
        price=bid / 100,
        margin=(bid - minimum) / 100,
        reject=int(bid < minimum),
        gap_pct=100 * (x["op"] / rows[k]["px"] - 1),
        target=0.97 * x["open"],
    )


def ledger(h, a, b, arm, scene, *, capital=base.CAP, omit=None):
    """Real-time loop. A rejected sale expires at the open, freeing this close."""
    rows = h.rows
    slip, lag = e.SCENARIOS[scene]
    guard = arm in ("D", "O", "late_D")
    flow_key = {"O": "U", "D": "F", "late_D": "late_F"}.get(arm, arm)
    peak = cash = capital * 100
    due = wallet = fees = divs = blocks = 0
    gap = watch = pending = None
    dd = 0
    path, legs, cancel = [], [], []
    for i in range(a, b + 1):
        x = rows[i]
        day = x["date"]
        if i == a:
            assert e.fillable(x, False)
            qty = e.can_buy(e.open_price(x, False, slip), cash, day)
            flow, fees = fill(x, qty, False, slip)
            cash += flow
            reserved = cash
        else:
            div = e.rounded(qty * x["div"] * 100)
            cash += div
            divs += div
            qty = increase(qty, x["bonus"])
            if gap is not None:
                due = increase(due, x["bonus"])
        if pending and i >= pending[0]:
            _, sell, o, k, reason = pending
            if not e.fillable(x, sell):
                blocks += 1
            elif sell and guard and (quote := auction(rows, k, i, slip))["reject"]:
                cancel.append(dict(origin=h.dates[o], decision=h.dates[k], **quote))
                pending = None
            else:
                pending = None
                n = (
                    qty // 200 * 100
                    if sell
                    else e.can_buy(e.open_price(x, False, slip), wallet, day)
                )
                assert n > 0 and n % 100 == 0
                flow, fee = fill(x, n, sell, slip)
                if sell:
                    assert gap is None
                    gap = i
                    due = qty
                    start_fee = fees
                    legs.append(
                        dict(
                            origin=h.dates[o],
                            decision=h.dates[k],
                            sale=day,
                            sold=n,
                            carry=wallet / 100,
                            proceeds=flow / 100,
                            buy_signal="",
                            cover="",
                            final="",
                            change="",
                            days="",
                            why="pending",
                            remaining="",
                            fees="",
                        )
                    )
                else:
                    assert gap is not None
                    legs[-1].update(
                        buy_signal=h.dates[k],
                        cover=day,
                        final=n,
                        change=qty + n - due,
                        days=i - gap,
                        why=reason,
                        remaining=(wallet + flow) / 100,
                        fees=(fees + fee - start_fee) / 100,
                    )
                    gap = None
                cash += flow
                wallet += flow
                fees += fee
                qty += -n if sell else n
        if pending is None and gap is not None:
            pull = x["px"] <= 0.97 * rows[gap]["op"]
            if pull or i - gap >= 19:
                pending = (i + 1 + lag, False, o, i, "pull" if pull else "expiry")
        if gap is None and pending is None:
            if (
                watch is None
                and i != omit
                and i in h.sig
                and h.sig[i]["G"]
                and not x[flow_key]
            ):
                watch = i
            if watch is not None:
                state, k = prev.confirm(rows, watch, h.sig[watch], i)
                if k is not None:
                    assert k == i
                    pending = (i + 1 + lag, True, watch, i, "sell")
                if state != "pending":
                    watch = None
        assert cash >= wallet >= 0 and cash - wallet == reserved + divs and qty > 0
        nav = cash + qty * e.rounded(x["close"] * 100)
        peak = max(peak, nav)
        dd = max(dd, 1 - nav / peak)
        path.append((qty, cash, nav, wallet, pending, gap, watch))
    moves = [t["change"] for t in legs if t["cover"]]
    rec = dict(
        shares=qty,
        cash=cash / 100,
        nav=nav / 100,
        fees=fees / 100,
        dd=round(100 * dd, 5),
        dividends=divs / 100,
        closed=len(moves),
        positive=sum(v > 0 for v in moves),
        negative=sum(v < 0 for v in moves),
        worst=min(moves, default=""),
        open_gap=int(gap is not None),
        pending_sell=int(bool(pending and pending[1])),
        blocks=blocks,
        cancelled=len(cancel),
    )
    return rec, legs, path, cancel


def opportunity(h, z, scene):
    rows = h.rows
    k = h.idx[z["decision"]]
    slip, lag = e.SCENARIOS.get(scene, (2, int(scene == "sell_late")))
    wait = 1 if scene == "buy_late" else 0 if scene == "sell_late" else lag
    s = next(
        (i for i in range(k + 1 + lag, len(rows)) if e.fillable(rows[i], True)), None
    )
    result = dict(
        scene=scene,
        sale="",
        floor="",
        opening="",
        price="",
        margin="",
        reject="",
        gap_pct="",
        target="",
        observed=0,
        mature="",
        best="",
        lot_days="",
        cheapest="",
        low_space="",
        trigger="",
        cover="",
        cover_price="",
        why="",
        change="",
        net20="",
        net_end="",
    )
    if s is None:
        return result
    result.update(auction(rows, k, s, slip), observed=min(20, len(rows) - s - 1))
    if s + 20 >= len(rows):
        return result
    assert not any(x["bonus"] for x in rows[k + 1 : s + 1])
    money = fill(rows[s], 5000, True, slip)[0]
    due, held = 10000, 5000
    choices = []
    for j in range(s + 1, s + 21):
        bar = rows[j]
        due = increase(due, bar["bonus"])
        held = increase(held, bar["bonus"])
        if e.fillable(bar, False):
            n = e.can_buy(e.open_price(bar, False, slip), money, bar["date"])
            choices.append((held + n - due, bar["op"], bar["date"]))
    low = min(choices, key=lambda v: v[1])
    trigger = next(
        j
        for j in range(s, s + 20)
        if rows[j]["px"] <= 0.97 * rows[s]["op"] or j == s + 19
    )
    cover = next(
        (j for j in range(trigger + 1 + wait, len(rows)) if e.fillable(rows[j], False)),
        None,
    )
    result.update(
        mature=h.dates[s + 20],
        best=max(v[0] for v in choices),
        lot_days=sum(v[0] >= 100 for v in choices),
        cheapest=low[2],
        low_space=100 * (1 - low[1] / rows[s]["op"]),
        trigger=h.dates[trigger],
        why="pull" if rows[trigger]["px"] <= 0.97 * rows[s]["op"] else "expiry",
    )
    if cover is None:
        return result
    # Revalue both accounts at D20 even when a delayed cover occurs later.
    end = max(s + 20, cover)
    units = [5000, 10000]
    cash = [money, 0]
    for j in range(s + 1, end + 1):
        bar = rows[j]
        for t in (0, 1):
            cash[t] += e.rounded(units[t] * bar["div"] * 100)
            units[t] = increase(units[t], bar["bonus"])
        if j == cover:
            n = e.can_buy(e.open_price(bar, False, slip), money, bar["date"])
            cash[0] += fill(bar, n, False, slip)[0]
            units[0] += n
            result.update(
                cover=bar["date"], cover_price=bar["open"], change=units[0] - units[1]
            )
        net = (
            cash[0] - cash[1] + (units[0] - units[1]) * e.rounded(bar["close"] * 100)
        ) / 100
        if j == s + 20:
            result["net20"] = net
    result["net_end"] = net
    return result


def decisions(h, ts, features):
    for z in ts:
        origin = z["origin"]
        f = features[origin]
        for scene in (*SCENES, "sell_late", "buy_late"):
            q = opportunity(h, z, scene)
            if scene == "base":
                for a, b in [
                    ("sale", "sale"),
                    ("mature", "maturity"),
                    ("change", "t_change"),
                    ("net20", "t_net"),
                    ("best", "best_change"),
                    ("cover", "t_day"),
                ]:
                    assert q[a] == z[b], (origin, a, q[a], z[b])
            flags = dict(
                T=0,
                A=z["A"],
                U=z["U"],
                F=f["F"],
                O=int(z["U"] or q["reject"]) if q["sale"] else "",
                D=int(f["F"] or q["reject"]) if q["sale"] else "",
            )
            yield dict(
                **{
                    k: z[k]
                    for k in (
                        "origin",
                        "wave",
                        "first",
                        "unresolved",
                        "label",
                        "decision",
                    )
                },
                **q,
                **flags,
                added=f["added"],
                available=f["available"],
                burn=f["burn"],
                post_speed=f["post_speed"],
                refills=f["refills"],
                later=f["later"],
                post_empty=f["post_empty"],
            )


def stats(items, arm):
    x = [v["change"] if not v[arm] else 0 for v in items]
    hard = [v for v in items if not v["lot_days"] and v["change"] < 0]
    return dict(
        n=len(items),
        skip=sum(v[arm] for v in items),
        gains=sum(v["change"] > 0 for v in items),
        kept=sum(t > 0 for t in x),
        loss=sum(v["change"] < 0 for v in items),
        left=sum(t < 0 for t in x),
        hard=len(hard),
        avoided=sum(v[arm] for v in hard),
        mean=mean(x),
        net=mean(v["net20"] if not v[arm] else 0 for v in items),
        tail=base.short_tail(x),
    )


def paired(items, arm):
    groups = defaultdict(list)
    for z in items:
        groups[z["wave"]].append(
            ((z["U"] - z[arm]) * z["change"], (z["U"] - z[arm]) * z["net20"])
        )
    values = [
        (sum(x for x, y in g), sum(y for x, y in g), len(g)) for g in groups.values()
    ]

    def avg(v):
        a, b, n = map(sum, zip(*v))
        return a / n, b / n

    g = random.Random(77)
    sims = [avg(g.choices(values, k=len(values))) for _ in range(5000)]
    drop = [avg(values[:i] + values[i + 1 :]) for i in range(len(values))]
    rec = dict(waves=len(values))
    for j, k in enumerate(("shares", "nav")):
        a = sorted(z[j] for z in sims)
        ds = [z[j] for z in drop]
        rec.update(
            {
                k: avg(values)[j],
                k + "_low": a[124],
                k + "_high": a[4874],
                k + "_min": min(ds),
                k + "_max": max(ds),
                k + "_positive": sum(x > 0 for x in ds),
            }
        )
    return rec


def analyse(data, features, out):
    tables = defaultdict(list)
    for scene in SCENES:
        items = [v for v in data if v["scene"] == scene and v["mature"] and v["cover"]]
        for scope, rows in [
            ("all", items),
            ("first", [v for v in items if v["first"]]),
            ("unresolved", [v for v in items if v["unresolved"]]),
            ("early", [v for v in items if v["origin"] < "2021"]),
            ("later", [v for v in items if v["origin"] >= "2021"]),
        ]:
            for arm in ARMS:
                meta = dict(scene=scene, scope=scope, arm=arm)
                tables["groups"].append(dict(**meta, **stats(rows, arm)))
                if arm in ("F", "O", "D") and scope in ("all", "first"):
                    tables["paired"].append(dict(**meta, **paired(rows, arm)))
            for pool in ("all", "U_allowed"):
                bins = defaultdict(list)
                for z in rows:
                    if pool == "U_allowed" and z["U"]:
                        continue
                    f = features[z["origin"]]
                    for k in ("", "L_", "E_"):
                        if f[k + "burn"] != "":
                            burn = f[k + "burn"]
                            bins[
                                k + "prior",
                                "spent"
                                if f[k + "first_empty"]
                                else "inflow"
                                if burn < 0
                                else "retained",
                            ].append(z)
                        if f[k + "later"]:
                            bins[k + "refill", int(f[k + "refills"] > 0)].append(z)
                            bins[
                                k + "burst",
                                "empty" if f[k + "post_empty"] else "positive",
                            ].append(z)
                            bins[
                                k + "speed",
                                "adding"
                                if f[k + "post_speed"] < 0
                                else "at_least_100pct"
                                if f[k + "post_speed"] >= 100
                                else "slower",
                            ].append(z)
                    bins["open", z["reject"]].append(z)
                    bins["flow", z["F"]].append(z)
                for (k, v), g in bins.items():
                    tables["strata"].append(
                        dict(
                            scene=scene,
                            scope=scope,
                            pool=pool,
                            feature=k,
                            value=v,
                            **stats(g, "T"),
                        )
                    )
    for k, rows in tables.items():
        emit(out, k, rows)


def actual_room(h, b, orders, curve, scene):
    """Independent opportunities under each continuous account's actual sale wallet."""
    slip = e.SCENARIOS[scene][0]
    for t in orders:
        s = h.idx[t["sale"]]
        if s + 20 > b:
            continue
        held = curve[s][0]
        wallet = curve[s][3]
        assert wallet == round((t["carry"] + t["proceeds"]) * 100)
        due = held + t["sold"]
        ceiling1 = ceiling(t["sold"] + 100, wallet, t["sale"], slip)
        choices = []
        for j in range(s + 1, s + 21):
            bar = h.rows[j]
            due = increase(due, bar["bonus"])
            held = increase(held, bar["bonus"])
            if e.fillable(bar, False):
                n = e.can_buy(e.open_price(bar, False, slip), wallet, bar["date"])
                choices.append((held + n - due, bar["date"], bar["open"]))
        best = max(choices, key=lambda x: x[0])
        yield dict(
            origin=t["origin"],
            sale=t["sale"],
            sold=t["sold"],
            wallet=wallet / 100,
            plus100=ceiling1,
            action=int(any(x["div"] or x["bonus"] for x in h.rows[s + 1 : s + 21])),
            lot_days=sum(x[0] >= 100 for x in choices),
            best=best[0],
            first_best=best[1],
            opening=best[2],
            change=t["change"],
            cover=t["cover"],
            why=t["why"],
        )


def accounts(h, subs, out, audit):
    tables = defaultdict(list)
    keys = (*base.prior.KEY, "arm")

    def ident(z):
        return tuple(z[k] for k in keys)

    accounts = {ident(z): z for z in prev.read(past.HERE / "report/accounts.csv")}
    legs = defaultdict(list)
    for z in prev.read(past.HERE / "report/cycles.csv"):
        legs[ident(z)].append(z)
    for window, start, end, scene, ref in accounts:
        if ref != "H":
            continue
        a, b = h.idx[start], h.idx[end]
        hold = base.replay(h, a, b, "H", scene)[0]
        recent = window == "extended" and start == base.JUL
        for arm in (*ARMS, "late_U", "late_F", "late_D"):
            if arm.startswith("late_") and scene != "base":
                continue
            key = window, start, end, scene, arm
            meta = dict(zip(keys, key))
            rec, orders, path, cancel = ledger(h, a, b, arm, scene)
            row = dict(**meta, **base.relative(rec, hold))
            tables["accounts"].append(row)
            tables["cycles"].extend(dict(**meta, **z) for z in orders)
            tables["cancelled"].extend(dict(**meta, **z) for z in cancel)
            if window == "main" and arm in ("U", "F", "D", "A"):
                assert a == 0
                tables["wallet_room"].extend(
                    dict(**meta, **item)
                    for item in actual_room(h, b, orders, path, scene)
                )
            if arm in ("A", "U", "T"):
                refrow = accounts[key]
                for k, v in row.items():
                    if k != "cancelled":
                        assert str(v) == refrow[k], (key, k, v, refrow[k])
                for z, t in zip(orders, legs[key], strict=True):
                    assert all(str(v) == t[k] for k, v in z.items())
                book = old.gated(h, {h.dates[i]: dict(X=h.rows[i][arm]) for i in h.sig})
                prior = base.replay(book, a, b, "T", scene)[2]
                assert path == [v[:7] for v in prior]
                audit["anchors"] += 1
                audit["anchor_legs"] += len(orders)
                audit["anchor_days"] += len(path)
            if window == "extended" and arm in ("D", "O", "F", "late_D", "late_F"):
                for j, sub in subs.items():
                    if a <= j < b:
                        assert ledger(sub, a, j, arm, scene)[2] == path[: j - a + 1]
                        audit["prefix"] += 1
            if recent and scene == "base":
                for i, (qty, cash, nav, wallet, pending, gap, watch) in enumerate(
                    path, a
                ):
                    tables["recent"].append(
                        dict(
                            date=h.dates[i],
                            arm=arm,
                            shares=qty,
                            cash=cash / 100,
                            nav=nav / 100,
                            gap=int(gap is not None),
                            pending=("sell" if pending[1] else "buy")
                            if pending
                            else "",
                        )
                    )
            if (window == "main" or recent) and arm in ("D", "U", "F"):
                for cap in base.CAPS[:3]:
                    bench = base.replay(h, a, b, "H", scene, capital=cap)[0]
                    z = ledger(h, a, b, arm, scene, capital=cap)[0]
                    tables["capital"].append(
                        dict(**meta, capital=cap, **base.relative(z, bench))
                    )
                if scene == "base":
                    for t in orders:
                        y = ledger(h, a, b, arm, scene, omit=h.idx[t["origin"]])[0]
                        tables["omit"].append(
                            dict(**meta, removed=t["origin"], **base.relative(y, hold))
                        )
    for name, rows in tables.items():
        emit(out, name, rows)
        audit[name] = len(rows)


def ceiling(n, wallet, day, slip):
    """Static no-limit quote in cents. Buy order fees include the minimum."""

    def ok(p):
        price = e.rounded(p * (1 + slip / 10000))
        return n * price + e.costs(price, n, False, day) <= wallet

    lo, hi = 0, wallet // n + 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if ok(mid):
            lo = mid
        else:
            hi = mid
    assert ok(lo) and not ok(hi)
    return lo / 100


def diagnostic(h, ds, bars, features, data, out):
    balances = []
    prices = []
    restore = []
    for z in data:
        origin = z["origin"]
        if z["scene"] == "base" and features[origin]["available"]:
            i = ds.index(origin)
            total = 0
            for j, d in enumerate(ds[i - 9 : i + 1]):
                bar = bars[d]
                total += bar["C"]
                balances.append(
                    dict(
                        origin=origin,
                        date=d,
                        step=j - 4,
                        large=float(bar["L"]),
                        extra=float(bar["E"]),
                        net=float(bar["C"]),
                        balance=float(total),
                    )
                )
        if not z["mature"]:
            continue
        s = h.idx[z["sale"]]
        slip = e.SCENARIOS.get(z["scene"], e.SCENARIOS["base"])[0]
        cash = fill(h.rows[s], 5000, True, slip)[0]
        one = ceiling(5100, cash, z["sale"], slip)
        even = ceiling(5000, cash, z["sale"], slip)
        low = h.rows[h.idx[z["cheapest"]]]["open"]
        event = any(x["div"] or x["bonus"] for x in h.rows[s + 1 : s + 21])
        prices.append(
            dict(
                origin=origin,
                scene=z["scene"],
                sale=z["sale"],
                cash=cash / 100,
                even=even,
                plus100=one,
                action=int(event),
                lowest_date=z["cheapest"],
                lowest=low,
                room=round(one - low, 2) if not event else "",
                best=z["best"],
            )
        )
    b = h.idx[base.CUT]
    origins = [
        z["origin"]
        for z in data
        if z["scene"] == "base" and z["origin"] <= base.CUT and z["added"]
    ]
    for scene in SCENES:
        f = ledger(h, 0, b, "F", scene)[0]
        u, _, path, _ = ledger(h, 0, b, "U", scene)
        for day in origins + ["all"]:
            restored = origins if day == "all" else [day]
            rows = [
                dict(x, F=x["U"]) if x["date"] in restored else x
                for x in h.rows[: b + 1]
            ]
            sub = base.History(rows)
            y, legs, curve, _ = ledger(sub, 0, b, "F", scene)
            if day == "all":
                assert curve == path and y == u
            restore.append(
                dict(
                    scene=scene,
                    restore=day,
                    delta_F=y["shares"] - f["shares"],
                    delta_U=y["shares"] - u["shares"],
                    net_F=round(y["nav"] - f["nav"], 2),
                    net_U=round(y["nav"] - u["nav"], 2),
                    change=next((z["change"] for z in legs if z["origin"] == day), ""),
                    sales=" ".join(z["origin"] for z in legs),
                )
            )
    for name, items in [
        ("balances", balances),
        ("ceilings", prices),
        ("restore", restore),
    ]:
        emit(out, name, items)


def run(older, d, folder, out):
    out.mkdir(exist_ok=True, parents=True)
    rows, meta = prev.load(older, d)
    reference = past.HERE / "report/audit.json"
    anchor = json.loads(reference.read_bytes())
    assert meta == anchor["input"]
    audit = dict(
        protocol=r.sha(HERE / "protocol.md"),
        diagnostic=r.sha(HERE / "diagnostic.md"),
        R76=r.sha(reference),
        input=meta,
        coverage=[],
        anchors=0,
        anchor_days=0,
        anchor_legs=0,
        prefix=0,
        phases=[],
    )
    days, sources = old.inputs(folder, rows, meta, audit, older, d)
    assert audit["files"] == anchor["files"] and audit["coverage"] == anchor["coverage"]
    bars = past.prices(folder, past.last.load_bars(folder, sources[old.REF]))
    raw = json.loads(
        (folder / f"{old.REF}_daily.json").read_text(), parse_float=Decimal
    )
    for v in raw["items"]:
        item = dict(zip(raw["fields"], v, strict=True))
        bars[old.iso(item["trade_date"])]["low"] = item["low"]
    features = panel(days, bars)
    subs = {}
    for end, phase in [
        (r.POL["cut"], "cut"),
        (base.CUT, "pre"),
        (r.FREEZE, "freeze"),
        (r.END, "extended"),
    ]:

        def limit(data):
            return {k: v for k, v in data.items() if k <= end}

        ds = [x for x in days if x <= end]
        f = panel(ds, limit(bars))
        assert f == limit(features)
        h = base.History([dict(x) for x in rows if x["date"] <= end])
        _, flow, peer, z, _ = past.build(
            h, ds, limit(bars), {k: limit(v) for k, v in sources.items()}
        )
        for row in h.rows:
            t = row["date"]
            if t in z:
                assert z[t]["U"] == f[t]["U"]
            row.update(
                T=0,
                A=z[t]["A"] if t in z else 0,
                low=bars[t]["low"],
                reference=bars[t]["ref"],
                **{k: f[t][k] for k in ("U", "F", "late_U", "late_F")},
            )
        subs[len(h.rows) - 1] = h
        if phase == "cut":
            continue
        with TemporaryDirectory() as temp:
            alerts, ts = past.events(h, ds, flow, peer, z, phase, Path(temp))
            for key in ("alerts", "waves", "decisions"):
                name = key + "_" + phase + ".csv"
                assert (Path(temp) / name).read_bytes() == (
                    past.HERE / "report" / name
                ).read_bytes()
        data = list(decisions(h, ts, f))
        emit(out, "decisions_" + phase, data)
        waves = []
        for w in h.waves:
            sample = [
                x for x in data if x["scene"] == "base" and x["wave"] == w["wave"]
            ]
            waves.append(
                dict(
                    **w,
                    T=len(sample),
                    mature=sum(bool(x["mature"]) for x in sample),
                    **{
                        arm + "_skip": sum(x[arm] == 1 for x in sample)
                        for arm in ("U", "F", "O", "D")
                    },
                )
            )
        emit(out, "waves_" + phase, waves)
        emit(
            out,
            "alerts_" + phase,
            [
                dict(
                    **{
                        k: x[k]
                        for k in (
                            "origin",
                            "wave",
                            "G",
                            "decision",
                            "state",
                            "label",
                            "known",
                            "A",
                            "U",
                        )
                    },
                    F=f[x["origin"]]["F"],
                )
                for x in alerts
            ],
        )
        audit["phases"].append(
            dict(
                end=end,
                traded=len(h.rows),
                waves=len(waves),
                no_alert=sum(not w["R"] for w in waves),
                alerts=len(alerts),
                G=sum(x["G"] for x in alerts),
                T=len(ts),
                mature=sum(bool(z["maturity"]) for z in ts),
            )
        )
        if phase == "pre":
            analyse(data, f, out)
        if phase == "extended":
            watch = sorted(set(z) | {day for day in ds if day >= base.JUL})
            emit(out, "features", [dict(date=day, **f[day]) for day in watch])
            for j, sub in subs.items():
                assert sub.sig == {i: v for i, v in h.sig.items() if i <= j}
            accounts(h, subs, out, audit)
            diagnostic(h, ds, bars, f, data, out)
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print({k: v for k, v in audit.items() if k not in ("input", "coverage", "files")})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    run(*map(Path, sys.argv[1:]))

"""R79 dates and execution primitives. Only the size of a turn sale may change."""

from input80 import END, read
from inputs79 import JUL, s

e = s.e
MODES = ("D", "price", "fund", "late", "clean")


def half(score):
    return score == 1.5 or score >= 2


def size(qty, full):
    return qty // (200 if full else 400) * 100


def moves(rows, j):
    base = rows[j]["op"]
    rr = [rows[i]["op"] / base - 1 for i in range(j + 1, j + 21)]
    out = {}
    for k in (5, 10, 20):
        out["up" + str(k)] = 100 * max(0, max(rr[:k]))
        out["down" + str(k)] = -100 * min(0, min(rr[:k]))
    low = next((i for i, v in enumerate(rr, 1) if v + 1 <= 0.95), 0)
    high = next((i for i, v in enumerate(rr[:5], 1) if v + 1 >= 1.05), 0)
    out.update(deep=int(bool(low)), fast=int(bool(high)), low_day=low, high_day=high)
    return out


def fixed_trade(h, event, full):
    """No initial residual cash. Shadow quotes before actual cover never fund a trade."""
    rows = h.rows
    slip, sl, bl = s.timing(event["scene"])
    k = h.idx[event["decision"]]
    a = next(i for i in range(k + 1 + sl, len(rows)) if e.fillable(rows[i], True))
    assert h.dates[a] == event["sale"]
    n = size(10000, full)
    wallet, fee = s.fill(rows[a], n, True, slip)
    q = 10000 - n
    due = 10000
    extra = 0
    trigger = cover = None
    worst = ratio = 0.0
    worst_day = ratio_day = ""
    for i in range(a, max(a + 21, h.idx[event["cover"]] + 1)):
        x = rows[i]
        day = x["date"]
        if i > a:
            extra += e.rounded(q * x["div"] * 100) - e.rounded(due * x["div"] * 100)
            q, due = (s.increase(v, x["bonus"]) for v in (q, due))
            if cover is None and e.fillable(x, False):
                possible = e.can_buy(e.open_price(x, False, slip), wallet, day)
                gap = due - q
                shortage = gap - possible
                if shortage > worst:
                    worst_day = day
                if shortage / gap > ratio:
                    ratio_day = day
                worst = max(worst, shortage)
                ratio = max(ratio, shortage / gap)
                if trigger is not None and i >= trigger + 1 + bl:
                    cash, commission = s.fill(x, possible, False, slip)
                    fee += commission
                    wallet += cash
                    q += possible
                    assert possible > 0 and wallet >= 0
                    cover = i
                    change = q - due
                    severe = int(-10 * change > gap)
                    short_pct = 100 * max(0, -change) / gap
        if trigger is None and (x["px"] <= 0.97 * rows[a]["op"] or i - a >= 19):
            trigger = i
        if i == a + 20:
            net = (extra + wallet + (q - due) * e.rounded(x["close"] * 100)) / 100
    assert h.dates[trigger] == event["trigger"] and h.dates[cover] == event["cover"]
    assert h.dates[a + 20] == event["mature"]
    if full:
        assert (change, net) == (int(event["change"]), float(event["net20"]))
    return {
        "shares": change,
        "nav": net,
        "loss": max(0, -change),
        "severe": severe,
        "actual_pct": short_pct,
        "worst_day": worst_day,
        "ratio_day": ratio_day,
        "max_short": worst,
        "max_pct": ratio * 100,
        "fees": fee / 100,
    }


def independent(h, fixed, scores):
    records = []
    for t in fixed:
        info = {
            k: t[k]
            for k in ("wave", "scene", "origin", "sale", "trigger", "cover", "mature")
        }
        a = h.idx[t["sale"]]
        signal = scores[t["origin"]]
        fwd = moves(h.rows, a)
        assert fwd["deep"] == int(t["deep"])
        info.update(
            signal,
            **fwd,
            days=h.idx[t["cover"]] - a,
            basis=e.open_price(h.rows[a], True, s.timing(t["scene"])[0]),
        )
        for name in ("B", "Q"):
            trade = fixed_trade(h, t, name == "B")
            info.update({name + "_" + k: v for k, v in trade.items()})
        records.append(info)
    return records


def roll(h, a, b, scene, capital, orders, mode, scores):
    # B and U provide size-independent dates. Recompute fills, wallet and holdings from scratch.
    slip, _, _ = s.timing(scene)
    sales = {h.idx[v["sale"]]: v for v in orders}
    assert len(sales) == len(orders)
    cash = peak = capital * 100
    dividends = wallet = fees = q = due = 0
    dd = 0.0
    active = None
    ledger = []
    path = []
    for i in range(a, b + 1):
        x = h.rows[i]
        day = x["date"]
        if i == a:
            q = e.can_buy(e.open_price(x, False, slip), cash, day)
            amount, fees = s.fill(x, q, False, slip)
            cash += amount
            reserved = cash
        else:
            div = e.rounded(q * x["div"] * 100)
            dividends += div
            cash += div
            q = s.increase(q, x["bonus"])
            due = s.increase(due, x["bonus"])
        if i in sales:
            assert active is None and e.fillable(x, True)
            active = sales[i]
            origin = active["origin"]
            turn = origin in scores
            full = (
                not turn
                or mode == "B"
                or (mode in MODES and half(scores[origin][mode]))
            )
            assert mode != "U" or not turn
            n = size(q, full)
            assert n > 0
            due = q
            proceeds, fee = s.fill(x, n, True, slip)
            q -= n
            wallet += proceeds
            cash += proceeds
            fees += fee
            leg = {
                "origin": origin,
                "turn": int(turn),
                "decision": active["decision"],
                "sale": day,
                "start_qty": due,
                "sold": n,
                "cover": "",
                "bought": "",
                "change": "",
                "severe": "",
            }
            ledger.append(leg)
        if active and active["cover"] == day:
            assert e.fillable(x, False)
            n = e.can_buy(e.open_price(x, False, slip), wallet, day)
            assert n > 0
            flow, fee = s.fill(x, n, False, slip)
            wallet += flow
            cash += flow
            fees += fee
            leg.update(
                cover=day,
                bought=n,
                change=q + n - due,
                severe=int((due - q - n) * 10 > due - q),
            )
            q += n
            active = None
            due = 0
        assert cash >= wallet >= 0 and q > 0 and cash - wallet == reserved + dividends
        nav = cash + q * e.rounded(x["close"] * 100)
        peak = max(peak, nav)
        dd = max(dd, 1 - nav / peak)
        path.append((q, cash, nav, wallet))
    closed = [z["change"] for z in ledger if z["cover"]]
    return (
        {
            "shares": q,
            "cash": cash / 100,
            "nav": nav / 100,
            "fees": fees / 100,
            "dd": round(100 * dd, 5),
            "closed": len(closed),
            "open_gap": int(active is not None),
            "worst": min(closed, default=""),
            "severe": sum(z["severe"] for z in ledger if z["cover"]),
        },
        ledger,
        path,
    )


def accounts(packs, scores, tables):
    h = packs[END].h
    checked = days = prefixes = 0
    for z in read(79, "accounts"):
        if z["arm"] not in ("B", "U"):
            continue
        window, start, end, scene, original = (z[k] for k in s.KEY)
        cap = int(z["capital"])
        a, b = h.idx[start], h.idx[end]
        recent = window == "extended" and start == JUL
        plan = packs[END].plans[original]
        _, orders, past, _ = s.replay(plan, a, b, "U", scene, capital=cap)
        benchmark = scene if scene in s.e.SCENARIOS else "base"
        hold = s.base.replay(h, a, b, "H", benchmark, capital=cap)[0]
        modes = ["U"] if original == "U" else ["B", "Q", "D"]
        if original == "B" and scene == "base" and cap == 450000:
            modes.extend(MODES[1:])
        for arm in modes:
            keys = {
                "window": window,
                "start": start,
                "end": end,
                "scene": scene,
                "capital": cap,
                "arm": arm,
            }
            rec, legs, path = roll(h, a, b, scene, cap, orders, arm, scores)
            result = s.base.relative(rec, hold)
            tables["accounts"].append(keys | result)
            if arm == original:
                assert all(str(v) == z[k] for k, v in result.items() if k != "severe")
                assert path == [v[:4] for v in past]
                checked += 1
                days += len(path)
            if cap != 450000:
                continue
            if window == "case" and scene == "base" and arm in ("U", "B", "Q", "D"):
                for j, ps in enumerate(path, a):
                    if h.dates[j] >= "2026-12-16":
                        tables["case"].append(
                            {
                                "arm": arm,
                                "date": h.dates[j],
                                "qty": ps[0],
                                "nav": ps[2] / 100,
                                "wallet": ps[3] / 100,
                                "pending": ("sell" if past[j - a][4][1] else "buy")
                                if past[j - a][4]
                                else "",
                            }
                        )
            if window in ("case", "main", "extended") and arm in ("U", "B", "D", "Q"):
                for v in legs:
                    tables["cycles"].append(keys | v)
            if (
                (recent or window == "main")
                and scene == "base"
                and arm in ("B", "D", "Q", "U")
            ):
                for v in legs:
                    alt = s.replay(plan, a, b, "U", scene, omit=h.idx[v["origin"]])[1]
                    new = roll(h, a, b, scene, cap, alt, arm, scores)[0]
                    tables["omit"].append(
                        keys | {"removed": v["origin"]} | s.base.relative(new, hold)
                    )
            if window == "extended" and arm == "D":
                for t, pack in packs.items():
                    j = h.idx[t]
                    if a <= j < b:
                        short = s.replay(pack.plans["B"], a, j, "U", scene)[1]
                        assert (
                            path[: j - a + 1]
                            == roll(pack.h, a, j, scene, cap, short, arm, scores)[2]
                        )
                        prefixes += 1
    return {"anchors": checked, "days": days, "prefixes": prefixes}

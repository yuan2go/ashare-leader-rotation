"""Independent whole-lot accounts. All orders wait for an eligible open."""

import numpy as np
from source81 import read, roll, s

e = s.e
OLD = ("H", "U", "B", "Q", "D")
NEW = ("M", "I", "S", "L")
CAP = 450000
SCENES = ("base", "slip7", "T2", "sell_late", "buy_late")


def decide(sig, i, mode, active, staged):
    if mode in ("M", "E", "P"):
        risk = sig[mode][i]
        return ("sell" if risk else "buy") if risk != active else ""
    x = sig["X"][i]
    if not active:
        return "sell" if x == 3 else ""
    if sig["repaired"][i] or (mode == "I" and x < 3):
        return "buy"
    if mode == "S" and x < 3 and not staged:
        return "half"
    return ""


def execute(h, sig, a, b, mode, scene="base", cap=CAP, skip=None):
    slip, sl, bl = s.timing(scene)
    cash = cap * 100
    q = due = wallet = divs = 0
    active = staged = False
    pending = ""
    eligible = origin = -1
    leg = None
    legs = []
    path = []
    for i in range(a, b + 1):
        x = h.rows[i]
        day = x["date"]
        if i == a:
            assert e.fillable(x, False)
            q = e.can_buy(e.open_price(x, False, slip), cash, day)
            cash += s.fill(x, q, False, slip)[0]
            reserve = cash
        else:
            div = e.rounded(q * x["div"] * 100)
            divs += div
            cash += div
            q = s.increase(q, x["bonus"])
            due = s.increase(due, x["bonus"])
        if active and e.fillable(x, False):
            assert leg is not None
            gap = due - q
            possible = e.can_buy(e.open_price(x, False, slip), wallet, day)
            leg["max_short"] = max(leg["max_short"], gap - possible)
            leg["max_pct"] = max(leg["max_pct"], 100 * (gap - possible) / gap)
        if pending and i >= eligible and e.fillable(x, pending == "sell"):
            if pending == "sell":
                assert not active
                due = q
                n = q // 200 * 100
                assert n > 0
                flow = s.fill(x, n, True, slip)[0]
                q -= n
                active = True
                leg = {
                    "signal": h.dates[origin],
                    "sale": day,
                    "sold": n,
                    "partial": "",
                    "cover": "",
                    "change": None,
                    "severe": None,
                    "max_short": 0,
                    "max_pct": 0,
                }
                legs.append(leg)
            else:
                assert active
                half = pending == "half"
                n = e.can_buy(
                    e.open_price(x, False, slip), wallet // 2 if half else wallet, day
                )
                flow = s.fill(x, n, False, slip)[0] if n else 0
                if half:
                    staged = True
                    leg["partial"] = day if n else ""
                else:
                    assert n > 0
                    leg.update(
                        cover=day,
                        change=q + n - due,
                        severe=int((due - q - n) * 10 > due - q),
                    )
                    active = staged = False
                    due = 0
                q += n
            wallet += flow
            cash += flow
            pending = ""
        assert cash - wallet == reserve + divs and cash >= wallet >= 0 and q > 0
        path.append((q, cash, cash + q * e.rounded(x["close"] * 100), wallet))
        if not pending:
            pending = decide(sig, i, mode, active, staged)
            if pending == "sell" and day == skip:
                pending = ""
            origin = i
            eligible = i + 1 + (sl if pending == "sell" else bl)
    return path, legs, pending


def metrics(nav):
    nav = np.asarray(nav)
    peak = np.maximum.accumulate(nav, axis=-1)
    return (1 - nav / peak).max(axis=-1) * 100


def stats(h, a, path, legs, cap, pending):
    q, c, n, _w = np.array(path).T
    nav = np.r_[cap, n / 100]
    low = int(np.argmax(1 - nav / np.maximum.accumulate(nav)))
    high = int(nav[: low + 1].argmax())
    recovery = next((j for j in range(low + 1, len(nav)) if nav[j] >= nav[high]), None)

    def day(j):
        return h.dates[a + j - 1] if j else "initial"

    changes = sorted(v["change"] for v in legs if v["cover"])
    return {
        "nav": nav[-1],
        "qty": q[-1],
        "cash": c[-1] / 100,
        "dd": metrics(nav),
        "peak": day(high),
        "bottom": day(low),
        "recovery": day(recovery) if recovery else "",
        "underwater": (recovery or len(nav) - 1) - high,
        "avg": 100 * (1 - c / n).mean(),
        "sales": len(legs),
        "open_gap": len(legs) - len(changes),
        "pending": pending,
        "positive": sum(v > 0 for v in changes),
        "severe": sum(v["severe"] for v in legs if v["cover"]),
        "worst": min(changes, default=0),
        "tail": np.mean(changes[: (len(changes) + 9) // 10]) if changes else None,
        "max_short": max(
            (v["max_short"] for v in legs if v["max_short"] is not None), default=None
        ),
        "max_pct": max(
            (v["max_pct"] for v in legs if v["max_short"] is not None), default=None
        ),
    }


def flows(h, a, b, path, cap, scene):
    slip = s.timing(scene)[0]
    oq = 0
    cash = cap * 100
    prev = cap * 100
    out = []
    for x, (q, c, n, _) in zip(h.rows[a : b + 1], path, strict=True):
        op = e.rounded(x["open"] * 100)
        left = cash + e.rounded(oq * x["div"] * 100)
        diff = q - s.increase(oq, x["bonus"])
        friction = left - c - diff * op
        assert friction >= 0
        if diff:
            assert s.fill(x, abs(diff), diff < 0, slip)[0] == c - left
        else:
            assert friction == 0
        out.append(
            (q * op / (c + q * op), friction / prev, friction, n - prev + friction)
        )
        oq, cash, prev = q, c, n
    return np.array(out)


def suite(pack, sig, scores, a, b, scene, cap, tag, tables, include65=False):
    h = pack.h
    meta = {
        "period": tag,
        "start": h.dates[a],
        "end": h.dates[b],
        "scene": scene,
        "capital": cap,
    }
    books = {}
    history = {}
    base = {}
    arms = OLD + NEW + (("E", "P") if include65 else ())
    for arm in arms:
        key = meta | {"arm": arm}
        if arm in OLD:
            orders = (
                []
                if arm == "H"
                else s.replay(
                    pack.plans["U" if arm == "U" else "B"],
                    a,
                    b,
                    "U",
                    scene,
                    capital=cap,
                )[1]
            )
            _rec, legs, path = roll(h, a, b, scene, cap, orders, arm, scores)
            pending = ""
            aux = [v | {"max_pct": None, "max_short": None} for v in legs]
        else:
            path, aux, pending = execute(h, sig, a, b, arm, scene, cap)
            if cap == CAP and tag in ("main", "recent"):
                tables["cycles"].extend(key | v for v in aux)
        result = stats(h, a, path, aux, cap, pending)
        books[arm] = flows(h, a, b, path, cap, scene)
        history[arm] = path
        result["friction"] = books[arm][:, 2].sum() / 100
        if arm == "H":
            base = result.copy()
        result.update(
            delta=result["qty"] - base["qty"], excess=result["nav"] - base["nav"]
        )
        result["wallet"] = path[-1][3] / 100
        mark = e.rounded(h.rows[b]["close"] * 100 * (1 + s.timing(scene)[0] / 10000))
        result["capacity"] = (
            e.can_buy(mark, path[-1][3], h.dates[b]) if result["open_gap"] else 0
        )
        result["marked_delta"] = result["delta"] + result["capacity"]
        result["double"] = int(
            not result["open_gap"] and result["delta"] > 0 and result["excess"] > 0
        )
        if tag == "main" and arm in OLD[1:]:
            ref = next(
                z
                for z in read(80, "accounts")
                if z["window"] == "main"
                and z["scene"] == scene
                and z["arm"] == arm
                and int(z["capital"]) == cap
            )
            for k in ["nav", "delta", "excess", "dd", "open_gap"]:
                assert abs(result[k] - float(ref[k])) < 0.00001, (arm, k)
        tables["accounts"].append(key | result)
        if arm == "L" and scene == "base" and cap == CAP and tag in ("main", "recent"):
            for leg in aux:
                alt, other, _ = execute(h, sig, a, b, arm, skip=leg["signal"])
                z = stats(h, a, alt, other, cap, "")
                tables["omit"].append(
                    {
                        "period": tag,
                        "removed": leg["signal"],
                        "delta": z["qty"] - base["qty"],
                        "excess": z["nav"] - base["nav"],
                        "gap": z["open_gap"],
                        "dd": z["dd"],
                    }
                )
        if tag == "main" and cap == CAP and scene == "base":
            for left, right in [
                ("2021-02-19", "2023-10-20"),
                ("2015-07-29", "2017-05-24"),
                ("2018-01-02", "2018-12-28"),
            ]:
                i, j = h.idx[left], h.idx[right]
                pos = np.array(path)
                stock = 1 - pos[:, 1] / pos[:, 2]
                px = np.array([float(x["px"]) for x in h.rows[i : j + 1]])
                worst = np.argsort(np.diff(np.log(px)))[:10] + i
                tables["stress"].append(
                    {
                        "arm": arm,
                        "start": left,
                        "end": right,
                        "days": j - i,
                        "net": 100 * (pos[j, 2] / pos[i, 2] - 1),
                        "avg": 100 * stock[i:j].mean(),
                        "dd": metrics(pos[i : j + 1, 2]),
                        "heavy": int(sum(stock[i:j] > 0.9)),
                        "worst_heavy": int(sum(stock[worst] > 0.9)),
                    }
                )
    if tag == "main" and cap == CAP:
        down = np.array([x["px"] for x in h.rows[a : b + 1]], float)
        for v in ["I", "S", "U", "D", "H"]:
            gap = books["L"] - books[v]
            mask = np.diff(down) < 0
            net = history["L"][-1][2] - history[v][-1][2]
            assert gap[:, 3].sum() - gap[:, 2].sum() == net
            tables["attribution"].append(
                {
                    "scene": scene,
                    "versus": v,
                    "down": gap[1:, 3][mask].sum() / 100,
                    "up_flat": gap[1:, 3][~mask].sum() / 100,
                    "initial": gap[0, 3] / 100,
                    "cost": gap[:, 2].sum() / 100,
                    "net": net / 100,
                }
            )
    return books, history

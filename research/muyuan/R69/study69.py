"""R69. Run at repository root with the R66 and R67 snapshot directories."""

import json
import math
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R68"))
import study68 as base  # noqa: E402

prev, r, e = base.prev, base.r, base.e
increase, fill, emit = base.increase, base.fill, base.emit
LOT = e.LOT
ARMS = ("H", "T", "K", "Q", "J", "F", "L", "C")
EVENT = ("T", "K", "J", "F", "L", "C")
CUT, JUL = base.CUT, base.JUL


def week(rows, s):
    if s + 4 >= len(rows):
        return "pending"
    ref = rows[s]["op"]
    low = min(x["px"] for x in rows[s : s + 5])
    if low <= 0.97 * ref:
        return "target"
    return "A" if low >= ref else "B"


def correction(rows, s, i, arm):
    """Called after the ordinary full-cover condition has been checked."""
    ref = rows[s]["op"]
    if arm == "K" and i > s and rows[i]["px"] > rows[i - 1]["px"] > ref:
        return "half"
    if arm not in ("J", "F", "L", "C") or i < s + 4:
        return None
    group = week(rows, s)
    if group == "target":
        return None
    if i == s + 4:
        if arm == "J" or (arm == "F" and group == "A"):
            return "full"
        if arm == "L" and group == "A":
            return "half"
    elif arm == "C" and group == "A":
        if min(x["px"] for x in rows[s + 5 : i + 1]) < ref:
            return None
        if rows[i]["px"] > max(x["px"] for x in rows[s : s + 5]):
            return "half"
    return None


# R68 account loop retained here for split, wallet and lag parity.
def simulate(rows, sig, a, b, arm, scene="base", omit=None, isolated=False):
    """One account. All arms share the T signal and ordinary expiry."""
    slip, lag = e.SCENARIOS[scene]
    peak = cash = prev.CAP * 100
    due = qty = wallet = divs = fees = blocks = 0
    watch = sell = half = cover = gap = None
    path = []
    legs = []
    dd = 0
    for i in range(a, b + 1):
        x = rows[i]
        day = x["date"]
        if i == a:
            if isolated:
                qty = 10000
                peak = qty * e.rounded(x["close"] * 100)
                cash = 0
            else:
                assert e.fillable(x, False)
                qty = e.can_buy(e.open_price(x, False, slip), cash, day)
                flow, fees = fill(x, qty, False, slip)
                cash += flow
            unspent = cash
        else:
            div = e.rounded(qty * x["div"] * 100)
            cash += div
            divs += div
            qty = increase(qty, x["bonus"])
            if gap is not None:
                due = increase(due, x["bonus"])
        if sell and i >= sell[0]:
            if not e.fillable(x, True):
                blocks += 1
            else:
                _, o, k = sell
                assert gap is None and watch is None
                due = qty
                n = qty // ((4 if arm == "Q" else 2) * LOT) * LOT
                assert n > 0
                flow, fee = fill(x, n, True, slip)
                leg = dict(
                    origin=rows[o]["date"],
                    decision=rows[k]["date"],
                    sale=day,
                    sold=n,
                    carry=wallet / 100,
                    proceeds=flow / 100,
                    half_day="",
                    partial=0,
                    cover="",
                    final="",
                    change="",
                    days="",
                    why="pending",
                    remaining="",
                    fees="",
                )
                legs.append(leg)
                fee_start = fees
                qty -= n
                fees += fee
                wallet += flow
                cash += flow
                gap = i
                sell = None
        if gap is not None:
            for part in (True, False):
                order = half if part else cover
                if not order or i < order[0]:
                    continue
                if not e.fillable(x, False):
                    blocks += 1
                    break
                price = e.open_price(x, False, slip)
                n = e.can_buy(price, wallet // 2 if part else wallet, day)
                assert n > 0 and n % LOT == 0
                flow, fee = fill(x, n, False, slip)
                qty += n
                fees += fee
                cash += flow
                wallet += flow
                if part:
                    leg.update(half_day=day, partial=n)
                    half = None
                else:
                    assert half is None
                    leg.update(
                        cover=day,
                        final=n,
                        change=qty - due,
                        days=i - gap,
                        why=order[1],
                        remaining=wallet / 100,
                        fees=(fees - fee_start) / 100,
                    )
                    gap = cover = None
        if gap is not None and not cover:
            ref = rows[gap]["op"]
            if x["px"] <= 0.97 * ref or i - gap >= 19:
                cover = (i + 1 + lag, "pull" if x["px"] <= 0.97 * ref else "expiry")
            elif not half and not leg["partial"]:
                action = correction(rows, gap, i, arm)
                if action == "half":
                    half = (i + 1 + lag, "half")
                elif action == "full":
                    cover = (i + 1 + lag, "early")
        if arm != "H" and gap is None and not sell:
            v = sig.get(i)
            if watch is None and v and i != omit and v["G"]:
                watch = i
            if watch is not None:
                w = sig[watch]
                if w["strong"] and x["px"] >= rows[w["peak"]]["px"]:
                    watch = None
                elif not w["strong"] or x["px"] < min(y["px"] for y in rows[i - 5 : i]):
                    sell = (i + 1 + lag, watch, i)
                    watch = None
                elif i - watch >= 3:
                    watch = None
        assert cash >= wallet >= 0 and cash - wallet == unspent + divs and qty > 0
        nav = cash + qty * e.rounded(x["close"] * 100)
        peak = max(peak, nav)
        dd = max(dd, 1 - nav / peak)
        path.append((qty, cash, nav, wallet, sell, half, cover, gap, watch))
    changes = [x["change"] for x in legs if x["cover"]]
    return (
        dict(
            shares=qty,
            cash=cash / 100,
            nav=nav / 100,
            fees=fees / 100,
            dd=round(100 * dd, 5),
            dividends=divs / 100,
            closed=len(changes),
            positive=sum(c > 0 for c in changes),
            negative=sum(c < 0 for c in changes),
            worst=min(changes, default=""),
            partials=sum(bool(z["partial"]) for z in legs),
            open_gap=int(gap is not None),
            pending_sell=int(bool(sell)),
            blocks=blocks,
        ),
        legs,
        path,
    )


def compare_event(rows, idx, x):
    """All branches have the same isolated 10,000-share endowment and sale."""
    k = idx[x["decision"]]
    s = idx[x["sale"]]
    b = min(s + 20, len(rows) - 1)
    maturity = b == s + 20
    phase = week(rows, s)
    ref = rows[s]["op"]

    def after(p):
        return 100 * (p / ref - 1)

    out = {
        f: x[f]
        for f in (
            "kind",
            "wave",
            "first",
            "rank",
            "origin",
            "decision",
            "sale",
            "maturity",
            "observed",
        )
    }
    assert bool(out["maturity"]) == maturity
    for j in range(5):
        out["d" + str(j + 1)] = after(rows[s + j]["px"]) if s + j <= b else ""
    out.update(
        group=phase,
        d5_date=rows[s + 4]["date"] if b >= s + 4 else "",
        d6_date=rows[s + 5]["date"] if b >= s + 5 else "",
        d6_gap_pct=100 * (rows[s + 5]["op"] / rows[s + 4]["px"] - 1)
        if b >= s + 5
        else "",
        later_days="",
        later_first="",
        later_possible="",
    )
    # Post-D5 opportunity at any buyable open, independent of the strategy's fills.
    funds = fill(rows[s], 5000, True, 2)[0]
    full = 10000
    held = 5000
    times = []
    for j in range(s + 1, b + 1):
        y = rows[j]
        full = increase(full, y["bonus"])
        held = increase(held, y["bonus"])
        if e.fillable(y, False) and j >= s + 5:
            n = e.can_buy(e.open_price(y, False, 2), funds, y["date"])
            if n + held - full >= LOT:
                times.append(y["date"])
    if maturity:
        out.update(
            later_days=len(times),
            later_first=times[0] if times else "",
            later_possible=int(bool(times)),
        )
    hold, _, holdpath = simulate(rows, {}, k, b, "H", isolated=True)
    sig = {k: dict(G=True, strong=False)}
    for arm in EVENT:
        z, legs, path = simulate(rows, sig, k, b, arm, isolated=True)
        (leg,) = legs
        assert leg["sale"] == x["sale"] and leg["sold"] == 5000
        if leg["cover"]:
            offset = idx[leg["cover"]] - k
            assert leg["change"] == path[offset][0] - holdpath[offset][0]
        metrics = dict(
            half=leg["half_day"],
            partial=leg["partial"],
            cover=leg["cover"],
            final=leg["final"],
            at_cover=leg["change"],
            delta="",
            excess="",
            vs_T="",
            rel_vs_T="",
            both="",
        )
        if arm == "T":
            bench = z
        if maturity:
            if arm in ("T", "K"):
                assert (
                    leg["change"] == x[arm.lower() + "_change"]
                    and round(z["nav"] - hold["nav"], 2) == x[arm.lower() + "_net"]
                )
            diff = round(z["nav"] - bench["nav"], 2)
            metrics.update(
                delta=z["shares"] - hold["shares"] if not z["open_gap"] else "",
                excess=round(z["nav"] - hold["nav"], 2),
                vs_T=diff,
                rel_vs_T=diff / (100 * rows[k]["close"]),
                both=int(
                    not z["open_gap"] and z["shares"] > bench["shares"] and diff > 0
                ),
            )
        out.update({arm + "_" + key: value for key, value in metrics.items()})
    return out


def summary(rows, arm):
    assert all(x[arm + "_delta"] != "" for x in rows)
    deltas = [x[arm + "_delta"] for x in rows]
    n = math.ceil(len(rows) / 10)
    return dict(
        n=len(rows),
        waves=len({x["wave"] for x in rows}),
        lot_possible=sum(x["later_possible"] for x in rows),
        t_loss=sum(x["T_delta"] < 0 for x in rows),
        j_both=sum(x["J_both"] for x in rows),
        acted=sum(
            bool(x[arm + "_half"]) or x[arm + "_cover"] != x["T_cover"] for x in rows
        ),
        gains=sum(z >= LOT for z in deltas),
        losses=sum(z < 0 for z in deltas),
        sacrificed=sum(x["T_delta"] >= LOT and x[arm + "_delta"] < LOT for x in rows),
        saved=sum(x["T_delta"] < 0 and x[arm + "_delta"] >= 0 for x in rows),
        improved=sum(x[arm + "_delta"] > x["T_delta"] for x in rows),
        harmed=sum(x[arm + "_delta"] < x["T_delta"] for x in rows),
        both=sum(x[arm + "_both"] for x in rows),
        avg_delta_vs_T=mean(x[arm + "_delta"] - x["T_delta"] for x in rows),
        avg_pct_vs_T=mean(x[arm + "_rel_vs_T"] for x in rows),
        tail_n=n,
        tail_mean=mean(max(-z, 0) for z in sorted(deltas)[:n]),
    )


def summarize(events, name):
    groups = []
    drops = []
    for kind, first in [("T", 1), ("T", 0), ("R", 1), ("R", 0)]:
        pool = [
            x
            for x in events
            if x["kind"] == kind and x["maturity"] and (x["first"] or not first)
        ]
        for key in ("all", "target", "eligible", "A", "B", "B_recovered", "B_below"):
            g = [
                x
                for x in pool
                if key in ("all", x["group"])
                or key == "eligible"
                and x["group"] in ("A", "B")
                or x["group"] == "B"
                and key == ("B_recovered" if x["d5"] >= 0 else "B_below")
            ]
            if not g:
                continue
            for arm in EVENT:
                groups.append(
                    dict(
                        period=name,
                        kind=kind,
                        first_only=first,
                        group=key,
                        arm=arm,
                        **summary(g, arm),
                    )
                )
        if kind == "T" and name == "pre":
            for x in pool:
                if x["group"] != "A":
                    continue
                for arm in ("J", "F", "L", "C"):
                    drops.append(
                        dict(
                            first_only=first,
                            removed=x["origin"],
                            arm=arm,
                            **summary([y for y in pool if y != x], arm),
                        )
                    )
    return groups, drops


def accounts(rows, prefixes, sig, out, audit):
    dates = [x["date"] for x in rows]
    orig = prev.read(base.HERE / "report/accounts.csv")
    prior = prev.read(base.HERE / "report/cycles.csv")
    stats = []
    cycles = []
    drops = []
    for bench in orig:
        if bench["arm"] != "H":
            continue
        win, start, end, scene = [bench[k] for k in ("window", "start", "end", "scene")]
        a, b = dates.index(start), dates.index(end)
        for arm in ARMS:
            keys = dict(window=win, start=start, end=end, scene=scene, arm=arm)
            z, legs, path = simulate(rows, sig, a, b, arm, scene)
            if arm == "H":
                hold = z

            def relative(rec):
                delta = rec["shares"] - hold["shares"]
                excess = round(rec["nav"] - hold["nav"], 2)
                return dict(
                    **keys,
                    **rec,
                    delta=delta,
                    excess=excess,
                    double=int(not rec["open_gap"] and delta > 0 and excess > 0),
                )

            rec = relative(z)
            stats.append(rec)
            cycles.extend(dict(**keys, **leg) for leg in legs)
            if arm in ("H", "T", "K", "Q"):

                def match(v):
                    return all(v[k] == p for k, p in keys.items())

                (anchor,) = [x for x in orig if match(x)]
                for k in rec:
                    assert str(rec[k]) == anchor[k], (keys, k)
                audit["accounts_matched"] += 1
                for leg, x in zip(legs, [l0 for l0 in prior if match(l0)], strict=True):
                    assert all(str(v) == x[k] for k, v in leg.items())
                    audit["cycles_matched"] += 1
            if win == "extended":
                for j, ps in prefixes.items():
                    if a <= j < b:
                        assert (
                            simulate(rows[: j + 1], ps, a, j, arm, scene)[2]
                            == path[: j - a + 1]
                        )
                        audit["prefix_accounts"] += 1
            if scene == "base" and (
                win == "main" or (win == "extended" and start == JUL)
            ):
                for leg in legs:
                    after = simulate(
                        rows, sig, a, b, arm, scene, dates.index(leg["origin"])
                    )[0]
                    drops.append(dict(removed=leg["origin"], **relative(after)))
    for title, items in [("accounts", stats), ("cycles", cycles), ("omit", drops)]:
        emit(out, title, items)
        audit[title] = len(items)
    return stats, cycles


def attribution(rows, sig, stats, cycles, out):
    dates = [x["date"] for x in rows]
    records = []
    for t in stats:
        if t["arm"] != "T":
            continue
        key = {k: t[k] for k in ("window", "start", "end", "scene")}

        def matching(x):
            return all(x[k] == v for k, v in key.items())

        (f,) = [x for x in stats if x["arm"] == "F" and matching(x)]
        original = [x for x in cycles if x["arm"] == "T" and matching(x)]
        free = [x for x in cycles if x["arm"] == "F" and matching(x)]
        locked = {
            dates.index(x["origin"]): sig[dates.index(x["origin"])] for x in original
        }
        fixed, legs, _ = simulate(
            rows,
            locked,
            dates.index(t["start"]),
            dates.index(t["end"]),
            "F",
            t["scene"],
        )
        assert [z["sale"] for z in legs] == [z["sale"] for z in original]
        no_change = not any(z["why"] == "early" for z in legs)
        if no_change:
            assert t["nav"] == fixed["nav"] and t["shares"] == fixed["shares"]
        old = {z["origin"] for z in original}
        new = {z["origin"] for z in free}
        rec = dict(
            **key,
            t_trades=len(old),
            f_trades=len(new),
            fixed_early=sum(z["why"] == "early" for z in legs),
            early_dates=" ".join(z["sale"] for z in legs if z["why"] == "early"),
            added=" ".join(sorted(new - old)),
            excluded=" ".join(sorted(old - new)),
            open_T=t["open_gap"],
            open_fixed=fixed["open_gap"],
            open_F=f["open_gap"],
        )
        for k in ("shares", "nav"):
            rec[k + "_timing"] = round(fixed[k] - t[k], 2)
            rec[k + "_reentry"] = round(f[k] - fixed[k], 2)
            rec[k + "_total"] = round(f[k] - t[k], 2)
        records.append(rec)
    emit(out, "attribution", records)


def paths(rows, events, out, stats, cycles):
    dates = [x["date"] for x in rows]
    data = []
    a_rows = []
    daily = []
    for x in events:
        if not x["sale"]:
            continue
        s = dates.index(x["sale"])
        wallet = fill(rows[s], 5000, True, 2)[0]
        full, held = 10000, 5000
        prefix = {k: x[k] for k in ("kind", "wave", "first", "origin", "sale", "group")}
        points = []
        proxy = ""
        for j in range(s, min(len(rows), s + 21)):
            y = rows[j]
            if j > s:
                full = increase(full, y["bonus"])
                held = increase(held, y["bonus"])

            def diff(price):
                return held + e.can_buy(price, wallet, y["date"]) - full

            if j == s + 4:
                proxy = diff(e.rounded(y["close"] * 100 * (1 + 2 / 10000)))
            change = (
                diff(e.open_price(y, False, 2))
                if j > s and e.fillable(y, False)
                else ""
            )
            pct = round(100 * (y["px"] / rows[s]["op"] - 1), 5)
            points.append([y["date"], pct, change])
            if x["kind"] == "T" or x["decision"] >= JUL:
                daily.append(
                    dict(
                        **prefix,
                        offset=j - s,
                        day=y["date"],
                        close_pct=pct,
                        open_delta=change,
                    )
                )
        if x["group"] == "A" and x["maturity"]:
            if points[5][2] != "":
                assert x["J_at_cover"] == points[5][2]
            a_rows.append(
                dict(
                    **prefix,
                    maturity=x["maturity"],
                    cost="high" if x["d5"] >= 3 else "low",
                    d5=x["d5"],
                    estimated_delta=proxy,
                    d6_open=points[5][2],
                    fill_day=x["J_cover"],
                    chase_change=x["J_at_cover"],
                    wait=x["T_delta"],
                    chase=x["J_delta"],
                    vs_T_pct=x["J_rel_vs_T"],
                    both=x["J_both"],
                )
            )
        if x["kind"] == "T":
            item = {
                k: x[k]
                for k in (
                    "origin",
                    "sale",
                    "maturity",
                    "group",
                    "first",
                    "wave",
                    "d5",
                    "d5_date",
                    "d6_date",
                    "later_days",
                )
            }
            item.update(path=points, proxy=proxy)
            for arm in EVENT:
                item[arm] = [
                    x[arm + "_" + f] for f in ("half", "cover", "delta", "vs_T")
                ]
            data.append(item)
    emit(out, "A_cost", a_rows)
    emit(out, "paths", daily)
    groups = []
    for kind in ("T", "R"):
        for first in (1, 0):
            for price in ("low", "high"):
                g = [
                    z
                    for z in a_rows
                    if z["kind"] == kind
                    and z["maturity"] <= CUT
                    and (not first or z["first"])
                    and z["cost"] == price
                ]
                if not g:
                    continue
                groups.append(
                    dict(
                        kind=kind,
                        first_only=first,
                        cost=price,
                        n=len(g),
                        both=sum(z["both"] for z in g),
                        avg_pct_vs_T=mean(z["vs_T_pct"] for z in g),
                        shares_vs_T=mean(z["chase"] - z["wait"] for z in g),
                        worse=sum(z["chase"] < z["wait"] for z in g),
                    )
                )
    emit(out, "cost_groups", groups)

    def recent(z):
        return z["start"] == JUL and z["end"] == r.END and z["scene"] == "base"

    book = {
        x["arm"]: [
            *[z["change"] for z in cycles if recent(z) and z["arm"] == x["arm"]],
            x["delta"],
            x["excess"],
        ]
        for x in stats
        if recent(x) and x["arm"] in EVENT
    }
    assert all(len(q) == 5 and sum(q[:3]) == q[3] for q in book.values())
    (out / "view.js").write_text(
        "const events = "
        + json.dumps(data, separators=(",", ":"))
        + ";\nconst recentBook = "
        + json.dumps(book)
        + ";\n"
    )


def run(old, d, out):
    rows, meta = prev.load(old, d)
    oldaudit = base.HERE / "report/audit.json"
    assert meta == json.loads(oldaudit.read_bytes())["input"]
    out.mkdir(exist_ok=True, parents=True)
    audit = dict(
        protocol=r.sha(HERE / "protocol.md"),
        input=meta,
        R68_audit=r.sha(oldaudit),
        accounts_matched=0,
        cycles_matched=0,
        prefix_accounts=0,
        coverage=[],
    )
    dates = [x["date"] for x in rows]
    groups = []
    drops = []
    prefixes = {}
    anchor = prev.read(base.HERE / "report/profiles.csv")
    sig = prev.features(rows)
    audit["R33"] = prev.archive(rows, sig)
    assert not audit["R33"]["differences"]
    for end, name in [
        (r.POL["cut"], "cut"),
        (CUT, "pre"),
        (r.FREEZE, "freeze"),
        (r.END, "extended"),
    ]:
        b = dates.index(end)
        sub = rows[: b + 1]
        ps = prefixes[b] = prev.features(sub)
        assert ps == {k: v for k, v in sig.items() if k <= b}
        if name == "cut":
            continue
        waves, inputs, _, _ = base.panel(sub)
        lookup = {day: i for i, day in enumerate(dates[: b + 1])}
        events = []
        for item in inputs:
            if item["sale"]:
                events.append(compare_event(sub, lookup, item))
            else:
                pending = {
                    k: item[k]
                    if k
                    in (
                        "kind",
                        "wave",
                        "first",
                        "rank",
                        "origin",
                        "decision",
                        "observed",
                    )
                    else ""
                    for k in events[0]
                }
                pending["group"] = "pending"
                events.append(pending)
        for w in waves:
            records = [x for x in events if x["wave"] == w["wave"] and x["kind"] == "T"]
            w.update(
                T=len(records),
                mature=sum(bool(x["maturity"]) for x in records),
                groups=" ".join(x["group"] for x in records),
            )
        if name == "extended":
            for z in anchor:
                (x,) = [
                    x
                    for x in events
                    if x["kind"] == z["kind"] and x["origin"] == z["origin"]
                ]
                assert (
                    x["group"]
                    == dict(
                        never_below="A",
                        below="B",
                        triggered="target",
                        pending="pending",
                    )[z["week"]]
                )
                assert str(x["later_possible"]) == z["later_lot"]
        audit["coverage"].append(
            dict(
                end=end,
                days=len(sub),
                waves=len(waves),
                no_alert=sum(not w["R"] for w in waves),
                R=sum(x["kind"] == "R" for x in events),
                T=sum(x["kind"] == "T" for x in events),
            )
        )
        emit(out, "waves_" + name, waves)
        emit(out, "events_" + name, events)
        g, o = summarize(
            [x for x in events if name == "pre" or x["decision"] >= JUL], name
        )
        groups += g
        drops += o
    emit(out, "groups", groups)
    emit(out, "drop_A", drops)
    stats, cycles = accounts(rows, prefixes, sig, out, audit)
    attribution(rows, sig, stats, cycles, out)
    paths(rows, events, out, stats, cycles)
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print({k: v for k, v in audit.items() if k != "input"})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run(*map(Path, sys.argv[1:]))

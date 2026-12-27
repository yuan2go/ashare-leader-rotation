"""R70. Run with Python 3.11 at repository root and external R66/R67 snapshots."""

import json
import math
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R69"))
import study69 as last  # noqa: E402

prev, r, e = last.prev, last.r, last.e
LOT, fill, increase, emit = last.LOT, last.fill, last.increase, last.emit
CUT, JUL = last.CUT, last.JUL
ARMS = ("H", "T", "M", "F", "P", "V", "U")


def protect(v):
    return v["strong"] and v["spread"] is not None and v["spread"] <= 0


def tail(samples):
    """Weighted average shortfall of the worst tenth, fractionally including the boundary."""
    remaining = 0.1
    total = 0
    for delta, w in sorted(samples):
        take = min(remaining, w)
        total += max(-delta, 0) * take
        remaining -= take
        if remaining <= 1e-12:
            break
    return total / 0.1


def distribution(pairs):
    # Inputs are joint (immediate, wait) share deltas for a single historic path.
    N = len(pairs)
    n = sum(same for a, b, same in pairs)
    z = dict(
        N=N,
        n=n,
        immediate="",
        wait="",
        upside="",
        downside="",
        edge="",
        pool_edge="",
        p_up="",
        p_down="",
        p_lot="",
        tail="",
        chase=0,
    )
    if N < 10 or not n:
        return z
    shrink = n / (n + math.sqrt(N))
    weights = [(1 - shrink) / N + (shrink / n if same else 0) for a, b, same in pairs]

    def avg(fun):
        return math.fsum(w * fun(a, b) for (a, b, _), w in zip(pairs, weights))

    edge = avg(lambda a, b: b - a)
    z.update(
        immediate=avg(lambda a, b: a),
        wait=avg(lambda a, b: b),
        upside=avg(lambda a, b: max(b - a, 0)),
        downside=avg(lambda a, b: max(a - b, 0)),
        edge=edge,
        pool_edge=mean(b - a for a, b, same in pairs),
        p_up=avg(lambda a, b: b > a),
        p_down=avg(lambda a, b: b < a),
        p_lot=avg(lambda a, b: b >= LOT),
        tail=tail([(b - a, w) for (a, b, _), w in zip(pairs, weights)]),
        chase=int(edge <= -LOT + 1e-9),
    )
    assert (
        abs(z["wait"] - z["immediate"] - edge) < 1e-7
        and abs(z["upside"] - z["downside"] - edge) < 1e-7
    )
    return z


class History:
    def __init__(self, rows):
        self.rows = rows
        self.dates = [x["date"] for x in rows]
        self.idx = {day: i for i, day in enumerate(self.dates)}
        self.sig = prev.features(rows)
        self.waves, self.ids = prev.waves(rows, self.sig)
        self.library = []
        for o, (wave, rank) in self.ids.items():
            if rank != 1:
                continue
            s = next(
                (j for j in range(o + 1, len(rows)) if e.fillable(rows[j], True)), None
            )
            if s is not None and s + 20 < len(rows) and self.dates[s + 20] <= CUT:
                self.library.append((wave, s))
        self.quotes = {}
        self.donors = {}

    def paths(self, o, s, i):
        key = (o, s, i)
        if key in self.donors:
            return self.donors[key]
        rows = self.rows
        wave = self.ids[o][0]
        age = i - s
        assert 0 <= age < 19
        ref = rows[s]["op"]
        status = min(y["px"] for y in rows[s : i + 1]) >= ref
        cases = []
        for w, j in self.library:
            if w >= wave or j + 20 >= i:
                continue
            k = j + age
            past = min(y["px"] for y in rows[j : k + 1])
            if past <= 0.97 * rows[j]["op"]:
                continue
            same = (past >= rows[j]["op"]) == status
            # Rebase that donor's remaining adjusted path to the current observed close.
            scale = rows[i]["close"] / rows[k]["px"]
            threshold = 0.97 * ref * rows[k]["px"] / rows[i]["px"]
            tr = next(
                (h for h in range(k + 1, j + 19) if rows[h]["px"] <= threshold), j + 19
            )
            assert tr + 1 <= j + 20 < i
            cases.append(
                (
                    e.rounded(rows[k + 1]["op"] * scale * 100),
                    e.rounded(rows[tr + 1]["op"] * scale * 100),
                    same,
                    j,
                )
            )
        self.donors[key] = (status, cases)
        return status, cases

    def pairs(self, o, s, i, due, wallet, slip):
        def buy(p):
            return (
                e.can_buy(e.rounded(p * (1 + slip / 10000)), wallet, self.dates[i])
                - due
            )

        return [(buy(a), buy(b), same) for a, b, same, j in self.paths(o, s, i)[1]]

    def value(self, o, s, i, due, wallet, slip):
        key = (o, s, i, due, wallet, slip)
        if key in self.quotes:
            return self.quotes[key]
        day = self.dates[i]

        def buy(cents):
            return e.can_buy(e.rounded(cents * (1 + slip / 10000)), wallet, day) - due

        status, cases = self.paths(o, s, i)
        now = self.rows[i]
        item = dict(
            origin=self.dates[o],
            sale=self.dates[s],
            asof=day,
            D=i - s + 1,
            state="A" if status else "B",
            due=due,
            budget=wallet / 100,
            move_pct=100 * (now["px"] / self.rows[s]["op"] - 1),
            close_delta=buy(e.rounded(now["close"] * 100)),
            last_maturity=max((self.dates[j + 20] for _, _, _, j in cases), default=""),
            **distribution(self.pairs(o, s, i, due, wallet, slip)),
        )
        self.quotes[key] = item
        return item


def simulate(
    h, a, b, arm, scene="base", omit=None, isolated=None, trace=None, allowed=None
):
    """Full-cover account, retaining R69 execution and explicit signal order."""
    rows = h.rows
    sig = h.sig if isolated is None else {a: dict(G=True, strong=False)}
    slip, lag = e.SCENARIOS[scene]
    qty = due = wallet = fees = divs = blocks = veto = 0
    peak = cash = prev.CAP * 100
    pending = gap = watch = None
    dd = 0
    legs = []
    path = []
    for i in range(a, b + 1):
        x = rows[i]
        day = x["date"]
        if i == a:
            if isolated is not None:
                qty = 10000
                cash = 0
                peak = qty * e.rounded(x["close"] * 100)
            else:
                assert e.fillable(x, False)
                qty = e.can_buy(e.open_price(x, False, slip), cash, day)
                flow, fees = fill(x, qty, False, slip)
                cash += flow
            unspent = cash
        else:
            div = e.rounded(qty * x["div"] * 100)
            divs += div
            cash += div
            qty = increase(qty, x["bonus"])
            if gap is not None:
                due = increase(due, x["bonus"])
        if pending and i >= pending[0]:
            _, sell, orig, signal, reason = pending
            if not e.fillable(x, sell):
                blocks += 1
            else:
                pending = None
                p = e.open_price(x, sell, slip)
                n = qty // (2 * LOT) * LOT if sell else e.can_buy(p, wallet, day)
                assert n > 0 and n % LOT == 0
                flow, fee = fill(x, n, sell, slip)
                if sell:
                    assert gap is None
                    gap = i
                    due = qty
                    o = orig
                    legs.append(
                        dict(
                            origin=h.dates[o],
                            decision=h.dates[signal],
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
                    fee0 = fees
                else:
                    assert gap is not None and o == orig
                    legs[-1].update(
                        buy_signal=h.dates[signal],
                        cover=day,
                        final=n,
                        change=qty + n - due,
                        days=i - gap,
                        why=reason,
                        remaining=(wallet + flow) / 100,
                        fees=(fees + fee - fee0) / 100,
                    )
                    gap = None
                fees += fee
                cash += flow
                wallet += flow
                qty += -n if sell else n
        if gap is not None and not pending:
            ref = rows[gap]["op"]
            if x["px"] <= 0.97 * ref or i - gap >= 19:
                pending = (
                    i + 1 + lag,
                    False,
                    o,
                    i,
                    "pull" if x["px"] <= 0.97 * ref else "expiry",
                )
            elif arm == "F" and last.correction(rows, gap, i, "F") == "full":
                pending = (i + 1 + lag, False, o, i, "early")
            elif arm in ("V", "U") or trace is not None:
                quote = h.value(o, gap, i, due - qty, wallet, slip)
                if trace is not None:
                    trace.append(quote)
                if arm in ("V", "U") and quote["chase"]:
                    pending = (i + 1 + lag, False, o, i, "risk")
        if arm != "H" and gap is None and not pending:
            v = sig.get(i)
            if (
                watch is None
                and v
                and i != omit
                and v["G"]
                and (allowed is None or i in allowed)
            ):
                raw = h.sig[isolated] if isolated is not None else v
                if (arm in ("P", "U") and protect(raw)) or (
                    arm == "M" and not raw["M"]
                ):
                    veto += 1
                else:
                    watch = i
            if watch is not None:
                w = sig[watch]
                if w["strong"] and x["px"] >= rows[w["peak"]]["px"]:
                    watch = None
                elif not w["strong"] or x["px"] < min(y["px"] for y in rows[i - 5 : i]):
                    pending = (
                        i + 1 + lag,
                        True,
                        isolated if isolated is not None else watch,
                        i,
                        "sell",
                    )
                    watch = None
                elif i - watch >= 3:
                    watch = None
        assert cash >= wallet >= 0 and cash - wallet == unspent + divs and qty > 0
        nav = cash + qty * e.rounded(x["close"] * 100)
        peak = max(peak, nav)
        dd = max(dd, 1 - nav / peak)
        path.append((qty, cash, nav, wallet, pending, gap, watch))
    changes = [z["change"] for z in legs if z["cover"]]
    return (
        dict(
            shares=qty,
            cash=cash / 100,
            nav=nav / 100,
            fees=fees / 100,
            dd=round(100 * dd, 5),
            dividends=divs / 100,
            closed=len(changes),
            positive=sum(z > 0 for z in changes),
            negative=sum(z < 0 for z in changes),
            worst=min(changes, default=""),
            open_gap=int(gap is not None),
            pending_sell=int(bool(pending and pending[1])),
            blocks=blocks,
            veto=veto,
            risk=sum(z["why"] == "risk" for z in legs),
        ),
        legs,
        path,
    )


def labels(h, z, held, b, wait_shares, hold_shares):
    """Evaluation only. Restore both books to a common terminal and split basis."""
    i = h.idx[z["asof"]]
    f = next((j for j in range(i + 1, b + 1) if e.fillable(h.rows[j], False)), None)
    out = dict(real_open="", actual_now="", actual_wait="", actual_edge="")
    if f is None:
        return out
    scaled = 1
    for j in range(i + 1, b + 1):
        x = h.rows[j]
        held = increase(held, x["bonus"])
        scaled *= 1 + x["bonus"]
        if j == f:
            held += e.can_buy(
                e.open_price(x, False, 2), e.rounded(z["budget"] * 100), x["date"]
            )
    out.update(
        real_open=h.dates[f],
        actual_now=(held - hold_shares) / scaled,
        actual_wait=(wait_shares - hold_shares) / scaled,
        actual_edge=(wait_shares - held) / scaled,
    )
    return out


def isolated(h, prefix):
    # R69 supplies event IDs and timing for cross-checking only.
    old = prev.read(last.HERE / "report" / ("events_" + prefix + ".csv"))
    events = []
    daily = []
    for x in old:
        o = h.idx[x["origin"]]
        k = h.idx[x["decision"]]
        v = h.sig[o]
        wave, rank = h.ids[o]
        assert wave == int(x["wave"]) and rank == int(x["rank"])
        if x["kind"] == "T":
            assert prev.confirm(h.rows, o, v, len(h.rows) - 1)[1] == k
        else:
            assert o == k
        state, j = prev.label(h.rows, o, v["peak"], len(h.rows) - 1)
        key = dict(
            kind=x["kind"],
            wave=wave,
            first=int(x["first"]),
            origin=x["origin"],
            decision=x["decision"],
        )
        item = dict(
            **key,
            sale=x["sale"],
            maturity=x["maturity"],
            strong=int(v["strong"]),
            spread_pct=v["spread"] * 100 if v["spread"] is not None else "",
            veto=int(protect(v)),
            shape=state,
            shape_date=h.dates[j] if j is not None else "",
            known_at_decision=int(j is not None and j <= k),
        )
        b = h.idx[x["maturity"]] if x["maturity"] else len(h.rows) - 1
        hold, _, _ = simulate(h, k, b, "H", isolated=o)
        trace = []
        for arm in ("T", "P", "V", "U"):
            rec, legs, path = simulate(
                h, k, b, arm, isolated=o, trace=trace if arm == "T" else None
            )
            leg = legs[0] if legs else {}
            mature = bool(x["maturity"])
            if arm == "T":
                bench = rec
                benchpath = path
                assert (
                    leg.get("sale", "") == x["sale"]
                    and leg.get("cover", "") == x["T_cover"]
                )
                if mature:
                    assert rec["shares"] - hold["shares"] == int(
                        x["T_delta"]
                    ) and round(rec["nav"] - hold["nav"], 2) == float(x["T_excess"])
            assert not mature or not rec["open_gap"]
            for field in ("cover", "change", "why", "buy_signal"):
                item[arm + "_" + field] = leg.get(field, "")
            item[arm + "_delta"] = rec["shares"] - hold["shares"] if mature else ""
            item[arm + "_excess"] = round(rec["nav"] - hold["nav"], 2) if mature else ""
            item[arm + "_vs_T_pct"] = (
                (rec["nav"] - bench["nav"]) / (100 * h.rows[k]["close"])
                if mature
                else ""
            )
        for q in trace:
            held = benchpath[h.idx[q["asof"]] - k][0]
            actual = (
                labels(h, q, held, b, bench["shares"], hold["shares"])
                if mature
                else dict(real_open="", actual_now="", actual_wait="", actual_edge="")
            )
            if mature and q["D"] == 5:
                assert (
                    abs(
                        actual["actual_edge"]
                        - (int(x["T_delta"]) - int(x["J_delta"]))
                        / math.prod(
                            1 + y["bonus"] for y in h.rows[h.idx[q["asof"]] + 1 : b + 1]
                        )
                    )
                    < 1e-7
                )
            daily.append({**key, **q, "maturity": x["maturity"], **actual})
        events.append(item)
    return events, daily


def aggregates(events, daily, phase):
    results = []
    scores = []
    for kind, first in [("T", 1), ("T", 0), ("R", 1), ("R", 0)]:

        def take(x):
            return (
                x["kind"] == kind and (not first or x["first"]) and bool(x["maturity"])
            )

        a = [x for x in events if take(x)]
        q = [x for x in daily if take(x) and x["edge"] != "" and x["actual_edge"] != ""]
        common = dict(phase=phase, kind=kind, first_only=first)
        for tm in ("D5", "all", "D1"):
            sub = [x for x in q if tm == "all" or x["D"] == int(tm[1:])]
            if not sub:
                continue
            for mod in ("zero", "pool_edge", "edge"):
                errors = [
                    (x[mod] if mod != "zero" else 0) - x["actual_edge"] for x in sub
                ]
                scores.append(
                    dict(
                        **common,
                        day=tm,
                        model=mod,
                        n=len(sub),
                        signals=len(set(x["origin"] for x in sub)),
                        rmse=math.sqrt(mean(d * d for d in errors)),
                        mae=mean(abs(d) for d in errors),
                        bias=mean(errors),
                    )
                )
        for group, g in [
            ("all", a),
            ("veto", [x for x in a if x["veto"]]),
            ("pass", [x for x in a if not x["veto"]]),
            ("risk", [x for x in a if x["V_why"] == "risk"]),
        ]:
            if not g:
                continue
            for arm in ("T", "P", "V", "U"):
                delta = [x[arm + "_delta"] for x in g]
                n = math.ceil(0.1 * len(g))
                results.append(
                    dict(
                        **common,
                        group=group,
                        arm=arm,
                        n=len(g),
                        waves=len(set(x["wave"] for x in g)),
                        relay=sum(x["shape"] == "relay" for x in g),
                        top=sum(x["shape"] == "top" for x in g),
                        known=sum(x["known_at_decision"] for x in g),
                        trades=sum(bool(x[arm + "_cover"]) for x in g),
                        early=sum(x[arm + "_why"] == "risk" for x in g),
                        gain=sum(z >= LOT for z in delta),
                        loss=sum(z < 0 for z in delta),
                        avg_delta=mean(delta),
                        better=sum(x[arm + "_delta"] > x["T_delta"] for x in g),
                        worse=sum(x[arm + "_delta"] < x["T_delta"] for x in g),
                        lost_wins=sum(
                            x["T_delta"] >= LOT and x[arm + "_delta"] < LOT for x in g
                        ),
                        saved=sum(
                            x["T_delta"] < 0 and x[arm + "_delta"] >= 0 for x in g
                        ),
                        avg_vs_T_pct=mean(x[arm + "_vs_T_pct"] for x in g),
                        tail_n=n,
                        tail_mean=mean(max(-z, 0) for z in sorted(delta)[:n]),
                    )
                )
    return results, scores


def accounts(h, prefixes, out, audit):
    prev69 = prev.read(last.HERE / "report/accounts.csv")
    prev67 = prev.read(prev.HERE / "report/accounts.csv")
    records = []
    cycles = []
    drops = []
    recent = []
    for ref in prev69:
        if ref["arm"] != "H":
            continue
        win, start, end, scene = [ref[k] for k in ("window", "start", "end", "scene")]
        a, b = h.idx[start], h.idx[end]
        for arm in ARMS:
            key = dict(window=win, start=start, end=end, scene=scene, arm=arm)
            trace = (
                []
                if start == JUL
                and win == "extended"
                and scene == "base"
                and arm in ("T", "P", "V", "U")
                else None
            )
            rec, legs, path = simulate(h, a, b, arm, scene, trace=trace)
            if arm == "H":
                hold = rec

            def summary(z):
                excess = round(z["nav"] - hold["nav"], 2)
                delta = z["shares"] - hold["shares"]
                return dict(
                    **key,
                    **z,
                    delta=delta,
                    excess=excess,
                    double=int(not z["open_gap"] and delta > 0 and excess > 0),
                )

            x = summary(rec)
            records.append(x)
            cycles.extend(dict(**key, **l0) for l0 in legs)
            if trace is not None:
                for q in trace:
                    # All three recent opportunities are free of rights or dividends.
                    s = h.idx[q["sale"]]
                    assert not any(y["bonus"] or y["div"] for y in h.rows[s : s + 21])
                    j = next(
                        j
                        for j in range(s, s + 20)
                        if h.rows[j]["px"] <= 0.97 * h.rows[s]["op"] or j == s + 19
                    )
                    end_wait = next(
                        m for m in range(j + 1, s + 21) if e.fillable(h.rows[m], False)
                    )
                    xw = h.rows[end_wait]
                    wait_n = e.can_buy(
                        e.open_price(xw, False, 2),
                        e.rounded(q["budget"] * 100),
                        xw["date"],
                    )
                    actual = labels(h, q, 0, s + 20, wait_n, q["due"])
                    recent.append(dict(arm=arm, **q, wait_day=xw["date"], **actual))
            if arm in ("H", "T", "M", "F"):
                (anchor,) = [
                    y
                    for y in (prev67 if arm == "M" else prev69)
                    if all(y[k] == v for k, v in key.items())
                ]
                for k0 in (
                    "shares",
                    "cash",
                    "nav",
                    "fees",
                    "dd",
                    "dividends",
                    "closed",
                    "positive",
                    "negative",
                    "worst",
                    "open_gap",
                    "blocks",
                    "delta",
                    "excess",
                ):
                    assert str(x[k0]) == anchor[k0], (key, k0, x[k0], anchor[k0])
                audit["matched"] += 1
            if win == "extended":
                for z, sub in prefixes.items():
                    if a <= z < b:
                        assert simulate(sub, a, z, arm, scene)[2] == path[: z - a + 1]
                        audit["prefix_paths"] += 1
            if (
                scene == "base"
                and arm in ("T", "P", "V", "U")
                and (win == "main" or win == "extended" and start == JUL)
            ):
                for leg in legs:
                    redo = simulate(h, a, b, arm, scene, omit=h.idx[leg["origin"]])[0]
                    drops.append(dict(removed=leg["origin"], **summary(redo)))
    for name, items in [
        ("accounts", records),
        ("cycles", cycles),
        ("omit", drops),
        ("recent", recent),
    ]:
        emit(out, name, items)
        audit[name] = len(items)
    return records, cycles, recent


def diagnose(h, daily, events, records, cycles, recent, out):
    attrs = []
    index = {k: {} for k in ("T", "P", "V", "U")}
    for x in records:
        if x["arm"] not in index:
            continue
        key = tuple(x[k] for k in ("window", "start", "end", "scene"))
        index[x["arm"]][key] = (x, [])
    for x in cycles:
        if x["arm"] in index:
            index[x["arm"]][tuple(x[k] for k in ("window", "start", "end", "scene"))][
                1
            ].append(x)
    for original, new in [("T", "V"), ("P", "U")]:
        for key, (before, legs) in index[original].items():
            win, start, end, scene = key
            after, free = index[new][key]
            keep = {h.idx[x["origin"]] for x in legs}
            fixed, locked, _ = simulate(
                h, h.idx[start], h.idx[end], new, scene, allowed=keep
            )
            matched = [x["sale"] for x in locked] == [x["sale"] for x in legs]
            row = dict(
                window=win,
                start=start,
                end=end,
                scene=scene,
                pair=original + new,
                matched=int(matched),
                prior=len(legs),
                later=len(free),
                added=" ".join(
                    x["origin"] for x in free if h.idx[x["origin"]] not in keep
                ),
                skipped=" ".join(
                    x["origin"]
                    for x in legs
                    if x["origin"] not in {y["origin"] for y in free}
                ),
                open_before=before["open_gap"],
                open_locked=fixed["open_gap"],
                open_after=after["open_gap"],
            )
            for f in ("shares", "nav"):
                row[f + "_timing"] = round(fixed[f] - before[f], 2) if matched else ""
                row[f + "_reentry"] = round(after[f] - fixed[f], 2) if matched else ""
                row[f + "_total"] = round(after[f] - before[f], 2)
            attrs.append(row)
    emit(out, "attribution", attrs)
    sens = []

    def review(q, name, first, carry):
        o, s, i = (h.idx[q[k]] for k in ("origin", "sale", "asof"))
        wallet = e.rounded(q["budget"] * 100)
        pairs = h.pairs(o, s, i, q["due"], wallet, 2)
        values = [distribution(pairs[:j] + pairs[j + 1 :]) for j in range(len(pairs))]
        edges = [v["edge"] for v in values if v["edge"] != ""]
        no_change = h.value(o, s, i, q["due"], wallet - e.rounded(carry * 100), 2)[
            "edge"
        ]
        sens.append(
            dict(
                arm=name,
                first=first,
                sale=q["sale"],
                asof=q["asof"],
                D=q["D"],
                N=q["N"],
                n=q["n"],
                due=q["due"],
                carry=carry,
                edge=q["edge"],
                no_carry=no_change,
                min_edge=min(edges, default=""),
                max_edge=max(edges, default=""),
                flips=sum(v["chase"] != q["chase"] for v in values),
                unpriced=len(values) - len(edges),
                worst10_share=0.1 * q["tail"] / q["downside"]
                if q["downside"] > 0
                else 0,
                actual_edge=q["actual_edge"],
            )
        )

    for q in recent:
        (leg,) = [
            z
            for z in index[q["arm"]]["extended", JUL, r.END, "base"][1]
            if z["sale"] == q["sale"]
        ]
        review(q, q["arm"], "", leg["carry"])
    for x in events:
        if x["kind"] == "T" and x["V_why"] == "risk":
            (q,) = [
                a
                for a in daily
                if a["kind"] == "T"
                and a["origin"] == x["origin"]
                and a["asof"] == x["V_buy_signal"]
            ]
            assert q["chase"]
            review(q, "isolated", x["first"], 0)
    emit(out, "sensitivity", sens)
    # Viewer uses derived estimates and share outcomes only.
    fields = "asof D state due budget move_pct close_delta N n immediate wait upside downside edge p_up p_down p_lot tail chase actual_now actual_wait actual_edge real_open".split()
    series = {}
    for q in recent:
        if q["arm"] not in ("T", "P"):
            continue
        series.setdefault(q["arm"] + " " + q["sale"], []).append([q[k] for k in fields])
    for q in daily:
        if q["kind"] == "T":
            series.setdefault("I " + q["sale"], []).append([q[k] for k in fields])
    data = dict(fields=fields, series=series)
    (out / "view.js").write_text(
        "const data = " + json.dumps(data, separators=(",", ":")) + ";\n"
    )


def run(old, d, out):
    rows, meta = prev.load(old, d)
    ref = last.HERE / "report/audit.json"
    assert meta == json.loads(ref.read_bytes())["input"]
    h = History(rows)
    audit = dict(
        protocol=r.sha(HERE / "protocol.md"),
        R69_audit=r.sha(ref),
        input=meta,
        R33=prev.archive(rows, h.sig),
        matched=0,
        prefix_paths=0,
        coverage=[],
    )
    assert not audit["R33"]["differences"]
    out.mkdir(exist_ok=True, parents=True)
    prefixes = {}
    groups = []
    scores = []
    for day, name in [
        (r.POL["cut"], "cut"),
        (CUT, "pre"),
        (r.FREEZE, "freeze"),
        (r.END, "extended"),
    ]:
        b = h.idx[day]
        sub = prefixes[b] = History(rows[: b + 1]) if day != r.END else h
        assert sub.sig == {k: v for k, v in h.sig.items() if k <= b}
        if name == "cut":
            continue
        events, daily = isolated(sub, name)
        for q in daily:
            assert (
                not q["last_maturity"]
                or q["last_maturity"] < q["asof"]
                and q["last_maturity"] <= CUT
            )
        wlist = []
        for w0 in sub.waves:
            z = [x for x in events if x["wave"] == w0["wave"] and x["kind"] == "T"]
            wlist.append(
                dict(
                    **w0,
                    T=len(z),
                    veto=sum(x["veto"] for x in z),
                    mature=sum(bool(x["maturity"]) for x in z),
                    V_chase=sum(x["V_why"] == "risk" for x in z),
                    U_chase=sum(x["U_why"] == "risk" for x in z),
                )
            )
        audit["coverage"].append(
            dict(
                end=day,
                days=b + 1,
                waves=len(wlist),
                no_R=sum(not w0["R"] for w0 in wlist),
                R=sum(x["kind"] == "R" for x in events),
                T=sum(x["kind"] == "T" for x in events),
            )
        )
        emit(out, "events_" + name, events)
        emit(out, "waves_" + name, wlist)
        emit(out, "pricing_" + name, daily)
        g, sc = aggregates(
            [x for x in events if name == "pre" or x["decision"] >= JUL],
            [x for x in daily if name == "pre" or x["decision"] >= JUL],
            name,
        )
        groups += g
        scores += sc
    emit(out, "groups", groups)
    emit(out, "scores", scores)
    records, cycles, recent = accounts(h, prefixes, out, audit)
    diagnose(h, daily, events, records, cycles, recent, out)
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print({k: v for k, v in audit.items() if k != "input"})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run(*map(Path, sys.argv[1:]))

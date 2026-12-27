"""R71. A shadow order has no position, budget or knowledge of the next open."""

import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R70"))
import study70 as old  # noqa: E402

prev, r, e = old.prev, old.r, old.e
LOT, fill, increase, emit = old.LOT, old.fill, old.increase, old.emit
CUT, JUL = old.CUT, old.JUL
PAIRS = [("T", "V", "L"), ("P", "U", "K")]
ARMS = "HTPVULK"
KEY = ("window", "start", "end", "scene")


@dataclass
class Clock:
    sale: int
    ref: float
    trigger: int | None = None
    release: int | None = None

    def opening(self, i, bar, lag):
        if (
            self.trigger is not None
            and self.release is None
            and i >= self.trigger + 1 + lag
            and e.fillable(bar, False)
        ):
            self.release = i

    def closing(self, i, bar):
        if self.trigger is None and (
            bar["px"] <= 0.97 * self.ref or i - self.sale >= 19
        ):
            self.trigger = i


def replay(h, a, b, arm, scene="base", *, omit=None, bypass=None, seed=None):
    """R70 full-cover ledger with concurrent clocks, optional isolated T seed."""
    rows = h.rows
    sig = h.sig
    locked = arm in ("L", "K")
    dynamic = arm in ("V", "U", "L", "K")
    protected = arm in ("P", "U", "K")
    clocks = []
    blocked = []
    active = []
    end = None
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
            if seed is not None:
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
        for j in active:
            clocks[j].opening(i, x, lag)
        active = [j for j in active if clocks[j].release is None]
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
                    if locked and bypass is None:
                        assert not active
                    active.append(len(legs))
                    clocks.append(Clock(i, x["op"]))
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
        for j in active:
            clocks[j].closing(i, x)
        guarding = [j for j in active if legs[j]["origin"] != bypass]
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
            elif dynamic and h.value(o, gap, i, due - qty, wallet, slip)["chase"]:
                pending = (i + 1 + lag, False, o, i, "risk")
        if arm != "H" and gap is None and not pending:
            forced = seed is not None and i == a
            # Isolated decisions start on an already confirmed T close. After
            # release only outstanding orders and observations may complete.
            taking = seed is None or not clocks or clocks[0].release is None
            v = sig.get(i)
            if forced:
                pending = (i + 1 + lag, True, seed, i, "sell")
            elif taking and watch is None and v and i != omit and v["G"]:
                if protected and old.protect(v):
                    veto += 1
                elif locked and guarding:
                    assert guarding == [len(legs) - 1] and legs[-1]["why"] == "risk"
                    origin = legs[-1]["origin"]
                    assert origin != bypass
                    blocked.append((origin, day))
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
                        watch,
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
        state = tuple((j, clocks[j].trigger) for j in active)
        path.append((qty, cash, nav, wallet, pending, gap, watch, state))
        if (
            seed is not None
            and clocks
            and i >= clocks[0].sale + 20
            and clocks[0].release is not None
            and pending is gap is watch is None
        ):
            end = i
            break
    for leg, c in zip(legs, clocks, strict=True):
        leg["shadow_signal"] = h.dates[c.trigger] if c.trigger is not None else ""
        leg["release"] = h.dates[c.release] if c.release is not None else ""
        leg["locked_days"] = 0
        if leg["cover"]:
            cover = h.idx[leg["cover"]]
            assert c.release is None or cover <= c.release
            if leg["why"] != "risk":
                assert cover == c.release
            leg["locked_days"] = (c.release if c.release is not None else b + 1) - cover
    held_lock = bool(locked and guarding and gap is None)

    changes = [z["change"] for z in legs if z["cover"]]
    return (
        dict(
            shares=qty,
            locked=int(held_lock),
            lock_days=sum(z["locked_days"] for z in legs if z["origin"] != bypass)
            if locked
            else 0,
            rejected=len(blocked),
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
        blocked,
        end,
    )


def report(name):
    with (old.HERE / "report" / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def cohort(h, phase, events, out):
    """Independent paired opportunities. A free second sale may settle after D21."""
    cases = []
    for t in events:
        if t["kind"] != "T":
            continue
        o, a = [h.idx[t[k]] for k in ("origin", "decision")]
        assert prev.confirm(h.rows, o, h.sig[o], len(h.rows) - 1)[1] == a
        b = len(h.rows) - 1
        books = {k: replay(h, a, b, k, seed=o) for k in "TVL"}
        t0, v0, l0 = [books[k][1][0] for k in "TVL"]
        assert t0["cover"] == t["T_cover"] and v0["cover"] == t["V_cover"]
        assert len(books["L"][1]) == len(books["T"][1]) == 1
        assert l0 == v0 and t0["cover"] == l0["release"]
        ends = [x[-1] for x in books.values()]
        mature = None not in ends
        rec = {
            k: t[k] for k in ("wave", "first", "origin", "decision", "sale", "shape")
        }
        trades = books["V"][1][1:]
        blocked = [d for _, d in books["L"][3]]
        assert all(z["origin"] in blocked for z in trades)
        rec.update(
            cover=l0["cover"],
            why=l0["why"],
            unlock=l0["release"],
            days=l0["locked_days"],
            blocked=" ".join(blocked),
            resales=len(trades),
            resale_origins=" ".join(x["origin"] for x in trades),
            end=h.dates[max(ends)] if mature else "",
        )
        # A settled book is carried passively to the common endpoint, including rights.
        for k in "HTVL":
            rec[k + "_shares"] = rec[k + "_nav"] = ""
        rec["gain"] = rec["nav_gain"] = rec["nav_pct"] = ""
        if mature:
            term = max(ends)
            for k in "HTVL":
                qty, cash, start = (10000, 0, a)
                if k != "H":
                    qty, cash = books[k][2][-1][:2]
                    start = books[k][-1]
                for i in range(start + 1, term + 1):
                    x = h.rows[i]
                    cash += e.rounded(qty * x["div"] * 100)
                    qty = increase(qty, x["bonus"])
                rec[k + "_shares"] = qty
                rec[k + "_nav"] = (
                    cash + qty * e.rounded(h.rows[term]["close"] * 100)
                ) / 100
            rec["gain"] = rec["L_shares"] - rec["V_shares"]
            rec["nav_gain"] = round(rec["L_nav"] - rec["V_nav"], 2)
            rec["nav_pct"] = rec["nav_gain"] / (100 * h.rows[a]["close"])
            if term == h.idx[t["maturity"]]:
                for arm in "TL":
                    prior = "V" if arm == "L" else "T"
                    assert rec[arm + "_shares"] - rec["H_shares"] == int(
                        t[prior + "_delta"]
                    )
                    assert round(rec[arm + "_nav"] - rec["H_nav"], 2) == float(
                        t[prior + "_excess"]
                    )
        cases.append(rec)
    emit(out, "paired_" + phase, cases)
    waves = []
    for wave in h.waves:
        sub = [z for z in cases if int(z["wave"]) == wave["wave"]]
        waves.append(
            dict(
                **wave,
                T=len(sub),
                mature=sum(bool(x["end"]) for x in sub),
                chased=sum(x["why"] == "risk" for x in sub),
                locks=sum(x["days"] > 0 for x in sub),
                reentry=sum(x["resales"] for x in sub),
                changed=sum(x["gain"] not in (0, "") for x in sub),
            )
        )
    emit(out, "waves_" + phase, waves)
    result = []
    for first in (True, False):
        g = [
            x
            for x in cases
            if (phase == "pre" or x["decision"] >= JUL)
            and (not first or int(x["first"]))
        ]
        for label, subset in [
            ("all", g),
            ("relay", [x for x in g if x["shape"] == "relay"]),
            ("top", [x for x in g if x["shape"] == "top"]),
            ("resold", [x for x in g if x["resales"]]),
        ]:
            a = [x for x in subset if x["end"]]
            if not a:
                continue
            d = dict(
                phase=phase,
                first=int(first),
                subset=label,
                total=len(subset),
                mature=len(a),
                chase=sum(x["why"] == "risk" for x in a),
                rejected=sum(bool(x["blocked"]) for x in a),
                resold=sum(bool(x["resales"]) for x in a),
                better=sum(x["gain"] > 0 for x in a),
                worse=sum(x["gain"] < 0 for x in a),
                avg_shares=mean(x["gain"] for x in a),
                avg_nav=mean(x["nav_gain"] for x in a),
                avg_pct=mean(x["nav_pct"] for x in a),
            )
            for arm in "TVL":
                delta = [x[arm + "_shares"] - x["H_shares"] for x in a]
                d[arm + "_win"] = sum(x >= LOT for x in delta)
                d[arm + "_loss"] = sum(x < 0 for x in delta)
            result.append(d)
    return result


def classify(h, origin, b):
    i = h.idx[origin]
    v = h.sig[i]
    reason, j = prev.confirm(h.rows, i, v, b)
    shape, _ = prev.label(h.rows, i, v["peak"], b)
    return dict(
        wave=h.ids[i][0],
        shape=shape,
        reason=reason,
        confirmation=h.dates[j] if j is not None else "",
    )


def audit_accounts(h, subs, out, audit):
    anchors = {tuple(x[k] for k in KEY) + (x["arm"],): x for x in report("accounts")}
    cycles = {}
    for x in report("cycles"):
        cycles.setdefault(tuple(x[k] for k in KEY) + (x["arm"],), []).append(x)
    fixed = {tuple(x[k] for k in KEY) + (x["pair"],): x for x in report("attribution")}
    t_events = {x["origin"]: x for x in report("events_extended") if x["kind"] == "T"}
    tables = {
        k: []
        for k in ["accounts", "cycles", "locks", "signals", "pairs", "omit", "bypass"]
    }
    for key in anchors:
        win, start, end, scene, arm = key
        if arm != "H":
            continue
        wid = key[:-1]
        head = dict(zip(KEY, wid, strict=True))
        a, b = h.idx[start], h.idx[end]
        books = {}
        for k in ARMS:
            rec, legs, path, blocked, _ = replay(h, a, b, k, scene)
            if k == "H":
                hold = rec

            def relative(z):
                delta = z["shares"] - hold["shares"]
                excess = round(z["nav"] - hold["nav"], 2)
                return dict(
                    delta=delta,
                    excess=excess,
                    double=int(not z["open_gap"] and delta > 0 and excess > 0),
                )

            info = dict(**head, arm=k)
            item = dict(**info, **rec, **relative(rec))
            books[k] = (item, legs, blocked)
            tables["accounts"].append(item)
            tables["cycles"].extend({**info, **z} for z in legs)
            if k not in "LK":
                oldrow = anchors[wid + (k,)]
                assert all(str(item[f]) == val for f, val in oldrow.items()), (
                    item,
                    oldrow,
                )
                audit["anchor"] += 1
                for z, x in zip(legs, cycles.get(wid + (k,), []), strict=True):
                    assert all(str({**info, **z}[f]) == val for f, val in x.items())
                    audit["anchor_legs"] += 1
            if win == "extended":
                for i, sub in subs.items():
                    if a <= i < b:
                        small = replay(sub, a, i, k, scene)
                        assert small[2] == path[: i - a + 1]
                        assert small[3] == [z for z in blocked if h.idx[z[1]] <= i]
                        audit["prefix"] += 1
            if (
                k in "LK"
                and scene == "base"
                and (win == "main" or win == "extended" and start == JUL)
            ):
                for z in legs:
                    origin = z["origin"]
                    redo = replay(h, a, b, k, scene, omit=h.idx[origin])[0]
                    tables["omit"].append(
                        dict(**info, removed=origin, **redo, **relative(redo))
                    )
                    if win == "main" and z["locked_days"]:
                        redo, trial, *_ = replay(h, a, b, k, scene, bypass=origin)
                        extras = [
                            x
                            for x in trial
                            if x["origin"] not in {y["origin"] for y in legs}
                        ]
                        tables["bypass"].append(
                            dict(
                                **info,
                                bypass=origin,
                                added=" ".join(x["origin"] for x in extras),
                                shares_vs_locked=redo["shares"] - rec["shares"],
                                nav_vs_locked=round(redo["nav"] - rec["nav"], 2),
                                **redo,
                                **relative(redo),
                            )
                        )
        for wait, free, gate in PAIRS:
            base, regular, _ = books[wait]
            orig, unrestricted, _ = books[free]
            gated, guarded, blocked = books[gate]
            prior = fixed[wid + (wait + free,)]
            assert prior["matched"] == "1"
            for f in ("shares", "nav"):
                assert round(gated[f] - base[f], 2) == float(prior[f + "_timing"])
            audit["fixed"] += 1
            free_by = {x["origin"]: x for x in unrestricted}
            keep = {x["origin"] for x in regular}
            info = dict(**head, arm=gate)
            for j, (z, x) in enumerate(zip(guarded, regular, strict=True)):
                for f in ("origin", "decision", "sale"):
                    assert z[f] == x[f]
                assert z["release"] == x["cover"]
                if not z["locked_days"]:
                    continue
                origin = z["origin"]
                hits = [sig for start0, sig in blocked if start0 == origin]
                next_leg = guarded[j + 1] if j + 1 < len(guarded) else {}
                tables["locks"].append(
                    dict(
                        **info,
                        origin=origin,
                        sale=z["sale"],
                        cover=z["cover"],
                        change=z["change"],
                        trigger=z["shadow_signal"],
                        release=z["release"],
                        days=z["locked_days"],
                        blocked=" ".join(hits),
                        free_extra=" ".join(t for t in hits if t in free_by),
                        next_origin=next_leg.get("origin", ""),
                        next_sale=next_leg.get("sale", ""),
                        next_change=next_leg.get("change", ""),
                    )
                )
                for t in hits:
                    assert t >= z["cover"] and (not z["release"] or t < z["release"])
                    extra = free_by.get(t, {})
                    tag = classify(h, t, b)
                    te = t_events.get(t, {})
                    # Future labels are not included in shorter windows.
                    mature = bool(te.get("maturity") and te["maturity"] <= end)
                    tables["signals"].append(
                        dict(
                            **info,
                            parent=origin,
                            cover=z["cover"],
                            release=z["release"],
                            signal=t,
                            **tag,
                            same_wave=int(h.ids[h.idx[origin]][0] == tag["wave"]),
                            resale=extra.get("sale", ""),
                            rebuy=extra.get("cover", ""),
                            change=extra.get("change", ""),
                            fees=extra.get("fees", ""),
                            T_isolated=te["T_delta"] if mature else "",
                        )
                    )
            extra = [z for z in unrestricted if z["origin"] not in keep]
            assert all(z["origin"] in {t for _, t in blocked} for z in extra)
            tables["pairs"].append(
                dict(
                    **info,
                    wait=wait,
                    free=free,
                    sells=len(guarded),
                    kept_from_free=len(keep & free_by.keys()),
                    unrestricted=len(unrestricted),
                    locks=sum(bool(z["locked_days"]) for z in guarded),
                    blocked=len(blocked),
                    extra=len(extra),
                    missed=sum(z["change"] != "" and z["change"] > 0 for z in extra),
                    avoided=sum(z["change"] != "" and z["change"] < 0 for z in extra),
                    open_extra=sum(z["change"] == "" for z in extra),
                    fees_saved=round(orig["fees"] - gated["fees"], 2),
                    shares_vs_free=gated["shares"] - orig["shares"],
                    nav_vs_free=round(gated["nav"] - orig["nav"], 2),
                    shares_vs_wait=gated["shares"] - base["shares"],
                    nav_vs_wait=round(gated["nav"] - base["nav"], 2),
                    gap=gated["open_gap"],
                    gap_free=orig["open_gap"],
                    gap_wait=base["open_gap"],
                )
            )
    for k, v in tables.items():
        emit(out, k, v)
        audit[k] = len(v)


def attribution(h, out):
    """Ex-post branches from the same actual V sale. No subsequent signals."""
    cases = []
    b = h.idx[CUT]
    for scene, (slip, _) in e.SCENARIOS.items():
        _, legs, path, _, _ = replay(h, 0, b, "V", scene)
        _, locked, _, blocked, _ = replay(h, 0, b, "L", scene)
        keep = {x["origin"] for x in locked}
        for z in legs:
            if z["origin"] in keep:
                continue
            (parent,) = [p for p, d in blocked if d == z["origin"]]
            o, s, c, t = (h.idx[z[f]] for f in ("origin", "sale", "cover", "release"))
            end = max(s + 20, c, t)
            assert end <= b
            qty, cash, _, wallet = path[s][:4]
            sold = z["sold"]
            proceeds = e.rounded(z["proceeds"] * 100)
            assert e.rounded(z["carry"] * 100) + proceeds == wallet
            due = qty + sold
            assert wallet - proceeds == path[s - 1][3]
            assert due == increase(path[s - 1][0], h.rows[s]["bonus"])
            risk_signal = h.idx[z["buy_signal"]]
            owed = due
            for i in range(s + 1, risk_signal + 1):
                owed = increase(owed, h.rows[i]["bonus"])
            q = (
                h.value(o, s, risk_signal, owed - path[risk_signal][0], wallet, slip)
                if z["why"] == "risk"
                else None
            )
            assert q is None or q["chase"]
            case = dict(
                scene=scene,
                parent=parent,
                origin=z["origin"],
                sale=z["sale"],
                sold=sold,
                carry=z["carry"],
                cover=z["cover"],
                days=c - s,
                why=z["why"],
                edge=q["edge"] if q else "",
                release=z["release"],
                end=h.dates[end],
            )
            for arm, cover in [("hold", None), ("actual", c), ("wait", t)]:
                n, funds = (due, cash - proceeds) if cover is None else (qty, cash)
                for i in range(s + 1, end + 1):
                    bar = h.rows[i]
                    funds += e.rounded(n * bar["div"] * 100)
                    n = increase(n, bar["bonus"])
                    if i == cover:
                        assert e.fillable(bar, False)
                        buy = e.can_buy(
                            e.open_price(bar, False, slip), wallet, bar["date"]
                        )
                        funds += fill(bar, buy, False, slip)[0]
                        n += buy
                        if arm == "actual":
                            assert (n, funds) == path[c][:2] and buy == z["final"]
                value = funds + n * e.rounded(h.rows[end]["close"] * 100)
                if arm == "hold":
                    held, nav = n, value
                else:
                    case[arm + "_delta"] = n - held
                    case[arm + "_excess"] = (value - nav) / 100
            cases.append(case)
    emit(out, "second_sale", cases)

    def read_table(name):
        with (out / (name + ".csv")).open() as handle:
            return list(csv.DictReader(handle))

    locks = [
        x for x in read_table("locks") if x["window"] == "main" and x["arm"] == "L"
    ]
    for z in cases:
        (parent,) = [
            x for x in locks if x["scene"] == z["scene"] and x["origin"] == z["parent"]
        ]
        z["first_cover"] = parent["cover"]
        z["unlock"] = parent["release"]
    view = dict(
        cases=cases,
        recent=[
            x
            for x in read_table("cycles")
            if x["start"] == JUL
            and x["window"] == "extended"
            and x["arm"] in ("T", "L", "K", "P")
        ],
    )
    (out / "view.js").write_text(
        "const ledger = " + json.dumps(view, separators=(",", ":")) + ";\n"
    )


def run(older, d, out):
    rows, meta = prev.load(older, d)
    ref = old.HERE / "report/audit.json"
    anchor = json.loads(ref.read_bytes())
    assert anchor["input"] == meta
    audit = dict(
        protocol=r.sha(HERE / "protocol.md"),
        anchor_hash=r.sha(ref),
        input=meta,
        anchor=0,
        anchor_legs=0,
        fixed=0,
        prefix=0,
        coverage=[],
    )
    out.mkdir(exist_ok=True, parents=True)
    h = old.History(rows)
    assert h.dates[-1] == r.END
    subs = {}
    groups = []
    for day, phase in [
        (r.POL["cut"], "cut"),
        (CUT, "pre"),
        (r.FREEZE, "freeze"),
        (r.END, "extended"),
    ]:
        b = h.idx[day]
        sub = subs[b] = old.History(rows[: b + 1]) if day != r.END else h
        assert sub.sig == {i: x for i, x in h.sig.items() if i <= b}
        if phase == "cut":
            continue
        events = report("events_" + phase)
        assert {h.dates[i] for i in sub.sig} == {
            z["origin"] for z in events if z["kind"] == "R"
        }
        assert {
            h.dates[i]
            for i, v in sub.sig.items()
            if prev.confirm(sub.rows, i, v, b)[1] is not None
        } == {z["origin"] for z in events if z["kind"] == "T"}
        groups += cohort(sub, phase, events, out)
        audit["coverage"].append(
            dict(
                end=day,
                days=b + 1,
                waves=len(sub.waves),
                R=len(sub.sig),
                G=sum(z["G"] for z in sub.sig.values()),
                T=sum(z["kind"] == "T" for z in events),
            )
        )
    emit(out, "groups", groups)
    audit_accounts(h, subs, out, audit)
    attribution(h, out)
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print({k: v for k, v in audit.items() if k != "input"})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run(*map(Path, sys.argv[1:]))

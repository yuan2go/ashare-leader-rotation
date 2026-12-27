"""R68. Run from repository root, with R66 and R67 external data directories."""

import json
import math
import sys
from pathlib import Path
from statistics import mean, median, pstdev

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R67"))
import study67 as prev  # noqa: E402

r, e = prev.r, prev.e
CUT, JUL = prev.CUT, prev.JUL
ARMS = ("H", "T", "M", "Q", "S", "K", "U")
LOT = e.LOT


def increase(n, bonus):
    return n + math.floor(n * bonus + 1e-9)


def fill(x, n, sell, slip):
    p = e.open_price(x, sell, slip)
    fee = e.costs(p, n, sell, x["date"])
    return (n * p if sell else -n * p) - fee, fee


def simulate(rows, sig, gate, a, b, arm, scene="base", omit=None, isolated=False):
    """One account. gate is only consulted at the close confirming the sale."""
    slip, lag = e.SCENARIOS[scene]
    peak = cash = prev.CAP * 100
    due = qty = wallet = divs = fees = blocks = veto = 0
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
            elif (
                arm in ("K", "U")
                and half is None
                and not leg["partial"]
                and i > gap
                and x["px"] > rows[i - 1]["px"] > ref
            ):
                half = (i + 1 + lag, "half")
        if arm != "H" and gap is None and not sell:
            v = sig.get(i)
            if watch is None and v and i != omit and v["G"] and (arm != "M" or v["M"]):
                watch = i
            if watch is not None:
                w = sig[watch]
                if w["strong"] and x["px"] >= rows[w["peak"]]["px"]:
                    watch = None
                elif not w["strong"] or x["px"] < min(y["px"] for y in rows[i - 5 : i]):
                    if arm in ("S", "U") and not gate[watch, i]:
                        veto += 1
                    else:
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
            veto=veto,
            blocks=blocks,
        ),
        legs,
        path,
    )


def features(rows, k, h):
    if k < 59:
        return None
    p = [y["px"] for y in rows[k - 59 : k + 1]]
    tail = p[-20:]
    span = max(tail) - min(tail)
    return (
        1 - p[-1] / rows[h]["px"],
        (p[-1] - min(tail)) / span if span else 0.5,
        mean(tail) / mean(p) - 1,
        pstdev(p[j] / p[j - 1] - 1 for j in range(-20, 0)),
    )


def actual(rows, k):
    """Label the next tradable sale. The open that defines the ceiling is never a signal."""
    s = next((j for j in range(k + 1, len(rows)) if e.fillable(rows[j], True)), None)
    template = dict(
        sale="",
        maturity="",
        observed=0,
        space="",
        best_day="",
        best_change="",
        first_lot="",
        lot_days="",
        opportunity="",
        pull="",
        hit="",
        t_day="",
        t_change="",
        t_net="",
        t_rel="",
        half_day="",
        k_day="",
        k_change="",
        k_net="",
        k_rel="",
    )
    if s is None:
        return template
    template.update(sale=rows[s]["date"], observed=min(20, len(rows) - 1 - s))
    if s + 20 >= len(rows):
        return template
    b = s + 20
    slip = e.SCENARIOS["base"][0]
    assert not any(x["bonus"] for x in rows[k + 1 : s + 1])
    funds = fill(rows[s], 5000, True, slip)[0]
    base = 10000
    held = 5000
    possible = []
    for j in range(s + 1, b + 1):
        x = rows[j]
        base = increase(base, x["bonus"])
        held = increase(held, x["bonus"])
        if e.fillable(x, False):
            n = e.can_buy(e.open_price(x, False, slip), funds, x["date"])
            possible.append((x["op"], x["date"], held + n - base))
    assert possible
    low, day, _ = min(possible)
    lot_days = [t for _, t, n in possible if n >= LOT]
    info = dict(
        sale=rows[s]["date"],
        maturity=rows[b]["date"],
        observed=20,
        space=100 * (1 - low / rows[s]["op"]),
        best_day=day,
        best_change=max(z[-1] for z in possible),
        first_lot=lot_days[0] if lot_days else "",
        lot_days=len(lot_days),
        opportunity=int(bool(lot_days)),
        pull=int(min(x["px"] for x in rows[s:b]) <= 0.97 * rows[s]["op"]),
    )
    entry = {k: dict(G=True, strong=False)}
    h, _, hpath = simulate(rows, {}, {}, k, b, "H", isolated=True)
    for arm in ("T", "K"):
        z, legs, path = simulate(rows, entry, {}, k, b, arm, isolated=True)
        (leg,) = legs
        assert leg["sale"] == rows[s]["date"]
        diff = round(z["nav"] - h["nav"], 2)
        prefix = arm.lower()
        info[prefix + "_day"] = leg["cover"]
        info[prefix + "_change"] = leg["change"]
        info[prefix + "_net"] = diff
        info[prefix + "_rel"] = diff / (100 * rows[k]["close"])
        if arm == "T":
            info["hit"] = int(bool(leg["cover"]) and leg["change"] >= LOT)
            assert info["hit"] <= info["opportunity"]
        else:
            info["half_day"] = leg["half_day"]
        if leg["cover"]:
            # The change is measured on the cover date. Later bonuses accrue to both books.
            offset = s - k + leg["days"]
            assert leg["change"] == path[offset][0] - hpath[offset][0]
    assert template.keys() == info.keys()
    return {**template, **info}


def forecast(pool, vec):
    empty = dict(
        n=len(pool),
        neighbors="",
        near_dates="",
        estimate="",
        p_lot="",
        p_hit="",
        naive="",
        base_lot="",
        base_hit="",
        allow=1,
    )
    if len(pool) < 10 or vec is None:
        return empty
    scale = [pstdev(v) for v in zip(*(p[1] for p in pool))]

    def distance(p):
        return (
            sum(((x - y) / sd) ** 2 for x, y, sd in zip(vec, p[1], scale) if sd),
            p[0],
        )

    near = sorted(pool, key=distance)[: math.ceil(math.sqrt(len(pool)))]

    def summarize(p):
        return (
            median(z["space"] for _, _, z in p),
            mean(z["opportunity"] for _, _, z in p),
            mean(z["hit"] for _, _, z in p),
        )

    est, lot, hit = summarize(near)
    naive, base_lot, base_hit = summarize(pool)
    return dict(
        n=len(pool),
        neighbors=len(near),
        near_dates=" ".join(z[0] for z in near),
        estimate=est,
        p_lot=lot,
        p_hit=hit,
        naive=naive,
        base_lot=base_lot,
        base_hit=base_hit,
        allow=int(est >= 3 and hit >= 0.5),
    )


def panel(rows):
    sig = prev.features(rows)
    waves, ids = prev.waves(rows, sig)
    library = []
    seen = set()
    labels = {}
    events = []
    gate = {}
    for i, v in sig.items():
        num, rank = ids[i]
        state, t = prev.confirm(rows, i, v, len(rows) - 1)
        for kind, k in [("R", i), ("T", t)]:
            if k is None:
                continue
            day = rows[k]["date"]
            vec = features(rows, k, v["peak"])
            pool = [
                item
                for wave, item in library
                if wave < num
                and item[2]["maturity"]
                and item[2]["maturity"] < min(day, JUL)
            ]
            pred = forecast(pool, vec)
            if k not in labels:
                labels[k] = actual(rows, k)
            y = labels[k]
            first = (kind, num) not in seen
            seen.add((kind, num))
            row = dict(
                kind=kind,
                wave=num,
                first=int(first),
                rank=rank,
                origin=rows[i]["date"],
                decision=day,
                high=rows[v["peak"]]["date"],
                G=int(v["G"]),
                M=int(v["M"]),
                **dict(zip(("spent", "position", "spread", "vol"), vec or [""] * 4)),
                **pred,
                **y,
            )
            events.append(row)
            if kind == "R" and first and vec is not None:
                library.append((num, (day, vec, y)))
            if kind == "T":
                gate[i, k] = pred["allow"]
                assert state in ("weak", "direct")
    return waves, events, sig, gate


def score(events):
    stats = []
    for scope, kind, first in [
        ("T_first", "T", True),
        ("T_all", "T", False),
        ("R_all", "R", False),
        ("R_first", "R", True),
    ]:
        rows = [
            x
            for x in events
            if x["kind"] == kind
            and (not first or x["first"])
            and x["maturity"]
            and x["estimate"] != ""
        ]
        if not rows:
            continue
        for method, est, lot, hit in [
            ("base", "naive", "base_lot", "base_hit"),
            ("near", "estimate", "p_lot", "p_hit"),
        ]:
            stats.append(
                dict(
                    scope=scope,
                    method=method,
                    n=len(rows),
                    mae=mean(abs(x["space"] - x[est]) for x in rows),
                    lot_brier=mean((x["opportunity"] - x[lot]) ** 2 for x in rows),
                    hit_brier=mean((x["hit"] - x[hit]) ** 2 for x in rows),
                    bias=mean(x[est] - x["space"] for x in rows),
                )
            )
    return stats


def group(events):
    t = [x for x in events if x["kind"] == "T" and x["maturity"]]
    samples = {
        "all_T": t,
        "first_T": [x for x in t if x["first"]],
        "all_R": [x for x in events if x["kind"] == "R" and x["maturity"]],
        "spent_5": [x for x in t if x["spent"] != "" and x["spent"] >= 0.05],
        "spent_under_5": [x for x in t if x["spent"] != "" and x["spent"] < 0.05],
        "pass": [x for x in t if x["estimate"] != "" and x["allow"]],
        "blocked": [x for x in t if not x["allow"]],
        "cold": [x for x in t if x["estimate"] == ""],
        "T_loss": [x for x in t if x["t_change"] < 0],
        "T_gain": [x for x in t if x["t_change"] > 0],
        "T_flat": [x for x in t if x["t_change"] == 0],
        "partial": [x for x in t if x["half_day"]],
        "no_lot": [x for x in t if not x["opportunity"]],
        "missed_lot": [x for x in t if x["opportunity"] and not x["hit"]],
    }
    stats = []
    for name, g in samples.items():
        if not g:
            continue
        for arm in ("t", "k"):
            c = [x[arm + "_change"] for x in g if x[arm + "_change"] != ""]
            assert len(c) == len(g)
            tail = math.ceil(len(c) / 10)
            stats.append(
                dict(
                    group=name,
                    arm=arm.upper(),
                    n=len(c),
                    waves=len({x["wave"] for x in g}),
                    median_space=median(x["space"] for x in g),
                    opportunities=sum(x["opportunity"] for x in g),
                    pull=sum(x["pull"] for x in g),
                    gain=sum(n >= LOT for n in c),
                    positive_nav=sum(x[arm + "_net"] > 0 for x in g),
                    double=sum(
                        x[arm + "_net"] > 0 and x[arm + "_change"] >= LOT for x in g
                    ),
                    loss=sum(n < 0 for n in c),
                    sum_change=sum(c),
                    tail_n=tail,
                    worst_shortfall=mean(max(-n, 0) for n in sorted(c)[:tail]),
                    mean_relative_pct=mean(x[arm + "_rel"] for x in g),
                )
            )
    return stats


def add_window(dest, key, data):
    dest.extend(dict(period=key, **x) for x in data)


def emit(dest, name, items):
    r.write(
        dest,
        name + ".csv",
        [
            {k: round(v, 7) if isinstance(v, float) else v for k, v in x.items()}
            for x in items
        ],
    )


def threshold(n, wallet, day):
    """Highest quoted open, cents, ignoring day-specific trading limits."""

    def ok(p):
        price = e.rounded(p * (1 + e.SCENARIOS["base"][0] / 10000))
        return price * n + e.costs(price, n, False, day) <= wallet

    lo, hi = 0, wallet // n + 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if ok(mid):
            lo = mid
        else:
            hi = mid
    assert ok(lo) and not ok(lo + 1)
    return lo / 100


def diagnose(rows, ev, cycles, out):
    dates = [x["date"] for x in rows]
    slip = e.SCENARIOS["base"][0]
    profiles = []
    traces = []
    for x in ev:
        if x["kind"] != "T" and x["decision"] < JUL:
            continue
        s = dates.index(x["sale"])
        b = s + x["observed"]
        ref = rows[s]["op"]
        funds = fill(rows[s], 5000, True, slip)[0]
        full = 10000
        held = 5000
        path = []
        for j in range(s + 1, b + 1):
            y = rows[j]
            full = increase(full, y["bonus"])
            held = increase(held, y["bonus"])
            n = (
                e.can_buy(e.open_price(y, False, slip), funds, y["date"])
                if e.fillable(y, False)
                else None
            )
            path.append(n + held - full if n is not None else None)
            traces.append(
                dict(
                    kind=x["kind"],
                    origin=x["origin"],
                    sale=x["sale"],
                    offset=j - s,
                    day=y["date"],
                    change=path[-1],
                )
            )
        opportunities = [
            k + 1 for k, n in enumerate(path) if n is not None and n >= LOT
        ]
        if x["maturity"]:
            assert len(opportunities) == x["lot_days"]
            assert max(n for n in path if n is not None) == x["best_change"]
        week = "pending"
        if b >= s + 4:
            low = min(y["px"] for y in rows[s : s + 5])
            week = (
                "triggered"
                if low <= 0.97 * ref
                else "below"
                if low < ref
                else "never_below"
            )
        profiles.append(
            dict(
                kind=x["kind"],
                wave=x["wave"],
                first=x["first"],
                origin=x["origin"],
                decision=x["decision"],
                sale=x["sale"],
                maturity=x["maturity"],
                observed=x["observed"],
                estimate=x["estimate"],
                space=x["space"],
                first_offset=opportunities[0] if opportunities else "",
                observed_lot_days=len(opportunities),
                week=week,
                later_lot=int(any(k >= 5 for k in opportunities))
                if x["maturity"]
                else "",
                t_day=x["t_day"],
                t_change=x["t_change"],
                half_day=x["half_day"],
                k_day=x["k_day"],
                k_change=x["k_change"],
            )
        )
    emit(out, "profiles", profiles)
    emit(out, "daily_room", traces)
    stats = []
    for first in [False, True]:
        pool = [
            x
            for x in profiles
            if x["kind"] == "T"
            and x["maturity"] <= CUT
            and x["maturity"]
            and (not first or x["first"])
        ]
        for w in ("triggered", "below", "never_below"):
            g = [x for x in pool if x["week"] == w]
            stats.append(
                dict(
                    first_only=int(first),
                    week=w,
                    n=len(g),
                    later_lot=sum(x["later_lot"] for x in g),
                    t_win=sum(x["t_change"] > 0 for x in g),
                    t_loss=sum(x["t_change"] < 0 for x in g),
                    t_sum=sum(x["t_change"] for x in g),
                    k_win=sum(x["k_change"] > 0 for x in g),
                    k_loss=sum(x["k_change"] < 0 for x in g),
                    k_sum=sum(x["k_change"] for x in g),
                )
            )
    emit(out, "week", stats)
    levels = []
    for z in cycles:
        if (z["start"], z["end"], z["scene"], z["arm"]) != (JUL, r.END, "base", "T"):
            continue
        s = dates.index(z["sale"])
        assert not any(y["bonus"] or y["div"] for y in rows[s : s + 21])
        n = z["sold"]
        for carry in [0, 1]:
            budget = e.rounded((z["proceeds"] + carry * z["carry"]) * 100)
            need = threshold(n + LOT, budget, z["sale"])
            flat = threshold(n, budget, z["sale"])
            eligible = [y for y in rows[s + 1 : s + 21] if e.fillable(y, False)]
            changes = [
                e.can_buy(e.open_price(y, False, slip), budget, y["date"]) - n
                for y in eligible
            ]
            if carry:
                assert (
                    changes[[y["date"] for y in eligible].index(z["cover"])]
                    == z["change"]
                )
            good = [y["date"] for y, c in zip(eligible, changes) if c >= LOT]
            assert good == [y["date"] for y in eligible if y["open"] <= need]
            levels.append(
                dict(
                    origin=z["origin"],
                    sale=z["sale"],
                    sold=n,
                    with_carry=carry,
                    budget=budget / 100,
                    flat_ceiling=flat,
                    lot_ceiling=need,
                    required_drop_pct=100 * (1 - need / rows[s]["open"]),
                    lot_days=len(good),
                    first=good[0] if good else "",
                    best_change=max(changes),
                    actual_change=z["change"] if carry else "",
                )
            )
    emit(out, "thresholds", levels)
    view = [
        dict(
            x,
            path=[
                [y["day"], y["change"]]
                for y in traces
                if x["origin"] == y["origin"] and x["kind"] == y["kind"]
            ],
        )
        for x in profiles
        if x["kind"] == "T"
    ]
    (out / "view.js").write_text(
        "const paths = "
        + json.dumps(view, separators=(",", ":"))
        + ";\n"
        + "const levels = "
        + json.dumps(levels, separators=(",", ":"))
        + ";\n"
    )


def run(old, d, out):
    rows, meta = prev.load(old, d)
    root = prev.HERE / "report"
    anchor = json.loads((root / "audit.json").read_bytes())
    assert all(meta[k] == anchor[k] for k in meta)
    out.mkdir(parents=True, exist_ok=True)
    days = [x["date"] for x in rows]
    waves, ev, sig, gate = panel(rows)
    assert prev.archive(rows, sig) == anchor["archive"]
    assert all(
        not x["maturity"] or x["t_change"] != "" and x["k_change"] != "" for x in ev
    )
    audit = dict(
        start=days[0],
        end=days[-1],
        input=meta,
        protocol=r.sha(HERE / "protocol.md"),
        R67_audit=r.sha(root / "audit.json"),
        R33=anchor["archive"],
        prefixes=[],
        prefix_paths=0,
        account_matches=0,
        leg_matches=0,
        isolated_matches=0,
    )
    scores = []
    groups = []
    prefixes = {}
    for cutoff, name in [
        (r.POL["cut"], "cut"),
        (prev.CUT, "pre"),
        (r.FREEZE, "freeze"),
        (r.END, "extended"),
    ]:
        b = days.index(cutoff)
        w, events, ps, pg = panel(rows[: b + 1])
        prefixes[b] = (ps, pg)
        assert pg == {(i, k): v for (i, k), v in gate.items() if k <= b}
        assert ps == {i: v for i, v in sig.items() if i <= b}
        full = {(x["kind"], x["origin"]): x for x in ev}
        for x in events:
            later = full[x["kind"], x["origin"]]
            for key in list(x)[: list(x).index("sale")]:
                assert x[key] == later[key]
            if x["maturity"]:
                assert x == later
        audit["prefixes"].append(
            dict(
                end=cutoff,
                traded=b + 1,
                waves=len(w),
                no_R=sum(not a["R"] for a in w),
                R=sum(x["kind"] == "R" for x in events),
                T=len(pg),
            )
        )
        if name == "cut":
            continue
        for z in w:
            subset = [x for x in events if x["wave"] == z["wave"]]
            for typ in ("R", "T"):
                g = [x for x in subset if x["kind"] == typ and x["maturity"]]
                z[typ + "_mature"] = len(g)
                z[typ + "_possible"] = sum(x["opportunity"] for x in g)
                z[typ + "_captured"] = sum(x["hit"] for x in g)
        emit(out, "waves_" + name, w)
        emit(out, "events_" + name, events)
        section = (
            events if name == "pre" else [x for x in events if x["decision"] >= JUL]
        )
        add_window(scores, name, score(section))
        add_window(groups, name, group(section))
    for hist in ["paths_pre", "paths_extended"]:
        sample = prev.read(root / (hist + ".csv"))
        for x in sample:
            (v,) = [z for z in ev if z["kind"] == "T" and z["origin"] == x["alert"]]
            assert (x["T"], x["sale"], x["cover"], int(x["change"])) == (
                v["decision"],
                v["sale"],
                v["t_day"],
                v["t_change"],
            )
            audit["isolated_matches"] += 1
    emit(out, "scores", scores)
    emit(out, "groups", groups)
    accounts = []
    cycles = []
    omissions = []
    original = prev.read(root / "accounts.csv")
    prior = prev.read(root / "cycles.csv")
    for ref in original:
        if ref["arm"] != "H":
            continue
        win, start, end, scene = [ref[k] for k in ("window", "start", "end", "scene")]
        a, b = days.index(start), days.index(end)
        for arm in ARMS:
            key = dict(window=win, start=start, end=end, scene=scene, arm=arm)
            res, legs, path = simulate(rows, sig, gate, a, b, arm, scene)
            if arm == "H":
                hold = res

            def summary(z):
                delta = z["shares"] - hold["shares"]
                extra = round(z["nav"] - hold["nav"], 2)
                return dict(
                    **key,
                    **z,
                    delta=delta,
                    excess=extra,
                    double=int(not z["open_gap"] and delta > 0 and extra > 0),
                )

            rec = summary(res)
            accounts.append(rec)
            cycles.extend(dict(**key, **leg) for leg in legs)
            if arm in ("H", "T", "M"):

                def match(z):
                    return all(z[k] == v for k, v in key.items())

                (p,) = [z for z in original if match(z)]
                for k in set(p) & set(rec):
                    assert str(rec[k]) == p[k], (key, k, p[k], rec[k])
                audit["account_matches"] += 1
                for oldleg, leg in zip(
                    [z for z in prior if match(z)], legs, strict=True
                ):
                    for k in ("origin", "sale", "sold", "cover", "change", "why"):
                        assert oldleg[k] == str(leg[k])
                    audit["leg_matches"] += 1
            if win == "extended":
                for z, (ps, pg) in prefixes.items():
                    if a <= z < b:
                        assert (
                            simulate(rows[: z + 1], ps, pg, a, z, arm, scene)[2]
                            == path[: z - a + 1]
                        )
                        audit["prefix_paths"] += 1
            if scene == "base" and (
                win == "main" or win == "extended" and start == JUL
            ):
                for leg in legs:
                    redo = simulate(
                        rows, sig, gate, a, b, arm, scene, days.index(leg["origin"])
                    )[0]
                    omissions.append(dict(removed=leg["origin"], **summary(redo)))
    for name, items in [
        ("accounts", accounts),
        ("cycles", cycles),
        ("omit", omissions),
    ]:
        emit(out, name, items)
    diagnose(rows, ev, cycles, out)
    audit.update(accounts=len(accounts), cycles=len(cycles), omissions=len(omissions))
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print({k: v for k, v in audit.items() if k != "input"})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run(*map(Path, sys.argv[1:]))

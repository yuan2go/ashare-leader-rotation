"""R78. Conditional partial repurchases with an actual cash and share ledger."""

import json
import random
import sys
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R77"))
import study77 as last  # noqa: E402

prev, base, r, emit, e = last.prev, last.base, last.r, last.emit, last.e
fill, increase = last.fill, last.increase
ARMS = ("U", "L", "P", "C", "W", "S")
SCENES = (*last.SCENES, "sell_late", "buy_late")
KEY = (*base.prior.KEY, "arm")


def timing(scene):
    slip, lag = e.SCENARIOS.get(scene, (2, 0))
    return slip, lag + int(scene == "sell_late"), lag + int(scene == "buy_late")


def lot(n):
    return (n + 99) // 100 * 100


def cost(p, n, day):
    return p * n + e.costs(p, n, False, day)


def limits(missing, wallet, day, slip):
    """Quoted cents before buy slippage. Static, uncapped by the exchange limits."""
    n = lot(missing)
    return tuple(round(last.ceiling(q, wallet, day, slip) * 100) for q in (n, n + 100))


def permission(arm, up, net):
    if arm == "U":
        return False
    if arm == "L":
        return True
    if arm == "P":
        return up
    if arm == "C":
        return net
    assert arm in ("S", "W")
    return up and net


def opening(x, slip, missing, wallet, first):
    if not e.fillable(x, False):
        return 0, "blocked"
    p = e.open_price(x, False, slip)
    goal = lot(missing) + 100
    if cost(p, goal, x["date"]) > wallet:
        return 0, "over_limit"
    if first:
        n = missing // 200 * 100
        if not n or cost(p, n, x["date"]) + cost(p, goal - n, x["date"]) > wallet:
            return 0, "split_cost"
        return n, "half"
    return e.can_buy(p, wallet, x["date"]), "lock"


def replay(
    h,
    a,
    b,
    arm,
    scene,
    *,
    capital=base.CAP,
    omit=None,
    seed=None,
    trace=False,
    through=None,
):
    """With seed, start immediately before a fixed sale, then hold after cover."""
    slip, sell_lag, buy_lag = timing(scene)
    sale_key = "late_U" if arm in ("late_U", "late_S") else "U"
    late = arm in ("late_S", "post_late")
    rule = {"post_late": "S", "late_S": "S", "late_U": "U"}.get(arm, arm)
    rows = h.rows
    due = qty = wallet = divs = blocks = fees = 0
    cash = peak = capital * 100
    pending = gap = watch = None
    signals = {}
    dd = 0
    legs, path, details = [], [], []
    for i in range(a, b + 1):
        x = rows[i]
        day = x["date"]
        if i == a:
            if seed:
                qty, wallet, o, k = seed
                cash = wallet
                peak = qty * e.rounded(x["close"] * 100) + cash
                pending = (a, True, o, k, "sell")
            else:
                assert e.fillable(x, False)
                qty = e.can_buy(e.open_price(x, False, slip), cash, day)
                flow, fees = fill(x, qty, False, slip)
                cash += flow
            reserved = cash - wallet
        else:
            div = e.rounded(qty * x["div"] * 100)
            cash += div
            divs += div
            qty = increase(qty, x["bonus"])
            if gap is not None:
                due = increase(due, x["bonus"])
        if pending and pending[1] and i >= pending[0]:
            if not e.fillable(x, True):
                blocks += 1
            else:
                assert gap is None and not signals
                _, _, o, k, _ = pending
                pending = None
                gap = i
                due = qty
                n = qty // 200 * 100
                assert n > 0
                initial_fee = fees
                flow, fee = fill(x, n, True, slip)
                leg = dict(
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
                    start_qty=qty,
                    half_signal="",
                    half_day="",
                    partial=0,
                    partial_price="",
                    final_price="",
                    requests=0,
                    rejected=0,
                )
                legs.append(leg)
                qty -= n
                cash += flow
                wallet += flow
                fees += fee
        if gap is not None:
            missing = due - qty
            s = gap
            assert missing > 0
            ref = rows[s]["op"]
            if trace or i == s:
                even, plus = limits(missing, wallet, day, slip)
                if i == s:
                    leg.update(even=even / 100, plus=plus / 100)
            if trace:
                t = dict(
                    origin=leg["origin"],
                    date=day,
                    age=i - s,
                    missing=missing,
                    wallet=wallet / 100,
                    even=even / 100,
                    plus=plus / 100,
                    split_limit=tranche_limit(missing, wallet, day, slip)
                    if not leg["partial"]
                    else "",
                    opening=x["open"],
                    arrival="",
                    result="",
                    bought=0,
                    close=x["close"],
                    up="",
                    net="",
                    request="",
                    after_wallet="",
                    after_missing="",
                )
                details.append(t)
            arrival = signals.pop(i, None)
            n = 0
            if pending and i >= pending[0]:
                assert arrival is None
                _, _, _, k, reason = pending
                if e.fillable(x, False):
                    n = e.can_buy(e.open_price(x, False, slip), wallet, day)
                    assert n > 0
                else:
                    blocks += 1
                    reason = "blocked"
                if trace:
                    t.update(arrival=h.dates[k], result=reason)
            elif arrival is not None:
                k = arrival
                first = rule != "W" and not leg["partial"]
                n, reason = opening(x, slip, missing, wallet, first)
                leg["rejected"] += int(not n)
                if trace:
                    t.update(arrival=h.dates[k], result=reason)
            if n:
                flow, fee = fill(x, n, False, slip)
                price = e.open_price(x, False, slip)
                cash += flow
                wallet += flow
                fees += fee
                qty += n
                if trace:
                    t["bought"] = n
                if reason == "half":
                    assert (
                        not leg["partial"]
                        and cost(price, lot(due - qty) + 100, day) <= wallet
                    )
                    leg.update(
                        half_signal=h.dates[k],
                        half_day=day,
                        partial=n,
                        partial_price=price / 100,
                    )
                else:
                    assert reason != "lock" or qty - due >= 100
                    leg.update(
                        buy_signal=h.dates[k],
                        cover=day,
                        final=n,
                        change=qty - due,
                        days=i - s,
                        why=reason,
                        remaining=wallet / 100,
                        fees=(fees - initial_fee) / 100,
                        final_price=price / 100,
                    )
                    pending = gap = None
                    signals.clear()
            if trace:
                t.update(after_wallet=wallet / 100, after_missing=due - qty)
            if gap is not None and pending is None:
                pull = x["px"] <= 0.97 * ref
                up = x["px"] > rows[i - 1]["px"]
                net = x["prior_net" if late else "net"]
                request = ""
                if pull or i - s >= 19:
                    request = "pull" if pull else "expiry"
                    pending = (i + 1 + buy_lag, False, o, i, request)
                elif (
                    i > s
                    and (through is None or leg["origin"] <= through)
                    and permission(rule, up, net is not None and net > 0)
                ):
                    signals[i + 1 + buy_lag] = i
                    request = "conditional"
                    leg["requests"] += 1
                if trace:
                    t.update(
                        up=int(up),
                        net=float(net) if net is not None else "",
                        request=request,
                    )
        if not seed and gap is None and pending is None:
            if (
                watch is None
                and i != omit
                and i in h.sig
                and h.sig[i]["G"]
                and not x[sale_key]
            ):
                watch = i
            if watch is not None:
                state, k = prev.confirm(rows, watch, h.sig[watch], i)
                if k is not None:
                    assert k == i
                    pending = (i + 1 + sell_lag, True, watch, i, "sell")
                if state != "pending":
                    watch = None
        assert cash >= wallet >= 0 and cash - wallet == reserved + divs and qty > 0
        nav = cash + qty * e.rounded(x["close"] * 100)
        peak = max(peak, nav)
        dd = max(dd, 1 - nav / peak)
        path.append((qty, cash, nav, wallet, pending, gap, watch, tuple(signals)))
        if seed and i >= a + 20 and gap is None:
            break
    changes = [z["change"] for z in legs if z["cover"]]
    rec = dict(
        shares=qty,
        cash=cash / 100,
        nav=nav / 100,
        fees=fees / 100,
        dd=round(100 * dd, 5),
        dividends=divs / 100,
        closed=len(changes),
        positive=sum(v > 0 for v in changes),
        negative=sum(v < 0 for v in changes),
        worst=min(changes, default=""),
        open_gap=int(gap is not None),
        pending_sell=int(bool(pending and pending[1])),
        blocks=blocks,
        cancelled=0,
        partials=sum(bool(z["partial"]) for z in legs),
        locks=sum(z["why"] == "lock" for z in legs),
    )
    return rec, legs, path, details


def fixed(h, z, scene, qty, carry, kind, out):
    s = h.idx[z["sale"]]
    seed = qty, carry, h.idx[z["origin"]], h.idx[z["decision"]]
    _, held = base.last.passive(h, qty, carry, s, s + 20)
    meta = dict(
        kind=kind,
        scene=scene,
        origin=z["origin"],
        wave=z["wave"],
        first=z["first"],
        U=z["U"],
        sale=z["sale"],
        qty=qty,
        carry=carry / 100,
        deep=int(
            min(x["op"] for x in h.rows[s + 1 : s + 21]) <= 0.95 * h.rows[s]["op"]
        ),
    )
    for arm in (*ARMS, "post_late"):
        _, (leg,), path, details = replay(
            h, s, len(h.rows) - 1, arm, scene, seed=seed, trace=arm == "S"
        )
        net = (path[20][2] - held) / 100
        if arm == "U":
            ref = leg
            nav = net
            assert leg["cover"] == z["cover"]
            if kind == "reset":
                assert leg["change"] == z["change"] and net == z["net20"]
            else:
                assert leg["change"] == z["actual"]
        row = dict(
            **meta,
            arm=arm,
            even=leg["even"],
            plus=leg["plus"],
            sold=leg["sold"],
            partial=leg["partial"],
            half_day=leg["half_day"],
            final=leg["final"],
            cover=leg["cover"],
            why=leg["why"],
            change=leg["change"],
            net20=net,
            wait=ref["why"],
            baseline=ref["change"],
            delta=leg["change"] - ref["change"],
            extra=round(net - nav, 2),
        )
        out["fixed"].append(row)
        if arm == "S" and kind == "wallet":
            out["fixed_trace"].extend(dict(scene=scene, **t) for t in details)


def boot(rows):
    pool = defaultdict(list)
    for v in rows:
        pool[v["wave"]].append(v)
    data = [
        (sum(v["delta"] for v in g), sum(v["extra"] for v in g), len(g))
        for g in pool.values()
    ]

    def avg(items):
        q, c, n = map(sum, zip(*items))
        return q / n, c / n

    gen = random.Random(78)
    sample = [avg(gen.choices(data, k=len(data))) for _ in range(5000)]
    drop = [avg(data[:i] + data[i + 1 :]) for i in range(len(data))]
    rec = dict(waves=len(data))
    for j, k in enumerate(("shares", "nav")):
        values = sorted(x[j] for x in sample)
        rec.update(
            {
                k: avg(data)[j],
                k + "_lo": values[124],
                k + "_hi": values[4874],
                k + "_drop_min": min(x[j] for x in drop),
                k + "_drop_max": max(x[j] for x in drop),
            }
        )
    return rec


def analyse(tables):
    for kind in ("wallet", "reset"):
        for scene in SCENES:
            sample = [
                z for z in tables["fixed"] if z["kind"] == kind and z["scene"] == scene
            ]
            sets = dict(
                all=sample,
                first=[z for z in sample if z["first"]],
                early=[z for z in sample if z["origin"] < "2021"],
                later=[z for z in sample if z["origin"] >= "2021"],
                deep=[z for z in sample if z["deep"]],
                shallow=[z for z in sample if not z["deep"]],
                pull=[z for z in sample if z["wait"] == "pull"],
                expiry=[z for z in sample if z["wait"] == "expiry"],
            )
            if kind == "reset":
                sets["allowed"] = [z for z in sample if not z["U"]]
            for scope, part in sets.items():
                if not part:
                    continue
                for arm in (*ARMS, "post_late"):
                    g = [z for z in part if z["arm"] == arm]
                    meta = dict(kind=kind, scene=scene, scope=scope, arm=arm, n=len(g))
                    changes = [z["change"] for z in g]
                    tables["groups"].append(
                        dict(
                            **meta,
                            half=sum(z["partial"] > 0 for z in g),
                            locks=sum(z["why"] == "lock" for z in g),
                            wins=sum(c > 0 for c in changes),
                            losses=sum(c < 0 for c in changes),
                            tail=base.short_tail(changes),
                            better=sum(z["delta"] > 0 for z in g),
                            worse=sum(z["delta"] < 0 for z in g),
                            gain=sum(max(0, z["delta"]) for z in g),
                            cost=-sum(min(0, z["delta"]) for z in g),
                            delta=sum(z["delta"] for z in g),
                            net=round(sum(z["extra"] for z in g), 2),
                        )
                    )
                    if scope in ("all", "allowed") and arm == "S":
                        tables["paired"].append(dict(**meta, **boot(g)))


def past_table(name):
    return prev.read(last.HERE / "report" / (name + ".csv"))


def accounts(h, subs, tables, events, audit):
    def key(z):
        return tuple(z[k] for k in KEY)

    old = {key(z): z for z in past_table("accounts")}
    legs = defaultdict(list)
    for z in past_table("cycles"):
        legs[key(z)].append(z)
    for window, start, end, scene, who in old:
        if who != "U":
            continue
        a, b = h.idx[start], h.idx[end]
        recent = window == "extended" and start == base.JUL
        run_scenes = [scene]
        if scene == "base" and (window == "main" or recent):
            run_scenes += ["sell_late", "buy_late"]
        for scenario in run_scenes:
            benchmark = scenario if scenario in last.SCENES else "base"
            hold = base.replay(h, a, b, "H", benchmark)[0]
            for arm in (*ARMS, "late_U", "late_S", "post_late"):
                if arm not in ARMS and scenario != "base":
                    continue
                ident = (window, start, end, scenario, arm)
                keys = dict(zip(KEY, ident))
                trace = (
                    recent
                    or window == "main"
                    or (window == "year" and start.startswith("2025"))
                ) and arm == "S"
                z, orders, path, detail = replay(h, a, b, arm, scenario, trace=trace)
                row = dict(**keys, **base.relative(z, hold))
                tables["accounts"].append(row)
                tables["cycles"].extend(dict(**keys, **t) for t in orders)
                if ident in old:
                    ref = old[ident]
                    assert all(str(row[k]) == v for k, v in ref.items())
                    for t, y in zip(orders, legs[ident], strict=True):
                        assert all(str((keys | t)[k]) == v for k, v in y.items())
                    past = last.ledger(h, a, b, arm, scenario)[2]
                    assert [x[:7] for x in path] == past
                    audit["anchors"] += 1
                    audit["old_cycles"] += len(orders)
                    audit["days_checked"] += len(path)
                if trace:
                    tables["trace"].extend(dict(**keys, **t) for t in detail)
                if window == "extended" and arm != "U":
                    for j, sub in subs.items():
                        if a <= j < b:
                            short = replay(sub, a, j, arm, scenario, trace=trace)
                            assert short[2] == path[: j - a + 1]
                            if trace:
                                assert short[3] == [
                                    v for v in detail if v["date"] <= sub.dates[-1]
                                ]
                            audit["prefix"] += 1
                if recent and scenario == "base":
                    for i, (
                        qty,
                        cash,
                        nav,
                        wallet,
                        pending,
                        gap,
                        watch,
                        signals,
                    ) in enumerate(path, a):
                        tables["recent"].append(
                            dict(
                                date=h.dates[i],
                                arm=arm,
                                shares=qty,
                                cash=cash / 100,
                                nav=nav / 100,
                                wallet=wallet / 100,
                                gap=int(gap is not None),
                                pending=("sell" if pending[1] else "buy")
                                if pending
                                else "",
                                conditions=len(signals),
                            )
                        )
                if window == "main" and arm == "U":
                    for t in orders:
                        origin = t["origin"]
                        v = events[origin, scenario]
                        assert v["sale"] == t["sale"] and not v["U"]
                        fixed(
                            subs[b],
                            dict(v, actual=t["change"]),
                            scenario,
                            t["start_qty"],
                            round(t["carry"] * 100),
                            "wallet",
                            tables,
                        )
                if (window == "main" or recent) and arm in ("U", "S"):
                    for capital in base.CAPS[:3]:
                        alt, orders2, *_ = replay(
                            h, a, b, arm, scenario, capital=capital
                        )
                        bench = base.replay(h, a, b, "H", benchmark, capital=capital)[0]
                        tables["capital"].append(
                            dict(
                                **keys,
                                capital=capital,
                                **base.relative(alt, bench),
                                july25=next(
                                    (
                                        t["change"]
                                        for t in orders2
                                        if t["origin"] == "2025-07-29"
                                    ),
                                    "",
                                ),
                            )
                        )
                    if scenario in ("base", "T2"):
                        for t in orders:
                            y = replay(h, a, b, arm, scenario, omit=h.idx[t["origin"]])[
                                0
                            ]
                            tables["omit"].append(
                                dict(
                                    **keys,
                                    removed=t["origin"],
                                    **base.relative(y, hold),
                                )
                            )


def prepare(older, d, folder, audit):
    rows, meta = prev.load(older, d)
    ref = last.HERE / "report/audit.json"
    anchor = json.loads(ref.read_bytes())
    assert meta == anchor["input"]
    audit.update(input=meta, R77=r.sha(ref), coverage=[], phases=[])
    days, sources = last.old.inputs(folder, rows, meta, audit, older, d)
    assert audit["files"] == anchor["files"] and audit["coverage"] == anchor["coverage"]
    bars = last.past.prices(
        folder, last.past.last.load_bars(folder, sources[last.old.REF])
    )
    daily = json.loads(
        (folder / f"{last.old.REF}_daily.json").read_text(), parse_float=last.Decimal
    )
    lows = {last.old.iso(t[1]): t[daily["fields"].index("low")] for t in daily["items"]}
    subs = {}
    events = {}
    for day, phase in [
        (r.POL["cut"], "cut"),
        (base.CUT, "pre"),
        (r.FREEZE, "freeze"),
        (r.END, "extended"),
    ]:

        def limit(t):
            return {k: v for k, v in t.items() if k <= day}

        ds = [x for x in days if x <= day]
        f = last.panel(ds, limit(bars))
        h = base.History([dict(v) for v in rows if v["date"] <= day])
        for row in h.rows:
            t = row["date"]
            i = ds.index(t)
            row.update(
                low=lows[t],
                reference=bars[t]["ref"],
                U=f[t]["U"],
                late_U=f[t]["late_U"],
                net=bars[t]["C"],
                prior_net=bars.get(ds[i - 1], {}).get("C") if i else None,
            )
        subs[len(h.rows) - 1] = h
        if phase == "cut":
            continue
        _, flow, peer, z, _ = last.past.build(
            h, ds, limit(bars), {k: limit(v) for k, v in sources.items()}
        )
        with TemporaryDirectory() as tmp:
            alerts, ts = last.past.events(h, ds, flow, peer, z, phase, Path(tmp))
            data = list(last.decisions(h, ts, f))
            emit(Path(tmp), "decisions_" + phase, data)
            name = "decisions_" + phase + ".csv"
            assert (Path(tmp) / name).read_bytes() == (
                last.HERE / "report" / name
            ).read_bytes()
        archived = past_table("waves_" + phase)
        for wave, v in zip(h.waves, archived, strict=True):
            assert all(str(val) == v[k] for k, val in wave.items())
        for x, y in zip(alerts, past_table("alerts_" + phase), strict=True):
            assert all(str(x[k]) == v for k, v in y.items() if k != "F")
        audit["phases"].append(
            dict(
                day=day,
                traded=len(h.rows),
                waves=len(h.waves),
                no_R=sum(w["R"] == 0 for w in h.waves),
                alerts=len(alerts),
                G=sum(x["G"] for x in alerts),
                T=len(ts),
                mature=sum(bool(x["maturity"]) for x in ts),
            )
        )
        if phase == "pre":
            events = {(z["origin"], z["scene"]): z for z in data}
    for j, sub in subs.items():
        assert sub.rows == h.rows[: j + 1] and sub.sig == {
            i: v for i, v in h.sig.items() if i <= j
        }
    return h, subs, events, [z for z in data if z["origin"] >= base.JUL]


def tranche_limit(missing, wallet, day, slip):
    n = missing // 200 * 100
    goal = lot(missing) + 100
    if not n:
        return ""
    lo, hi = 0, wallet // goal + 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        p = e.rounded(mid * (1 + slip / 10000))
        if cost(p, n, day) + cost(p, goal - n, day) <= wallet:
            lo = mid
        else:
            hi = mid
    return lo / 100


def diagnostic(h, tables):
    b = h.idx[base.CUT]
    for scene in last.SCENES:
        u, orders, *_ = replay(h, 0, b, "U", scene)
        end = u
        for t in orders:
            day = t["origin"]
            rec, legs, path, _ = replay(h, 0, b, "S", scene, through=day)
            assert [x["origin"] for x in legs] == [x["origin"] for x in orders]
            tables["switch"].append(
                dict(
                    scene=scene,
                    origin=day,
                    shares=rec["shares"],
                    increment=rec["shares"] - end["shares"],
                    net=round(rec["nav"] - end["nav"], 2),
                    total=rec["shares"] - u["shares"],
                )
            )
            end = rec
        s, _, curve, _ = replay(h, 0, b, "S", scene)
        assert path == curve and rec == s
    for t in tables["fixed_trace"]:
        if t["scene"] != "T2" or t["result"] not in ("half", "lock"):
            continue
        i = h.idx[t["date"]] - 1
        x = h.rows[i]
        assert h.idx[t["arrival"]] == i - 1
        tables["between"].append(
            dict(
                origin=t["origin"],
                arrival=t["arrival"],
                interim=x["date"],
                up=int(x["px"] > h.rows[i - 1]["px"]),
                net=float(x["net"]),
                date=t["date"],
                result=t["result"],
                bought=t["bought"],
            )
        )
    for phase, end in [("pre", base.CUT), ("freeze", r.FREEZE), ("extended", r.END)]:
        legs = [
            x
            for x in tables["cycles"]
            if x["window"] == ("main" if phase == "pre" else phase)
            and x["start"] == h.dates[0]
            and x["scene"] == "base"
            and x["arm"] == "S"
        ]
        alert_list = past_table("alerts_" + phase)
        for w in past_table("waves_" + phase):
            # Use the recorded wave id even if the textual alert list changes.
            alerts = {z["origin"] for z in alert_list if z["wave"] == w["wave"]}
            selected = [x for x in legs if x["origin"] in alerts]
            tables["waves"].append(
                dict(
                    asof=end,
                    **{
                        k: w[k]
                        for k in (
                            "wave",
                            "trough",
                            "confirmed",
                            "peak_asof",
                            "turned",
                            "R",
                            "G",
                            "T",
                            "mature",
                            "U_skip",
                        )
                    },
                    origins=" ".join(sorted(alerts)),
                    sold=len(selected),
                    half=sum(bool(t["partial"]) for t in selected),
                    closed=sum(bool(t["cover"]) for t in selected),
                    change=" ".join(str(t["change"]) for t in selected),
                )
            )


def run(older, d, folder, out):
    audit = dict(
        protocol=r.sha(HERE / "protocol.md"),
        anchors=0,
        old_cycles=0,
        days_checked=0,
        prefix=0,
    )
    out.mkdir(parents=True, exist_ok=True)
    h, subs, events, recent = prepare(older, d, folder, audit)
    tables = defaultdict(list)
    for (_, scene), z in events.items():
        if z["mature"]:
            fixed(subs[h.idx[base.CUT]], z, scene, 10000, 0, "reset", tables)
    accounts(h, subs, tables, events, audit)
    analyse(tables)
    diagnostic(h, tables)
    # Separate, already-observed cases. Never merge with the pre-July estimand.
    fresh = defaultdict(list)
    for z in recent:
        if z["mature"]:
            fixed(h, z, z["scene"], 10000, 0, "reset", fresh)
    tables["recent_fixed"] = fresh["fixed"]
    audit["diagnostic"] = r.sha(HERE / "diagnostic.md")
    for name, items in tables.items():
        emit(out, name, items)
        audit[name] = len(items)
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print({k: v for k, v in audit.items() if k not in ("input", "coverage", "files")})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run(*map(Path, sys.argv[1:]))

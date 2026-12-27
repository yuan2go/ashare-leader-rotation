"""R73. Per-share opportunity pricing; whole lots only in the executed ledger."""

import csv
import json
import math
import sys
from pathlib import Path
from statistics import mean
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R72"))
import study72 as last  # noqa: E402

prior, old, prev, r, e = last.prior, last.old, last.prev, last.r, last.e
emit, CUT, JUL, LOT = last.emit, last.CUT, last.JUL, last.LOT
CAP = prev.CAP
SIZES = (2500, 5000, 10000, 50000)
CAPS = (CAP // 2, CAP, 2 * CAP, 10 * CAP)
ARMS = "HTPVBREC"
DYNAMIC = "BREC"
LEVEL = 100 * LOT / 5000
STOP = 5.0


def read(name):
    with (last.HERE / "report" / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def hit(edge):
    return edge != "" and edge <= -LEVEL + 1e-10


def emergency(gap, close, peak):
    return gap >= STOP - 1e-10 and close > peak


class History(old.History):
    def __init__(self, rows):
        super().__init__(rows)
        self.unit_cache = {}

    def per_share(self, o, s, i, slip):
        sale = self.rows[s]
        bonus = math.prod(1 + bar["bonus"] for bar in self.rows[s + 1 : i + 1])
        tax = 0.001 if sale["date"] < "2023-08-28" else 0.0005
        u = e.open_price(sale, True, slip) * (1 - 0.00025 - tax) / bonus

        def change(cents):
            cost = e.rounded(cents * (1 + slip / 10000)) * (1 + 0.00025)
            return 100 * (u / cost - 1)

        status, scenarios = self.paths(o, s, i)
        pairs = [(change(a), change(b), same) for a, b, same, _ in scenarios]
        return pairs, status, scenarios, -change(e.rounded(self.rows[i]["close"] * 100))

    def unit(self, o, s, i, slip):
        key = o, s, i, slip
        if key in self.unit_cache:
            return self.unit_cache[key]
        x = self.rows[i]
        pairs, status, scenarios, short = self.per_share(o, s, i, slip)
        result = old.distribution(pairs)
        latest = max((self.dates[j + 20] for _, _, _, j in scenarios), default="")
        assert not latest or latest < self.dates[i] and latest <= CUT
        peak = self.rows[self.sig[o]["peak"]]["px"]
        result = dict(
            unit_edge=result["edge"],
            unit_now=result["immediate"],
            unit_wait=result["wait"],
            gap_pct=short,
            above_pct=100 * (x["px"] / peak - 1),
            last_maturity=latest,
            ratio=int(hit(result["edge"])),
            stop=int(emergency(short, x["px"], peak)),
            N=result["N"],
            n=result["n"],
            state="A" if status else "B",
        )
        self.unit_cache[key] = result
        return result

    def estimate(self, o, s, i, due, wallet, slip):
        lot = self.value(o, s, i, due, wallet, slip)
        frac = 100 * lot["edge"] / due if lot["edge"] != "" else ""
        return dict(
            asof=self.dates[i],
            D=i - s + 1,
            due=due,
            budget=wallet / 100,
            edge=lot["edge"],
            lot_pct=frac,
            lot_rule=int(hit(frac)),
            fixed=lot["chase"],
            **self.unit(o, s, i, slip),
        )


class Policy:
    """Each order remains subject to R71's fill and order priority checks."""

    def __init__(self, h, arm, lag):
        self.h, self.arm, self.lag = h, arm, lag
        self.rows, self.sig, self.idx, self.dates = h.rows, h.sig, h.idx, h.dates
        self.parents = {}
        self.chased = []
        self.trace = []

    def value(self, o, s, i, due, wallet, slip):
        if o not in self.parents:
            self.parents[o] = next(
                (
                    p
                    for p, t in reversed(self.chased)
                    if last.still_waiting(self.h, t, o, self.lag)
                ),
                None,
            )
        parent = self.parents[o]
        quote = self.h.estimate(o, s, i, due, wallet, slip)
        if parent is None:
            chase = quote["ratio"] if self.arm in "RC" else quote["fixed"]
        else:
            chase = quote["stop"] if self.arm in "EC" else 0
        if chase:
            self.chased.append((o, s))
        self.trace.append(
            dict(
                origin=self.dates[o],
                sale=self.dates[s],
                parent=self.dates[parent] if parent is not None else "",
                **quote,
                chase=chase,
            )
        )
        return {"chase": chase}


def replay(h, a, b, k, scene="base", *, seed=None, omit=None, capital=CAP):
    policy = Policy(h, k, e.SCENARIOS[scene][1]) if k in DYNAMIC else None
    # Only the R67 research layer's initial capital varies inside this
    # synchronous call. The account and all mutable state start afresh.
    with patch.object(prev, "CAP", capital):
        rec, legs, path, _, end = prior.replay(
            policy or h, a, b, "V" if policy else k, scene, seed=seed, omit=omit
        )
    assert prev.CAP == CAP
    earlier = []
    for z in legs:
        p = next(
            (
                t
                for t in reversed(earlier)
                if t["cover"] <= z["origin"]
                and (not t["release"] or z["origin"] < t["release"])
            ),
            None,
        )
        z["parent"] = p["origin"] if p else ""
        z["protection"] = int(bool(p) and z["why"] == "risk")
        if policy:
            o = h.idx[z["origin"]]
            if o in policy.parents:
                assert policy.parents[o] == (h.idx[p["origin"]] if p else None)
            if z["protection"]:
                assert k in "EC"
        if z["why"] == "risk":
            earlier.append(z)
    rec.update(
        resales=sum(bool(z["parent"]) for z in legs),
        protection=sum(z["protection"] for z in legs),
    )
    return rec, legs, path, policy.trace if policy else [], end


def wait_trace(h, o, s, b, n, wallet, scene):
    """Evaluate all unrecovered closes without inspecting the next opening auction."""
    slip, lag = e.SCENARIOS[scene]
    held, due = n
    trace = []
    for i in range(s, b + 1):
        x = h.rows[i]
        if i > s:
            held = prior.increase(held, x["bonus"])
            due = prior.increase(due, x["bonus"])
        if x["px"] <= 0.97 * h.rows[s]["op"] or i - s >= 19:
            return trace, i
        trace.append(h.estimate(o, s, i, due - held, wallet, slip))
    return trace, None


def fill_at(h, signal, b, scene):
    if signal is None:
        return None
    return next(
        (
            j
            for j in range(signal + 1 + e.SCENARIOS[scene][1], b + 1)
            if e.fillable(h.rows[j], False)
        ),
        None,
    )


def local_outcome(h, s, qty, sold, wallet, proceeds, c, term, scene):
    """No further trading. Initial holding and cash outside the sale wallet cancel."""
    slip, _ = e.SCENARIOS[scene]
    held, nav = last.passive(h, qty + sold, wallet - proceeds, s, term)
    n, cash = qty, wallet
    for i in range(s + 1, c + 1):
        x = h.rows[i]
        cash += e.rounded(n * x["div"] * 100)
        n = prior.increase(n, x["bonus"])
    bar = h.rows[c]
    assert e.fillable(bar, False)
    buy = e.can_buy(e.open_price(bar, False, slip), wallet, bar["date"])
    cash += prior.fill(bar, buy, False, slip)[0]
    n, cash = last.passive(h, n + buy, cash, c, term)
    return n - held, (cash - nav) / 100


def first(h, trace, field, default):
    return next((h.idx[x["asof"]] for x in trace if x[field]), default)


def short_tail(values):
    return mean(
        sorted([max(0, -x) for x in values], reverse=True)[
            : math.ceil(0.1 * len(values))
        ]
    )


def independent(h, events, phase, out):
    b = len(h.rows) - 1
    records = []
    daily = []
    errors = []
    for z in events:
        o, s = h.idx[z["origin"]], h.idx[z["sale"]]
        assert e.fillable(h.rows[s], True)
        for sold in SIZES:
            proceeds = prior.fill(h.rows[s], sold, True, 2)[0]
            trace, target = wait_trace(h, o, s, b, (sold, 2 * sold), proceeds, "base")
            basic = dict(
                wave=z["wave"],
                first=int(not z["previous"]),
                origin=z["origin"],
                sale=z["sale"],
                sold=sold,
            )
            daily.extend({**basic, **x} for x in trace)
            wait = fill_at(h, target, b, "base")
            mature = wait is not None and s + 20 <= b
            rec = dict(**basic, maturity=h.dates[s + 20] if mature else "")
            if mature:
                assert wait <= s + 20

            def outcome(c):
                return local_outcome(
                    h, s, sold, sold, proceeds, proceeds, c, s + 20, "base"
                )

            for field in ("never", "fixed", "lot_rule", "ratio", "stop"):
                i = target if field == "never" else first(h, trace, field, target)
                c = fill_at(h, i, b, "base")
                rec[field + "_signal"] = (
                    h.dates[i] if i is not None and i != target else ""
                )
                rec[field + "_cover"] = h.dates[c] if c is not None else ""
                delta, excess = outcome(c) if mature else ("", "")
                rec[field + "_delta"] = delta
                rec[field + "_excess"] = excess
                rec[field + "_pct"] = (
                    100
                    * delta
                    / sold
                    / math.prod(1 + y["bonus"] for y in h.rows[s + 1 : s + 21])
                    if mature
                    else ""
                )
            if mature and sold == 5000:
                assert rec["never_delta"] == int(z["wait_delta"])
            records.append(rec)
            if mature and len(trace) >= 5 and trace[4]["unit_edge"] != "":
                row = trace[4]
                c = fill_at(h, s + 4, b, "base")
                scale = math.prod(1 + bar["bonus"] for bar in h.rows[s + 5 : s + 21])
                actual = 100 * (rec["never_delta"] - outcome(c)[0]) / scale / row["due"]
                errors.append(
                    dict(
                        **basic,
                        asof=row["asof"],
                        actual=actual,
                        unit=row["unit_edge"],
                        lot=row["lot_pct"],
                        zero=0,
                    )
                )
    emit(out, "sizes_" + phase, records)
    if phase == "extended":
        emit(out, "daily", daily)
    if phase == "pre":
        emit(out, "errors", errors)
    stats = []
    scores = []
    for segment in ("first", "all"):

        def include(x):
            return (segment == "all" or x["first"]) and (
                phase == "pre" or x["origin"] >= JUL
            )

        cases = [x for x in records if include(x) and x["maturity"]]
        for field in ("fixed", "lot_rule", "ratio", "stop", "never"):
            decisions = {}
            for z in cases:
                decisions.setdefault(z["origin"], set()).add(z[field + "_signal"])
            for sold in SIZES:
                sample = [x for x in cases if x["sold"] == sold]
                if not sample:
                    continue
                v = [x[field + "_pct"] for x in sample]
                stats.append(
                    dict(
                        phase=phase,
                        subset=segment,
                        rule=field,
                        sold=sold,
                        n=len(v),
                        disagree=sum(len(z) > 1 for z in decisions.values()),
                        early=sum(bool(x[field + "_signal"]) for x in sample),
                        wins=sum(x[field + "_delta"] >= LOT for x in sample),
                        loss=sum(x < 0 for x in v),
                        avg_pct=mean(v),
                        worst_pct=min(v),
                        tail_pct=short_tail(v),
                    )
                )
        for sold in SIZES:
            sample = [x for x in errors if include(x) and x["sold"] == sold]
            if not sample:
                continue
            row = dict(phase=phase, subset=segment, sold=sold, n=len(sample))
            for f in ["lot", "unit", "zero"]:
                diff = [x[f] - x["actual"] for x in sample]
                row[f + "_rmse"] = math.sqrt(mean(v * v for v in diff))
                row[f + "_bias"] = mean(diff)
            scores.append(row)
    return stats, scores


def paired(h, events, phase, out):
    cases = []
    ref = {x["origin"]: x for x in read("paired_" + phase)}
    for z in events:
        o, k = h.idx[z["origin"]], h.idx[z["decision"]]
        books = {arm: replay(h, k, len(h.rows) - 1, arm, seed=o) for arm in "TBREC"}
        ends = [x[-1] for x in books.values()]
        min_day = max(h.idx[leg["sale"]] + 20 for x in books.values() for leg in x[1])
        term = max(ends + [min_day]) if None not in ends else len(h.rows)
        mature = term < len(h.rows)
        row = dict(
            wave=z["wave"],
            first=int(not z["previous"]),
            origin=z["origin"],
            decision=z["decision"],
            sale=z["sale"],
            end=h.dates[term] if mature else "",
        )
        for arm in "HTBREC":
            book = books.get(arm)
            legs = book[1] if book else []
            row[arm + "_first"] = legs[0]["cover"] if legs else ""
            row[arm + "_resold"] = " ".join(x["origin"] for x in legs[1:])
            row[arm + "_stops"] = sum(x["protection"] for x in legs)
            row[arm + "_delta"] = row[arm + "_excess"] = ""
            if mature:
                qty, nav = last.hold_to(h, book, k, term)
                if arm == "H":
                    base, base_nav = qty, nav
                row[arm + "_delta"] = qty - base
                row[arm + "_excess"] = round(nav - base_nav, 2)
        assert row["B_first"] == row["E_first"] and row["R_first"] == row["C_first"]
        anchor = ref[z["origin"]]
        if anchor["end"]:
            end = h.idx[anchor["end"]]
            held, nav = last.hold_to(h, None, k, end)
            n, v = last.hold_to(h, books["B"], k, end)
            assert (n - held, round(v - nav, 2)) == (
                int(anchor["B_delta"]),
                float(anchor["B_excess"]),
            )
        cases.append(row)
    emit(out, "paired_" + phase, cases)
    waves = []
    for w in h.waves:
        g = [x for x in cases if int(x["wave"]) == w["wave"]]
        waves.append(
            dict(
                **w,
                T=len(g),
                mature=sum(bool(x["end"]) for x in g),
                B_resold=sum(bool(x["B_resold"]) for x in g),
                C_resold=sum(bool(x["C_resold"]) for x in g),
                C_stops=sum(x["C_stops"] for x in g),
            )
        )
    emit(out, "waves_" + phase, waves)
    stats = []
    for group in ("first", "all"):
        g = [
            x
            for x in cases
            if (phase == "pre" or x["decision"] >= JUL)
            and (group == "all" or x["first"])
        ]
        a = [x for x in g if x["end"]]
        if not a:
            continue
        for arm in "TBREC":
            delta = [x[arm + "_delta"] for x in a]
            stats.append(
                dict(
                    phase=phase,
                    group=group,
                    arm=arm,
                    n=len(g),
                    mature=len(a),
                    wins=sum(v >= LOT for v in delta),
                    loss=sum(v < 0 for v in delta),
                    mean=mean(delta),
                    tail=short_tail(delta),
                    worst=min(delta),
                    avg_nav=mean(x[arm + "_excess"] for x in a),
                    resold=sum(bool(x[arm + "_resold"]) for x in a),
                    guards=sum(x[arm + "_stops"] for x in a),
                    better=sum(x[arm + "_delta"] > x["B_delta"] for x in a),
                    worse=sum(x[arm + "_delta"] < x["B_delta"] for x in a),
                )
            )
    return stats


def decisions(h, phase):
    all_rows = read("events_" + phase)
    assert set(h.dates[o] for o in h.sig) == {
        z["origin"] for z in all_rows if z["kind"] == "R"
    }
    entries = [z for z in all_rows if z["kind"] == "T"]
    actual = {
        h.dates[o]: h.dates[k]
        for o, v in h.sig.items()
        if (k := prev.confirm(h.rows, o, v, len(h.rows) - 1)[1]) is not None
    }
    assert actual == {x["origin"]: x["decision"] for x in entries}
    for z in entries:
        i = h.idx[z["decision"]]
        s = next(j for j in range(i + 1, len(h.rows)) if e.fillable(h.rows[j], True))
        z["sale"] = h.dates[s]
    return entries


def guard_case(h, a, b, path, z, scene):
    """Freeze the resale funds and adjust the two covers to the same terminal."""
    o, s = h.idx[z["origin"]], h.idx[z["sale"]]
    qty, _, _, wallet = path[s - a][:4]
    sold = z["sold"]
    proceeds = e.rounded(100 * z["proceeds"])
    assert wallet == proceeds + e.rounded(100 * z["carry"])
    trace, target = wait_trace(h, o, s, b, (qty, qty + sold), wallet, scene)
    trigger = first(h, trace, "stop", target)
    base, guard = [fill_at(h, i, b, scene) for i in (target, trigger)]
    mature = base is not None and s + 20 <= b
    out = dict(
        parent=z["parent"],
        origin=z["origin"],
        sale=z["sale"],
        sold=sold,
        actual=z["cover"],
        signal=h.dates[trigger] if trigger != target else "",
        gap_pct=next((x["gap_pct"] for x in trace if x["stop"]), ""),
        guard=h.dates[guard] if guard is not None else "",
        wait=h.dates[base] if base is not None else "",
        terminal="",
        guard_delta="",
        wait_delta="",
        guard_pct="",
        wait_pct="",
        gain="",
        nav_gain="",
    )
    if mature:
        term = max(s + 20, base)

        def result(c):
            return local_outcome(h, s, qty, sold, wallet, proceeds, c, term, scene)

        now, v = result(guard)
        later, w = result(base)
        adjusted = sold * math.prod(1 + q["bonus"] for q in h.rows[s + 1 : term + 1])
        out.update(
            terminal=h.dates[term],
            guard_delta=now,
            wait_delta=later,
            guard_pct=100 * now / adjusted,
            wait_pct=100 * later / adjusted,
            gain=now - later,
            nav_gain=round(v - w, 2),
        )
    return out


def relative(rec, hold):
    delta = rec["shares"] - hold["shares"]
    excess = round(rec["nav"] - hold["nav"], 2)
    return dict(
        **rec,
        delta=delta,
        excess=excess,
        double=int(not rec["open_gap"] and delta > 0 and excess > 0),
    )


def accounts(h, subs, out, audit):
    key = prior.KEY
    anchor = {tuple(x[u] for u in key) + (x["arm"],): x for x in read("accounts")}
    trades = {}
    for x in read("cycles"):
        trades.setdefault(tuple(x[u] for u in key) + (x["arm"],), []).append(x)
    reports = {
        name: []
        for name in [
            "accounts",
            "cycles",
            "reentries",
            "omit",
            "capital",
            "recent",
            "comparisons",
        ]
    }
    for id_ in anchor:
        win, start, end, scene, who = id_
        if who != "H":
            continue
        a, b = h.idx[start], h.idx[end]
        info = dict(zip(key, id_[:-1], strict=True))
        books = {}
        for k in ARMS:
            meta = dict(**info, arm=k)
            rec, legs, path, trace, _ = replay(h, a, b, k, scene)
            if k == "H":
                hold = rec
            z = {**meta, **relative(rec, hold)}
            reports["accounts"].append(z)
            reports["cycles"].extend({**meta, **leg} for leg in legs)
            books[k] = z, legs
            if k in "HTPVB":
                oldkey = id_[:-1] + (k,)
                oldrow = anchor[oldkey]
                assert all(
                    str(z[f]) == v for f, v in oldrow.items() if f != "denied"
                ), (z, oldrow)
                audit["anchors"] += 1
                for leg, past in zip(legs, trades.get(oldkey, []), strict=True):
                    assert all(
                        str({**meta, **leg}[f]) == v
                        for f, v in past.items()
                        if f not in ("denied", "edge")
                    )
                    audit["anchor_legs"] += 1
            if win == "extended":
                for i, sub in subs.items():
                    if a <= i < b:
                        partial = replay(sub, a, i, k, scene)
                        assert partial[2] == path[: i - a + 1]
                        assert partial[3] == [
                            x for x in trace if x["asof"] <= h.dates[i]
                        ]
                        audit["prefix"] += 1
                if scene == "base":
                    reports["recent"].extend(
                        {**meta, **x} for x in trace if x["sale"] >= JUL
                    )
            if k in "BC":
                for leg in legs:
                    if leg["parent"]:
                        record = guard_case(h, a, b, path, leg, scene)
                        assert (
                            record["actual"] == record["guard" if k == "C" else "wait"]
                        )
                        reports["reentries"].append({**meta, **record})
            if (
                (win == "main" or win == "extended" and start == JUL)
                and scene == "base"
                and k == "C"
            ):
                for x in legs:
                    removed = x["origin"]
                    alt = replay(h, a, b, k, scene, omit=h.idx[removed])[0]
                    reports["omit"].append(
                        dict(**meta, removed=removed, **relative(alt, hold))
                    )
        for k, ref in [("C", "B"), ("R", "B"), ("E", "B"), ("C", "R"), ("C", "T")]:
            rec, legs = books[k]
            ctrl, other = books[ref]
            current = {x["origin"]: x for x in legs}
            baseline = {x["origin"]: x for x in other}
            shared = current.keys() & baseline.keys()
            reports["comparisons"].append(
                dict(
                    **info,
                    arm=k,
                    ref=ref,
                    common=len(shared),
                    different_cover=sum(
                        current[j]["cover"] != baseline[j]["cover"] for j in shared
                    ),
                    extra=" ".join(j for j in current if j not in baseline),
                    lost=" ".join(j for j in baseline if j not in current),
                    delta=rec["shares"] - ctrl["shares"],
                    nav_diff=round(rec["nav"] - ctrl["nav"], 2),
                    open_gap=rec["open_gap"],
                    ref_gap=ctrl["open_gap"],
                )
            )
        if (win == "main" or win == "extended" and start == JUL) and scene == "base":
            for capital in CAPS:
                h0 = replay(h, a, b, "H", capital=capital)[0]
                for k in "BC":
                    rec, legs, *_ = replay(h, a, b, k, capital=capital)
                    z = relative(rec, h0)
                    if capital == CAP:
                        assert all(books[k][0][f] == v for f, v in z.items())
                    reports["capital"].append(
                        dict(
                            **info,
                            arm=k,
                            capital=capital,
                            hold=h0["shares"],
                            **z,
                            gain_pct=100 * z["delta"] / h0["shares"],
                            sales=" ".join(z["sale"] for z in legs),
                            covers=" ".join(z["cover"] for z in legs),
                        )
                    )
    for name, v in reports.items():
        emit(out, name, v)
        audit[name] = len(v)
    return reports


def diagnostics(h, out, tables):
    local = []
    detail = []
    for win, a, b in [("main", 0, h.idx[CUT]), ("extended", h.idx[JUL], h.idx[r.END])]:
        for scene, (slip, lag) in e.SCENARIOS.items():
            _, legs, path, *_ = replay(h, a, b, "C", scene)
            for z in legs:
                if z["parent"]:
                    continue
                o, s = h.idx[z["origin"]], h.idx[z["sale"]]
                qty, _, _, wallet = path[s - a][:4]
                sold = z["sold"]
                proceeds = e.rounded(z["proceeds"] * 100)
                trace, target = wait_trace(h, o, s, b, (qty, qty + sold), wallet, scene)
                wait = fill_at(h, target, b, scene)
                if wait is None or s + 20 > b:
                    continue
                term = max(s + 20, wait)

                def outcome(c):
                    return local_outcome(
                        h, s, qty, sold, wallet, proceeds, c, term, scene
                    )

                record = dict(
                    window=win,
                    scene=scene,
                    origin=z["origin"],
                    sale=z["sale"],
                    sold=sold,
                    quotes=len(trace),
                    priced=sum(x["unit_edge"] != "" for x in trace),
                    min_edge=min(
                        (x["unit_edge"] for x in trace if x["unit_edge"] != ""),
                        default="",
                    ),
                )
                for label in ("fixed", "ratio", "wait"):
                    when = target if label == "wait" else first(h, trace, label, target)
                    c = fill_at(h, when, b, scene)
                    record[label + "_cover"] = h.dates[c]
                    record[label + "_delta"], record[label + "_nav"] = outcome(c)
                assert record["ratio_cover"] == z["cover"]
                local.append(record)
                if win != "extended" or scene != "base":
                    continue
                for q in trace:
                    i = h.idx[q["asof"]]
                    pairs = h.per_share(o, s, i, slip)[0]
                    v = old.distribution(pairs)
                    assert v["edge"] == q["unit_edge"] and v["edge"] != ""
                    drop = [
                        old.distribution(pairs[:j] + pairs[j + 1 :])["edge"]
                        for j in range(len(pairs))
                    ]
                    valid = [x for x in drop if x != ""]
                    c = fill_at(h, i, b, scene)
                    now, nav = outcome(c)
                    detail.append(
                        dict(
                            sale=z["sale"],
                            **q,
                            upside=v["upside"],
                            downside=v["downside"],
                            tail=v["tail"],
                            p_up=v["p_up"],
                            low=min(valid),
                            high=max(valid),
                            flips=sum(hit(x) != q["ratio"] for x in valid),
                            unpriced=len(drop) - len(valid),
                            chase_day=h.dates[c],
                            actual_now=now,
                            wait_day=h.dates[wait],
                            actual_wait=record["wait_delta"],
                            real_edge=record["wait_delta"] - now,
                        )
                    )
    emit(out, "first_sales", local)
    emit(out, "recent_detail", detail)
    with (out / "sizes_pre.csv").open() as f:
        stress = [
            z for z in csv.DictReader(f) if z["sold"] == "5000" and z["stop_signal"]
        ]
    emit(out, "stress", stress)
    view = dict(
        detail=detail,
        capital=tables["capital"],
        guards=[
            z for z in tables["reentries"] if z["window"] == "main" and z["arm"] == "B"
        ],
        summary=[z for z in tables["accounts"] if z["window"] == "main"],
    )
    (out / "view.js").write_text(
        "const data = " + json.dumps(view, separators=(",", ":")) + ";\n"
    )


def run(older, d, out):
    rows, meta = prev.load(older, d)
    ref = last.HERE / "report/audit.json"
    assert meta == json.loads(ref.read_bytes())["input"]
    audit = dict(
        protocol=r.sha(HERE / "protocol.md"),
        R72=r.sha(ref),
        input=meta,
        anchors=0,
        anchor_legs=0,
        prefix=0,
        coverage=[],
    )
    out.mkdir(exist_ok=True, parents=True)
    h = History(rows)
    assert h.dates[-1] == r.END
    subs = {}
    size = []
    scores = []
    groups = []
    for day, phase in [
        (r.POL["cut"], "cut"),
        (CUT, "pre"),
        (r.FREEZE, "freeze"),
        (r.END, "extended"),
    ]:
        b = h.idx[day]
        sub = subs[b] = History(rows[: b + 1]) if day != r.END else h
        assert sub.sig == {i: v for i, v in h.sig.items() if i <= b}
        if phase == "cut":
            continue
        events = decisions(sub, phase)
        stats, err = independent(sub, events, phase, out)
        size += stats
        scores += err
        groups += paired(sub, events, phase, out)
        audit["coverage"].append(
            dict(
                end=day,
                days=b + 1,
                waves=len(sub.waves),
                no_R=sum(not w["R"] for w in sub.waves),
                R=len(sub.sig),
                G=sum(v["G"] for v in sub.sig.values()),
                T=len(events),
            )
        )
    emit(out, "size_stats", size)
    emit(out, "scores", scores)
    emit(out, "groups", groups)
    tables = accounts(h, subs, out, audit)
    diagnostics(h, out, tables)
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print({k: v for k, v in audit.items() if k != "input"})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run(*map(Path, sys.argv[1:]))

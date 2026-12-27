"""R72. Keep the R71 ledger and execution; restrict only its early buy signal."""

import csv
import json
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R71"))
import study71 as prior  # noqa: E402

old, prev, r, e = prior.old, prior.prev, prior.r, prior.e
emit, LOT, CUT, JUL = prior.emit, prior.LOT, prior.CUT, prior.JUL
PAIRS = [("B", "V", "L", "T"), ("X", "U", "K", "P")]
BASE = {"B": "V", "X": "U"}


def load_report(name):
    with (prior.HERE / "report" / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def still_waiting(h, s, o, lag):
    """Only replay through the new warning's opening auction, never its future."""
    if o <= s:
        return False
    c = prior.Clock(s, h.rows[s]["op"])
    for j in range(s, o):
        c.closing(j, h.rows[j])
        c.opening(j + 1, h.rows[j + 1], lag)
        if c.release is not None:
            return False
    return True


class Limit:
    """R71 consults value only when the usual pullback/expiry rule has not fired."""

    def __init__(self, h, lag, allow=None):
        self.source = h
        self.rows, self.dates, self.idx, self.sig = h.rows, h.dates, h.idx, h.sig
        self.lag, self.allow = lag, allow
        self.chased = []
        self.parent = {}
        self.denied = {}

    def value(self, o, s, i, due, wallet, slip):
        if o not in self.parent:
            # A later sale is impossible until actual cover; a prior order
            # alone never enables reentry in the R71 ledger.
            self.parent[o] = next(
                (
                    p
                    for p, t in reversed(self.chased)
                    if still_waiting(self.source, t, o, self.lag)
                ),
                None,
            )
        quote = self.source.value(o, s, i, due, wallet, slip)
        if quote["chase"]:
            if self.parent[o] is not None and self.allow != o:
                self.denied.setdefault(o, (i, quote["edge"]))
                return {**quote, "chase": 0}
            self.chased.append((o, s))
        return quote


def replay(h, a, b, arm, scene="base", *, seed=None, omit=None, allow=None):
    controlled = arm in BASE
    gate = Limit(h, e.SCENARIOS[scene][1], allow) if controlled else None
    acc, legs, path, blocked, end = prior.replay(
        gate or h, a, b, BASE.get(arm, arm), scene, seed=seed, omit=omit
    )
    # Independently reconstruct each link using R71's actual, concurrent
    # clocks after replay. This also covers a resale reaching its target on D1.
    risks = []
    for z in legs:
        o = h.idx[z["origin"]]
        parent = next(
            (
                v
                for v in reversed(risks)
                if v["cover"] <= z["origin"]
                and (not v["release"] or z["origin"] < v["release"])
            ),
            None,
        )
        z.update(parent=parent["origin"] if parent else "", denied="", edge="")
        if controlled:
            if o in gate.parent:
                assert gate.parent[o] == (h.idx[z["parent"]] if parent else None)
            if o in gate.denied:
                day, z["edge"] = gate.denied[o]
                z["denied"] = h.dates[day]
            if parent and o != allow:
                assert z["why"] != "risk" and z["cover"] == z["release"]
        if z["why"] == "risk":
            risks.append(z)
    return acc, legs, path, blocked, end


def strict(rows, k, peak):
    if k + 20 >= len(rows):
        return ""
    future = [x["px"] for x in rows[k + 1 : k + 21]]
    return int(max(future) <= peak and 1 - min(future) / peak >= 0.05)


def rel_amount(h):
    amounts = [x["amount"] for x in h.rows]
    return [
        x / mean(amounts[i - 20 : i]) if i >= 20 else 1.0 for i, x in enumerate(amounts)
    ]


def contrast(h, rel, o, parent):
    v = h.sig[o]
    d = dict(breakout_pct="", between_rel="", eff_change_pct="", fade="")
    if parent is not None and h.ids[o][0] == h.ids[parent][0]:
        last = h.sig[parent]
        p1, p2 = last["peak"], v["peak"]
        high1, high2 = (h.rows[j]["px"] for j in (p1, p2))
        assert p1 < p2 and high2 > high1
        d.update(
            breakout_pct=100 * (high2 / high1 - 1),
            between_rel=sum(rel[p1 + 1 : p2 + 1]),
            eff_change_pct=100 * (v["ratio"] / last["ratio"] - 1),
            fade=int(v["ratio"] < last["ratio"]),
        )
    return d


def describe(h, phase, out):
    rel = rel_amount(h)
    seen = {}
    panel = []
    b = len(h.rows) - 1
    for x in prior.report("events_" + phase):
        kind = x["kind"]
        o, k = [h.idx[x[key]] for key in ("origin", "decision")]
        v = h.sig[o]
        wave = h.ids[o][0]
        parent = seen.get((kind, wave))
        seen[kind, wave] = o
        assert int(x["first"]) == int(parent is None)
        reason, j = prev.confirm(h.rows, o, v, b)
        assert (kind == "R" and k == o) or (kind == "T" and k == j)
        state, day = prev.label(h.rows, o, v["peak"], b)
        high = h.rows[v["peak"]]["px"]
        y = dict(
            kind=kind,
            wave=wave,
            origin=x["origin"],
            decision=x["decision"],
            G=int(v["G"]),
            confirmation=reason,
            previous=h.dates[parent] if parent is not None else "",
            peak=h.dates[v["peak"]],
            rel_amount=rel[o],
            eff_vs_previous_wave=v["ratio"],
            **contrast(h, rel, o, parent),
            shape=state,
            shape_date=h.dates[day] if day is not None else "",
            known=int(day is not None and day <= k),
            strict=strict(h.rows, k, high),
            strict_end=h.dates[k + 20] if k + 20 <= b else "",
            maturity=x["maturity"],
            wait_delta=int(x["T_delta"]) if x["maturity"] else "",
        )
        panel.append(y)
    assert {y["origin"] for y in panel if y["kind"] == "R"} == {
        h.dates[i] for i in h.sig
    }
    assert {y["origin"] for y in panel if y["kind"] == "T"} == {
        h.dates[i]
        for i, v in h.sig.items()
        if prev.confirm(h.rows, i, v, b)[1] is not None
    }
    emit(out, "events_" + phase, panel)
    results = []
    for kind in "RT":
        g = [
            x
            for x in panel
            if x["kind"] == kind and (phase == "pre" or x["decision"] >= JUL)
        ]
        for name, subset in [
            ("all", g),
            ("first", [x for x in g if not x["previous"]]),
            ("repeat", [x for x in g if x["previous"]]),
            ("fade", [x for x in g if x["fade"] == 1]),
            ("other", [x for x in g if x["fade"] == 0]),
        ]:
            eligible = [
                x for x in subset if x["strict"] != "" and x["wait_delta"] != ""
            ]
            clean = [x for x in eligible if not x["known"]]
            results.append(
                dict(
                    phase=phase,
                    kind=kind,
                    group=name,
                    n=len(subset),
                    mature=len(eligible),
                    top=sum(x["shape"] == "top" for x in subset),
                    strict=sum(x["strict"] for x in eligible),
                    known=sum(x["known"] for x in eligible),
                    clean=len(clean),
                    clean_strict=sum(x["strict"] for x in clean),
                    clean_gain=sum(x["wait_delta"] >= LOT for x in clean),
                    clean_loss=sum(x["wait_delta"] < 0 for x in clean),
                )
            )
    return panel, results


def hold_to(h, book, start, term):
    n, cash, j = 10000, 0, start
    if book:
        n, cash = book[2][-1][:2]
        j = book[-1]
    assert j <= term
    for x in h.rows[j + 1 : term + 1]:
        cash += e.rounded(n * x["div"] * 100)
        n = prior.increase(n, x["bonus"])
    return n, (cash + n * e.rounded(h.rows[term]["close"] * 100)) / 100


def cohort(h, phase, panel, out):
    anchors = {x["origin"]: x for x in load_report("paired_" + phase)}
    cases = []
    for x in panel:
        if x["kind"] != "T":
            continue
        o, k = h.idx[x["origin"]], h.idx[x["decision"]]
        books = {a: replay(h, k, len(h.rows) - 1, a, seed=o) for a in "TVLB"}
        ref = anchors[x["origin"]]
        assert books["B"][1][0] == books["V"][1][0] == books["L"][1][0]
        assert len(books["V"][1]) - 1 == int(ref["resales"])
        if ref["end"]:
            for a in "TVL":
                n, nav = hold_to(h, books[a], k, h.idx[ref["end"]])
                assert (n, nav) == (int(ref[a + "_shares"]), float(ref[a + "_nav"]))
        ends = [v[-1] for v in books.values()]
        maturities = [h.idx[z["sale"]] + 20 for v in books.values() for z in v[1]]
        term = max(ends + maturities) if None not in ends else len(h.rows)
        mature = term < len(h.rows)
        trades = books["B"][1]
        case = dict(
            wave=x["wave"],
            first=int(not x["previous"]),
            origin=x["origin"],
            decision=x["decision"],
            initial_cover=trades[0]["cover"],
            why=trades[0]["why"],
            parent_release=trades[0]["release"],
            blocked_by_L=ref["blocked"],
            resold=" ".join(z["origin"] for z in trades[1:]),
            denied=" ".join(z["denied"] for z in trades if z["denied"]),
            end=h.dates[term] if mature else "",
        )
        for a in "HTVLB":
            case[a + "_delta"] = case[a + "_excess"] = ""
            if mature:
                n, nav = hold_to(h, books.get(a), k, term)
                if a == "H":
                    base, base_nav = n, nav
                case[a + "_delta"] = n - base
                case[a + "_excess"] = round(nav - base_nav, 2)
        cases.append(case)
    emit(out, "paired_" + phase, cases)
    waves = []
    for w in h.waves:
        sub = [x for x in cases if x["wave"] == w["wave"]]
        waves.append(
            dict(
                **w,
                T=len(sub),
                mature=sum(bool(x["end"]) for x in sub),
                chase=sum(x["why"] == "risk" for x in sub),
                resold=sum(bool(x["resold"]) for x in sub),
                denied=sum(bool(x["denied"]) for x in sub),
            )
        )
    emit(out, "waves_" + phase, waves)
    results = []
    for name in ("first", "all", "resold"):
        g = [
            x
            for x in cases
            if (phase == "pre" or x["decision"] >= JUL) and (name == "all" or x[name])
        ]
        m = [x for x in g if x["end"]]
        if not m:
            continue
        for a in "TVLB":
            delta = [x[a + "_delta"] for x in m]
            results.append(
                dict(
                    phase=phase,
                    group=name,
                    arm=a,
                    total=len(g),
                    mature=len(m),
                    waves=len({x["wave"] for x in m}),
                    resold=sum(bool(x["resold"]) for x in m),
                    denied=sum(bool(x["denied"]) for x in m),
                    win=sum(z >= LOT for z in delta),
                    loss=sum(z < 0 for z in delta),
                    avg_delta=mean(delta),
                    avg_excess=mean(x[a + "_excess"] for x in m),
                    B_better=sum(x["B_delta"] > x[a + "_delta"] for x in m),
                    B_worse=sum(x["B_delta"] < x[a + "_delta"] for x in m),
                )
            )
    return results


def accounts(h, subs, path, out, audit):
    old_accounts = {
        tuple(z[f] for f in prior.KEY) + (z["arm"],): z for z in load_report("accounts")
    }
    old_cycles = {}
    for z in load_report("cycles"):
        old_cycles.setdefault(tuple(z[f] for f in prior.KEY) + (z["arm"],), []).append(
            z
        )
    known = {z["origin"] for z in load_report("second_sale") if z["scene"] == "base"}
    rel = rel_amount(h)
    reports = {
        f: [] for f in ["accounts", "cycles", "pairs", "resales", "omit", "restore"]
    }
    for key in old_accounts:
        win, start, end, scene, arm = key
        if arm != "H":
            continue
        a, b = h.idx[start], h.idx[end]
        wid = key[:-1]
        info = dict(zip(prior.KEY, wid, strict=True))
        books = {}
        for k in prior.ARMS + "BX":
            acc, legs, rows, blocked, _ = replay(h, a, b, k, scene)
            if k == "H":
                hold = acc

            def totals(x):
                delta = x["shares"] - hold["shares"]
                excess = round(x["nav"] - hold["nav"], 2)
                return dict(
                    **x,
                    delta=delta,
                    excess=excess,
                    double=int(not x["open_gap"] and delta > 0 and excess > 0),
                )

            meta = dict(**info, arm=k)
            rec = dict(
                **meta,
                **totals(acc),
                resales=sum(bool(z["parent"]) for z in legs),
                denied=sum(bool(z["denied"]) for z in legs),
            )
            books[k] = (rec, legs)
            reports["accounts"].append(rec)
            reports["cycles"].extend({**meta, **z} for z in legs)
            if k not in BASE:
                assert all(
                    str(rec[f]) == v for f, v in old_accounts[wid + (k,)].items()
                )
                audit["anchors"] += 1
                for z, p in zip(legs, old_cycles.get(wid + (k,), []), strict=True):
                    assert all(str({**meta, **z}[f]) == v for f, v in p.items())
                    audit["anchor_cycles"] += 1
            if win == "extended":
                for j, sub in subs.items():
                    if a <= j < b:
                        partial = replay(sub, a, j, k, scene)
                        assert partial[2] == rows[: j - a + 1]
                        assert partial[3] == [z for z in blocked if z[1] <= h.dates[j]]
                        for s, t in zip(
                            partial[1],
                            [x for x in legs if x["sale"] <= h.dates[j]],
                            strict=True,
                        ):
                            assert s["parent"] == t["parent"]
                            assert s["denied"] == (
                                t["denied"] if t["denied"] <= h.dates[j] else ""
                            )
                        audit["prefix"] += 1
            if (
                k in BASE
                and scene == "base"
                and (win == "main" or win == "extended" and start == JUL)
            ):
                for z in legs:
                    removed = h.idx[z["origin"]]
                    for label, kw in [
                        ("omit", dict(omit=removed)),
                        ("restore", dict(allow=removed)),
                    ]:
                        if label == "restore" and not z["parent"]:
                            continue
                        new = replay(h, a, b, k, scene, **kw)[0]
                        reports[label].append(
                            dict(
                                **meta,
                                origin=z["origin"],
                                **totals(new),
                                shares_vs_original=new["shares"] - rec["shares"],
                                nav_vs_original=round(new["nav"] - rec["nav"], 2),
                            )
                        )

        def by_origin(k):
            return {z["origin"]: z for z in books[k][1]}

        for k, free, locked, wait in PAIRS:
            meta = dict(**info, arm=k)
            rec, legs = books[k]
            current = by_origin(k)
            v = by_origin(free)
            for other in [free, locked, wait]:
                control = by_origin(other)
                common = control.keys() & current.keys()
                for date in common:
                    assert current[date]["sale"] == control[date]["sale"]
                firsts = [z for z in legs if not z["parent"] and z["origin"] in control]
                match = sum(z["cover"] == control[z["origin"]]["cover"] for z in firsts)
                same = sum(
                    all(
                        z[f] == control[z["origin"]][f]
                        for f in ("cover", "sold", "final", "change", "carry")
                    )
                    for z in firsts
                )
                ctrl = books[other][0]
                gone = [d for d in control if d not in current]
                tied = [
                    d
                    for d in gone
                    if any(
                        z["parent"]
                        and z["sale"] <= d
                        and (not z["cover"] or d < z["cover"])
                        for z in legs
                    )
                ]
                reports["pairs"].append(
                    dict(
                        **meta,
                        control=other,
                        common=len(common),
                        common_first=len(firsts),
                        same_first_cover=match,
                        identical_first=same,
                        added=" ".join(d for d in current if d not in control),
                        missing=" ".join(gone),
                        occupied=" ".join(tied),
                        shares_vs=rec["shares"] - ctrl["shares"],
                        nav_vs=round(rec["nav"] - ctrl["nav"], 2),
                        gap=rec["open_gap"],
                        other_gap=ctrl["open_gap"],
                    )
                )
            for z in legs:
                if not z["parent"]:
                    continue
                p = current[z["parent"]]
                o, op = h.idx[z["origin"]], h.idx[z["parent"]]
                w = path[z["origin"]]
                first = path[z["parent"]]
                peer = v.get(z["origin"], {})
                sell = h.idx[z["sale"]]
                reports["resales"].append(
                    dict(
                        **meta,
                        parent=z["parent"],
                        first_sale=p["sale"],
                        first_cover=p["cover"],
                        first_change=p["change"],
                        first_release=p["release"],
                        first_shape=first["shape"]
                        if first["shape_date"] and first["shape_date"] <= end
                        else "",
                        first_strict=first["strict"]
                        if first["strict_end"] <= end
                        else "",
                        wave=w["wave"],
                        origin=z["origin"],
                        decision=z["decision"],
                        sale=z["sale"],
                        sold=z["sold"],
                        known8=int(z["origin"] in known),
                        same_wave=int(first["wave"] == w["wave"]),
                        **contrast(h, rel, o, op),
                        known=w["known"],
                        shape=w["shape"]
                        if w["shape_date"] and w["shape_date"] <= end
                        else "",
                        strict=w["strict"] if w["strict_end"] <= end else "",
                        denied=z["denied"],
                        edge=z["edge"],
                        cover=z["cover"],
                        why=z["why"],
                        change=z["change"],
                        days=z["days"],
                        mature=int(sell + 20 <= b and bool(z["cover"])),
                        free_cover=peer.get("cover", ""),
                        free_change=peer.get("change", ""),
                        same_funds=int(
                            bool(peer)
                            and all(
                                z[f] == peer[f] for f in ("sold", "carry", "proceeds")
                            )
                        ),
                    )
                )
    for name, records in reports.items():
        emit(out, name, records)
        audit[name] = len(records)
    return reports


def passive(h, qty, cash, start, term):
    for j in range(start + 1, term + 1):
        x = h.rows[j]
        cash += e.rounded(qty * x["div"] * 100)
        qty = prior.increase(qty, x["bonus"])
    return qty, cash + qty * e.rounded(h.rows[term]["close"] * 100)


def local(h, path, a, b, z, scene):
    s = h.idx[z["sale"]]
    slip, lag = e.SCENARIOS[scene]
    if not z["cover"] or s + 20 > b:
        return None
    c = h.idx[z["cover"]]
    if z["denied"]:
        start = h.idx[z["denied"]] + lag + 1
        f = next(j for j in range(start, c + 1) if e.fillable(h.rows[j], False))
    else:
        f = c
    term = max(s + 20, c, f)
    qty, cash, _, wallet = path[s - a][:4]
    held, nav = passive(
        h, qty + z["sold"], cash - e.rounded(z["proceeds"] * 100), s, term
    )
    row = dict(
        origin=z["origin"],
        sale=z["sale"],
        sold=z["sold"],
        denied=z["denied"],
        free_day=h.dates[f],
        wait_day=z["cover"],
        terminal=h.dates[term],
    )
    for name, j in [("free", f), ("wait", c)]:
        n, money, _, balance = path[j - a][:4]
        if j < c:
            assert balance == wallet
            bar = h.rows[j]
            buy = e.can_buy(e.open_price(bar, False, slip), wallet, bar["date"])
            money += prior.fill(bar, buy, False, slip)[0]
            n += buy
        else:
            assert balance == e.rounded(z["remaining"] * 100) and n >= z["final"]
        n, money = passive(h, n, money, j, term)
        row[name + "_delta"] = n - held
        row[name + "_excess"] = (money - nav) / 100
    row["gain"] = row["wait_delta"] - row["free_delta"]
    row["nav_gain"] = round(row["wait_excess"] - row["free_excess"], 2)
    return row


def diagnose(h, tables, out):
    raw = {x["origin"]: x for x in prior.report("events_extended") if x["kind"] == "R"}
    hits = []
    local_rows = []
    confirmation = []
    for item in tables["accounts"]:
        k = item["arm"]
        if k not in BASE:
            continue
        a, b = h.idx[item["start"]], h.idx[item["end"]]
        scene = item["scene"]
        info = {key: item[key] for key in prior.KEY + ("arm",)}
        _, legs, path, _, _ = replay(h, a, b, k, scene)
        by_origin = {z["origin"]: z for z in legs}
        for z in legs:
            if k == "B" and z["parent"]:
                row = local(h, path, a, b, z, scene)
                if row is not None:
                    local_rows.append({**info, **row})
            if z["why"] != "risk" or not z["locked_days"]:
                continue
            for i in range(h.idx[z["cover"]], h.idx.get(z["release"], b + 1)):
                v = h.sig.get(i)
                if v is None:
                    continue
                day = h.dates[i]
                sold = by_origin.get(day, {})
                assert not sold or sold["parent"] == z["origin"]
                blocked_by_filter = bool(k == "X" and v["G"] and old.protect(v))
                reason, decision = prev.confirm(h.rows, i, v, b)
                shadow = raw[day]
                mature = bool(shadow["maturity"] and shadow["maturity"] <= item["end"])
                # After opening auction, before the close's decision.
                busy = any(
                    t["decision"] < day < t["sale"]
                    or t["sale"] <= day < (t["cover"] or "9999")
                    or t["origin"] < day <= t["decision"]
                    for t in legs
                )
                hits.append(
                    dict(
                        **info,
                        parent=z["origin"],
                        cover=z["cover"],
                        release=z["release"],
                        origin=day,
                        G=int(v["G"]),
                        filter=int(blocked_by_filter),
                        busy=int(busy),
                        status=reason,
                        decision=h.dates[decision] if decision is not None else "",
                        sale=sold.get("sale", ""),
                        change=sold.get("change", ""),
                        strict_R=strict(h.rows[: b + 1], i, h.rows[v["peak"]]["px"]),
                        raw_sale=shadow["sale"] if mature else "",
                        raw_cover=shadow["T_cover"] if mature else "",
                        raw_delta=shadow["T_delta"] if mature else "",
                        raw_excess=shadow["T_excess"] if mature else "",
                    )
                )
                if (
                    k == "B"
                    and scene == "base"
                    and item["window"] == "extended"
                    and item["start"] == JUL
                    and v["G"]
                    and v["strong"]
                ):
                    for j in range(i, min(i + 3, b) + 1):
                        low = min(x["px"] for x in h.rows[j - 5 : j])
                        dist = 100 * (h.rows[j]["px"] / low - 1)
                        high = 100 * (h.rows[j]["px"] / h.rows[v["peak"]]["px"] - 1)
                        confirmation.append(
                            dict(
                                origin=day,
                                day=h.dates[j],
                                vs_low_pct=dist,
                                vs_peak_pct=high,
                            )
                        )
                        if dist < 0 or high >= 0:
                            break
    assert sum(bool(x["sale"]) for x in hits) == len(tables["resales"])
    emit(out, "candidates", hits)
    emit(out, "confirmation", confirmation)
    emit(out, "same_wallet", local_rows)
    return local_rows, confirmation


def viewer(tables, local_rows, confirmation, out):
    details = []
    for x in local_rows:
        if x["window"] != "main":
            continue
        (z,) = [
            z
            for z in tables["resales"]
            if z["window"] == "main"
            and z["arm"] == "B"
            and z["scene"] == x["scene"]
            and z["origin"] == x["origin"]
        ]
        details.append({**z, **x})
    summary = [
        z
        for z in tables["accounts"]
        if z["arm"] in ("T", "L", "B", "V", "P", "X")
        and (z["window"] == "main" or z["window"] == "extended" and z["start"] == JUL)
    ]
    display = dict(details=details, check=confirmation, summary=summary)
    (out / "view.js").write_text(
        "const book = " + json.dumps(display, separators=(",", ":")) + ";\n"
    )


def run(older, d, out):
    rows, meta = prev.load(older, d)
    anchor = prior.HERE / "report/audit.json"
    assert meta == json.loads(anchor.read_bytes())["input"]
    audit = dict(
        protocol=r.sha(HERE / "protocol.md"),
        parent_hash=r.sha(anchor),
        input=meta,
        anchors=0,
        anchor_cycles=0,
        prefix=0,
        coverage=[],
    )
    out.mkdir(exist_ok=True, parents=True)
    h = old.History(rows)
    assert h.dates[-1] == r.END
    subs = {}
    quality = []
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
        events, summary = describe(sub, phase, out)
        quality += summary
        groups += cohort(sub, phase, events, out)
        audit["coverage"].append(
            dict(
                end=day,
                days=b + 1,
                waves=len(sub.waves),
                no_R=sum(not z["R"] for z in sub.waves),
                R=len(sub.sig),
                G=sum(z["G"] for z in sub.sig.values()),
                T=sum(x["kind"] == "T" for x in events),
            )
        )
    emit(out, "shape_groups", quality)
    emit(out, "groups", groups)
    index = {x["origin"]: x for x in events if x["kind"] == "T"}
    tables = accounts(h, subs, index, out, audit)
    local_rows, confirmation = diagnose(h, tables, out)
    viewer(tables, local_rows, confirmation, out)
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print({k: v for k, v in audit.items() if k != "input"})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run(*map(Path, sys.argv[1:]))

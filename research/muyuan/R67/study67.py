"""Rebuild R67 from local snapshots. Run at repository root with Python 3.11."""

import csv
import hashlib
import io
import json
import sys
import tarfile
from datetime import date
from math import floor
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R66"))
import study as r  # noqa: E402

e = r.e
CUT = "2026-06-30"
JUL = "2026-07-01"
START = r.POL["start"]
CAP = r.POL["capital"]


def read(p):
    with open(p, encoding="utf8") as f:
        return list(csv.DictReader(f))


def load(old, d):
    later, meta = r.inputs(old)
    assert (
        meta["hashes"]
        == json.loads((r.HERE / "report/audit.json").read_bytes())["hashes"]
    )
    code = r.CODE
    legacy = Path(f"data/verified/legacy_{code}.csv")
    files = [
        legacy,
        Path("data/calendar.csv"),
        Path("data/actions.csv"),
        Path("policy.json"),
    ]
    lines = read(legacy)
    assert [x["date"] for x in lines] == [x["date"] for x in read(files[1])]
    early = {x["date"]: x for x in lines if x["date"] < r.START}

    def table(name):
        p = d / "provider" / (name + ".json")
        t = json.loads(p.read_bytes())
        rows = [dict(zip(t["fields"], a, strict=True)) for a in t["items"]]
        out = {date.fromisoformat(x["trade_date"]).isoformat(): x for x in rows}
        assert len(out) == len(rows) and all(x["ts_code"] == code + ".SZ" for x in rows)
        return out

    quotes, lim, factors = map(table, ["daily", "limit", "factor"])
    assert lim.keys() == early.keys()
    assert quotes.keys() == {k for k, x in early.items() if x["tradable"] == "1"}
    susp = [k for k, x in early.items() if x["tradable"] == "0"]
    assert len(quotes) + len(susp) == len(early) and all(
        float(early[k]["volume"]) == 0 for k in susp
    )
    acts = {
        x["ex_date"]: x
        for x in read(files[2])
        if x["code"] == code and START <= x["ex_date"] < r.START
    }
    divs = {
        date.fromisoformat(x[3]).isoformat(): x
        for x in json.loads((old / "provider/dividend.json").read_bytes())["items"]
        if x[3] and r.compact(START) <= x[3] < r.compact(r.START)
    }
    assert acts.keys() == divs.keys() and acts.keys() <= quotes.keys()
    for k, x in acts.items():
        assert x["announce_date"] < k == x["pay_date"] and (
            not float(x["bonus_per_share"]) or x["share_date"] == k
        )
        assert divs[k][2:] == [
            r.compact(x["announce_date"]),
            r.compact(k),
            r.compact(k),
            float(x["cash_per_share"]),
            float(x["bonus_per_share"]),
        ]
    rows = []
    mult = 1.0
    for k in sorted(quotes):
        x = quotes[k]
        z = early[k]
        o, h, low, c = [x[f] for f in ("open", "high", "low", "close")]
        assert [o, h, low, c] == [float(z[f]) for f in ("open", "high", "low", "close")]
        ref = x["pre_close"]
        up, down = lim[k]["up_limit"], lim[k]["down_limit"]
        assert (
            down <= low <= min(o, c) <= max(o, c) <= h <= up
            and down < ref < up
            and min(x["vol"], x["amount"]) > 0
        )
        div, bonus = divs[k][-2:] if k in acts else (0, 0)
        assert div == float(z["div"]) and 1 + bonus == float(z["split"])
        if rows:
            assert ref == float(z["ref"])
            assert abs((rows[-1]["close"] - div) / (1 + bonus) - ref) <= (
                0.015 if k in acts else 0.005
            )
            assert (
                factors[k]["adj_factor"] != factors[rows[-1]["date"]]["adj_factor"]
            ) == (k in acts)
            if k in acts:
                mult *= rows[-1]["close"] / ref
        rows.append(
            dict(
                date=k,
                px=c * mult,
                op=o * mult,
                open=o,
                close=c,
                upper=up,
                lower=down,
                amount=x["amount"] * 1000,
                div=div,
                bonus=bonus,
                opened=True,
            )
        )
    assert (
        rows[-1]["close"]
        == min(
            json.loads((old / "provider/daily.json").read_bytes())["items"],
            key=lambda a: a[1],
        )[6]
    )
    for x in later:
        rows.append(dict(x, px=x["px"] * mult, op=x["op"] * mult, bonus=0))
    return rows, dict(
        early_rows=len(quotes),
        calendar_through_freeze=len(lines),
        suspensions=susp,
        early_actions=list(acts),
        later=meta,
        hashes={
            **{str(f): r.sha(f) for f in files},
            **{
                n: r.sha(d / "provider" / n)
                for n in ["daily.json", "limit.json", "factor.json"]
            },
        },
    )


def archive(rows, sig):
    folder = HERE.parent / "R33"
    with tarfile.open(
        fileobj=io.BytesIO(
            b"".join(p.read_bytes() for p in sorted(folder.glob("evidence.tar.xz.*")))
        ),
        mode="r:xz",
    ) as f:
        b = f.extractfile("signals.csv").read()
    with (folder / "manifest.tsv").open() as f:
        assert hashlib.sha256(b).hexdigest() == next(
            x["sha256"]
            for x in csv.DictReader(f, delimiter="\t")
            if x["path"] == "signals.csv"
        )
    orig = {
        x["date"]: int(x["G"])
        for x in csv.DictReader(io.StringIO(b.decode()))
        if x["code"] == r.CODE and x["side"] == "1"
    }
    new = {
        rows[i]["date"]: int(s["G"])
        for i, s in sig.items()
        if "2016-12-09" <= rows[i]["date"] <= "2026-12-10"
    }
    return dict(
        original=len(orig),
        original_G=sum(orig.values()),
        rebuilt=len(new),
        rebuilt_G=sum(new.values()),
        differences=[
            (k, orig.get(k), new.get(k))
            for k in sorted(orig.keys() | new.keys())
            if orig.get(k) != new.get(k)
        ],
    )


def features(rows):
    s = r.signals(rows)
    px = [x["px"] for x in rows]
    for i, v in s.items():
        spread = (
            mean(px[i - 19 : i + 1]) / mean(px[i - 59 : i + 1]) - 1 if i >= 59 else None
        )
        age = i - v["peak"]
        v.update(
            spread=spread,
            age=age,
            M=spread is not None and spread > 0,
            D=age >= 3,
            T=True,
        )
    return s


def waves(rows, sig):
    """Date the up legs independently, using the same tie and turn conventions."""
    px = [x["px"] for x in rows]
    hi = lo = state = 0
    result = []
    for i, c in enumerate(px):
        if state == 0:
            if c >= px[hi]:
                hi = i
            if c <= px[lo]:
                lo = i
            if c / px[lo] >= 1.05:
                state = 1
            elif c / px[hi] <= 0.95:
                state = -1
            else:
                continue
            extreme = i
            if state == 1:
                result.append([lo, i, i, None])
        if state * (c - px[extreme]) >= 0:
            extreme = i
        if state == 1:
            result[-1][2] = extreme
        if state * (1 - c / px[extreme]) >= 0.05:
            if state == 1:
                result[-1][3] = i
            else:
                result.append([extreme, i, i, None])
            state = -state
            extreme = i
    ids = {}
    out = []
    for n, (a, b, h, z) in enumerate(result, 1):
        alerts = [i for i in range(b, z or len(rows)) if i in sig]
        for rank, i in enumerate(alerts, 1):
            ids[i] = (n, rank)
        out.append(
            dict(
                wave=n,
                trough=rows[a]["date"],
                confirmed=rows[b]["date"],
                peak_asof=rows[h]["date"],
                turned=rows[z]["date"] if z else "",
                rise_pct=round(100 * (px[h] / px[a] - 1), 4),
                R=len(alerts),
                G=sum(sig[i]["G"] for i in alerts),
                alerts=" ".join(rows[i]["date"] for i in alerts),
            )
        )
    assert ids.keys() == sig.keys()
    return out, ids


def label(rows, i, h, b):
    for j in range(i + 1, min(i + 20, b) + 1):
        v = rows[j]["px"] / rows[h]["px"]
        if v > 1:
            return "relay", j
        if 1 - v >= 0.05:
            return "top", j
    return ("timeout", i + 20) if b >= i + 20 else ("pending", None)


def confirm(rows, i, v, b):
    if not v["G"]:
        return "noG", None
    if not v["strong"]:
        return "direct", i
    for j in range(i, min(i + 3, b) + 1):
        if rows[j]["px"] >= rows[v["peak"]]["px"]:
            return "recovered", None
        if rows[j]["px"] < min(x["px"] for x in rows[j - 5 : j]):
            return "weak", j
    return ("timeout" if b >= i + 3 else "pending"), None


def simulate(rows, sig, a, b, arm, scene="base", omit=None, isolated=False):
    """An isolated event starts with 10,000 shares at signal close, no cash."""
    slip, lag = e.SCENARIOS[scene]
    qty = wallet = fees = blocked = divs = skips = 0
    pending = watch = gap = None
    legs = []
    path = []
    dd = 0
    if isolated:
        initial = qty = 10000
        peak = qty * e.rounded(rows[a]["close"] * 100)
        unspent = cash = 0
    else:
        peak = cash = CAP * 100
    for i in range(a, b + 1):
        x = rows[i]
        day = x["date"]
        if i != a:
            amt = e.rounded(x["div"] * qty * 100)
            divs += amt
            cash += amt
            if x["bonus"]:

                def after_bonus(n):
                    return n + floor(n * x["bonus"] + 1e-9)

                if gap:
                    legs[-1]["due"] = after_bonus(qty + legs[-1]["due"]) - after_bonus(
                        qty
                    )
                qty = after_bonus(qty)
        elif not isolated:
            assert e.fillable(x, False), day
            price = e.open_price(x, False, slip)
            initial = qty = e.can_buy(price, cash, day)
            fees = e.costs(price, qty, False, day)
            unspent = cash = cash - price * qty - fees
        if pending and i >= pending[0]:
            _, sell, origin, why = pending
            if not e.fillable(x, sell):
                blocked += 1
            else:
                pending = None
                price = e.open_price(x, sell, slip)
                n = (
                    qty // (2 * e.LOT) * e.LOT
                    if sell
                    else e.can_buy(price, wallet, day)
                )
                assert n > 0 and n % e.LOT == 0
                cost = e.costs(price, n, sell, day)
                fees += cost
                flow = (n if sell else -n) * price - cost
                wallet += flow
                cash += flow
                qty += -n if sell else n
                if sell:
                    assert gap is None
                    gap = (i, origin)
                    legs.append(
                        dict(
                            origin=rows[origin]["date"],
                            sale=day,
                            sold=n,
                            due=n,
                            sell_fee=cost / 100,
                            cover="",
                            bought="",
                            buy_fee="",
                            change="",
                            why="pending",
                            balance=wallet / 100,
                        )
                    )
                else:
                    assert gap is not None
                    legs[-1].update(
                        cover=day,
                        bought=n,
                        buy_fee=cost / 100,
                        change=n - legs[-1]["due"],
                        why=why,
                        balance=wallet / 100,
                    )
                    gap = None
        if gap and not pending:
            j, o = gap
            if x["px"] <= 0.97 * rows[j]["op"]:
                pending = (i + 1 + lag, False, o, "pull")
            elif i - j + 1 >= 20:
                pending = (i + 1 + lag, False, o, "expiry")
        if arm != "H" and i in sig and i != omit and sig[i]["G"] and sig[i][arm]:
            if gap or pending or watch is not None:
                skips += 1
            elif sig[i]["strong"]:
                watch = i
            else:
                pending = (i + 1 + lag, True, i, "alert")
        if watch is not None:
            if x["px"] >= rows[sig[watch]["peak"]]["px"]:
                watch = None
            elif x["px"] < min(y["px"] for y in rows[i - 5 : i]):
                pending = (i + 1 + lag, True, watch, "weak")
                watch = None
            elif i - watch >= 3:
                watch = None
        assert qty >= 0 and cash >= wallet >= 0 and cash - wallet == unspent + divs
        nav = cash + qty * e.rounded(x["close"] * 100)
        peak = max(peak, nav)
        dd = max(dd, 1 - nav / peak)
        path.append((qty, cash, nav, wallet, pending, watch, gap))
        if isolated and legs and not gap:
            break
    closed = [x["change"] for x in legs if x["cover"]]
    return (
        dict(
            initial=initial,
            shares=qty,
            cash=cash / 100,
            nav=nav / 100,
            dd=round(100 * dd, 5),
            fees=fees / 100,
            dividends=divs / 100,
            closed=len(closed),
            positive=sum(n > 0 for n in closed),
            negative=sum(n < 0 for n in closed),
            worst=min(closed, default=""),
            open_gap=int(bool(gap)),
            queued="" if not pending else ("sell" if pending[1] else "buy"),
            watching=int(watch is not None),
            blocks=blocked,
            occupied=skips,
        ),
        legs,
        path,
    )


def events(rows, sig, ids, b):
    data = []

    def day(i):
        return "" if i is None else rows[i]["date"]

    for i, v in sig.items():
        if i > b:
            break
        wave, rank = ids[i]
        outcome, j = label(rows, i, v["peak"], b)
        state, k = confirm(rows, i, v, b)
        x = dict(
            wave=wave,
            rank=rank,
            alert=day(i),
            high=day(v["peak"]),
            age=v["age"],
            spread_pct="" if v["spread"] is None else round(v["spread"] * 100, 5),
            G=int(v["G"]),
            state=state,
            T=day(k),
            M=int(v["M"]),
            D=int(v["D"]),
            label=outcome,
            matured=day(j),
            known=int(k is not None and j is not None and j <= k),
            sale="",
            cover="",
            why="",
            change="",
            excess="",
        )
        if k is not None:
            t, legs, path = simulate(rows, {i: v}, i, b, "T", isolated=True)
            if legs:
                leg = legs[0]
                x.update({key: leg[key] for key in ["sale", "cover", "why", "change"]})
                if leg["cover"]:
                    h = simulate(rows, {}, i, i + len(path) - 1, "H", isolated=True)[0]
                    x.update(excess=round(t["nav"] - h["nav"], 2))
                    assert x["change"] == t["shares"] - h["shares"]
        data.append(x)
    return data


def groups(period, ev):
    out = []
    for name, fn in [
        ("first_R", lambda x: x["rank"] == 1),
        ("R", lambda x: True),
        ("G", lambda x: x["G"]),
        ("T", lambda x: x["T"]),
        ("unknown_at_T", lambda x: x["T"] and not x["known"]),
    ]:
        pool = [x for x in ev if fn(x)]
        for rule in ("all", "M_pass", "M_block", "D_pass", "D_block"):
            sub = [
                x
                for x in pool
                if rule == "all" or x[rule[0]] == int(rule.endswith("pass"))
            ]
            closed = [x for x in sub if x["cover"]]
            out.append(
                dict(
                    period=period,
                    pool=name,
                    rule=rule,
                    count=len(sub),
                    waves=len({x["wave"] for x in sub}),
                    **{
                        k: sum(x["label"] == k for x in sub)
                        for k in ["relay", "top", "timeout", "pending"]
                    },
                    closed=len(closed),
                    inc=sum(x["change"] > 0 for x in closed),
                    dec=sum(x["change"] < 0 for x in closed),
                    sum_delta=sum(x["change"] for x in closed),
                    sum_excess=round(sum(x["excess"] for x in closed), 2),
                )
            )
    return out


def diagnostics(rows, ev, period):
    idx = {x["date"]: i for i, x in enumerate(rows)}
    paths = []
    seen = set()
    for x in ev:
        if not x["T"]:
            continue
        assert x["cover"]
        i, h, k, s, b = [idx[x[f]] for f in ("alert", "high", "T", "sale", "cover")]
        peak = rows[h]["px"]
        sale = rows[s]["op"]
        stop = next(
            j for j in range(s, b) if rows[j]["px"] <= 0.97 * sale or j - s == 19
        )
        assert all(not e.fillable(rows[j], False) for j in range(stop + 1, b))
        rel = rows[i]["amount"] / mean(y["amount"] for y in rows[i - 20 : i])
        at_open = min([sale] + [y["px"] for y in rows[i:s]]) <= 0.95 * peak
        cross = next((y["date"] for y in rows[s : stop + 1] if y["px"] > peak), "")
        paths.append(
            dict(
                **x,
                first_T=int(x["wave"] not in seen),
                amount_ratio=round(rel, 5),
                thin=int(rel < 1),
                hit_before_or_at_open=int(at_open),
                peak_to_open_pct=round(100 * (1 - sale / peak), 4),
                min_close_vs_sale_pct=round(
                    100 * (min(y["px"] for y in rows[s : stop + 1]) / sale - 1), 4
                ),
                recovery=cross,
                trigger=rows[stop]["date"],
                relative_pct=round(x["excess"] / rows[i]["close"] / 100, 6),
            )
        )
        seen.add(x["wave"])
    stats = []
    for group, a in [
        ("all", paths),
        ("unknown", [x for x in paths if not x["known"]]),
        ("first_T", [x for x in paths if x["first_T"]]),
    ]:
        for field in ["label", "why", "thin", "M", "known", "hit_before_or_at_open"]:
            for val in sorted({x[field] for x in a}):
                z = [x for x in a if x[field] == val]
                stats.append(
                    dict(
                        period=period,
                        group=group,
                        field=field,
                        value=val,
                        n=len(z),
                        relay=sum(x["label"] == "relay" for x in z),
                        top=sum(x["label"] == "top" for x in z),
                        expiry=sum(x["why"] == "expiry" for x in z),
                        inc=sum(x["change"] > 0 for x in z),
                        dec=sum(x["change"] < 0 for x in z),
                        sum_change=sum(x["change"] for x in z),
                        sum_excess=round(sum(x["excess"] for x in z), 2),
                        mean_relative_pct=round(mean(x["relative_pct"] for x in z), 5),
                    )
                )
    return paths, stats


def run(old, d, out):
    rows, audit = load(old, d)
    out.mkdir(exist_ok=True, parents=True)
    days = [x["date"] for x in rows]
    sig = features(rows)
    audit["archive"] = archive(rows, sig)
    assert not audit["archive"]["differences"]
    _, ids = waves(rows, sig)
    prefixes = {}
    for cutoff in [r.POL["cut"], CUT, r.FREEZE]:
        z = days.index(cutoff)
        prefixes[z] = features(rows[: z + 1])
        assert prefixes[z] == {i: v for i, v in sig.items() if i <= z}
    audit["prefix_accounts"] = 0
    audit["queries"] = {}
    for name in ["receipt.json", "receipt3.json", "receipt4.json"]:
        info = json.loads((d / "provider" / name).read_bytes())
        for key, spec in info.get("queries", info).items():
            if key in ("daily", "limit", "factor"):
                audit["queries"][key] = {
                    k: spec[k] for k in ("api", "params", "fields", "received")
                }
    assert set(audit["queries"]) == {"daily", "limit", "factor"}
    audit.update(
        trading_rows=len(days),
        start=days[0],
        end=days[-1],
        prefix=[],
        protocol=r.sha(HERE / "protocol.md"),
    )
    groups_out = []
    stats = []
    accounts = []
    cycles = []
    omit = []
    for label_date, suffix in [(CUT, "pre"), (r.FREEZE, "freeze"), (r.END, "extended")]:
        b = days.index(label_date)
        past = rows[: b + 1]
        ps = features(past)
        assert ps == {i: v for i, v in sig.items() if i <= b}
        ww, ii = waves(past, ps)
        assert ii == {i: v for i, v in ids.items() if i <= b}
        ev = events(past, ps, ii, b)
        r.write(out, "events_" + suffix + ".csv", ev)
        r.write(out, "waves_" + suffix + ".csv", ww)
        if suffix in ("pre", "extended"):
            paths, stat = diagnostics(
                past,
                ev if suffix == "pre" else [x for x in ev if x["alert"] >= JUL],
                suffix,
            )
            r.write(out, "paths_" + suffix + ".csv", paths)
            stats += stat
        groups_out += groups(
            suffix, ev if suffix == "pre" else [x for x in ev if x["alert"] >= JUL]
        )
        audit["prefix"].append(
            dict(
                end=label_date,
                days=b + 1,
                waves=len(ww),
                complete=sum(bool(x["turned"]) for x in ww),
                no_R=sum(not x["R"] for x in ww),
                signals=len(ev),
            )
        )
    r.write(out, "groups.csv", groups_out)
    r.write(out, "diagnosis.csv", stats)
    tests = [("main", days[0], CUT)]
    for year in range(int(days[0][:4]), int(CUT[:4]) + 1):
        y = [day for day in days if int(day[:4]) == year and day <= CUT]
        tests.append(("year", y[0], y[-1]))
    for start in [days[0], r.FIRST, JUL]:
        tests.extend([("freeze", start, r.FREEZE), ("extended", start, r.END)])
    prev = read(r.HERE / "report/accounts.csv")
    original_legs = read(r.HERE / "report/cycles.csv")
    audit["R66_accounts"] = audit["R66_legs"] = 0
    for win, start, end in tests:
        a, b = days.index(start), days.index(end)
        for scene in e.SCENARIOS:
            for arm in ("H", "T", "M", "D"):
                key = dict(window=win, start=start, end=end, scene=scene, arm=arm)
                rec, legs, path = simulate(rows, sig, a, b, arm, scene)
                if arm == "H":
                    hold = rec

                def summary(z):
                    extra = round(z["nav"] - hold["nav"], 2)
                    delta = z["shares"] - hold["shares"]
                    return dict(
                        **key,
                        **z,
                        delta=delta,
                        excess=extra,
                        double=int(not z["open_gap"] and delta > 0 and extra > 0),
                    )

                accounts.append(summary(rec))
                cycles.extend(dict(**key, **x) for x in legs)
                if (
                    end in [r.FREEZE, r.END]
                    and start in [r.FIRST, JUL]
                    and arm in ["H", "T"]
                ):

                    def matches(item):
                        return item["capital"] == str(CAP) and all(
                            item[k] == key[k] for k in ("start", "end", "arm", "scene")
                        )

                    oldrec = next(x for x in prev if matches(x))
                    for k in (
                        "initial",
                        "shares",
                        "cash",
                        "nav",
                        "dd",
                        "fees",
                        "dividends",
                        "closed",
                        "open_gap",
                        "excess",
                    ):
                        assert float(oldrec[k]) == accounts[-1][k], (key, k)
                    audit["R66_accounts"] += 1
                    prior = [x for x in original_legs if matches(x)]
                    for leg, p in zip(legs, prior, strict=True):
                        assert all(str(v) == p[k] for k, v in leg.items() if k != "due")
                        audit["R66_legs"] += 1
                if end == r.END:
                    for cutoff in [r.POL["cut"], CUT, r.FREEZE]:
                        if start <= cutoff:
                            z = days.index(cutoff)
                            pre = simulate(
                                rows[: z + 1],
                                prefixes[z],
                                a,
                                z,
                                arm,
                                scene,
                            )
                            assert path[: z - a + 1] == pre[-1]
                            audit["prefix_accounts"] += 1
                if scene == "base" and (win == "main" or start == JUL and end == r.END):
                    for leg in legs:
                        result = simulate(
                            rows, sig, a, b, arm, scene, days.index(leg["origin"])
                        )[0]
                        omit.append(dict(removed=leg["origin"], **summary(result)))
    for name, data in [("accounts", accounts), ("cycles", cycles), ("omit", omit)]:
        r.write(out, name + ".csv", data)
    # Self-contained local data for the offline wave viewer. No raw quotes.
    tables = {}
    for name, keys in {
        "waves_extended": "wave trough confirmed peak_asof turned rise_pct",
        "events_extended": "wave alert age spread_pct state T M label matured sale cover change",
        "accounts": "window start end scene arm delta excess open_gap closed dd",
    }.items():
        tables[name.split("_")[0]] = [
            {k: x[k] for k in keys.split()} for x in read(out / (name + ".csv"))
        ]
    (out / "view.js").write_text(
        "const report = " + json.dumps(tables, separators=(",", ":")) + ";\n"
    )
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(audit["prefix"], audit["R66_accounts"], audit["R66_legs"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run(*map(Path, sys.argv[1:]))

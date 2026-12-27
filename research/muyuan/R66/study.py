"""R66. Run from repository root, using a separate, local data directory."""

import csv
import hashlib
import io
import json
import sys
import tarfile
from datetime import date
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path.cwd()))
import engine as e

HERE = Path(__file__).resolve().parent
POL = json.loads(Path("policy.json").read_text())
CODE = POL["reference"]
START = "2021-12-01"
FIRST = "2023-01-03"
END = "2026-12-25"
FREEZE = POL["freeze"]
ARMS = ["H", "R", "G", "C", "T", "B", "L", "G_all"]
LOT = e.LOT


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compact(s):
    return s.replace("-", "")


def write(folder, name, rows):
    with (folder / name).open("w", newline="", encoding="utf8") as f:
        out = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def inputs(d):
    def read(name):
        return json.loads((d / name).read_bytes())

    def tab(name):
        t = read("provider/" + name + ".json")
        return [dict(zip(t["fields"], r, strict=True)) for r in t["items"]]

    def table(name):
        rows = tab(name)
        keyed = {date.fromisoformat(r["trade_date"]).isoformat(): r for r in rows}
        assert len(rows) == len(keyed) and all(
            r["ts_code"] == CODE + ".SZ" for r in rows
        )
        return keyed

    days = sorted(
        date.fromisoformat(x["cal_date"]).isoformat()
        for x in tab("calendar")
        if x["is_open"] == 1
    )
    assert days[0] == START and days[-1] == END
    assert [k for k in days if k <= FREEZE] == [
        r["date"]
        for r in csv.DictReader(open("data/calendar.csv"))
        if r["date"] >= START
    ]
    events = {
        r["ex_date"]: r
        for r in csv.DictReader(open("data/actions.csv"))
        if r["code"] == CODE and START <= r["ex_date"] <= END
    }
    other = {
        date.fromisoformat(r["ex_date"]).isoformat(): r
        for r in tab("dividend")
        if r["ex_date"] and r["ex_date"] >= compact(START)
    }
    assert events.keys() == other.keys()
    for k, x in events.items():
        y = other[k]
        assert x["announce_date"] < k == x["pay_date"] and y["imp_ann_date"] == compact(
            x["announce_date"]
        )
        assert (
            y["pay_date"] == compact(k)
            and float(x["cash_per_share"]) == y["cash_div_tax"]
        )
        assert float(x["bonus_per_share"]) == y["stk_div"] == 0
    raw = table("daily")
    limits = table("limit")
    factors = table("factor")
    qq = {
        r[0]: r
        for name in ("qq23", "qq")
        for r in read(name)["data"]["sz" + CODE]["day"]
    }
    sz = read("szse")["data"]
    assert sz["code"] == CODE
    exchange = {r[0]: r for r in sz["picupdata"]}
    sina = {x["day"]: x for x in read("sina")}
    so = {}
    for year in range(int(START[:4]), int(END[:4]) + 1):
        b = (d / f"sohu{year}").read_bytes()
        batch = json.loads(b[b.index(b"[") : b.rindex(b"]") + 1].decode("gb18030"))[0][
            "hq"
        ]
        for r in batch:
            if START <= r[0] <= END:
                assert r[0] not in so
                so[r[0]] = r
    assert (
        days
        == sorted(so)
        == sorted(raw)
        == sorted(qq)
        == sorted(limits)
        == sorted(factors)
    )
    assert sorted(exchange) == [x for x in days if x >= min(exchange)]
    prior = None
    mult = 1.0
    rows = []
    diffs = []
    for day in days:
        x = raw[day]
        s = so[day]
        o, h, low, c = [float(s[i]) for i in (1, 6, 5, 2)]
        amount = float(s[8]) * 10000
        assert [o, h, low, c] == [x[k] for k in ["open", "high", "low", "close"]]
        assert [o, h, low, c] == [float(qq[day][i]) for i in (1, 3, 4, 2)]
        if day in sina:
            assert [o, h, low, c] == [
                float(sina[day][k]) for k in ["open", "high", "low", "close"]
            ]
        if day in exchange:
            assert [o, h, low, c] == [float(exchange[day][i]) for i in (1, 4, 3, 2)]
        diffs.append(abs(x["amount"] * 1000 - amount))
        ref = x["pre_close"]
        up, down = limits[day]["up_limit"], limits[day]["down_limit"]
        assert (
            down <= low <= min(o, c) <= max(o, c) <= h <= up
            and down < ref < up
            and amount > 0
            and x["vol"] > 0
        )
        div = float(events[day]["cash_per_share"]) if day in events else 0.0
        if prior is not None:
            assert abs(prior - div - ref) <= (0.015 if div else 0.005)
            assert (
                factors[day]["adj_factor"] != factors[rows[-1]["date"]]["adj_factor"]
            ) == bool(div)
            if div:
                mult *= prior / ref
        rows.append(
            dict(
                date=day,
                open=o,
                close=c,
                amount=amount,
                upper=up,
                lower=down,
                opened=True,
                div=div,
                px=c * mult,
                op=o * mult,
            )
        )
        prior = c
    files = ["sohu" + str(y) for y in range(2021, 2027)] + [
        "qq23",
        "qq",
        "sina",
        "szse",
    ]
    files += [
        "provider/" + s + ".json"
        for s in ("daily", "factor", "limit", "dividend", "calendar")
    ]
    return rows, dict(
        rows=len(days),
        start=START,
        end=END,
        extended=sum(k > FREEZE for k in days),
        july=sum(k >= "2026-07-01" for k in days),
        actions=list(events),
        szse=len(exchange),
        sina=len(sina),
        max_amount_gap_yuan=max(diffs),
        hashes={x: sha(d / x) for x in files},
    )


def signals(rows):
    px = [x["px"] for x in rows]
    amount = [x["amount"] for x in rows]
    rel = [
        v / mean(amount[i - 20 : i]) if i >= 20 else 1.0 for i, v in enumerate(amount)
    ]
    ma = [mean(px[i - 19 : i + 1]) if i >= 19 else None for i in range(len(rows))]
    hi = lo = 0
    direction = 0
    prev = None
    out = {}
    for i, c in enumerate(px):
        if direction == 0:
            if c >= px[hi]:
                hi = i
            if c <= px[lo]:
                lo = i
            if c / px[lo] >= 1.05:
                direction, a = 1, lo
            elif c / px[hi] <= 0.95:
                direction, a = -1, hi
            else:
                continue
            peak, armed, last = i, True, -10
        distance = direction * (c - px[peak])
        if distance > 0:
            armed = True
        if distance >= 0:
            peak = i
        if direction * (1 - c / px[peak]) >= 0.05:
            if direction == 1:
                prev = (px[peak] / px[a] - 1) / sum(rel[a + 1 : peak + 1])
            a, peak, armed, last = peak, i, True, -10
            direction = -direction
        if direction == 1 and armed and 1 - c / px[peak] >= 0.02:
            armed = False
            if i - last <= 5:
                continue
            last = i
            if prev is None or i < 20:
                continue
            eff = (px[peak] / px[a] - 1) / sum(rel[a + 1 : peak + 1])
            out[i] = dict(
                G=eff < prev, peak=peak, ratio=eff / prev, strong=c > ma[i] > ma[i - 1]
            )
    return out


def compare(rows, sig):
    folder = HERE.parent / "R33"
    buf = io.BytesIO(
        b"".join(x.read_bytes() for x in sorted(folder.glob("evidence.tar.xz.*")))
    )
    with tarfile.open(fileobj=buf, mode="r:xz") as pack:
        b = pack.extractfile("signals.csv").read()
    expected = next(
        x["sha256"]
        for x in csv.DictReader((folder / "manifest.tsv").open(), delimiter="\t")
        if x["path"] == "signals.csv"
    )
    assert hashlib.sha256(b).hexdigest() == expected

    def valid(day):
        return FIRST <= day <= "2026-12-10"

    original = {
        r["date"]: int(r["G"])
        for r in csv.DictReader(io.StringIO(b.decode()))
        if r["code"] == CODE and r["side"] == "1" and valid(r["date"])
    }
    rebuilt = {
        rows[i]["date"]: int(s["G"]) for i, s in sig.items() if valid(rows[i]["date"])
    }
    return dict(
        original=len(original),
        rebuilt=len(rebuilt),
        original_G=sum(original.values()),
        rebuilt_G=sum(rebuilt.values()),
        discrepancies=[
            (x, original.get(x), rebuilt.get(x))
            for x in sorted(original.keys() | rebuilt.keys())
            if original.get(x) != rebuilt.get(x)
        ],
    )


def simulate(rows, sig, a, b, capital, arm, scene="base", omit=None):
    slip, extra = e.SCENARIOS[scene]
    carry = arm in ("C", "T", "B", "L")
    cash = peak = capital * 100
    shares = wallet = fees = divs = blocked = 0
    dd = 0.0
    legs = []
    daily = []
    pending = watch = gap = None
    skipped = []
    for i in range(a, b + 1):
        x = rows[i]
        day = x["date"]
        money = e.rounded(x["div"] * shares * 100)
        cash += money
        divs += money
        if i == a:
            assert e.fillable(x, False)
            price = e.open_price(x, False, slip)
            initial = shares = e.can_buy(price, cash, day)
            assert shares > 0
            fees = e.costs(price, shares, False, day)
            cash -= price * shares + fees
            unspent = cash
        if pending and i >= pending[0]:
            _, sell, origin, reason = pending
            if not e.fillable(x, sell):
                blocked += 1
            else:
                pending = None
                price = e.open_price(x, sell, slip)
                if sell:
                    assert gap is None
                    qty = (shares // (2 * LOT)) * LOT
                    assert qty > 0
                    cost = e.costs(price, qty, True, day)
                    cash += price * qty - cost
                    shares -= qty
                    wallet += price * qty - cost
                    gap = (i, origin, qty)
                    legs.append(
                        dict(
                            origin=rows[origin]["date"],
                            sale=day,
                            sold=qty,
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
                    qty = e.can_buy(price, cash if arm == "G_all" else wallet, day)
                    cost = e.costs(price, qty, False, day)
                    assert qty > 0
                    shares += qty
                    cash -= price * qty + cost
                    wallet = wallet - price * qty - cost if carry else 0
                    legs[-1].update(
                        cover=day,
                        bought=qty,
                        buy_fee=cost / 100,
                        change=qty - gap[2],
                        why=reason,
                        balance=wallet / 100,
                    )
                    gap = None
                fees += cost
        if gap and pending is None:
            j, o, n = gap
            target = x["px"] <= 0.97 * rows[j]["op"]
            if arm == "L":
                proxy = e.rounded(x["close"] * 100 * (1 + slip / 10000))
                target = e.can_buy(proxy, wallet, day) >= n + LOT
            why = None
            if target:
                why = "lot" if arm == "L" else "pull"
            elif arm == "B" and x["px"] > rows[sig[o]["peak"]]["px"]:
                why = "break"
            elif i - j + 1 >= 20:
                why = "expiry"
            if why:
                pending = (i + 1 + extra, False, o, why)
        if arm != "H" and i in sig and i != omit and (arm == "R" or sig[i]["G"]):
            if gap or pending or watch is not None:
                skipped.append((day, "occupied"))
            elif arm == "T" and sig[i]["strong"]:
                watch = i
            else:
                pending = (i + 1 + extra, True, i, "alert")
        if watch is not None:
            if x["px"] >= rows[sig[watch]["peak"]]["px"]:
                skipped.append((rows[watch]["date"], "recovered"))
                watch = None
            elif x["px"] < min(y["px"] for y in rows[i - 5 : i]):
                pending = (i + 1 + extra, True, watch, "weak")
                watch = None
            elif i - watch >= 3:
                skipped.append((rows[watch]["date"], "timeout"))
                watch = None
        assert cash >= wallet >= 0 and shares >= 0 and shares % LOT == 0
        if arm != "G_all":
            assert cash - wallet >= unspent + divs
        equity = cash + shares * e.rounded(x["close"] * 100)
        peak = max(peak, equity)
        dd = max(dd, 1 - equity / peak)
        daily.append((day, shares, cash, equity, wallet, pending, watch))
    changes = [z["change"] for z in legs if z["cover"]]
    change = shares - initial
    assert change == sum(changes) - (gap[2] if gap else 0)
    return (
        dict(
            initial=initial,
            shares=shares,
            delta=change,
            cash=cash / 100,
            nav=equity / 100,
            ret=round((equity / (100 * capital) - 1) * 100, 5),
            dd=round(dd * 100, 5),
            fees=fees / 100,
            dividends=divs / 100,
            closed=len(changes),
            positive=sum(x > 0 for x in changes),
            negative=sum(x < 0 for x in changes),
            worst=min(changes, default=None),
            open_gap=int(gap is not None),
            queued="" if pending is None else ("sell" if pending[1] else "buy"),
            watching=int(watch is not None),
            blocks=blocked,
            skips=len(skipped),
        ),
        legs,
        daily,
    )


def run(d, dest):
    assert __debug__
    rows, meta = inputs(d)
    dateidx = {x["date"]: i for i, x in enumerate(rows)}
    sig = signals(rows)
    meta["r33"] = compare(rows, sig)
    assert not meta["r33"]["discrepancies"]
    dest.mkdir(exist_ok=False)
    main = POL["capital"]
    months = [k for k in dateidx if k.startswith("2026-07")]
    ends = [FREEZE, "2026-12-10", END]
    periods = [(FIRST, k, main) for k in ends]
    for y in ("2023", "2024", "2025", "2026"):
        keys = [k for k in dateidx if k.startswith(y) and k <= FREEZE]
        periods.append((keys[0], keys[-1], main))
    for begin in months:
        for end in ends:
            for cap in (main, 400000):
                periods.append((begin, end, cap))
    results = []
    trades = []
    drops = []
    prefixes = 0
    for begin, end, cap in periods:
        a, b = dateidx[begin], dateidx[end]
        for scene in e.SCENARIOS:
            for arm in ARMS:
                info = dict(start=begin, end=end, capital=cap, scene=scene, arm=arm)
                stats, legs, daily = simulate(rows, sig, a, b, cap, arm, scene)
                if arm == "H":
                    base = stats["nav"]
                diff = round(stats["nav"] - base, 2)
                results.append(
                    dict(
                        **info,
                        **stats,
                        excess=diff,
                        equiv=round(diff / rows[b]["close"], 3),
                    )
                )
                if begin in (FIRST, months[0], months[-1]) and end in (END, FREEZE):
                    trades.extend(dict(**info, **z) for z in legs)
                if begin == FIRST and end == FREEZE and scene == "base":
                    for leg in legs:
                        key = dateidx[leg["origin"]]
                        after = simulate(rows, sig, a, b, cap, arm, omit=key)[0]
                        drops.append(
                            dict(
                                arm=arm,
                                omitted=leg["origin"],
                                delta=after["delta"],
                                excess=round(after["nav"] - base, 2),
                                open_gap=after["open_gap"],
                            )
                        )
                if begin in (FIRST, months[0]) and cap == main and end == END:
                    for stop in (dateidx[FREEZE], dateidx["2026-12-10"], b - 1):
                        short = rows[: stop + 1]
                        shortsig = signals(short)
                        assert shortsig == {i: s for i, s in sig.items() if i <= stop}
                        assert (
                            simulate(short, shortsig, a, stop, cap, arm, scene)[2]
                            == daily[: stop - a + 1]
                        )
                        prefixes += 1
    meta["account_prefixes"] = prefixes
    meta["scenarios"] = len(results)
    alerts = [
        dict(
            day=rows[i]["date"],
            high=rows[t["peak"]]["date"],
            eff_ratio=round(t["ratio"], 6),
            G=int(t["G"]),
            strong=int(t["strong"]),
            phase="history" if rows[i]["date"] <= FREEZE else "extension",
        )
        for i, t in sig.items()
        if rows[i]["date"] >= FIRST
    ]
    sensitivity = []
    for cap in (main, 400000):
        for end in ends:
            for arm in ARMS:
                for scene in e.SCENARIOS:
                    group = [
                        t
                        for t in results
                        if t["start"] in months
                        and (t["end"], t["capital"], t["arm"], t["scene"])
                        == (end, cap, arm, scene)
                    ]
                    assert len(group) == len(months)
                    changes = [t["delta"] for t in group]
                    sensitivity.append(
                        dict(
                            arm=arm,
                            end=end,
                            capital=cap,
                            scene=scene,
                            starts=len(group),
                            both=sum(
                                t["delta"] > 0 and t["excess"] > 0 and not t["open_gap"]
                                for t in group
                            ),
                            open_gap=sum(t["open_gap"] for t in group),
                            min_delta=min(changes),
                            max_delta=max(changes),
                            min_excess=min(t["excess"] for t in group),
                            max_excess=max(t["excess"] for t in group),
                        )
                    )
    for name, table in [
        ("accounts", results),
        ("cycles", trades),
        ("omit", drops),
        ("alerts", alerts),
        ("july", sensitivity),
    ]:
        write(dest, name + ".csv", table)
    (dest / "audit.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(meta["r33"], "prefixes", prefixes, "accounts", len(results))
    for t in results:
        if (
            t["scene"] == "base"
            and t["capital"] == main
            and (
                (t["start"] == FIRST and t["end"] == FREEZE)
                or (t["start"] in (months[0], months[-1]) and t["end"] == END)
            )
        ):
            print(
                *[
                    t[k]
                    for k in (
                        "start",
                        "end",
                        "arm",
                        "initial",
                        "shares",
                        "delta",
                        "excess",
                        "equiv",
                        "ret",
                        "dd",
                        "closed",
                        "open_gap",
                        "queued",
                    )
                ]
            )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

"""Audit submitted totals; with a local source directory also recompute using independent cent arithmetic."""

import csv
import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from study import END, FIRST, FREEZE, POL, inputs, signals, simulate, write


def cents(v):
    return int((Decimal(str(v)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def fee(price, n, sell, day):
    gross = price * n
    return max(500, (gross + 2000) // 4000) + (
        ((gross + 500) // 1000 if day < "2023-08-28" else (gross + 1000) // 2000)
        if sell
        else 0
    )


def fill(o, slip):
    return (cents(o) * (10000 + slip) + 5000) // 10000


def needed(o, n, slip):
    px = fill(o, slip)
    return px * n + fee(px, n, False, None)


def max_quote(budget, n, slip):
    lo, hi = 0, budget // n + 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if needed(mid / 100, n, slip) <= budget:
            lo = mid
        else:
            hi = mid
    return lo / 100


def audit(dst, source=None):
    def read(file):
        with (dst / (file + ".csv")).open() as f:
            return list(csv.DictReader(f))

    accounts = read("accounts")
    legs = read("cycles")

    def key(t):
        return (t["start"], t["end"], t["capital"], t["scene"], t["arm"])

    by = {key(t): t for t in accounts}
    assert len(by) == len(accounts) == 3480
    covered = 0
    for k, r in by.items():
        h = by[k[:-1] + ("H",)]
        assert cents(r["nav"]) - cents(h["nav"]) == cents(r["excess"])
        assert int(r["shares"]) - int(h["shares"]) == int(r["delta"])
        if k[0] not in (FIRST, "2026-07-01", "2026-07-31") or k[1] not in (FREEZE, END):
            continue
        g = [x for x in legs if key(x) == k]
        assert sum(int(t["bought"] or 0) - int(t["sold"]) for t in g) == int(r["delta"])
        assert sum(bool(t["cover"]) for t in g) == int(r["closed"])
        covered += 1
    assert all(
        any(
            x["arm"] == a
            and x["scene"] == "base"
            and x["end"] in ("2024-12-31", "2025-12-31")
            and int(x["delta"]) <= 0
            and float(x["excess"]) < 0
            for x in accounts
        )
        for a in ("G", "C", "T", "B", "L")
    )
    print("Account comparisons", len(by), "cycle ledgers", covered)
    if not source:
        return
    rows, meta = inputs(source)
    assert meta["hashes"] == json.loads((dst / "audit.json").read_text())["hashes"]
    ds = [x["date"] for x in rows]
    sig = signals(rows)
    idx = {d: i for i, d in enumerate(ds)}
    thresholds = []
    omitted = []
    for k, r in by.items():
        begin, end, cap, scene, arm = k
        if begin not in (FIRST, "2026-07-01", "2026-07-31") or end not in (FREEZE, END):
            continue
        slip = 7 if scene == "slip7" else 2
        n = int(r["initial"])
        cash = int(cap) * 100 - needed(rows[idx[begin]]["open"], n, slip)
        wallet = 0
        assert (
            0 <= cash
            and needed(rows[idx[begin]]["open"], n + 100, slip) > int(cap) * 100
        )
        g = [x for x in legs if key(x) == k]
        lookup = {x[a]: x for x in g for a in ("sale", "cover") if x[a]}
        for day in ds[idx[begin] : idx[end] + 1]:
            x = rows[idx[day]]
            cash += cents(Decimal(str(x["div"])) * n)
            if day not in lookup:
                continue
            t = lookup[day]
            sold = int(t["sold"])
            if day == t["sale"]:
                assert sold == n // 200 * 100
                price = fill(x["open"], -slip)
                f = fee(price, sold, True, day)
                assert f == cents(t["sell_fee"])
                n -= sold
                cash += price * sold - f
                wallet += price * sold - f
            else:
                qty = int(t["bought"])
                budget = cash if arm == "G_all" else wallet
                cost = needed(x["open"], qty, slip)
                assert cost <= budget < needed(x["open"], qty + 100, slip)
                assert cost - qty * fill(x["open"], slip) == cents(t["buy_fee"])
                if (
                    begin.startswith("2026-07")
                    and end == END
                    and scene == "base"
                    and arm in ("G", "T", "C", "G_all")
                ):
                    thresholds.append(
                        dict(
                            start=begin,
                            capital=cap,
                            arm=arm,
                            origin=t["origin"],
                            cover=day,
                            sold=sold,
                            bought=qty,
                            budget=budget / 100,
                            one_max=max_quote(budget, sold + 100, slip),
                            two_max=max_quote(budget, sold + 200, slip),
                            two_remaining=(budget - needed(x["open"], sold + 200, slip))
                            / 100,
                        )
                    )
                n += qty
                cash -= cost
                wallet = budget - cost if arm in ("C", "T", "B", "L") else 0
        assert (
            n == int(r["shares"])
            and cash == cents(r["cash"])
            and cash + n * cents(rows[idx[end]]["close"]) == cents(r["nav"])
        ), k
    for cap in (400000, POL["capital"]):
        for scene in ("base", "slip7", "T2"):
            for arm in ("G", "T", "C", "B", "L"):
                seqs = set()
                for begin in (v for v in ds if v.startswith("2026-07")):

                    def trial(omit):
                        return simulate(
                            rows, sig, idx[begin], idx[END], cap, arm, scene, omit
                        )

                    h = by[begin, END, str(cap), scene, "H"]
                    original, g, _ = trial(None)
                    seqs.add(tuple(t["origin"] for t in g))
                    for leg in g:
                        stat, _, _ = trial(idx[leg["origin"]])
                        omitted.append(
                            dict(
                                start=begin,
                                capital=cap,
                                scene=scene,
                                arm=arm,
                                omitted=leg["origin"],
                                delta=stat["delta"],
                                excess=round(stat["nav"] - float(h["nav"]), 2),
                                open_gap=stat["open_gap"],
                            )
                        )
                if cap == POL["capital"] and scene == "base":
                    print(arm, "unique paths", len(seqs))
    for name, table in (("thresholds", thresholds), ("july_omit", omitted)):
        path = dst / (name + ".csv")
        if path.exists():
            assert read(name) == [{k: str(v) for k, v in t.items()} for t in table]
        else:
            write(dst, name + ".csv", table)
    print("Independent execution totals verified", covered, "omissions", len(omitted))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    audit(*map(Path, sys.argv[1:]))

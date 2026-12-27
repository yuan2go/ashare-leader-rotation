"""Independent quote, flow-clock and accounting tests for the R78 snapshots."""

import json
import sys
import unittest
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from study78 import (
    last,
    opening,
    limits,
    lot,
    permission,
    tranche_limit,
    replay,
    prev,
    e,
)


class Boundaries(unittest.TestCase):
    def test_lots_and_fees(self):
        self.assertEqual(lot(2051), 2100)
        self.assertEqual(limits(200, 300500, "2025-01-02", 0)[1], 1000)
        self.assertLess(tranche_limit(200, 300500, "2025-01-02", 0), 10)
        x = dict(date="2025-01-02", open=10, upper=11, opened=True)
        self.assertEqual(opening(x, 0, 200, 300500, True), (0, "split_cost"))
        self.assertEqual(opening(x, 0, 200, 301000, True), (100, "half"))
        self.assertEqual(opening(x, 0, 200, 300500, False), (300, "lock"))
        self.assertEqual(
            opening(dict(x, open=11), 0, 200, 999999, True), (0, "blocked")
        )

    def test_strict(self):
        self.assertFalse(permission("S", False, True))
        self.assertFalse(permission("S", True, False))
        self.assertTrue(permission("S", True, True))

    def test_partial_and_bonus(self):
        # Quantity grows after the first half. Only the residual is targeted.
        rows = []
        for i, (op, c, b) in enumerate(
            [(10, 9.8, 0), (9.8, 9.9, 0), (9.7, 9.95, 0), (4.8, 5, 1)]
        ):
            rows.append(
                dict(
                    date=f"2025-01-0{i + 2}",
                    open=op,
                    close=c,
                    op=op * (1 + b),
                    px=c * (1 + b),
                    div=0,
                    bonus=b,
                    opened=True,
                    upper=None,
                    lower=None,
                    net=1,
                )
            )
        h = SimpleNamespace(rows=rows, dates=[x["date"] for x in rows])
        z, (t,), _, trail = replay(
            h, 0, 3, "S", "base", seed=(10000, 0, 0, 0), trace=True
        )
        self.assertEqual(t["partial"], 2500)
        self.assertEqual(trail[-1]["missing"], 5000)
        self.assertEqual(t["change"], z["shares"] - 20000)
        self.assertGreaterEqual(t["change"], 100)
        self.assertEqual(t["why"], "lock")

    def test_stale_condition_and_pull(self):
        rows = [
            dict(
                date=f"2025-01-0{i + 2}",
                open=p,
                close=c,
                op=p,
                px=c,
                div=0,
                bonus=0,
                opened=True,
                upper=None,
                lower=None,
                net=1,
            )
            for i, (p, c) in enumerate(
                [(10, 9.8), (9.8, 9.9), (9.8, 9.5), (9.6, 9.6), (9.4, 9.6)]
            )
        ]
        h = SimpleNamespace(rows=rows, dates=[x["date"] for x in rows])
        z, (t,), _, trail = replay(
            h, 0, 4, "S", "T2", seed=(10000, 0, 0, 0), trace=True
        )
        self.assertEqual([v["result"] for v in trail], ["", "", "", "half", "pull"])
        self.assertEqual(t["why"], "pull")
        self.assertFalse(z["open_gap"])
        self.assertEqual(t["half_signal"], rows[1]["date"])
        self.assertEqual(t["buy_signal"], rows[2]["date"])


def read(k):
    return prev.read(out / (k + ".csv"))


def cents(x):
    return int(Decimal(x) * 100)


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def raw(api):
            t = json.loads(
                (folder / f"{last.old.REF}_{api}.json").read_text(), parse_float=Decimal
            )
            return {
                last.old.iso(row[1]): dict(zip(t["fields"], row)) for row in t["items"]
            }

        cls.quotes = raw("daily")
        cls.order = raw("moneyflow")
        cls.days = sorted(cls.quotes)
        cls.traces = read("trace") + read("fixed_trace")

    def test_inverse_to_one_cent(self):
        for z in self.traces:
            slip = 7 if z["scene"] == "slip7" else 2
            cash = cents(z["wallet"])
            missing = int(z["missing"])
            target = ((missing + 99) // 100) * 100
            half = missing // 200 * 100
            for key, blocks in [
                ("even", [target]),
                ("plus", [target + 100]),
                ("split_limit", [half, target + 100 - half]),
            ]:
                if not z[key]:
                    continue
                for offset in [0, 1]:
                    p = e.open_price(
                        dict(open=(cents(z[key]) + offset) / 100, upper=None),
                        False,
                        slip,
                    )
                    cost = sum(p * n + max(500, (p * n + 2000) // 4000) for n in blocks)
                    self.assertEqual(cost <= cash, offset == 0, (z["date"], key))

    def test_close_and_open(self):
        pos = {d: i for i, d in enumerate(self.days)}
        for z in self.traces:
            d = z["date"]
            self.assertEqual(Decimal(z["opening"]), self.quotes[d]["open"])
            if z["net"]:
                v = self.order[d]
                net = sum(
                    v["buy_" + k + "_amount"] - v["sell_" + k + "_amount"]
                    for k in ("lg", "elg")
                )
                self.assertEqual(Decimal(z["net"]), net)
                if z["request"] == "conditional":
                    self.assertGreater(net, 0)
                    self.assertGreater(
                        self.quotes[d]["close"], self.quotes[d]["pre_close"]
                    )
                    self.assertGreater(int(z["age"]), 0)
            if z["result"] in ("over_limit", "half", "lock", "split_cost"):
                self.assertEqual(
                    pos[d] - pos[z["arrival"]],
                    1 + int(z["scene"] in ("T2", "buy_late")),
                )
            if z["result"] == "lock":
                self.assertLessEqual(int(z["after_missing"]), -100)
            if z["result"] == "half":
                self.assertEqual(int(z["bought"]), int(z["missing"]) // 200 * 100)

    def test_wallet_conservation(self):
        for t in read("cycles"):
            cash = cents(t["carry"]) + cents(t["proceeds"])
            for k, price in [("partial", "partial_price"), ("final", "final_price")]:
                if t[price]:
                    gross = int(t[k]) * cents(t[price])
                    cash -= gross + max(500, (gross + 2000) // 4000)
            if t["cover"]:
                self.assertEqual(cash, cents(t["remaining"]))
                self.assertGreaterEqual(cash, 0)

    def test_fixed_baseline(self):
        v = {
            (x["origin"], x["scene"]): x
            for x in prev.read(last.HERE / "report/wallet_room.csv")
            if x["arm"] == "U"
        }
        for x in read("fixed"):
            if x["arm"] == "U" and x["kind"] == "wallet" and x["scene"] in last.SCENES:
                ref = v[x["origin"], x["scene"]]
                for key in ("sold", "sale", "change", "cover"):
                    self.assertEqual(x[key], ref[key])
                self.assertEqual(x["plus"], ref["plus100"])

    def test_anchors(self):
        a = json.loads((out / "audit.json").read_text())
        self.assertEqual(
            [a[k] for k in ("anchors", "old_cycles", "days_checked", "prefix")],
            [76, 393, 53612, 136],
        )
        self.assertEqual([z["mature"] for z in a["phases"]], [51, 53, 54])
        self.assertEqual(sum(x["asof"] == "2026-12-25" for x in read("waves")), 136)

    def test_attribution(self):
        a = {
            (z["scene"], z["arm"]): z for z in read("accounts") if z["window"] == "main"
        }
        inc = defaultdict(int)
        for x in read("switch"):
            inc[x["scene"]] += int(x["increment"])
        for s in inc:
            self.assertEqual(inc[s], int(a[s, "S"]["delta"]) - int(a[s, "U"]["delta"]))

    def test_key_paths(self):
        d = {
            (v["kind"], v["arm"]): v
            for v in read("fixed")
            if v["scene"] == "T2" and v["origin"] == "2025-07-29"
        }
        self.assertEqual(
            [
                d[k]["change"]
                for k in [
                    ("wallet", "U"),
                    ("wallet", "S"),
                    ("reset", "S"),
                    ("wallet", "post_late"),
                ]
            ],
            ["-18600", "600", "-800", "-18600"],
        )
        legs = [
            v
            for v in read("cycles")
            if v["arm"] == "S" and v["start"] == "2026-07-01" and v["scene"] == "base"
        ]
        self.assertEqual(
            [x["change"] for x in legs if x["window"] == "extended"], ["200", "300"]
        )
        self.assertEqual(
            [x["change"] for x in legs if x["window"] == "freeze"], ["200", ""]
        )


if __name__ == "__main__":
    folder, out = map(Path, sys.argv[1:])
    unittest.main(argv=[sys.argv[0]])

"""Cross-check with exact order amounts, raw quotes and R73 isolated replays."""

import json
import sys
import unittest
from fractions import Fraction as Q
from pathlib import Path
from study77 import old, prev, base, feature, track, persistent, auction, floor_cents, e


def table(name):
    return prev.read(out / (name + ".csv"))


class Boundary(unittest.TestCase):
    def test_persistent(self):
        self.assertFalse(persistent([1, 1, 0, 0, 0], [-1, 0, 0, 0, 0]))
        self.assertFalse(persistent([1, 1, 1, -2, -1], [1, 1, 1, 1, 1]))
        self.assertTrue(persistent([1, 1, 1, 0, 0], [-2, 0, 0, 0, 0]))
        self.assertFalse(persistent([1, 1, 1, 0, 0], [-3, 1, 0, 0, 0]))

    def test_no_post_burst(self):
        z = track(100, [])
        self.assertEqual((z["speed"], z["first_empty"]), ("", ""))
        self.assertEqual(track(100, [10, -150])["speed"], 70)
        self.assertEqual(track(100, [10, -150])["first_empty"], 2)

    def test_missing(self):
        self.assertEqual(feature([{"C": 3, "E": 2}] * 9 + [None])["F"], 0)

    def test_floor(self):
        rows = [
            dict(low=Q("20.01"), close=21),
            dict(reference=Q("10.50"), open=10.01, lower=9),
        ]
        self.assertEqual(floor_cents(rows, 0, 1), 1001)
        rows[0]["px"] = 21
        rows[1]["date"] = "2026-01-20"
        rows[1]["op"] = 20.02
        self.assertEqual(auction(rows, 0, 1, 0)["reject"], 0)
        rows[1].update(open=10, op=20, close=99, low=0)
        self.assertEqual(auction(rows, 0, 1, 0)["reject"], 1)


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def raw(api):
            t = json.loads(
                (folder / f"{old.REF}_{api}.json").read_text(), parse_float=Q
            )
            return {old.iso(x[1]): dict(zip(t["fields"], x)) for x in t["items"]}

        cls.quotes = raw("daily")
        cls.flow = raw("moneyflow")
        cls.days = sorted(
            list(cls.quotes)
            + json.loads((out / "audit.json").read_text())["input"]["suspensions"]
        )
        cls.dec = table("decisions_extended")

    def test_raw_amounts(self):
        for z in table("features"):
            i = self.days.index(z["date"])
            group = [self.flow.get(d) for d in self.days[i - 9 : i + 1]]
            if not all(group):
                self.assertEqual(z["available"], "0")
                self.assertEqual(z["F"], "0")
                continue

            def net(k):
                return [
                    x["buy_" + k + "_amount"] - x["sell_" + k + "_amount"]
                    for x in group
                ]

            a, b = net("lg"), net("elg")
            c = [x + y for x, y in zip(a, b)]
            for k, series in [("L_", a), ("E_", b), ("", c)]:
                self.assertEqual(Q(z[k + "prior"]), sum(series[:5]))
                self.assertEqual(Q(z[k + "net"]), sum(series[5:]))
                if sum(series[:5]) > 0:
                    self.assertAlmostEqual(
                        float(z[k + "speed"]),
                        float(-20 * sum(series[5:]) / sum(series[:5])),
                        places=5,
                    )
                if z[k + "later"]:
                    j = self.days.index(z[k + "burst"]) - i + 9
                    self.assertEqual(series[j], max(series[5:]))
                    if j < 9:
                        self.assertAlmostEqual(
                            float(z[k + "post_speed"]),
                            float(-100 * sum(series[j + 1 :]) / series[j] / (9 - j)),
                            places=5,
                        )
            u = sum(c[5:]) > 0 or sum(b[5:]) > 0
            f = u or (
                sorted(c[:5])[2] > 0 and all(sum(c[:j]) > 0 for j in range(5, 11))
            )
            self.assertEqual(int(z["F"]), f)
            self.assertEqual(int(z["U"]), u)

    def test_open(self):
        days = sorted(self.quotes)
        for z in self.dec:
            k, s = days.index(z["decision"]), days.index(z["sale"])
            p = self.quotes[days[k]]["low"]
            for j in range(k + 1, s + 1):
                p *= (
                    self.quotes[days[j]]["pre_close"]
                    / self.quotes[days[j - 1]]["close"]
                )
            self.assertEqual(-(-100 * p // 1), Q(z["floor"]) * 100)
            self.assertEqual(int(z["D"]), int(z["F"]) or Q(z["price"]) < p)

    def test_isolated(self):
        h = base.History(prev.load(older, d)[0])
        for z in self.dec:
            if z["scene"] not in e.SCENARIOS:
                continue
            k = h.idx[z["decision"]]
            _, legs, path, _, _ = base.replay(
                h, k, len(h.rows) - 1, "T", z["scene"], seed=h.idx[z["origin"]]
            )
            self.assertEqual(len(legs), 1)
            leg = legs[0]
            for key in ("sale", "cover", "change", "why"):
                self.assertEqual(z[key], str(leg[key]))
            day = h.idx[leg["sale"]] + 20
            _, hold = base.last.passive(h, 10000, 0, k, day)
            self.assertEqual(Q(z["net20"]) * 100, path[day - k][2] - hold)

    def test_static_threshold(self):
        for z in table("ceilings"):
            slip = 7 if z["scene"] == "slip7" else 2
            for k, n in [("plus100", 5100), ("even", 5000)]:
                for offset in (0, 1):
                    p = e.rounded(
                        (round(100 * float(z[k])) + offset) * (1 + slip / 10000)
                    )
                    self.assertEqual(
                        e.can_buy(p, round(float(z["cash"]) * 100), z["sale"]) >= n,
                        offset == 0,
                    )
            if z["room"]:
                self.assertEqual(float(z["room"]) >= 0, int(z["best"]) >= 100)

    def test_freeze(self):
        nov = [x for x in table("decisions_freeze") if x["origin"] == "2026-11-19"]
        self.assertEqual(len(nov), 5)
        self.assertTrue(all(not z["mature"] and not z["change"] for z in nov))
        self.assertTrue(
            all(not z["sale"] for z in nov if z["scene"] in ("T2", "sell_late"))
        )

    def test_preserve_first_run_cases(self):
        indexes = {(x["origin"], x["scene"]): x for x in self.dec}
        for date, flags in [
            ("2017-06-28", "011"),
            ("2020-03-20", "111"),
            ("2025-07-29", "000"),
            ("2026-07-08", "111"),
            ("2026-09-10", "000"),
            ("2026-11-19", "000"),
        ]:
            self.assertEqual("".join(indexes[date, "base"][k] for k in "UFD"), flags)
        self.assertEqual(indexes["2025-07-29", "T2"]["D"], "1")

    def test_wallet(self):
        trades = {
            (x["arm"], x["scene"], x["origin"]): x
            for x in table("cycles")
            if x["window"] == "main"
        }
        for z in table("wallet_room"):
            x = trades[z["arm"], z["scene"], z["origin"]]
            self.assertEqual(Q(z["wallet"]), Q(x["proceeds"]) + Q(x["carry"]))
            self.assertEqual(int(z["best"]) >= 100, int(z["lot_days"]) > 0)
            if int(x["days"]) <= 20:
                self.assertGreaterEqual(int(z["best"]), int(x["change"]))
            if not int(z["action"]):
                self.assertEqual(
                    Q(z["opening"]) <= Q(z["plus100"]), int(z["best"]) >= 100
                )

    def test_cancellations(self):
        keys = ("window", "start", "end", "scene", "arm", "origin")
        orders = {tuple(z[k] for k in keys) for z in table("cycles")}
        for z in table("cancelled"):
            self.assertLess(float(z["price"]), float(z["floor"]))
            self.assertNotIn(tuple(z[k] for k in keys), orders)


if __name__ == "__main__":
    older, d, folder, out = map(Path, sys.argv[1:])
    unittest.main(argv=[sys.argv[0]])

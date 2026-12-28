"""Read-only independent checks on locked results. No rewriting baseline tables."""

import csv
import json
import sys
import unittest
from decimal import Decimal
from pathlib import Path

from inputs79 import CUT, END, load, s
from rules79 import ARMS, compile_rules, pressure, windows
from stats79 import holm


def table(key, **filters):
    with (out / (key + ".csv")).open(encoding="utf8") as f:
        return [
            v for v in csv.DictReader(f) if all(v[k] == x for k, x in filters.items())
        ]


class Check(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.cal, cls.bars, cls.bad, _ = load(folder)
        cls.f = windows(cls.cal, cls.bars, cls.bad)
        cls.pack = compile_rules(cls.rows, cls.f, END)

    def test_strict_boundaries_and_missing(self):
        a = [{"C": x, "E": -1} for x in [-1, -1, -1, 1, 1] * 2]
        self.assertEqual(pressure(a)["persistent"], 1)
        self.assertEqual(pressure([None] + a[1:])["available"], 0)
        self.assertFalse(pressure(a[:9])["weak"])
        a[0]["C"] = 0
        self.assertTrue(pressure(a)["weak"])
        self.assertFalse(pressure(a)["persistent"])
        a[0]["C"] = -1
        a[-1]["E"] = 4
        self.assertFalse(pressure(a)["weak"])
        self.assertFalse(pressure(a)["veto"])

    def test_lake_direct(self):
        # Recompute the pressure flags with a second data store and separate arithmetic.
        lake = json.loads((folder / "lake.json").read_bytes())["flows"]
        count = 0
        for z in table("signals", asof="2026-12-25", kind="R"):
            t = z["origin"]
            i = self.cal.index(t)
            dates = self.cal[i - 9 : i + 1]
            if not all(k in lake for k in dates):
                continue

            def amount(k, q):
                v = lake[k]
                return round(100 * v["buy_" + q + "_amount"]) - round(
                    100 * v["sell_" + q + "_amount"]
                )

            total = [amount(k, "lg") + amount(k, "elg") for k in dates]
            e = sum(amount(k, "elg") for k in dates[5:])
            passes = e < 0 and all(
                sorted(w)[2] < 0 and sum(w) < 0 for w in (total[:5], total[5:])
            )
            self.assertEqual(int(z["persistent"]), int(passes))
            self.assertEqual(int(z["veto"]), int(e > 0 or sum(total[5:]) > 0))
            count += 1
        print("Alpha Lake R windows", count)
        self.assertGreater(count, 100)

    def test_prefix(self):
        # Truncate at each turn; the eventual top/relay classification must not be needed.
        h = self.pack.h
        for wave in h.waves:
            t = wave["turned"]
            if not t:
                continue
            j = h.idx[t]
            earlier = compile_rules(self.rows, self.f, t)
            for arm in ARMS:
                self.assertEqual(
                    earlier.plans[arm].sig,
                    {i: v for i, v in self.pack.plans[arm].sig.items() if i <= j},
                )

    def test_replay_against_independent(self):
        # R77 direct calculation vs R78 cash, dividends, share changes and pending orders.
        h = self.pack.h
        seen = 0
        for z in table("opportunities", asof=CUT, eligible="1"):
            if not z["sale"]:
                continue
            i = h.idx[z["sale"]]
            seed = 10000, 0, h.idx[z["origin"]], h.idx[z["decision"]]
            _, (leg,), path, _ = s.replay(h, i, h.idx[CUT], "U", z["scene"], seed=seed)
            _, held = s.base.last.passive(h, 10000, 0, i, i + 20)
            self.assertEqual(leg["cover"], z["cover"])
            self.assertEqual(leg["change"], int(z["change"]))
            self.assertEqual(path[20][2] - held, int(Decimal(z["net20"]) * 100))
            seen += 1
        print("independent ledgers", seen)
        self.assertGreater(seen, 800)

    def test_signal_days(self):
        rows = table("signals", asof=END)
        for t in rows:
            if t["kind"] == "turn":
                self.assertEqual(t["origin"], t["decision"])
                self.assertEqual(t["A"], "0")
                self.assertEqual(t["U"], "0")
            if t["kind"] == "R" and t["G"] == "0":
                self.assertEqual(t["U"], "0")
                if t["A"] == "1":
                    self.assertEqual(t["persistent"], "1")
            self.assertFalse(t["kind"] == "turn" and t["rank"] == "1")
        for z in table("cycles"):
            self.assertTrue(z["origin"] <= z["decision"] < z["sale"])
            if z["cover"]:
                self.assertTrue(z["sale"] <= z["signal"] < z["cover"])
        self.assertEqual(len(table("waves", asof=END)), 136)

    def test_holm(self):
        a = list(
            holm(
                [
                    {"arm": "A", "shares_p": 0.01, "nav_p": 0.011},
                    {"arm": "B", "shares_p": 0.1},
                ]
            )
        )
        self.assertEqual([x["holm"] for x in a], [0.04, 0.04, 0.2, 1.0])

    def test_known_case(self):
        u, b = [table("case", date=END, arm=arm)[0] for arm in ("U", "B")]
        self.assertEqual((u["gap"], u["pending"]), ("0", ""))
        self.assertEqual((b["gap"], b["pending"]), ("1", "buy"))
        z = table("signals", asof=END, origin="2026-12-16")[0]
        self.assertEqual((z["prev_neg"], z["recent_neg"], z["A"]), ("2", "5", "0"))


if __name__ == "__main__":
    folder, out = map(Path, sys.argv[1:])
    unittest.main(argv=[sys.argv[0]])

"""Boundary checks plus independent remeasurement with exact fractions."""

import json
import sys
import unittest
from fractions import Fraction as Q
from pathlib import Path
from study76 import old, prev, impact, gate, describe


class Boundaries(unittest.TestCase):
    def test_strict_inequality(self):
        self.assertEqual(gate(-1, 2, 1, 1)["A"], 0)
        self.assertEqual(gate(0, 1, 0, 1)["A"], 1)
        self.assertEqual(gate(-1, 0, 0, 1)["A"], 0)

    def test_unknown(self):
        self.assertEqual(gate(-1, 2, None, 1)["A"], 0)
        self.assertEqual(gate(1, -1, None, None)["A"], 1)
        self.assertIsNone(impact([{"L": 0}], "L")[3])

    def test_positive_return_is_not_negative_damage(self):
        rows = [
            dict(L=-1, ret=3, amount=100),
            dict(L=-2, ret=-2, amount=200),
            dict(L=5, ret=-7, amount=100),
        ]
        self.assertEqual(impact(rows, "L"), (2, 2, 2, 1))

    def test_repair_uses_only_observed_closes_and_reference(self):
        x = dict(L=-1, ret=-10, price=90, ref=100, location=0)
        y = dict(L=0, ret=12, price=50, ref=45, location=100)
        self.assertEqual(describe([x], "L")["L_eligible"], 0)
        self.assertEqual(describe([x, y], "L")["L_recovered"], 1)
        self.assertEqual(describe([x, dict(y, price=49)], "L")["L_recovered"], 0)


def read(name):
    return prev.read(out / (name + ".csv"))


class Evidence(unittest.TestCase):
    def test_day_ratios(self):
        def raw(name):
            t = json.loads(
                (folder / f"{old.REF}_{name}.json").read_text(), parse_float=Q
            )
            return {
                old.iso(x[1]): dict(zip(t["fields"], x, strict=True))
                for x in t["items"]
            }

        q = raw("daily")
        orders = raw("moneyflow")
        days = sorted(
            set(q)
            | set(json.loads((out / "audit.json").read_text())["input"]["suspensions"])
        )

        def net(day, k):
            sizes = {"L": ["lg"], "E": ["elg"], "C": ["lg", "elg"]}[k]
            return sum(
                orders[day]["buy_" + s + "_amount"]
                - orders[day]["sell_" + s + "_amount"]
                for s in sizes
            )

        def score(w, k):
            sell = [day for day in w if net(day, k) < 0]
            if not sell:
                return None
            p = sum(-1000 * net(day, k) / q[day]["amount"] for day in sell)
            d = sum(
                100 * max(0, 1 - q[day]["close"] / q[day]["pre_close"]) for day in sell
            )
            return d / p

        for z in read("features"):
            j = days.index(z["date"])
            w = days[j - 24 : j + 1]
            if len(w) < 25 or not set(w) <= q.keys():
                self.assertEqual(z["A"], z["M"])
                continue
            for k in ("E", "C", "L"):
                a, b = score(w[-5:], k), score(w[:20], k)
                for suffix, v in [("_I5", a), ("_I20", b)]:
                    if v is None:
                        self.assertEqual(z[k + suffix], "")
                    else:
                        self.assertAlmostEqual(
                            float(z[k + suffix]), float(v), delta=5.1e-8
                        )
            c = sum(net(d, "C") for d in w[-5:])
            e = sum(net(d, "E") for d in w[-5:])
            self.assertEqual(
                int(z["A"]),
                int(c > 0 or (e > 0 and a is not None and b is not None and a < b)),
            )

    def test_eligibility(self):
        for z in read("decisions_extended"):
            self.assertLessEqual(int(z["M"]), int(z["A"]))
            self.assertLessEqual(int(z["A"]), int(z["U"]))
            if z["A"] != z["M"]:
                self.assertEqual(z["signs"], "-+")
            for arm in ("U", "A", "late_A", "late_M"):
                self.assertEqual(
                    int(z[arm + "_change"]), int(z["t_change"]) if z[arm] == "0" else 0
                )

    def test_maturity(self):
        for x, y in zip(
            read("decisions_freeze"), read("decisions_extended"), strict=True
        ):
            for k in ("origin", "A", "U", "M", "L_I5", "L_I20", "decision"):
                self.assertEqual(x[k], y[k])
            if not x["maturity"]:
                self.assertTrue(y["maturity"])
                for k in ("t_change", "U_net", "A_change", "A_net"):
                    self.assertEqual(x[k], "")

    def test_nonanticipation(self):
        ev = {z["origin"]: z for z in read("decisions_extended")}
        for z in read("cycles"):
            if z["arm"] in ("A", "U", "late_A", "late_M"):
                self.assertEqual(ev[z["origin"]][z["arm"]], "0")
                self.assertTrue(z["origin"] <= z["decision"] < z["sale"])
                if z["cover"]:
                    self.assertTrue(z["sale"] <= z["buy_signal"] < z["cover"])

    def test_matched(self):
        choices = [z for z in read("matched_count") if z["scope"] == "T"]
        self.assertEqual(len(choices), 15)
        (picked,) = [z for z in choices if z["chosen"] == "1"]
        self.assertEqual(
            int(picked["shares"]),
            sum(int(z["A_change"]) - int(z["M_change"]) for z in read("decisions_pre")),
        )

    def test_restore(self):
        checks = [z for z in read("restore") if z["restored"] == "all"]
        self.assertEqual(len(checks), 6)
        for z in checks:
            self.assertEqual(z["matching_days"], z["total"])

    def test_drop_day(self):
        parts = read("days")
        for z in read("decisions_extended"):
            if z["available"] == "0":
                continue
            group = [x for x in parts if x["origin"] == z["origin"]]
            self.assertEqual(len(group), 5)
            self.assertEqual(
                int(z["A_flips"]), sum(x["without_A"] != z["A"] for x in group)
            )


if __name__ == "__main__":
    folder, out = map(Path, sys.argv[1:])
    unittest.main(argv=sys.argv[:1])

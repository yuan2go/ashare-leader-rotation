"""Run with the original R74 snapshots. No synthetic rows enter the reports."""

import json
import sys
import unittest
from fractions import Fraction
from pathlib import Path
from study75 import old, prev, feature, rule, quadrant


class Gate(unittest.TestCase):
    def test_zero_boundaries(self):
        self.assertFalse(rule(0, 2, 3))
        self.assertFalse(rule(1, 0, 0))
        self.assertEqual(quadrant(0, 0), "nonpositive_not_up")

    def test_one_condition_suffices(self):
        self.assertTrue(rule(0.1, -2, 0.01))
        self.assertTrue(rule(1, 2, -3))
        self.assertFalse(rule(0.1, -1, -1))

    def test_missing(self):
        z = feature([None] * 10)
        self.assertEqual((z["available"], z["Y"], z["M"], z["dE"]), (0, 0, 0, ""))

    def test_weighted(self):
        def row(amt, x):
            return dict(amount=amt, E=x, C=x, L=0, down=False)

        z = feature([row(100, 2)] * 5 + [row(100, -1)] * 4 + [row(600, 10)])
        self.assertAlmostEqual(z["E"], 0.6)
        self.assertAlmostEqual(z["dE"], -1.4)
        self.assertEqual((z["down_E"], z["flips"], z["M_flips"]), ("", 1, 1))


class Evidence(unittest.TestCase):
    def test_independent_flows(self):
        def get(api):
            t = json.loads(
                (folder / f"{old.REF}_{api}.json").read_bytes(), parse_float=Fraction
            )
            return {
                old.iso(x[1]): dict(zip(t["fields"], x, strict=True))
                for x in t["items"]
            }

        quotes = get("daily")
        amounts = get("moneyflow")
        days = sorted(
            set(quotes)
            | set(json.loads((out / "audit.json").read_text())["input"]["suspensions"])
        )

        def ratios(window):
            denom = sum(quotes[d]["amount"] for d in window)

            def diff(size):
                return (
                    1000
                    * sum(
                        amounts[d]["buy_" + size + "_amount"]
                        - amounts[d]["sell_" + size + "_amount"]
                        for d in window
                    )
                    / denom
                )

            return diff("lg"), diff("elg")

        for z in table("features"):
            i = days.index(z["date"])
            w = days[i - 9 : i + 1]
            ok = len(w) == 10 and set(w) <= quotes.keys()
            self.assertEqual(ok, bool(int(z["available"])))
            if not ok:
                continue
            l0, e0 = ratios(w[:5])
            l1, e1 = ratios(w[5:])
            for name, v in [
                ("L", l1),
                ("E", e1),
                ("C", l1 + e1),
                ("dC", l1 + e1 - l0 - e0),
                ("dL", l1 - l0),
                ("dE", e1 - e0),
            ]:
                self.assertAlmostEqual(float(z[name]), float(v), delta=5.1e-8)
            self.assertEqual(int(z["Y"]), int(l1 + e1 > 0 and (e1 > 0 or e1 > e0)))
            self.assertEqual(int(z["M"]), int(l1 + e1 > 0))

    def test_pairing_and_flags(self):
        for z in table("decisions_extended"):
            for arm in "MY":
                for col in ("change", "net"):
                    self.assertEqual(
                        float(z[arm + "_" + col]),
                        0 if int(z[arm]) else float(z["t_" + col]),
                    )
            self.assertEqual(
                int(z["M_improve"]), int(z["M"] == "1" and z["Ebetter"] == "1")
            )
            self.assertLessEqual(int(z["Y"]), int(z["M"]))

    def test_freeze(self):
        for before, after in zip(
            table("decisions_freeze"), table("decisions_extended"), strict=True
        ):
            for key in ["origin", "Y", "M", "C", "E", "dE", "decision"]:
                self.assertEqual(before[key], after[key])
            if not before["maturity"]:
                self.assertTrue(after["maturity"])
                for k in ("M_change", "Y_change", "t_change", "opportunity"):
                    self.assertEqual(before[k], "")

    def test_order_dates(self):
        signals = {z["origin"]: z for z in table("decisions_extended")}
        for z in table("cycles"):
            if z["arm"] not in "MY":
                continue
            v = signals[z["origin"]]
            self.assertEqual(v[z["arm"]], "0")
            self.assertTrue(z["origin"] <= z["decision"] < z["sale"])
            if z["cover"]:
                self.assertTrue(z["sale"] <= z["buy_signal"] < z["cover"])

    def test_drivers(self):
        self.assertEqual(len(table("drivers")), 6)
        for z in table("drivers"):
            self.assertEqual(z["after_omit"], "0")
            self.assertEqual(z["match_days"], z["days"])

    def test_account_identity(self):
        cases = {}
        for z in table("accounts"):
            k = (z["window"], z["start"], z["end"], z["scene"])
            if z["arm"] == "H":
                cases[k] = z
            self.assertEqual(
                int(z["shares"]) - int(cases[k]["shares"]), int(z["delta"])
            )
            self.assertAlmostEqual(
                float(z["nav"]) - float(cases[k]["nav"]), float(z["excess"]), places=2
            )
            if z["open_gap"] == "1":
                self.assertEqual(z["double"], "0")


def table(name):
    return prev.read(out / (name + ".csv"))


if __name__ == "__main__":
    folder, out = map(Path, sys.argv[1:])
    unittest.main(argv=sys.argv[:1])

"""Boundary cases plus independent calculations against the archived provider tables."""

import json
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path
from types import SimpleNamespace
from study74 import PEERS, REF, prev, iso, votes, window, gated


def bar(t=1, flow=1, delta=1, now=1):
    return dict(ret20=t, flow=flow, improve=delta, prior5=0, ret5=now)


class Votes(unittest.TestCase):
    def test_half(self):
        rows = [bar(), bar(), bar(-1, delta=-1), bar(0, delta=0)]
        x = votes(bar(now=2), rows)
        self.assertEqual((x["A"], x["F"], x["S"], x["X"]), (0, 0, 1, 0))

    def test_negative_but_improving(self):
        x = votes(bar(flow=-2), [bar(flow=-3)] * 3)
        self.assertEqual((x["positive"], x["F"], x["S"], x["X"]), (0, 1, 0, 1))

    def test_target_condition(self):
        x = votes(bar(delta=-1), [bar()] * 5)
        self.assertEqual((x["F"], x["score"], x["X"]), (0, 1, 0))

    def test_unknown(self):
        for own, n in [(None, 5), (bar(), 2)]:
            x = votes(own, [bar()] * n)
            self.assertEqual((x["score"], x["X"]), ("", 0))

    def test_gaps(self):
        bars = {k: (1, 100, 1) for k in range(21)}
        self.assertIsNone(window(bars, range(20)))
        self.assertEqual(window(bars, range(1, 21))["flow"], 1)
        bars[19] = (1, 100, None)
        self.assertIsNone(window(bars, range(1, 21)))
        del bars[19]
        self.assertIsNone(window(bars, range(1, 21)))

    def test_filter_at_origin(self):
        h = SimpleNamespace(dates=["a", "b"], sig={0: {"G": True}, 1: {"G": False}})
        g = gated(h, {"a": {"X": 1}, "b": {"X": 0}})
        self.assertTrue(h.sig[0]["G"])
        self.assertFalse(g.sig[0]["G"] or g.sig[1]["G"])


class Archive(unittest.TestCase):
    def test_components(self):
        # Independent 5/5/10 calendar blocks in decimal arithmetic.
        def data(c, api):
            t = json.loads((folder / f"{c}_{api}.json").read_text())
            return {
                iso(a[1]): list(map(lambda v: D(str(v)), a[2:])) for a in t["items"]
            }

        quotes = {c: data(c, "daily") for c in PEERS + [REF]}
        flows = {c: data(c, "moneyflow") for c in PEERS + [REF]}
        days = sorted(set.union(*(set(x) for x in quotes.values())))
        comp = {(z["date"], z["code"]): z for z in prev.read(out / "components.csv")}
        for z in prev.read(out / "features.csv"):
            day = z["date"]
            j = days.index(day)
            for c, q in quotes.items():
                w = days[j - 19 : j + 1] if j >= 19 else []
                if not w or not set(w) <= q.keys() or min(q) >= w[0]:
                    self.assertNotIn((day, c), comp)
                    continue

                def block(period):
                    a = b = D(0)
                    price = D(1)
                    for t in period:
                        _, _, _, close, ref, _, amount = q[t]
                        price *= close / ref
                        buy, sell, bigbuy, bigsell = flows[c][t]
                        a += buy + bigbuy - sell - bigsell
                        b += amount
                    return float(100 * (price - 1)), float(a * 1000 / b)

                ret, flow = block(w[15:])
                past, prior = block(w[10:15])
                for key, val in zip(
                    ("ret20", "ret5", "prior5", "flow", "improve"),
                    (block(w)[0], ret, past, flow, flow - prior),
                    strict=True,
                ):
                    self.assertAlmostEqual(
                        float(comp[day, c][key]), val, delta=0.000000051
                    )

    def test_orders(self):
        scores = {
            x["origin"]: x["X"] for x in prev.read(out / "decisions_extended.csv")
        }
        for z in prev.read(out / "cycles.csv"):
            if z["arm"] == "X":
                self.assertEqual(scores[z["origin"]], "0")
                self.assertTrue(z["origin"] <= z["decision"] < z["sale"])
                if z["cover"]:
                    self.assertTrue(z["sale"] <= z["buy_signal"] < z["cover"])

    def test_boundary(self):
        a = prev.read(out / "decisions_freeze.csv")[-1]
        b = prev.read(out / "decisions_extended.csv")[-1]
        self.assertEqual(a["origin"], b["origin"])
        self.assertFalse(a["maturity"] or a["x_change"])
        self.assertTrue(b["maturity"])


if __name__ == "__main__":
    folder, out = map(Path, sys.argv[1:])
    unittest.main(argv=sys.argv[:1])

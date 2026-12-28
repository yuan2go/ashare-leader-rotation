"""Run with R79 folder, private peer folder and R80 report folder."""

import csv
import sys
import unittest
from pathlib import Path
from statistics import mean

import numpy as np
from book80 import half, size
from input80 import CUT, END, SCENES, prepare, score
from inputs79 import s
from rules79 import compile_rules, windows
from stats80 import balance, probabilities, strata


def table(name, **keys):
    with (report / (name + ".csv")).open(encoding="utf8") as f:
        return [r for r in csv.DictReader(f) if all(r[k] == v for k, v in keys.items())]


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packs, cls.fixed, cls.scores, _, _ = prepare(old, group)
        cls.h = cls.packs[CUT].h

    def test_anchors(self):
        self.assertEqual(len(table("waves")), 136)
        self.assertEqual(len(table("waves", role="no_R")), 23)
        self.assertEqual(len(table("waves", fixed="1")), 86)
        self.assertEqual(len(table("events")), 430)
        self.assertEqual(
            {
                (v["wave"], v["scene"], v["origin"], v["sale"], v["cover"])
                for v in self.fixed
            },
            {
                (v["wave"], v["scene"], v["origin"], v["sale"], v["cover"])
                for v in table("events")
            },
        )

    def test_signal_clock(self):
        cal = list(range(11))
        own = {i: 0.98 for i in cal}
        other = [{i: 0.99 for i in cal} for _ in range(5)]
        trades = {i: {"C": -1, "E": -1} for i in cal}
        one = score(9, cal, own, other, trades, {7})
        self.assertEqual((one["D"], one["clean"], one["late"]), (3, 1.5, 1.5))
        trades[10] = {"C": 1000, "E": 1000}
        own[10] = 2
        for q in other:
            q[10] = 2
        self.assertEqual(score(9, cal, own, other, trades, {7}), one)
        self.assertEqual(score(9, cal, own, other[:2], trades, set())["D"], 1.5)
        self.assertTrue(half(1.5))
        self.assertEqual(size(11500, False), 2800)

    def test_direct_ledger(self):
        # Independent R78 wallet. At a quarter use a separate 5k sleeve that sells half.
        h = self.h
        for z in table("events"):
            j = h.idx[z["sale"]]
            k = h.idx[z["origin"]]
            for arm, n in (("B", 10000), ("Q", 5000)):
                _, (leg,), path, _ = s.replay(
                    h, j, h.idx[CUT], "U", z["scene"], seed=(n, 0, k, k)
                )
                _, held = s.base.last.passive(h, n, 0, j, j + 20)
                self.assertEqual(leg["cover"], z["cover"])
                self.assertEqual(leg["change"], int(z[arm + "_shares"]))
                self.assertAlmostEqual(
                    (path[20][2] - held) / 100, float(z[arm + "_nav"]), delta=0.03
                )
                self.assertGreaterEqual(
                    float(z[arm + "_max_short"]), float(z[arm + "_loss"])
                )
                self.assertGreaterEqual(
                    float(z[arm + "_max_pct"]), float(z[arm + "_actual_pct"])
                )
                self.assertEqual(
                    int(z[arm + "_severe"]), float(z[arm + "_actual_pct"]) > 10
                )

    def test_equal_exposure(self):
        for scene in SCENES:
            rows = table("events", scene=scene)
            prices = [
                s.e.open_price(
                    self.h.rows[self.h.idx[z["sale"]]], True, s.timing(scene)[0]
                )
                for z in rows
            ]
            for name in ("M", "N"):
                diff = [(float(z[name]) - int(z["full"])) * 2500 for z in rows]
                self.assertAlmostEqual(sum(diff), 0, delta=0.0001)
                self.assertAlmostEqual(
                    sum(u * int(z["days"]) for u, z in zip(diff, rows)), 0, delta=0.001
                )
                if name == "M":
                    for i, z in enumerate(rows):
                        avg = mean(
                            int(y["full"]) for y in rows if y["days"] == z["days"]
                        )
                        self.assertAlmostEqual(avg, float(z["M"]))
                else:
                    for p in (0, 1):
                        self.assertAlmostEqual(
                            sum(
                                v * u / 100 * int(z["days"]) ** p
                                for u, v, z in zip(diff, prices, rows)
                            ),
                            0,
                            delta=0.01,
                        )
                for k in ("shares", "nav"):
                    expectation = sum(
                        float(z[name]) * float(z["B_" + k])
                        + (1 - float(z[name])) * float(z["Q_" + k])
                        for z in rows
                    )
                    self.assertAlmostEqual(
                        expectation,
                        float(table("exposure", arm=name, scene=scene)[0][k]),
                        delta=0.01,
                    )

    def test_assignment_edges(self):
        d = np.array([1.0, 2.0, 3.0, 4.0])
        price = np.array([1.0, 1.0, 1.0, 1.0])
        x = np.array([0.0, 1.0, 0.0, 1.0])
        np.testing.assert_allclose(probabilities(np.ones((1, 4)), x, strata(d))[0], x)
        q = balance(d, price, x)
        self.assertAlmostEqual(q.sum(), x.sum())
        self.assertAlmostEqual(q @ d, x @ d)

    def test_discrimination(self):
        obs = table("events", scene="base")
        for label, sgn in (("deep", 1), ("fast", -1), ("B_severe", -1)):
            pairs = [
                sgn * (float(x["D"]) - float(y["D"]))
                for x in obs
                for y in obs
                if int(x[label]) and not int(y[label])
            ]
            truth = mean(1 if v > 0 else 0 if v < 0 else 0.5 for v in pairs)
            self.assertAlmostEqual(
                truth, float(table("tests", metric=label, scene="base")[0]["estimate"])
            )
        tests = sorted(table("tests", scene="base"), key=lambda x: float(x["wave_p"]))
        self.assertEqual(len(tests), 5)
        prev = 0
        for i, v in enumerate(tests):
            prev = max(prev, min(1, (5 - i) * float(v["wave_p"])))
            self.assertAlmostEqual(prev, float(v["holm"]))

    def test_truncated_signals(self):
        from inputs79 import load

        rows, cal, bars, bad, _ = load(old)
        f = windows(cal, bars, bad)
        for v in table("events", scene="base"):
            t = v["origin"]
            h = compile_rules(rows, f, t)
            self.assertTrue(h.events[h.h.idx[t]]["B"])
            self.assertEqual(h.events[h.h.idx[t]]["decision"], t)
        self.assertEqual(table("case", date=END, arm="D")[0]["pending"], "buy")
        self.assertFalse(table("events", wave="136"))

    def test_no_forward_observations(self):
        for z in table("events"):
            self.assertTrue(z["origin"] < z["sale"] <= z["trigger"] < z["cover"] <= CUT)
            self.assertTrue(z["mature"] <= CUT)
            for arm in ("B", "Q"):
                for tag in ("worst_day", "ratio_day"):
                    day = z[arm + "_" + tag]
                    self.assertTrue(not day or z["sale"] < day <= z["cover"])


if __name__ == "__main__":
    old, group, report = map(Path, sys.argv[1:])
    unittest.main(argv=[sys.argv[0]])

"""R73 synthetic boundaries and generated ledger checks."""

import unittest
import study73 as s
from test71 import history


def sample(*origins):
    h = history(*origins)
    h.estimate = lambda *a: dict(
        asof=h.dates[a[2]], fixed=1, ratio=1, stop=1, gap_pct=6
    )
    return h


class Decisions(unittest.TestCase):
    def test_thresholds_and_unknown_quote(self):
        self.assertFalse(s.hit(""))
        self.assertFalse(s.hit(-1.999))
        self.assertTrue(s.hit(-2))
        self.assertFalse(s.emergency(5, 100, 100))
        self.assertFalse(s.emergency(4.999, 101, 100))
        self.assertTrue(s.emergency(5, 101, 100))

    def test_unit_per_share_and_split(self):
        bars = history().rows
        h = s.History.__new__(s.History)
        h.rows = bars
        h.paths = lambda *a: (True, [(10000, 11000, True, 0)] * 10)
        initial = h.per_share(0, 1, 1, 2)[0][0]
        self.assertAlmostEqual(
            initial[0], 100 * ((9998 * (1 - 0.00025 - 0.0005)) / (10002 * 1.00025) - 1)
        )
        bars[2]["bonus"] = 1
        after = h.per_share(0, 1, 2, 2)[0][0]
        self.assertAlmostEqual(after[0] + 100, (initial[0] + 100) / 2)
        self.assertAlmostEqual(after[1] + 100, (initial[1] + 100) / 2)

    def test_guard_only_for_resale(self):
        h = sample(2)
        h.estimate = lambda *a: dict(fixed=1, ratio=0, stop=1)
        self.assertEqual(s.replay(h, 0, 30, "C")[1][0]["why"], "expiry")
        self.assertEqual(s.replay(h, 0, 30, "E")[1][1]["protection"], 1)
        self.assertEqual(s.replay(h, 0, 30, "B")[1][1]["why"], "expiry")

    def test_original_target_precedes_guard(self):
        h = sample(2)
        h.rows[3].update(px=97, close=97)
        leg = s.replay(h, 0, 30, "C")[1][1]
        self.assertEqual(
            (leg["why"], leg["parent"], leg["protection"]), ("pull", h.dates[0], 0)
        )

    def test_cross_release_and_blocked_auction(self):
        h = sample(2)
        h.rows[2].update(px=96, close=96)
        h.rows[4].update(open=110, op=110)
        leg = s.replay(h, 0, 30, "C")[1][1]
        self.assertEqual((leg["protection"], leg["cover"]), (1, h.dates[5]))
        self.assertEqual(s.replay(h, 0, 30, "R")[1][1]["cover"], h.dates[23])

    def test_t2_and_incomplete_guard(self):
        h = sample(4)
        rec, legs, *_ = s.replay(h, 0, 7, "C", "T2")
        self.assertEqual((rec["open_gap"], legs[1]["cover"]), (1, ""))
        self.assertEqual(s.replay(h, 0, 9, "C", "T2")[1][1]["cover"], h.dates[8])

    def test_cash_and_bonus_match_passive_local(self):
        h = sample(2)
        h.rows[7].update(px=96, close=96, bonus=0.5, div=0.35)
        h.rows[8].update(open=65, upper=70, lower=60)
        a, legs, path, *_ = s.replay(h, 0, 23, "C")
        b = s.replay(h, 0, 23, "R")[0]
        z = s.guard_case(h, 0, 23, path, legs[1], "base")
        self.assertEqual(z["gain"], a["shares"] - b["shares"])
        self.assertAlmostEqual(z["nav_gain"], a["nav"] - b["nav"], places=2)
        self.assertEqual(s.guard_case(h, 0, 22, path, legs[1], "base")["gain"], "")

    def test_budget_does_not_leak(self):
        h = sample()
        a = s.replay(h, 0, 25, "C", capital=s.CAP * 2)[0]
        b = s.replay(h, 0, 25, "C")[0]
        self.assertGreater(a["shares"], b["shares"])
        self.assertEqual(s.prev.CAP, s.CAP)


if __name__ == "__main__":
    unittest.main()

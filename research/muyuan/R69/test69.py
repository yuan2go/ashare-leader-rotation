"""Boundary checks for R69. These synthetic rows are never part of the study."""

import unittest
from datetime import date, timedelta

import study69 as study


def bars(closes):
    series = [100] + closes + [100] * 23
    return [
        dict(
            date=(date(2025, 1, 1) + timedelta(days=i)).isoformat(),
            open=100,
            close=c,
            op=100,
            px=c,
            bonus=0,
            div=0,
            upper=110,
            lower=90,
            opened=True,
        )
        for i, c in enumerate(series)
    ]


def leg(rows, arm, scene="base", b=22):
    return study.simulate(
        rows, {0: dict(G=True, strong=False)}, 0, b, arm, scene, isolated=True
    )[1][0]


class Timing(unittest.TestCase):
    def test_fifth_day_inclusive(self):
        rows = bars([100, 102, 101, 101, 103])
        self.assertEqual(study.week(rows[:5], 1), "pending")
        self.assertEqual(study.week(rows, 1), "A")
        self.assertEqual(leg(rows, "F", b=5)["cover"], "")
        self.assertEqual(leg(rows, "F")["cover"], rows[6]["date"])
        self.assertEqual(leg(rows, "L")["half_day"], rows[6]["date"])

    def test_one_dip_rejects_chase(self):
        rows = bars([103, 99, 101, 103, 104, 106])
        self.assertEqual(study.week(rows, 1), "B")
        for arm in ("C", "F", "L"):
            self.assertEqual(leg(rows, arm), leg(rows, "T"))
        self.assertEqual(leg(rows, "J")["cover"], rows[6]["date"])

    def test_fifth_day_target_takes_priority(self):
        rows = bars([102, 101, 104, 103, 97, 107])
        for arm in ("J", "F", "C", "L"):
            trade = leg(rows, arm)
            self.assertEqual(
                (trade["why"], trade["cover"], trade["partial"]),
                ("pull", rows[6]["date"], 0),
            )

    def test_strict_breakout_and_cancellation(self):
        rows = bars([102, 103, 102, 101, 104, 104, 105, 106, 96])
        trade = leg(rows, "C")
        self.assertEqual(trade["half_day"], rows[8]["date"])
        self.assertEqual(trade["cover"], rows[10]["date"])
        self.assertGreater(trade["partial"], 0)
        rows[6].update(px=99, close=99)
        self.assertEqual(leg(rows, "C"), leg(rows, "T"))

    def test_delay_and_blocked_recovery(self):
        rows = bars([100, 101, 102, 103, 104, 105, 106, 96])
        rows[8].update(open=110, op=110)
        trade = leg(rows, "C", "T2")
        self.assertEqual(trade["sale"], rows[2]["date"])
        self.assertEqual(trade["half_day"], rows[9]["date"])
        self.assertEqual(trade["cover"], rows[10]["date"])
        self.assertEqual(leg(rows, "F", "T2")["cover"], rows[9]["date"])


if __name__ == "__main__":
    unittest.main()

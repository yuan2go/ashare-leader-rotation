"""Isolated clock tests. Synthetic bars do not enter the reports."""

import unittest
from datetime import date, timedelta
from types import SimpleNamespace

from study71 import replay


def history(*origins):
    dates = [(date(2025, 1, 1) + timedelta(days=i)).isoformat() for i in range(50)]
    return SimpleNamespace(
        dates=dates,
        idx={d: i for i, d in enumerate(dates)},
        rows=[
            dict(
                date=d,
                open=100,
                op=100,
                px=100,
                close=100,
                bonus=0,
                div=0,
                upper=110,
                lower=90,
                opened=True,
            )
            for d in dates
        ],
        sig={i: dict(G=True, strong=False, spread=None) for i in (0, *origins)},
        value=lambda *args: {"chase": 1},
    )


class Reentry(unittest.TestCase):
    def test_chase_day_block_no_queue_and_release_close(self):
        h = history(2, 3, 4)
        h.rows[3].update(px=97, close=97)
        _, legs, _, blocked, _ = replay(h, 0, 7, "L")
        self.assertEqual(blocked, [(h.dates[0], h.dates[j]) for j in (2, 3)])
        self.assertEqual(legs[0]["release"], h.dates[4])
        self.assertEqual(legs[0]["locked_days"], 2)
        self.assertEqual(legs[1]["origin"], h.dates[4])
        self.assertEqual(legs[1]["sale"], h.dates[5])
        del h.sig[4]
        self.assertEqual(len(replay(h, 0, 7, "L")[1]), 1)

    def test_limit_at_shadow_open(self):
        h = history(4, 5)
        h.rows[3].update(px=96, close=96)
        h.rows[4].update(open=110, op=110)
        rec, legs, _, blocked, _ = replay(h, 0, 6, "L")
        self.assertEqual(legs[0]["release"], h.dates[5])
        self.assertEqual(legs[1]["sale"], h.dates[6])
        self.assertEqual(len(blocked), 1)
        self.assertEqual(rec["blocks"], 0)
        self.assertEqual(replay(h, 0, 6, "T")[0]["blocks"], 1)

    def test_t2_shadow_keeps_advancing_during_real_order(self):
        h = history(4, 5)
        h.rows[3].update(px=97, close=97)
        _, legs, _, blocked, _ = replay(h, 0, 8, "L", "T2")
        self.assertEqual(
            [legs[0][k] for k in ("sale", "cover", "shadow_signal", "release")],
            [h.dates[i] for i in (2, 4, 3, 5)],
        )
        self.assertEqual(len(blocked), 1)
        self.assertEqual(legs[1]["sale"], h.dates[7])

    def test_expiry_and_open_ended_lock(self):
        h = history(20, 21)
        rec, legs, path, _, _ = replay(h, 0, 20, "L")
        self.assertEqual(
            (rec["locked"], rec["open_gap"], legs[0]["release"]), (1, 0, "")
        )
        _, legs, full, _, _ = replay(h, 0, 22, "L")
        self.assertEqual(full[:21], path)
        self.assertEqual(
            (legs[0]["release"], legs[0]["locked_days"]), (h.dates[21], 19)
        )
        self.assertEqual(legs[1]["sale"], h.dates[22])

    def test_regular_target_beats_chase(self):
        h = history(2)
        h.rows[1].update(px=97, close=97)
        _, legs, _, blocked, _ = replay(h, 0, 5, "L")
        self.assertEqual((legs[0]["why"], legs[0]["locked_days"]), ("pull", 0))
        self.assertEqual(legs[1]["sale"], h.dates[3])
        self.assertFalse(blocked)

    def test_skip_one_lock_only(self):
        h = history(2, 4)
        _, legs, _, blocked, _ = replay(h, 0, 6, "L", bypass=h.dates[0])
        self.assertEqual(len(legs), 2)
        self.assertEqual(blocked, [(h.dates[2], h.dates[4])])
        self.assertEqual(len(replay(h, 0, 6, "V")[1]), 3)

    def test_unfinished_resale_not_mature(self):
        h = history(20)
        h.value = lambda o, *args: {"chase": int(o == 0)}
        self.assertIsNone(replay(h, 0, 21, "V", seed=0)[-1])
        self.assertEqual(replay(h, 0, 41, "V", seed=0)[-1], 41)
        self.assertEqual(replay(h, 0, 41, "L", seed=0)[-1], 21)

    def test_no_phantom_fill_or_dividend(self):
        h = history()
        h.rows[5].update(bonus=0.5, div=0.75)
        a = replay(h, 0, 24, "L")
        b = replay(h, 0, 24, "V")
        self.assertEqual(a[2], b[2])
        self.assertEqual(a[0]["dividends"], a[2][3][0] * 0.75)
        self.assertEqual(a[0]["fees"], b[0]["fees"])


if __name__ == "__main__":
    unittest.main()

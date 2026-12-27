"""Synthetic clock boundaries and independent checks of local replays."""

import unittest
import study72 as s
from test71 import history


def sample(*origins):
    h = history(*origins)
    h.value = lambda *args: dict(chase=1, edge=-110.0)
    return h


class Rules(unittest.TestCase):
    def test_chase_once_then_own_target_and_reset(self):
        h = sample(2, 4, 6)
        h.rows[5].update(px=96, close=96)
        _, legs, _, _, _ = s.replay(h, 0, 10, "B")
        self.assertEqual([x["origin"] for x in legs], [h.dates[t] for t in (0, 2, 6)])
        self.assertEqual([x["why"] for x in legs], ["risk", "pull", "risk"])
        self.assertEqual(legs[1]["denied"], h.dates[3])
        self.assertEqual(legs[1]["cover"], h.dates[6])
        self.assertEqual(legs[2]["parent"], "")

    def test_origin_before_release_binds_after_confirmation(self):
        h = sample(7)
        h.rows[6].update(px=105, close=105)
        h.rows[7].update(px=101, close=101)
        h.sig[7].update(strong=True, peak=6)
        h.rows[8].update(px=96, close=96)
        legs = s.replay(h, 0, 35, "B")[1]
        self.assertEqual(legs[0]["release"], h.dates[9])
        self.assertEqual(legs[1]["sale"], h.dates[9])
        self.assertEqual(legs[1]["cover"], h.dates[29])
        self.assertEqual(legs[1]["why"], "expiry")

    def test_release_open_eligible_unless_limit(self):
        h = sample(4)
        h.rows[3].update(px=97, close=97)
        self.assertEqual(s.replay(h, 0, 29, "B")[1][1]["why"], "risk")
        h.rows[4].update(open=110, op=110)
        self.assertEqual(s.replay(h, 0, 29, "B")[1][1]["why"], "expiry")

    def test_early_pull_and_lag(self):
        h = sample(4)
        h.rows[6].update(px=96, close=96)
        z = s.replay(h, 0, 29, "B", "T2")[1][1]
        self.assertEqual(
            (z["sale"], z["cover"], z["denied"]), (h.dates[6], h.dates[8], "")
        )
        self.assertEqual(z["parent"], h.dates[0])

    def test_no_lookahead_when_pending(self):
        h = sample(2)
        small = s.replay(h, 0, 10, "B")
        self.assertEqual(small[0]["open_gap"], 1)
        self.assertEqual(small[1][1]["release"], "")
        h.rows[11].update(px=94, close=94)
        full = s.replay(h, 0, 38, "B")
        self.assertEqual(full[2][:11], small[2])
        self.assertEqual(full[1][1]["cover"], h.dates[12])

    def test_same_wallet_matches_no_further_trades(self):
        h = sample(2)
        h.rows[4].update(open=105, op=105)
        h.rows[8].update(div=0.8, bonus=0.5, px=96)
        h.rows[9].update(open=65, op=97.5, lower=60, upper=70)
        _, legs, path, _, _ = s.replay(h, 0, 23, "B")
        row = s.local(h, path, 0, 23, legs[1], "base")
        free = s.replay(h, 0, 23, "B", allow=2)[0]
        wait = s.replay(h, 0, 23, "B")[0]
        self.assertEqual(row["gain"], wait["shares"] - free["shares"])
        self.assertAlmostEqual(row["nav_gain"], wait["nav"] - free["nav"], places=2)
        self.assertIsNone(s.local(h, path, 0, 22, legs[1], "base"))

    def test_strict_label_needs_full_20_no_higher_close(self):
        h = sample()
        h.rows[1]["px"] = 95
        self.assertEqual(s.strict(h.rows[:20], 0, 100), "")
        self.assertEqual(s.strict(h.rows, 0, 100), 1)
        h.rows[20]["px"] = 100.01
        self.assertEqual(s.strict(h.rows, 0, 100), 0)
        self.assertEqual(s.strict(h.rows, 1, 101), 0)

    def test_no_mutation_of_cached_quote(self):
        h = sample(2)
        quote = dict(chase=1, edge=-100)
        h.value = lambda *a: quote
        s.replay(h, 0, 27, "B")
        self.assertEqual(quote, dict(chase=1, edge=-100))
        self.assertEqual(s.replay(h, 0, 27, "V")[1][1]["why"], "risk")


if __name__ == "__main__":
    unittest.main()

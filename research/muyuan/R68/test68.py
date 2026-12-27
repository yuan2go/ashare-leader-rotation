"""Synthetic checks only for the new R68 timing and ledger rules."""

import unittest
from datetime import date, timedelta

from study68 import actual, e, simulate, threshold


def bars():
    return [
        dict(
            date=(date(2025, 1, 1) + timedelta(days=j)).isoformat(),
            open=40,
            close=40,
            op=40,
            px=40,
            div=0,
            bonus=0,
            upper=44,
            lower=36,
            opened=True,
        )
        for j in range(23)
    ]


class Checks(unittest.TestCase):
    def test_maturity_and_day_20(self):
        rows = bars()
        rows[21].update(open=38, op=38)
        self.assertEqual(actual(rows[:21], 0)["hit"], "")
        x = actual(rows, 0)
        self.assertEqual(
            (x["observed"], x["first_lot"], x["lot_days"], x["hit"]),
            (20, rows[21]["date"], 1, 1),
        )
        self.assertEqual(x["pull"], 0)
        self.assertEqual(x["t_day"], x["maturity"])

    def test_price_boundary(self):
        day = "2026-07-09"
        for n in (2500, 6500):
            p = threshold(n, 23623869, day)

            def size(v):
                cost = e.open_price(dict(open=v, upper=None), False, 2)
                return e.can_buy(cost, 23623869, day)

            self.assertGreaterEqual(size(p), n)
            self.assertLess(size(p + 0.01), n)

    def test_pending_partial_and_final(self):
        rows = bars()
        for j, c in [(2, 41), (3, 42), (4, 38)]:
            rows[j].update(px=c, close=c)
        sig = {0: dict(G=True, strong=False)}
        gate = {(0, 0): True}

        def run():
            return simulate(rows, sig, gate, 0, 10, "U", "T2", isolated=True)

        z, legs, _ = run()
        (leg,) = legs
        self.assertEqual(
            (leg["half_day"], leg["cover"]), (rows[5]["date"], rows[6]["date"])
        )
        self.assertEqual(z["shares"] - 10000, leg["change"])
        rows[5].update(open=44, op=44)
        z, legs, _ = run()
        self.assertEqual(z["blocks"], 1)
        self.assertEqual(legs[0]["half_day"], legs[0]["cover"])
        gate[0, 0] = False
        self.assertEqual(run()[1], [])

    def test_split_and_dividend_after_partial(self):
        rows = bars()
        rows[1].update(close=41, px=41)
        rows[2].update(close=42, px=42)
        rows[4].update(
            open=19.5, close=19, bonus=1, div=1, px=38, op=40, upper=21.45, lower=17.55
        )
        rows[5].update(open=19, close=19, op=38, px=38, upper=20.9, lower=17.1)
        z, legs, path = simulate(
            rows, {0: dict(G=True, strong=False)}, {}, 0, 5, "K", isolated=True
        )
        (leg,) = legs
        self.assertGreater(leg["partial"], 0)
        self.assertEqual(leg["change"], z["shares"] - 20000)
        self.assertEqual(z["dividends"], 5000 + leg["partial"])
        self.assertEqual(z["dividends"], (path[-1][1] - path[-1][3]) / 100)


if __name__ == "__main__":
    unittest.main()

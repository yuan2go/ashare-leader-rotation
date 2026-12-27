"""R70 boundary fixtures and prefix checks on the archived research output."""

import csv
import unittest
from datetime import date, timedelta
from types import SimpleNamespace

import study70 as st


class Pricing(unittest.TestCase):
    def test_veto_needs_both_conditions(self):
        for strong, spread, expected in [
            (True, None, False),
            (True, 0, True),
            (True, -0.1, True),
            (False, -0.1, False),
            (True, 0.01, False),
        ]:
            self.assertEqual(st.protect(dict(strong=strong, spread=spread)), expected)

    def test_lot_threshold_and_insufficient_cases(self):
        pairs = [(-500, -600, True)] * 10
        self.assertEqual(st.distribution(pairs)["chase"], 1)
        self.assertEqual(st.distribution(pairs[:9])["edge"], "")
        self.assertEqual(st.distribution([(0, -200, False)] * 10)["edge"], "")
        self.assertEqual(st.distribution(pairs[:9] + [(0, 0, True)])["chase"], 0)

    def test_joint_tail_shrinkage(self):
        pairs = [(0, 100, True)] * 4 + [(0, -300, False)] * 12
        # Equal weight to the same state and the entire library.
        q = st.distribution(pairs)
        self.assertAlmostEqual(q["upside"], 62.5)
        self.assertAlmostEqual(q["downside"], 112.5)
        self.assertAlmostEqual(q["edge"], -50)
        self.assertAlmostEqual(q["pool_edge"], -200)
        self.assertAlmostEqual(q["tail"], 300)
        self.assertAlmostEqual(st.tail([(-500, 0.02), (-100, 0.98)]), 180)

    def test_maturity_and_rebased_target(self):
        h = st.History.__new__(st.History)
        h.donors = {}
        h.ids = {29: (4, 1)}
        h.library = [(1, 1), (2, 10), (3, 9), (4, 0)]
        h.rows = [dict(op=100, px=100, close=100) for _ in range(31)]
        h.rows[9]["px"] = 97  # Already touched the target.
        h.rows[2].update(op=101, px=96)  # This dip cannot trigger from 105.
        h.rows[3].update(op=98, px=92)
        h.rows[4]["op"] = 94
        h.rows[30].update(px=105, close=105)
        # j=10 matures today and j=0 belongs to this wave. Only j=1 is usable.
        self.assertEqual(h.paths(29, 30, 30), (True, [(10605, 9870, True, 1)]))
        h.donors.clear()
        h.rows[30].update(px=100, close=100)
        self.assertEqual(h.paths(29, 30, 30), (True, [(10100, 9800, True, 1)]))

    def test_next_open_and_target_priority(self):
        bars = [
            dict(
                date=(date(2025, 1, 1) + timedelta(days=i)).isoformat(),
                open=100,
                close=100,
                op=100,
                px=100,
                bonus=0,
                div=0,
                upper=110,
                lower=90,
                opened=True,
            )
            for i in range(24)
        ]
        h = SimpleNamespace(
            rows=bars,
            dates=[x["date"] for x in bars],
            sig={0: dict(G=True, strong=False)},
            value=lambda *a: dict(chase=1),
        )

        def leg(scene="base"):
            return st.simulate(h, 0, 23, "U", scene, isolated=0)[1][0]

        self.assertEqual(leg()["cover"], h.dates[2])
        self.assertEqual(leg("T2")["cover"], h.dates[4])
        bars[1].update(px=97, close=97)
        self.assertEqual(leg()["why"], "pull")
        self.assertEqual(leg()["cover"], h.dates[2])

    def test_archived_prefix_predictions(self):
        def read(phase):
            with (st.HERE / "report" / f"pricing_{phase}.csv").open() as f:
                for row in csv.DictReader(f):
                    yield {
                        k: v
                        for k, v in row.items()
                        if k
                        not in (
                            "real_open",
                            "actual_now",
                            "actual_wait",
                            "actual_edge",
                            "maturity",
                        )
                    }

        full = list(read("extended"))
        for phase, cut in [("pre", st.CUT), ("freeze", st.r.FREEZE)]:
            prefix = list(read(phase))
            self.assertTrue(prefix)
            self.assertEqual(prefix, [x for x in full if x["asof"] <= cut])


if __name__ == "__main__":
    unittest.main()

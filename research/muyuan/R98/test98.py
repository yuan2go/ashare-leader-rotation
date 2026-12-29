"""Synthetic time and action invariants. Optional full local regression."""

import json
import sys
import unittest
from pathlib import Path

import data98 as d
import numpy as np
import pandas as pd
from book98 import calls, policy
from fit98 import fold_ids
from report98 import counts
from score98 import alarms, holm, independent

ROOT = Path(sys.argv.pop()) if len(sys.argv) > 1 else None


def fixture():
    n = 83
    x = np.arange(n)
    c = 100.0 + np.cos(x) * 0.5
    c[30:38] = [104, 106, 109, 111, 113, 114, 115, 112]
    c[38:44] = [107, 107, 113, 110, 102, 96]
    return pd.DataFrame(
        {
            "i": x,
            "dt": pd.date_range("2022-01-01", periods=n).strftime("%Y-%m-%d"),
            "close": c,
            "open": c - 0.1,
            "blocked": False,
            "can_sell": True,
            "eligible": True,
            "industry": 0.001,
            "sw": "A",
        }
    )


class Clock(unittest.TestCase):
    def test_prefix(self):
        g = fixture()
        for end in [31, 32, 35, 36, 39, 40, 44, 62, 74]:

            def orders(a):
                s, _, _, x, y = d.shadow(a, 30, len(a))
                return policy(s, len(a), x, y, {30: 1, 35: 0, 38: 0}, True, True, True)

            self.assertEqual(
                orders(g.iloc[:end]), {j: v for j, v in orders(g).items() if j < end}
            )
            pd.testing.assert_frame_equal(
                d.features(g.iloc[:end]), d.features(g).iloc[:end]
            )

    def test_label_shift(self):
        g = fixture()

        def get(end):
            return d.opportunities(g, 30, end, [(30, True, 38)], "a", "ORIG", "group")

        self.assertEqual(get(50)[0]["truth"], "pending")
        self.assertEqual(get(51)[0]["ready"], 50)
        self.assertEqual(get(56)[1]["ready"], 55)
        self.assertTrue(np.isnan(get(58)[2]["ready"]))
        self.assertEqual(get(59)[2]["ready"], 58)
        a = get(83)
        g.loc[40:, "close"] += 50
        b = get(83)
        for left, right in zip(a, b):
            for col in d.BASE + d.MORE + d.IND:
                self.assertAlmostEqual(left[col], right[col])

    def test_only_full(self):
        g = fixture()
        s, e, _b, x, y = d.shadow(g, 30, len(g))
        self.assertEqual(s[0], (30, True, 38))
        self.assertEqual(
            d.ledger.trace(g, None, 30, len(g), e, "normal")[2][0]["entry"],
            g.dt.iat[31],
        )
        for variant in [True, False]:
            p = policy(
                s,
                len(g),
                x,
                y,
                {30: variant, 35: variant, 38: variant},
                True,
                True,
                True,
            )
            self.assertTrue(all(v[0] in [0, 1] for v in p.values()))
            self.assertEqual(30 in p, variant)

    def test_c5_or_late(self):
        x = np.zeros(60, bool)
        z = x.copy()
        x[[38, 41]] = True
        z[41] = True
        seq = [(30, True, 38)]
        p = policy(seq, 60, x, z, {35: 0, 38: 0}, True, True, True)
        self.assertEqual(p[35][0], 0)
        self.assertNotIn(38, p)
        self.assertEqual(p[41][0], 0)
        z[38] = True
        self.assertEqual(policy(seq, 60, x, z, {38: 0}, True, True, True)[38][0], 0)
        self.assertEqual(policy(seq, 60, x, z, {}, True, True, True)[30][0], 1)

    def test_held_groups(self):
        g = pd.DataFrame(
            {
                "pool": ["MY", "ORIG", "EXT59"],
                "sector": ["A", "B", "C"],
                "year": [2026] * 3,
                "sw": ["x", "y", "y"],
            }
        )
        f = fold_ids(
            g,
            np.arange(3),
            {"养殖": {"a"}, "B": {"b"}},
            {2026: {"x": {"p"}, "y": {"q"}}},
        )
        for (_, ban), rows in f.items():
            self.assertIn(d.L.MY, ban)
            for row in rows:
                self.assertTrue([{"a", "p"}, {"b", "q"}, {"q"}][row] <= set(ban))

    def test_alert_budget(self):
        t = np.array([0, 1, 10, 20, 30, 40, 50, 60, 70, 80, 241, 242])
        g = pd.DataFrame(
            {"code": "a", "i": t, "ready": t + 20, "target": 0, "pZ": 0.8, "q90Z": 0.7}
        )
        fired = alarms(g, "Z")
        self.assertEqual(t[fired].tolist(), [0, 10, 20, 30, 40, 50, 60, 70, 242])
        g.loc[0, "target"] = 1
        self.assertIn(80, t[alarms(g, "Z")])
        g.loc[0, "ready"] = 80
        self.assertNotIn(80, t[alarms(g, "Z")])
        g["target"] = 1
        self.assertEqual(independent(g), 2)

    def test_mixed(self):
        g = pd.DataFrame(
            {
                "truth": ["sustained", "failed", "mixed", "mixed", "pending"],
                "choice": [1, 0, 1, 0, 1],
            }
        )
        r = counts(g, "T")
        self.assertEqual(
            (r["precision"], r["decisive_precision"], r["accuracy"], r["pending"]),
            (0.5, 1.0, 0.75, 1),
        )

    def test_holm(self):
        np.testing.assert_allclose(holm([0.001, 0.002, 1]), [0.248, 0.494, 1])

    def test_blocks(self):
        x = np.arange(14).reshape(7, 2)
        y = d.draw(x, 3, 5301, count=9, size=8)
        for result, (a, b, c) in zip(
            y, np.random.default_rng(5301).integers(0, 7, (9, 3))
        ):
            np.testing.assert_array_equal(
                result, x[np.r_[a : a + 3, b : b + 3, c : c + 2] % 7].sum(0)
            )

    def test_blocked_reset(self):
        a = np.zeros(45, bool)
        b = a.copy()
        a[[29, 36]] = True
        orders = policy(
            [(20, True, 29), (34, False, None)], 45, a, b, {29: 0}, True, True, True
        )
        self.assertNotIn(29, orders)
        self.assertEqual(orders[36], (0.0, "break"))


@unittest.skipUnless(ROOT, "requires private local run")
class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = ROOT / "eval"

    def report(self, name):
        return pd.read_csv(ROOT / "report" / (name + ".csv"))

    def test_private_digests(self):
        d.verify(ROOT)
        doc = json.loads((ROOT / "report/audit.json").read_bytes())
        for group, folder in [("private", self.root), ("aggregates", ROOT / "report")]:
            for k, h in doc[group].items():
                self.assertEqual(d.sha(folder / k), h)

    def test_full_reconciliation(self):
        f = pd.read_parquet(self.root / "fills.parquet")
        self.assertTrue(f.target.isin([0.0, 1.0]).all())
        self.assertFalse(f.duplicated(["pool", "arm", "code", "scene", "date"]).any())
        self.assertTrue(((f.decision == "initial") | (f.decision < f.date)).all())
        key = ["pool", "arm", "code", "scene"]
        self.assertTrue((f.groupby(key).cumcount() % 2 == 1 - f.target).all())
        a = self.report("summary")
        t = pd.read_parquet(self.root / "trades.parquet")
        totals = t.groupby(["pool", "arm", "scene"]).pnl.sum()
        for r in a.itertuples():
            self.assertAlmostEqual(totals.loc[r.pool, r.arm, r.scene] / r.names, r.net)
            self.assertAlmostEqual(r.exposure, r.matched)
        self.assertEqual(len(a), 156)

    def test_clock_support(self):
        a = (
            self.report("accuracy")
            .query("pool=='Closed745' and mode=='Offset' and model=='Z'")
            .set_index("task")
        )
        self.assertEqual(
            a.loc[["T", "F", "C5", "P", "D"], "true"].tolist(),
            [262, 204, 140, 203, 249],
        )
        self.assertEqual(a.loc["T", "events"], 745)
        self.assertEqual(a.loc["C5", "events"], 469)
        self.assertTrue((a.hit + a.miss == a.true).all())
        f = pd.read_parquet(self.root / "forecast.parquet")
        self.assertTrue((f.ready.dropna() - f.loc[f.ready.notna(), "i"] >= 20).all())
        self.assertFalse(((f.study == "Lake") & f.pool.str.startswith("JUL")).any())

    def test_decisions_without_labels(self):
        a = pd.read_parquet(self.root / "forecast.parquet")
        b = a.drop(columns=["ready", "target", "truth", "full", "watch"])
        for k in "BZI":
            pd.testing.assert_frame_equal(calls(a, k), calls(b, k))

    def test_primary(self):
        j = self.report("inference")
        self.assertEqual(len(j), 732)
        self.assertTrue((j.formal_p == 1).all())
        self.assertTrue((j.groupby("width").size() == 244).all())
        self.assertEqual(
            self.report("coverage").set_index("pool").loc[d.POOLS, "names"].tolist(),
            [20, 130, 130, 1],
        )
        w = self.report("waves").query("pool=='ORIG' and band=='20plus'")
        self.assertTrue(w.waves.eq(114).all())
        self.assertEqual(len(w), 9)

    def test_case(self):
        bridge = self.report("bridge")
        np.testing.assert_allclose(
            bridge[["before", "rise1", "between", "rise2", "after"]].sum(1),
            bridge.total,
            atol=0.001,
        )
        self.assertAlmostEqual(
            bridge.query("pool=='JUL31' and arm=='E'").iloc[0].total,
            -17251.08,
            places=2,
        )
        pnl = self.report("case_deals").groupby(["pool", "arm"]).pnl_yuan.sum()
        for r in bridge.itertuples():
            self.assertAlmostEqual(r.total, pnl.loc[r.pool, r.arm], places=2)


if __name__ == "__main__":
    unittest.main()

"""Synthetic causal checks and optional full private reconciliation."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from batch97 import align, check
from infer97 import draw, holm, match
from inputs97 import sha
from ledger97 import ARMS, masks, plans, score, single_position, trace
from report97 import dd, shifts

ROOT = Path(sys.argv.pop()) if len(sys.argv) > 1 else None


def asset():
    c = np.array(
        [100.0] * 20
        + [
            104,
            106,
            109,
            110,
            112,
            113,
            111,
            108,
            109,
            106,
            100,
            97,
            109,
            120,
            110,
            116,
            130,
        ],
        float,
    )
    return pd.DataFrame(
        {
            "dt": pd.date_range("2024-01-01", periods=len(c)).strftime("%Y-%m-%d"),
            "open": c - 0.1,
            "close": c,
            "industry": 0.01,
            "blocked": False,
            "can_sell": True,
            "eligible": True,
        }
    )


class Rules(unittest.TestCase):
    def test_truncate(self):
        g = asset()
        for end in (21, 24, 27, 28, 31, 35):

            def instructions(z, end=end):
                b, v, w = masks(z, 19, len(z))
                return {
                    k: {
                        j: t
                        for j, t in plans(z, 19, len(z), k, b[k], v, w).items()
                        if j < end - int(k == "Hold")
                    }
                    for k in ARMS
                }

            self.assertEqual(instructions(g), instructions(g.iloc[:end]))

    def test_confirmation(self):
        g = asset()
        buy, *_ = masks(g, 19, len(g))
        self.assertEqual(np.flatnonzero(buy["Wait"])[0], 23)
        self.assertFalse(buy["E"][19])
        g.loc[20, "industry"] = np.nan
        self.assertFalse(masks(g, 19, len(g))[0]["Peer"][20])
        g.loc[20, "eligible"] = False
        self.assertFalse(masks(g, 19, len(g))[0]["Wait"][23])

    def test_two_sales(self):
        g = asset()
        b, v, w = masks(g, 19, len(g))
        p = plans(g, 19, len(g), "Step", b["Step"], v, w)
        _, fills, deals, _, _ = trace(g, None, 19, len(g), p, "normal")
        self.assertEqual([t["target"] for t in fills[:3]], [1, 0.5, 0])
        self.assertEqual(deals[0]["entry"], g.dt.iat[21])

    def test_pending(self):
        g = asset()
        order = {
            19: (1.0, "enter"),
            21: (0.5, "trim"),
            22: (0.0, "wide"),
            24: (1.0, "enter"),
            26: (0.0, "wide"),
        }
        x = single_position(g, 19, len(g), order, 1)
        self.assertEqual(list(x), [19, 21, 26])
        self.assertEqual(len(trace(g, None, 19, len(g), order, "delay")[2]), 1)

    def test_limits(self):
        g = asset()
        p = {19: (1.0, "enter"), 22: (1.0, "enter"), 24: (0.0, "break")}
        g.loc[20, "blocked"] = True
        g.loc[25, "can_sell"] = False
        s, _, t, _, _ = trace(g, None, 19, len(g), p, "normal")
        self.assertEqual(
            (s["blocks"], t[0]["entry"], t[0]["exit"]), (2, g.dt.iat[23], g.dt.iat[26])
        )

    def test_suspension(self):
        np.testing.assert_equal(
            align(np.array([1.5, 2]), np.array([1, 4]), 6, 1.0),
            [1, 1.5, 1.5, 1.5, 2, 2],
        )
        self.assertAlmostEqual(dd(np.array([0.9, 0.85, 1.2, 1.1])), -0.15)

    def test_wave(self):
        g = asset()
        for level in [0.0, 1.0]:
            a = np.full(len(g), level)
            x = score(
                g,
                [(19, 25, "test")],
                np.zeros(len(g), bool),
                (a, a, g.close.to_numpy() ** level),
            )[0]
            for k in ["hit", "cover", "signed"]:
                self.assertAlmostEqual(x[k], level)

    def test_exposure(self):
        n = np.array([1.0, 1.1, 1.25, 0.75])
        v, s, a = match((n, n), 0.4)
        self.assertAlmostEqual(a, 0.4)
        np.testing.assert_allclose(v, 1 + s * (n - 1))

    def test_synchronous(self):
        r = np.random.default_rng(2)
        book = r.random((3, 3, 11))
        data = r.random((3, 2, 11))
        y = shifts(book, data)
        w = book[:, 1:].copy()
        w[:, 0] = np.roll(w[:, 0], 1, axis=1)
        w[:, 0, 0] = 0
        for k in range(11):
            self.assertAlmostEqual(y[k], (np.roll(w, k, axis=-1) * data).sum() / 3)

    def test_blocks(self):
        x = np.arange(14).reshape(7, 2)
        y = draw(x, 3, 5301, count=9, size=8)
        for result, (a, b, c) in zip(
            y, np.random.default_rng(5301).integers(0, 7, (9, 3))
        ):
            ix = np.r_[a : a + 3, b : b + 3, c : c + 2] % 7
            np.testing.assert_array_equal(result, x[ix].sum(0))
        np.testing.assert_allclose(holm([0.002, 0.001, 1]), [0.174, 0.088, 1])


@unittest.skipUnless(ROOT, "requires private R97 output")
class Full(unittest.TestCase):
    def report(self, k):
        return pd.read_csv(ROOT / "report" / (k + ".csv"))

    def test_hashes(self):
        check(ROOT)
        audit = json.loads((ROOT / "report/audit.json").read_bytes())
        for group, folder in [("private", "eval"), ("aggregate", "report")]:
            for file, value in audit[group].items():
                self.assertEqual(sha(ROOT / folder / file), value)

    def test_closed(self):
        t = pd.read_parquet(ROOT / "eval/trades.parquet")
        pnl = t.groupby(["pool", "arm", "scene"]).pnl.sum()
        for row in self.report("summary").itertuples():
            self.assertAlmostEqual(
                row.net, pnl.loc[row.pool, row.arm, row.scene] / row.names
            )
            self.assertLessEqual(row.dd, 0)
        stats = self.report("profit")
        for r in stats.itertuples():
            self.assertLessEqual(r.gain, r.peak + 1e-10)

    def test_case(self):
        x = self.report("bridge")
        np.testing.assert_allclose(
            x[["before", "rise1", "between", "rise2", "after"]].sum(1),
            x.total,
            atol=1e-5,
        )
        a = x.query("pool=='JUL31' and arm=='E'").iloc[0]
        self.assertAlmostEqual(a.total, -17251.08, places=2)
        y = self.report("case_deals").query("pool=='JUL31' and arm=='E'")
        self.assertEqual((len(y), (y.pnl_yuan > 0).sum()), (5, 2))
        self.assertAlmostEqual(y.pnl_yuan.sum(), a.total, places=2)

    def test_evidence(self):
        a = self.report("inference")
        self.assertEqual(len(a), 252)
        self.assertTrue(a.formal_p.eq(1).all())
        q = self.report("coverage").set_index("pool")
        self.assertEqual(
            q.loc[["ORIG", "MY", "EXT59", "EXT90"], "names"].tolist(), [20, 1, 130, 130]
        )
        w = self.report("waves").query("pool=='ORIG' and band=='20plus'")
        self.assertTrue(w.waves.eq(114).all())
        self.assertTrue(
            self.report("legacy").closed.tolist() == [276, 288, 148, 33, 170, 98, 68]
        )

    def test_clock(self):
        t = pd.read_parquet(ROOT / "eval/fills.parquet")
        self.assertTrue(((t.decision == "initial") | (t.decision < t.date)).all())
        self.assertFalse(t.duplicated(["pool", "code", "scene", "arm", "date"]).any())


if __name__ == "__main__":
    unittest.main()

"""Synthetic chronology tests plus independent checks on the published and local ledgers."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from data83 import CAL, END, HERE, LAYERS, MY, SPLIT, labels, minute
from fit83 import verify
from score83 import signals

PRIVATE = Path(sys.argv[1]) if len(sys.argv) > 1 else None
REPORT = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "report"


def pivots(xs):
    c = np.array(xs, float)
    return labels(c, c, np.arange(len(c)))


class Checks(unittest.TestCase):
    def test_boundaries(self):
        f = pivots([110, 100, 100, 102, 99, 110] + [110] * 21)
        self.assertEqual(f.loc[3, "at"], 1)
        self.assertEqual(f.loc[3, "confirm"], 0)
        self.assertEqual(f.loc[3, "y"], 0)
        self.assertEqual(f.loc[5, "direct"], 1)
        self.assertEqual(f.attempt.sum(), 1)
        self.assertEqual(f.bottom.sum(), 1)
        f = pivots([110, 100, 102] + [102] * 19 + [107])
        self.assertEqual(f.loc[2, "y"], 1)
        self.assertTrue(pd.isna(f.loc[2, "near"]))
        f = pivots([110, 100, 102] + [102] * 20 + [107])
        self.assertEqual(f.loc[2, "y"], 0)
        self.assertEqual(f.loc[2, "confirm"], 1)
        self.assertTrue(pd.isna(pivots([110, 100, 102, 107]).loc[2, "y"]))

    def test_prefix(self):
        c = [120, 110, 100, 104, 99, 102, 105, 110, 112, 100, 102, 103, 107] + [
            110
        ] * 64
        f = pivots(c)
        for n in range(3, 14):
            u = pivots(c[:n])
            for k in ["age", "bounce", "at", "attempt", "direct"]:
                np.testing.assert_allclose(u[k], f[k][:n], equal_nan=True)
        self.assertEqual(f.loc[1, "event"], 4)
        self.assertEqual(f.loc[4, "near"], 1)
        self.assertEqual(f.loc[7, "event"], 9)
        self.assertEqual(f.loc[12, "near"], 0)

    def test_minute(self):
        o = np.full((21, 48), 100.0)
        c = o.copy()
        v = np.ones_like(o)
        # The two final-session triples cannot cross lunch or next open.
        c[-1, [0, 5, 21, 45]] = 99
        o[-1, 6:9] = c[-1, 6:9] = 98
        v[-1, 0] = np.e
        v[-1, 5] = 1 / np.e
        row = minute(o, c, v).iloc[-1]
        self.assertEqual(row.negative, 2)
        self.assertAlmostEqual(row.A, 0.5)
        self.assertAlmostEqual(row.reclaim, 0.5)
        v[:20, 0] = 0
        self.assertTrue(pd.isna(minute(o, c, v).iloc[-1].A))

    def test_cap(self):
        ids = np.array([0, 1, 10, 20, 30, 40, 50, 60, 70, 80, 90, 241, 242])
        g = pd.DataFrame(
            {
                "i": ids,
                "ready": ids + 80,
                "task": "attempt",
                "target": 0.0,
                "B": 0.8,
                "gate_B": 0.7,
            }
        )
        self.assertEqual(
            list(ids[signals(g, "B")[0]]), [0, 10, 20, 30, 40, 50, 60, 70, 242]
        )
        g.loc[0, "target"] = 1
        self.assertEqual(list(ids[signals(g, "B")[0]])[-1], 90)
        g.loc[0, "gate_B"] = 0.8
        self.assertFalse(signals(g, "B")[0][0])

    def test_public(self):
        read = lambda k: pd.read_csv(REPORT / (k + ".csv"), dtype={"code": str})
        a = read("cases")
        self.assertEqual((len(a), a.confirm.sum()), (140, 72))
        self.assertTrue((a.anchor < a.watch).all() and (a.watch < a.settle).all())
        self.assertTrue(
            a.serial.is_unique and a.bounce.between(0.02, 0.07, inclusive="left").all()
        )
        self.assertTrue((a[a.persist == 1].after == "hit").all())
        f = read("folds")
        self.assertTrue((f.latest < f.cut).all())
        self.assertFalse(f[f.support].train.lt(1000).any())
        self.assertEqual(read("coverage").code.nunique(), 21)
        a = read("summary")
        self.assertTrue((a.hits + a.miss == a.events).all())
        self.assertTrue((a.full_hits <= a.full).all())
        clock = a[a.task.str.startswith("clock")]
        self.assertTrue((clock.hits == clock.early + clock.on + clock.late).all())
        t = read("tests")
        self.assertEqual(len(t), 12)
        self.assertTrue((t.strict_p == 1).all())
        for row in t[t.block == 60].itertuples():
            s = a[
                (a.layer == row.layer)
                & (a.task == "attempt")
                & (a["sample"] == "peers")
            ].set_index("arm")
            self.assertAlmostEqual(
                row.effect,
                s.loc["Z", "gain_pct"]
                if row.metric == "brier"
                else 100 * (s.loc["Z", "recall"] - s.loc["B", "recall"]),
                places=6,
            )

    @unittest.skipUnless(PRIVATE, "requires private inputs")
    def test_real(self):
        verify(PRIVATE, "eval")
        a = pd.read_parquet(PRIVATE / "panel.parquet")
        p = pd.read_parquet(PRIVATE / "eval.parquet")
        self.assertFalse(p.duplicated(["layer", "task", "code", "i"]).any())
        self.assertTrue((p[p.target.notna()].ready < END).all())
        self.assertTrue(p.i.between(SPLIT, END - 1).all())
        self.assertTrue((p.loc[p.target.notna(), "target"].isin([0, 1])).all())
        q = pd.read_csv(REPORT / "alerts.csv", dtype={"code": str})
        for key, g in q.groupby(["code", "layer", "task", "arm"]):
            self.assertTrue((np.diff(CAL.searchsorted(g.date)) >= 10).all(), key)
            false = CAL.searchsorted(g.loc[g.hit == 0, "date"])
            self.assertTrue(np.all(false[8:] - false[:-8] >= 242), key)
        for layer in LAYERS:
            for k in ["attempt", "wide", "clock", "clockwide"]:
                x = p[(p.task == k) & (p.layer == layer)]
                self.assertTrue(x.B.notna().equals(x.S.notna()))
        g = a[a.code == MY].reset_index(drop=True)
        v = g[g.attempt == 1]
        self.assertEqual(len(v), 140)
        for idx, r in v.iterrows():
            low = g.bounce.iloc[idx]
            s = g.bounce.iloc[idx + 1 : int(r.resolved) + 1]
            if r.confirm == 1:
                self.assertGreaterEqual(s.iloc[-1], 0.07 - 1e-10)
            self.assertGreaterEqual(low, 0.02 - 1e-10)
            if pd.notna(r.y):
                self.assertEqual(r.y, int(r.confirm == 1 and r.resolved - idx <= 20))
        for code, f in a.groupby("code"):
            f = f.reset_index(drop=True)
            bottoms = f.index[f.bottom == 1].to_numpy()
            for t in f.index[f.near.notna()]:
                cand = bottoms[np.abs(bottoms - t) <= 3]
                truth = any(t < j + f.loc[j, "pre_age"] <= t + 60 for j in cand)
                self.assertEqual(f.loc[t, "near"], int(truth))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])

"""Synthetic clock/regression tests and an independent replay of label order."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from data90 import ALL, END, HERE, MY, SPLIT, TASKS, data89, factors, passage, path, sha
from fit84 import verify
from fit90 import bands, project
from report90 import km
from score83 import signals

DEST = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
OUT = DEST / "report"


def read(k):
    return pd.read_csv(OUT / (k + ".csv"))


class Regression(unittest.TestCase):
    def test_order(self):
        self.assertEqual(passage(np.array([0.02, -0.03]), 0.02, -0.03), 1)
        self.assertEqual(passage(np.array([-0.03, 0.07]), 0.02, -0.03), -1)
        self.assertEqual(passage(np.array([0.0, -0.02]), 0.02, -0.03), 0)

    def test_survival(self):
        g = pd.DataFrame({"observed": [1, 2, 2, 3], "broken": [1, 0, 1, 1]})
        np.testing.assert_allclose(
            [x["survival"] for x in list(km(g))[:3]], [0.75, 0.5, 0.0]
        )

    def test_clock(self):
        o = np.ones(30)
        c = np.ones(30)
        i = np.arange(30) * 2
        c[3] = 0.9
        c[4] = 1.2
        short = path(c, o, i, 2, 22, {3}, 0.02)
        self.assertNotIn("Space", short)
        self.assertNotIn("Race", short)
        self.assertEqual(short["Life"], 0)
        full = path(c, o, i, 2, 23, {3}, 0.02)
        self.assertEqual(
            (full["Space"], full["Race"], full["before20"], full["ready20"]),
            (1, 0, 0, 44),
        )
        self.assertEqual(path(c, o, i, 2, 3, set(), 0.02)["observed"], 0)

    def test_prefix_and_units(self):
        c = np.exp(np.sin(np.arange(90)) * 0.01)
        o = c * 0.998
        a = factors(c, o, 70)
        self.assertEqual(a, factors(c[:71], o[:71], 70))
        np.testing.assert_allclose(
            list(a.values()), list(factors(c * 9, o * 9, 70).values()), atol=1e-11
        )
        self.assertEqual(factors(np.ones(90), o, 70), {})

    def test_projection(self):
        x = np.random.default_rng(9).normal(size=(130, 7))
        t, v = project(x[:100], x[100:], 3)
        np.testing.assert_allclose(t[:, :3].T @ t[:, 3:], 0, atol=1e-10)
        fr, one = project(x[:100], x[100:101], 3)
        np.testing.assert_allclose(fr, t)
        np.testing.assert_allclose(one[0], v[0])
        q = bands(np.arange(9), np.array([1, 4, 7]), np.arange(9))
        np.testing.assert_allclose(q[:, 1], [1, 4, 7])

    def test_pending(self):
        g = pd.DataFrame(
            {
                "i": np.arange(10) * 10,
                "ready": np.full(10, 80),
                "B": 0.8,
                "gate_B": 0.4,
                "task": "attempt",
                "target": [1] + [0] * 9,
            }
        )
        issued, _, _ = signals(g, "B")
        self.assertFalse(issued[8])
        self.assertTrue(issued[9])
        g["target"] = np.nan
        self.assertEqual(signals(g, "B")[0].sum(), 8)

    def test_aggregate_checksums(self):
        info = json.loads((OUT / "audit.json").read_bytes())
        self.assertEqual(info["inputs"]["protocol"], sha(HERE / "protocol.md"))
        for name, h in info["tables"].items():
            self.assertEqual(h, sha(OUT / (name + ".csv")))
        self.assertEqual(info["natural_oos"], 0)
        self.assertEqual(info["strict_pit"], "INCONCLUSIVE")
        self.assertFalse(any("code" in read(k).columns for k in info["tables"]))

    def test_budget_and_multiplicity(self):
        a = read("tests")
        m = read("models").query('sample=="peers"').set_index(["task", "layer", "arm"])
        self.assertEqual(len(a), 90)
        self.assertTrue(a.strict_p.eq(1).all())
        for _, z in a.groupby("block"):
            self.assertEqual(len(z), 30)
            self.assertEqual(set(z.layer), set(ALL))
            self.assertEqual(set(z.task), set(TASKS))
            z = z.sort_values("p")
            holm = np.minimum(
                1, np.maximum.accumulate(z.p.to_numpy() * np.arange(34, 4, -1))
            )
            np.testing.assert_allclose(z.holm34, holm, atol=1e-8)
            for r in z.itertuples():
                b = m.loc[r.task, r.layer, "B"]
                t = m.loc[r.task, r.layer, "Z"]
                effect = (
                    100 * (1 - t.brier / b.brier)
                    if r.metric == "brier"
                    else 100 * (t.hits - b.hits) / t.events
                )
                self.assertAlmostEqual(effect, r.effect, places=5)
                self.assertLessEqual(t.equal_fp, min(t.false, b.false))

    def test_sets(self):
        z = read("order").set_index("sample")
        self.assertEqual(z.loc["ORIG", "n"], 460)
        self.assertEqual(z.loc["MY", "n"], 25)
        self.assertTrue((z.before + z.after_only == z.reached).all())
        for col in ("first", "asym"):
            self.assertTrue(
                (
                    z[[col + "_up", col + "_down", col + "_none"]].sum(axis=1) == z.n
                ).all()
            )
        q = read("coverage")
        self.assertEqual(q.selected.sum(), 260)
        self.assertEqual(q.final_codes.sum(), 240)
        self.assertEqual(q.rows.sum(), 4856)

    @unittest.skipUnless(len(sys.argv) == 4, "requires local evidence")
    def test_independent_replay(self):
        verify(DEST, "eval")
        ev, src = map(Path, sys.argv[2:])
        orig, _, _ = data89.inputs(ev)
        bars = pd.read_parquet(src / "bars.parquet")
        active = bars[bars.is_suspended.eq(False)].copy()
        active["open"] = active.open * active.adj_factor
        active["close"] = active.close * active.adj_factor
        ext = {k: g for k, g in active.groupby("code")}
        assert not set(orig) & set(ext)
        d = pd.read_parquet(DEST / "events.parquet").query(
            f"active and eligible and i>={SPLIT}"
        )
        self.assertEqual(len(d), 470 + 25 + 4856)
        for code, g in d.groupby("code"):
            raw = orig[code] if code in orig else ext[code]
            prices = raw.loc[raw.i < END, ["i", "open", "close"]].set_index("i")
            c = prices.close.to_numpy()
            breaks = (prices.close < prices.close.shift().rolling(5).min()).to_numpy()
            std = np.log(prices.close / prices.close.shift()).rolling(20).std(ddof=0)
            for r in g.itertuples():
                j = prices.index.get_loc(r.i)
                self.assertFalse(breaks[j - 4 : j + 1].any())
                self.assertAlmostEqual(r.s20, std.loc[r.i], places=11)
                if j + 10 < len(c):
                    self.assertEqual(r.Life, int(not breaks[j + 1 : j + 11].any()))
                else:
                    self.assertTrue(pd.isna(r.Life))
                if j + 20 >= len(c):
                    self.assertTrue(pd.isna(r.Race) and pd.isna(r.Space))
                    continue
                relative = c[j + 1 : j + 21] / prices.open.iat[j + 1]
                hit, prior, side = False, False, 0
                alive = True
                for offset, value in enumerate(relative, 1):
                    if breaks[j + offset]:
                        alive = False
                    if value >= np.exp(3 * r.s20):
                        hit = True
                        prior |= alive
                    if not side:
                        if value >= np.exp(2 * r.s20):
                            side = 1
                        elif value <= np.exp(-2 * r.s20):
                            side = -1
                self.assertEqual(
                    (bool(r.Space), r.before20 >= 3 * r.s20, r.first, r.Race),
                    (hit, prior, side, int(side == 1)),
                )
        p = pd.read_parquet(DEST / "eval.parquet")
        self.assertEqual(len(p[p.code.eq(MY) & p.layer.eq("BRIDGE")]), 75)
        for k in ["dev", "eval"]:
            f = pd.read_csv(DEST / (k + "_folds.csv"))
            self.assertTrue((f.latest < f.cut).all())


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    unittest.main(argv=[sys.argv[0]], verbosity=2)

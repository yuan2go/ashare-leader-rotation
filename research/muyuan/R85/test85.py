"""Run from repo root. Optional args: published report, private run, evidence root."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from data85 import END, HERE, MY, baseline, bounds, inputs, label, rules
from fit84 import verify
from trade85 import BASE, audit, trigger

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "report"


def read(k):
    return pd.read_csv(OUT / (k + ".csv"), dtype={"code": str})


class Checks(unittest.TestCase):
    def test_clocks(self):
        c = np.array([100.0] * 20 + [102, 101, 100, 102, 98, 99, 101])
        buy, stop = rules(c)
        self.assertEqual(buy, {20})
        self.assertEqual(trigger(c, 20, "C1", stop["X5"], len(c))[0], 21)
        self.assertEqual(trigger(c, 20, "C3", stop["X5"], len(c))[1], "lost_high")
        self.assertEqual(trigger(c, 20, "W3", stop["X5"], len(c))[0], 23)
        self.assertEqual(trigger(c, 20, "C5", stop["X5"], len(c))[1], "breach")
        self.assertIn(25, stop["X2"])
        c[25] = 100
        self.assertNotIn(25, rules(c)[1]["X2"])
        g = pd.DataFrame({"close": c, "blocked": False, "can_sell": True})
        g.loc[25, "can_sell"] = False
        self.assertEqual(baseline(g, 0, len(c))[0]["exit"], 26)
        g.loc[21, "blocked"] = True
        self.assertIsNone(baseline(g, 0, len(c))[0]["entry"])

    def test_labels(self):
        c = np.array([100.0] * 20 + [102] + [104.0] * 20)
        o = np.full(len(c), 101.0)
        self.assertEqual(label(c, o, 20, 20, "T", 40), "pending")
        self.assertEqual(label(c, o, 20, 20, "T", 41), "sustained")
        c[-1] = 100
        self.assertEqual(label(c, o, 20, 20, "T", 41), "mixed")
        c[30] = c[-1] = 99
        self.assertEqual(label(c, o, 20, 20, "T", 41), "failed")
        c[20] = 97
        self.assertEqual(label(c, o, 15, 20, "Y", 41), "damage")
        c[-1] = 102
        self.assertEqual(label(c, o, 15, 20, "Y", 41), "pullback")

    def test_pairs(self):
        a = read("pairs")
        audit(a, read("accounts"), read("waves"), read("trades"), read("legacy"))
        p = a.query("sample=='peers'")
        self.assertEqual(len(p), 745 * 21)
        self.assertTrue((p.groupby(["code", "signal"]).arm.nunique() == 21).all())
        self.assertTrue((a[a.buy.notna()].buy > a[a.buy.notna()].signal).all())
        self.assertTrue((a[a.sell.notna()].sell > a[a.sell.notna()].buy).all())
        np.testing.assert_allclose(a.ret - a.original, a.save - a.miss, atol=1e-8)
        self.assertTrue((a[a.buy.isna()].ret == 0).all())
        self.assertTrue((p[p.arm == BASE].ret < 0).sum() == 459)
        self.assertEqual(len(read("opportunities").query("sample=='peers'")), 747)
        for k in [1, 3, 5]:

            def selected(entry, k=k):
                w = p[p.arm.eq(entry + str(k) + "_X5") & p.buy.notna()]
                return set(zip(w.code, w.signal, w.buy, w.sell))

            self.assertTrue(selected("C") <= selected("W"))

    def test_accounts(self):
        ac = read("accounts")
        self.assertEqual(len(ac), 572)
        index = ac.set_index(["sample", "code", "arm", "scene"])
        for key, g in read("trades").groupby(["sample", "code", "arm", "scene"]):
            b = index.loc[key]
            self.assertEqual(len(g), b.closed)
            self.assertTrue((g.entry < g.exit).all())
            self.assertTrue(np.all(g.entry.to_numpy()[1:] > g.exit.to_numpy()[:-1]))
            if not b.open:
                self.assertAlmostEqual(np.prod(1 + g.gross) - 1, b.gross, places=6)
                if key[0] != "peers":
                    self.assertAlmostEqual(np.prod(1 + g.net) - 1, b.net, places=6)
        for t in read("exposure").itertuples():
            self.assertAlmostEqual(
                t.additional_log - t.foregone_log, t.change, places=7
            )
            self.assertAlmostEqual(
                t.residual + t.exposure_reference, t.change, places=7
            )
        w = read("waves")
        self.assertTrue(w.cover.between(0, 1).all())
        self.assertTrue(w[w.arm == "HOLD"].cover.eq(1).all())
        for t in read("summary").query("group=='all'").itertuples():
            f = w[(w["sample"] == t.sample) & w.arm.eq(t.arm) & (w.rise >= 0.2 - 1e-12)]
            self.assertEqual(len(f), t.big)
            self.assertAlmostEqual(f.cover.mean(), t.big_cover)
            self.assertAlmostEqual(
                np.average(f.signed, weights=f.width), t.signed_share
            )

    def test_inference(self):
        t = read("tests")
        f = read("folds")
        self.assertTrue((f.latest < f.cut).all())
        self.assertEqual(len(t), 72)
        self.assertTrue(t.strict_p.eq(1).all())
        for _, z in t.groupby("block"):
            v = z.sort_values("p")
            np.testing.assert_allclose(
                v.holm28,
                np.minimum(
                    1, np.maximum.accumulate(v.p.to_numpy() * np.arange(28, 4, -1))
                ),
                atol=1e-8,
            )
        m = read("models").query("sample=='peers'").set_index(["layer", "task", "arm"])
        for q in t[t.block == 60].itertuples():
            b = m.loc[q.layer, q.task, "B"]
            k = m.loc[q.layer, q.task, q.arm]
            self.assertAlmostEqual(
                q.effect,
                k.gain if q.metric == "brier" else 100 * (k.hits - b.hits) / b.events,
            )

    @unittest.skipUnless(len(sys.argv) > 3, "private evidence required")
    def test_private(self):
        dest, ev = map(Path, sys.argv[2:4])
        verify(dest, "eval")
        p = pd.read_parquet(dest / "eval.parquet")
        self.assertTrue((p[p.target.notna()].ready < END).all())
        panels, _, _ = inputs(ev)
        events = pd.read_parquet(dest / "events.parquet")
        original = read("opportunities")
        for code, g in panels.items():
            lo, hi = bounds(g)
            sample = "MY_eval" if code == MY else "peers"
            f = original[(original["sample"] == sample) & (original.code == code)]
            c = g.close.to_numpy()
            o = g.open.to_numpy()
            for rec in baseline(g, lo, hi):
                t = rec["t"]
                row = f[f.signal == g.dt.iat[t]].iloc[0]
                self.assertGreater(c[t], max(c[t - 10 : t]))
                for kind, j in [("T", t), ("Y", rec["u"])]:
                    if j is None:
                        continue
                    day = g.i.iat[j]
                    e = events[(events.code == code) & (events.i == day)].iloc[0]
                    self.assertEqual(e.kind, kind)
                    prefix = c[: j + 1]
                    x = rules(prefix)
                    self.assertIn(j, x[0] if kind == "T" else x[1]["X5"])
                    tag = label(c, o, t, j, kind, hi)
                    self.assertEqual(tag, row.truth if kind == "T" else row.decline)
                    if tag != "pending":
                        self.assertEqual(e.ready, g.i.iat[j + 20])
                        self.assertEqual(e.result, int(tag in ("sustained", "damage")))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])

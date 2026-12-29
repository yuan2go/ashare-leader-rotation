"""Public checks, private event replay and a direct bootstrap index cross-check."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from data91 import (
    CLOCKS,
    END,
    HERE,
    MY,
    SPLIT,
    data89,
    factors,
    outcomes,
    pairs,
    sha,
    verify,
)
from decomposition91 import split
from fit91 import distribution
from score83 import signals

BASE = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
LOCAL = len(sys.argv) == 4


def read(name):
    return pd.read_csv(BASE / "report" / (name + ".csv"))


class Checks(unittest.TestCase):
    def test_prefix(self):
        c = np.exp(np.sin(np.arange(100)) * 0.01)
        o = c * 0.998
        for k in CLOCKS:
            d = 70 + k
            f = factors(c, o, d, k)
            self.assertEqual(f, factors(c[: d + 1], o[: d + 1], d, k))
            np.testing.assert_allclose(
                list(f.values()),
                list(factors(c * 11, o * 11, d, k).values()),
                atol=1e-10,
            )
            self.assertFalse(factors(np.ones(100), o, d, k))
        self.assertEqual(factors(c, o, 71, 1)["speed"], 0.0)

    def test_boundaries(self):
        c = np.ones(50)
        o = c.copy()
        c[10] = 1.5

        def run(stop, end):
            return outcomes(c, o, np.arange(50) * 2, 6, end, stop, 0.03, 3)

        self.assertEqual(run({10}, 27)["First"], 0)
        self.assertEqual(run({11}, 27)["First"], 1)
        self.assertNotIn("First", run({11}, 26))
        self.assertEqual(run({23}, 27)["Long"], 0)
        self.assertEqual(run({24}, 27)["Long"], 1)
        self.assertNotIn("Long", run(set(), 23))
        self.assertEqual(run({16}, 27)["Life"], 0)
        self.assertEqual(run({17}, 27)["restricted"], 10)
        c[10] = 1.0
        self.assertEqual(run(set(), 27)["none"], 1)

    def test_training_bands(self):
        h = np.zeros((9, 6))
        h[:, 3] = np.arange(9)
        h[:, 0] = h[:, 3] >= 3
        h[:, 5] = np.arange(1, 10)
        q = np.arange(9) / 10
        p = np.array([0.1, 0.4, 0.8])
        b = distribution(h, q, p, np.ones(3) * 0.02, "First")
        np.testing.assert_allclose(b[:, 1], [1, 4, 7])
        self.assertTrue(((b[:, 3] + p) <= 1).all())
        self.assertTrue((np.diff(b[:, 4:7], axis=1) <= 0).all())
        np.testing.assert_allclose(
            distribution(h, q, p, np.ones(3), "Life")[:, 7], [2, 5, 8]
        )

    def test_cooldown_and_pending(self):
        a = pd.DataFrame(
            {
                "i": np.arange(10) * 10,
                "ready": 80,
                "target": [1] + [0] * 9,
                "task": "1_First",
                "B": 0.9,
                "gate_B": 0.1,
            }
        )
        self.assertEqual(signals(a, "B")[0].tolist(), [True] * 8 + [False, True])
        a["target"] = np.nan
        self.assertEqual(signals(a, "B")[0].sum(), 8)

    def test_published(self):
        info = json.loads((BASE / "report/audit.json").read_bytes())
        self.assertEqual(info["inputs"]["protocol"], sha(HERE / "protocol.md"))
        for name, v in info["tables"].items():
            self.assertEqual(v, sha(BASE / "report" / (name + ".csv")))
            self.assertNotIn("code", read(name).columns)
        self.assertEqual(info["natural_oos"], 0)
        self.assertEqual(info["strict_pit"], "INCONCLUSIVE")
        a = read("paths")
        self.assertTrue((a.hit + a.break_first + a.none == a.n).all())
        self.assertEqual(a.loc[a["sample"] == "ORIG", "long"].tolist(), [33] * 3)
        self.assertEqual(a.loc[a["sample"] == "ORIG", "hit"].tolist(), [191, 138, 93])
        self.assertEqual(a.loc[a["sample"] == "MY", "long"].sum(), 0)

    def test_745(self):
        a = read("long33")
        z = pairs().reset_index(drop=True)
        self.assertEqual(set(z.index[z.held >= 21] + 1), set(a["case"]))
        self.assertEqual(a.held.tolist(), z.loc[z.held >= 21, "held"].tolist())
        for arm in ("B", "Z"):
            fired = a[[f"{arm}{k}_alert" for k in CLOCKS]]
            u = read("union").query('layer=="BRIDGE"').set_index("arm").loc[arm]
            self.assertEqual(fired.any(axis=1).sum(), 33 - u["miss"])
            self.assertEqual((fired.sum(axis=1) > 1).sum(), u.repeated)
            g = read("fixed745").query('layer=="BRIDGE"')
            self.assertEqual(fired.sum().tolist(), g.loc[g.arm == arm, "hit"].tolist())
            self.assertTrue(g.mismatch.eq(0).all())

    def test_inference(self):
        results = read("tests")
        self.assertEqual(len(results), 270)
        self.assertTrue(results.strict_p.eq(1).all())
        model = (
            read("models").query('sample=="peers"').set_index(["task", "layer", "arm"])
        )
        for _, a in results.groupby("block"):
            self.assertEqual(len(a), 90)
            z = a.sort_values("p")
            v = np.minimum(
                1, np.maximum.accumulate(z.p.to_numpy() * np.arange(94, 4, -1))
            )
            np.testing.assert_allclose(z.holm94, v, atol=1e-8)
            for r in a.itertuples():
                b = model.loc[r.task, r.layer, "B"]
                t = model.loc[r.task, r.layer, "Z"]
                self.assertLessEqual(t.equal_fp, min(b.false, t.false))
                delta = (
                    100 * (1 - t.brier / b.brier)
                    if r.metric == "brier"
                    else 100 * (t.hits - b.hits) / t.events
                )
                self.assertAlmostEqual(delta, r.effect, places=5)
        q = read("quota")
        self.assertEqual(
            q.groupby(["layer", "task", "sample"]).alerts.nunique().max(), 1
        )

    def test_updates(self):
        y = np.array([0.0, 0.0, 1.0])
        p = np.array([0.2, 0.2, 0.7])
        self.assertAlmostEqual(split(y, p).sum(), np.mean((y - p) ** 2))
        z = pd.read_csv(BASE / "decomposition.csv")
        a = z.merge(
            read("dynamic"),
            on=["sample", "layer", "arm", "start", "end", "n"],
            validate="1:1",
        )
        self.assertEqual(len(z), len(a))
        np.testing.assert_allclose(a.gain_y, a.mean_bias + a.centered, atol=1e-7)

    @unittest.skipUnless(LOCAL, "requires authorized raw inputs")
    def test_raw_order(self):
        verify(BASE, "eval")
        ev, src = map(Path, sys.argv[2:])
        orig, _, _ = data89.inputs(ev)
        x = pd.read_parquet(src / "bars.parquet")
        x = x[x.is_suspended.eq(False)].copy()
        for field in ["open", "close"]:
            x[field] = x[field] * x.adj_factor
        other = {code: g for code, g in x.groupby("code")}
        self.assertFalse(set(orig) & set(other))
        g = pd.read_parquet(BASE / "events.parquet")
        d = g[g.eligible & g.i.ge(SPLIT)]
        self.assertEqual(len(d), int(read("coverage").eligible.sum()))
        for code, b in d.groupby("code"):
            a = orig[code] if code in orig else other[code]
            a = a[a.i < END].reset_index(drop=True)
            c = a.close.to_numpy()
            o = a.open.to_numpy()
            i = a.i.to_numpy()
            x5 = (a.close < a.close.shift().rolling(5).min()).to_numpy()
            sigma = np.log(a.close / a.close.shift()).rolling(20).std(ddof=0).to_numpy()
            for r in b.itertuples():
                j = i.searchsorted(r.i)
                self.assertEqual(i[j - r.k], r.watch_i)
                self.assertFalse(x5[j - r.k + 1 : j + 1].any())
                self.assertAlmostEqual(sigma[j], r.s20, places=11)
                for key, h in [("Long", 20 - r.k), ("Life", 10)]:
                    if j + h < len(c):
                        self.assertEqual(
                            getattr(r, key), float(not x5[j + 1 : j + h + 1].any())
                        )
                    else:
                        self.assertTrue(np.isnan(getattr(r, key)))
                if j + 20 >= len(c):
                    self.assertTrue(np.isnan(r.First))
                    continue
                broke = False
                peak = 1.0
                for w in range(j + 1, j + 21):
                    if x5[w]:
                        broke = True
                        break
                    peak = max(peak, c[w] / o[j + 1])
                self.assertAlmostEqual(np.log(peak), r.before20, places=12)
                self.assertEqual(r.First, int(peak >= np.exp(3 * sigma[j])))
                self.assertEqual(r.none, int(not broke and not r.First))

    @unittest.skipUnless(LOCAL, "requires local predictions")
    def test_resampling(self):
        d = pd.read_parquet(BASE / "eval.parquet")
        self.assertEqual(d.loc[d.code == MY, "layer"].nunique(), 3)
        a = d[(d.layer == "EXT90") & d.task.eq("1_First")].sort_values(["code", "i"])
        series = np.zeros((END - SPLIT, 2))
        # Independent alert ledger. Keep unresolved alerts until the next day after maturity.
        for _, b in a.groupby("code"):
            for arm, sign in [("B", -1), ("Z", 1)]:
                alerts = []
                for r in b.itertuples():
                    if arm == "B" and r.target == 1:
                        series[r.i - SPLIT, 1] += 1
                    if getattr(r, arm) <= getattr(r, "gate_" + arm):
                        continue
                    if alerts and r.i - alerts[-1].i < 10:
                        continue
                    if (
                        sum(
                            r.i - t.i < 242 and not (t.target == 1 and t.ready < r.i)
                            for t in alerts
                        )
                        >= 8
                    ):
                        continue
                    alerts.append(r)
                    if r.target == 1:
                        series[r.i - SPLIT, 0] += sign
        self.assertEqual(series.sum(0).tolist(), [40, 976])
        n = len(series)
        starts = np.random.default_rng(5301).integers(
            0, n, size=(10000, (n + 59) // 60)
        )
        delta = series[:, 0] - 0.01 * series[:, 1]
        count = 0
        for group in np.array_split(starts, 50):
            idx = (group[:, :, None] + np.arange(60)) % n
            sums = delta[idx.reshape(len(group), -1)[:, :n]].sum(1)
            count += int(np.sum(sums >= 2 * delta.sum() - 1e-9))
        ref = (
            read("tests")
            .query(
                'layer=="EXT90" and task=="1_First" and metric=="recall" and block==60'
            )
            .iloc[0]
        )
        self.assertAlmostEqual((1 + count) / 10001, ref.p, places=10)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    unittest.main(argv=[sys.argv[0]], verbosity=2)

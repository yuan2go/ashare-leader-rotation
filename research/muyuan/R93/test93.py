"""Public regression checks and independent local event, budget and inference audit."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from data93 import (
    ARMS,
    END,
    HERE,
    MY,
    OLD,
    SPLIT,
    WINDOWS,
    labels,
    pairs,
    prev,
    sha,
    verify,
)
from fit93 import ALL, DROP, bands, specs
from report93 import reconcile
from score83 import draws
from score83 import signals as legacy
from score93 import CUM, HOLM, N, alarms, weights

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
PRIVATE = len(sys.argv) > 1


def read(name):
    return pd.read_csv(ROOT / "report" / (name + ".csv"))


class Check(unittest.TestCase):
    def test_strict_clock(self):
        c = np.full(45, 100.0)
        o = c.copy()
        c[8] = 106.0
        c[9] = 99.0
        o[6] = 90.0
        i = np.arange(len(c))
        d = np.array([5])
        f = labels(c, o, i, d)
        self.assertEqual(f["Break3"][0], 0)
        self.assertEqual(f["Break10"][0], 1)
        self.assertEqual(f["Break20"][0], 0)
        self.assertEqual(f["P15by3"][0], 1)
        self.assertAlmostEqual(f["before20"][0], np.log(106 / 90))
        o[6] = 60
        c[6] = 98
        f = labels(c, o, i, d)
        self.assertEqual(f["before20"][0], 0)
        self.assertEqual(f["Break3"][0], 1)
        self.assertEqual(f["ready3"][0], 8)

    def test_censor(self):
        c = np.full(40, 100.0)
        c[6] = 85.0
        f = labels(c, c, np.arange(40) + SPLIT - 10, np.array([5]))
        self.assertEqual(f["Break3"][0], 1)
        for name in ["ready10", "before10", "P5by20", "Break20", "Break10"]:
            self.assertTrue(np.isnan(f[name][0]))

    def test_boundaries(self):
        for j in [1, 3, 4, 10, 11, 20, 21]:
            c = np.full(36, 100.0)
            c[5 + j] = 99.0
            f = labels(c, c, np.arange(36), np.array([5]))
            self.assertEqual(
                [f[f"Break{h}"][0] for h in WINDOWS],
                [j <= 3, 3 < j <= 10, 10 < j <= 20],
            )

    def test_increments(self):
        self.assertEqual(DROP["Raise"], ["raise_line", "raise_low"])
        self.assertEqual(DROP["Peak"], ["refresh", "retain", "tested"])
        for layer in ALL:
            cols, b, arms = specs(layer)
            self.assertEqual(len(cols) - b, 18)
            for v, idx in zip(ARMS, arms, strict=True):
                removed = set(cols) - {cols[i] for i in idx}
                self.assertEqual(
                    removed, set(cols[b:] if v == "B" else DROP.get(v, []))
                )
                self.assertTrue(
                    {
                        "floor_gap",
                        "next_gap",
                        "advance",
                        "age20",
                        "age60",
                        "s20",
                    }.isdisjoint(removed)
                )

    def test_paths(self):
        rng = np.random.default_rng(93)
        x = np.maximum.accumulate(rng.random((120, 3)) * 6, axis=1)
        z = bands(rng.random(120), rng.random(15), np.full(135, 0.02), x, 120)
        self.assertTrue(np.isfinite(z).all())
        self.assertTrue((np.diff(z, axis=1) >= 0).all())
        self.assertTrue((np.diff(z[:, :, 3:], axis=2) <= 0).all())
        self.assertTrue((np.diff(z[:, :, :3], axis=2) >= 0).all())

    def test_calendar(self):
        # Include a synthetic block longer than the calendar. R82's prefix
        # reference assumes at most one wrap. Check this case by direct indexing.
        a = np.arange(73, dtype=float)
        start = np.random.default_rng(5301).integers(0, len(a), (10000, 1))
        indices = (start + np.arange(91)) % len(a)
        np.testing.assert_array_equal(
            weights(len(a), 91, 120, 5301) @ a, a[indices].sum(1)
        )
        for n, b, seed in [
            (728, 60, 5303),
            (843, 20, 5301),
            (843, 60, 5301),
            (843, 120, 5301),
        ]:
            ref = np.arange(n, dtype=float)[:, None]
            np.testing.assert_array_equal(
                weights(n, 843, b, seed) @ ref, draws(ref, b, 843, seed)
            )

    def test_lock(self):
        info = json.loads((ROOT / "report/audit.json").read_bytes())
        self.assertEqual(info["inputs"]["protocol"], sha(HERE / "protocol.md"))
        self.assertEqual(info["strict_pit"], "INCONCLUSIVE")
        self.assertEqual(info["natural_oos"], 0)
        for k, v in info["tables"].items():
            self.assertEqual(sha(ROOT / "report" / (k + ".csv")), v)
            self.assertTrue(
                set(read(k)).isdisjoint(
                    ["code", "ts_code", "open", "close", "volume", "token"]
                )
            )
        self.assertEqual(
            sha(ROOT / "report/long33.csv"), sha(OLD / "report/long33.csv")
        )
        self.assertEqual(len(pairs()), 745)
        self.assertEqual(
            read("long33")["case"].tolist(),
            list(np.flatnonzero(pairs().held >= 21) + 1),
        )
        self.assertTrue((read("fixed745").mismatch == 0).all())

    def test_holm(self):
        t = read("tests")
        self.assertEqual(len(t), 3 * N)
        self.assertTrue((t.strict_p == 1).all())
        for _, a in t.groupby("block"):
            g = a.sort_values("p")
            self.assertEqual(len(g), 1680)
            np.testing.assert_allclose(
                np.minimum(1, np.maximum.accumulate(g.p * np.arange(HOLM, 4, -1))),
                g.holm1684,
                atol=1e-8,
            )
            np.testing.assert_allclose(np.minimum(1, g.p * CUM), g.bound2529, atol=1e-8)

    def test_same_keys(self):
        t = read("tests").query("block==60")
        m = read("models").query('sample=="peers"')
        keys = ["layer", "task"]
        a = t.merge(m, on=keys + ["arm"], validate="m:1").merge(
            m[m.arm == "Z"][keys + ["brier", "hits", "n"]],
            on=keys,
            suffixes=("", "_z"),
            validate="m:1",
        )
        self.assertEqual(len(a), N)
        self.assertTrue(((a.n == a.n_z) & (a.n == a.rows)).all())
        expected = np.where(
            a.metric == "brier",
            100 * (1 - a.brier_z / a.brier),
            100 * (a.hits_z - a.hits) / a.positive_x,
        )
        np.testing.assert_allclose(a.effect, expected, atol=2e-7, equal_nan=True)

    def test_horizons(self):
        a = read("phases")
        for _, g in a.groupby(["layer", "sample", "arm", "k"]):
            self.assertAlmostEqual(g.prob.sum(), 1, places=8)
            self.assertEqual(g.events.sum(), g.n.iloc[0])
        b = read("targets")
        for _, g in b.groupby(["layer", "sample", "arm", "k", "x"]):
            np.testing.assert_allclose(g.stage_pred.cumsum(), g.pred, atol=1e-8)
            np.testing.assert_allclose(g.stage_n.cumsum() / g.n, g.actual, atol=1e-8)

    def test_ranking(self):
        r = read("rank_steps")
        p = read("rank_pairs")
        h = read("cal_history")
        for layer, g in p.groupby("layer"):
            a = g[g.group.isin(["within", "across", "years"])]
            total = g[g.group == "all"].iloc[0]
            self.assertEqual(a.pairs.sum(), total.pairs)
            self.assertAlmostEqual(a.weighted_change.sum(), total.change, places=8)
            s = r[(r.layer == layer) & (r.year == 0)]
            self.assertAlmostEqual(s.change.sum(), total.change, places=8)
        for _, g in h.groupby(["layer", "step", "year"]):
            self.assertAlmostEqual(g.contribution.sum(), g.total.iloc[0], places=7)
            self.assertEqual(np.sign(g.total.iloc[0]), np.sign(g.slope.iloc[0]))
        for row in r[(r.year > 0) & (r.layer != "BRIDGE")].itertuples():
            self.assertAlmostEqual(
                row.auc, row.raw_auc if row.slope_min > 0 else 1 - row.raw_auc, places=8
            )

    @unittest.skipUnless(PRIVATE, "needs private locked streams")
    def test_private(self):
        verify(ROOT, "eval")
        d = pd.read_parquet(ROOT / "eval.parquet")
        self.assertFalse(d.duplicated(["layer", "task", "code", "watch"]).any())
        e = pd.read_parquet(ROOT / "events.parquet")
        t = e[e.eligible & e.i.ge(SPLIT)]
        self.assertEqual(len(t), 21754)
        for h, prior in zip(WINDOWS, [0, 3, 10], strict=True):
            ready = t.available.ge(h)
            expected = (
                (t.broken.eq(1) & t.observed.between(prior + 1, h))
                .astype(float)
                .where(ready)
            )
            np.testing.assert_array_equal(expected, t[f"Break{h}"])
            for x in [5, 10, 15]:
                rate = (np.expm1(t[f"before{h}"]) >= x / 100).astype(float).where(ready)
                np.testing.assert_array_equal(rate, t[f"P{x}by{h}"])
        reconcile(d, Path(sys.argv[2]))

    @unittest.skipUnless(PRIVATE, "needs private locked streams")
    def test_reference(self):
        d = pd.read_parquet(ROOT / "eval.parquet")
        for layer, task in [
            ("BRIDGE", "1_Break3"),
            ("EXT59", "3_Break20"),
            ("EXT90", "5_P10by20"),
        ]:
            a = d[(d.layer == layer) & (d.task == task) & d.code.ne(MY)].reset_index(
                drop=True
            )
            fired, hit = alarms(a)
            for _, g in a.groupby("code"):
                for j, arm in enumerate(ARMS):
                    u, v, _ = legacy(g, arm)
                    np.testing.assert_array_equal(u, fired[g.index, j])
                    np.testing.assert_array_equal(v, hit[g.index, j])

    @unittest.skipUnless(PRIVATE, "needs private raw panels")
    def test_causal_scan(self):
        base = Path(sys.argv[3])
        orig, _, _ = prev.data89.inputs(base)
        ext = pd.read_parquet(Path(sys.argv[4]) / "bars.parquet")
        ext = ext[ext.is_suspended.eq(False)].copy()
        for col in ["open", "close"]:
            ext[col] = ext[col] * ext.adj_factor
        panels = {**orig, **dict(tuple(ext.groupby("code")))}
        events = pd.read_parquet(ROOT / "events.parquet")
        for code, g in events[events.eligible].groupby("code"):
            stock = panels[code]
            a = stock[stock.i.between(0, END - 1)]
            i, c, o = (a[col].to_numpy() for col in ("i", "close", "open"))
            for r in g.itertuples():
                d = i.searchsorted(r.i)
                self.assertEqual(d, r.serial + r.k)
                end = i.searchsorted(SPLIT) if r.i < SPLIT else len(i)
                first = 21
                peak = 1.0
                for h in range(1, 21):
                    if d + h < end and first == 21:
                        if c[d + h] < min(c[d + h - 5 : d + h]):
                            first = h
                        else:
                            peak = max(peak, c[d + h] / o[d + 1])
                    if h not in WINDOWS:
                        continue
                    name = "before" + str(h)
                    if d + h >= end:
                        self.assertTrue(np.isnan(getattr(r, name)))
                        continue
                    self.assertAlmostEqual(getattr(r, name), np.log(peak), places=11)
                    self.assertEqual(getattr(r, "ready" + str(h)), i[d + h])
                    self.assertEqual(
                        getattr(r, "Break" + str(h)),
                        int({3: 0, 10: 3, 20: 10}[h] < first <= h),
                    )

    @unittest.skipUnless(PRIVATE, "needs private locked streams")
    def test_resample(self):
        d = pd.read_parquet(ROOT / "eval.parquet")
        a = d[(d.layer == "BRIDGE") & (d.task == "1_Break3") & d.code.ne(MY)].dropna(
            subset=["B", "Z", "target"]
        )
        delta = (a.B - a.target) ** 2 * 0.99 - (a.Z - a.target) ** 2
        n = END - SPLIT
        series = np.zeros(n)
        np.add.at(series, a.i - SPLIT, delta)
        starts = np.random.default_rng(5301).integers(0, n, (10000, (n + 59) // 60))
        count = 0
        for batch in np.array_split(starts, 50):
            idx = ((batch[:, :, None] + np.arange(60)) % n).reshape(len(batch), -1)[
                :, :n
            ]
            count += (series[idx].sum(1) >= 2 * series.sum() - 1e-10).sum()
        r = (
            read("tests")
            .query(
                'layer=="BRIDGE" and task=="1_Break3" and arm=="B" and metric=="brier" and block==60'
            )
            .iloc[0]
        )
        self.assertAlmostEqual((1 + count) / 10001, r.p, places=10)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    unittest.main(argv=[sys.argv[0]], verbosity=2)

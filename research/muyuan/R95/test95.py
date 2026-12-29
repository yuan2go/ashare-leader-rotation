"""Lock checks, alternate reconstruction of label and alert clocks, resampling parity."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from data95 import (
    ARMS,
    CONTRASTS,
    CTRL,
    END,
    EXTRA,
    HERE,
    MY,
    SPLIT,
    anchors,
    base,
    future,
    pairs,
    prefix,
    room,
    sha,
    verify,
)
from fit95 import distribution
from score83 import signals as original
from score95 import CUM, DRAWS, HOLM, N, alarms, weights

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
LOCAL = len(sys.argv) == 5


def read(name):
    return pd.read_csv(ROOT / "report" / (name + ".csv"))


class Checks(unittest.TestCase):
    def test_trigger_clock(self):
        c = np.full(70, 100.0)
        c[34] = 96
        c[35] = 103
        c[38] = 100
        c[40:45] = 99
        c[44] = 97
        i = np.arange(len(c))
        a = anchors(c, c, 26, 34, len(c), True)
        self.assertEqual((a[0]["reclaim"], a[0]["confirmed"]), (35, 39))
        y, _ = future(c, c, i, 34, len(c), True, a[0], *a[2:])
        self.assertEqual((y["R"], y["H"], y["L"]), (1, 0, 0))
        c[40:45] = 103.0
        y, _ = future(c, c, i, 34, len(c), True, a[0], *a[2:])
        self.assertEqual(y["H"], 1)
        c[40:45] = 80.0
        y, _ = future(c, c, i, 34, len(c), True, a[0], *a[2:])
        self.assertEqual((y["R"], y["L"]), (1, 1))
        y, _ = future(c, c, i, 34, 44, True, a[0], *a[2:])
        self.assertTrue(np.isnan(y["L"]))

    def test_stop_first(self):
        c = np.full(70, 100.0)
        o = c.copy()
        c[20] = 99
        c[37] = 95
        c[38:] = 111
        a = anchors(c, o, 30, 35, len(c), False)
        self.assertNotIn("DS", a[0])
        self.assertNotIn("D3", a[0])
        y, stop = future(c, o, np.arange(len(c)), 35, len(c), False, a[0], *a[2:])
        self.assertEqual((y["S"], room(c, o, 35, stop)), (0, 0))
        c[37] = 100
        a = anchors(c, o, 30, 35, len(c), False)
        self.assertEqual((a[0]["D3"], a[0]["DS"]), (38, 38))
        self.assertAlmostEqual(room(c, o, 35, 56), np.log(1.11))

    def test_prefix(self):
        c = np.exp(np.cumsum(np.random.default_rng(95).normal(0, 0.02, 130)))
        o = c.copy()
        c[91] = min(c[86:91]) * 0.95
        for kind, b in [(True, 91), (False, 89)]:
            full = anchors(c, o, 84, b, len(c), kind)
            for label, j in full[0].items():
                clipped = anchors(c[: j + 1], o[: j + 1], 84, b, j + 1, kind)
                self.assertEqual(clipped[0][label], j)

                def x(end, b=b, j=j, kind=kind, full=full):
                    return prefix(
                        c[:end],
                        o[:end],
                        np.log(c[:end]),
                        np.log(o[:end]),
                        84,
                        b,
                        j,
                        kind,
                        *full[2:],
                    )

                self.assertEqual(x(len(c)), x(j + 1))
        self.assertFalse(
            set(CTRL + EXTRA)
            & {
                "H",
                "L",
                "R",
                "D",
                "S",
                "Late",
                "P10",
                "started",
                "survived",
                "case",
                "reclaimed",
                "space",
                "confirmed",
            }
        )

    def test_distribution(self):
        s = np.linspace(0.01, 0.99, 180)
        v = distribution(s, s, np.full(360, 0.02), s * 8)
        self.assertTrue((np.diff(v[:, :3]) >= 0).all())
        self.assertTrue((np.diff(v[:, 3:]) <= 0).all())
        self.assertTrue((v[:, 3:] >= 0).all() and (v[:, 3:] <= 1).all())
        np.testing.assert_array_equal(v[:180], v[180:])

    def test_dates(self):
        for n, b, seed in [
            (728, 60, 5303),
            (843, 20, 5301),
            (843, 60, 5301),
            (843, 120, 5301),
        ]:
            x = weights(n, 843, b, seed, 4103)
            starts = np.random.default_rng(seed).integers(
                0, n, (len(x), (843 + b - 1) // b)
            )
            for j in (0, 1, 4095, 4096, 4102):
                idx = (starts[j, :, None] + np.arange(b)).ravel()[:843] % n
                np.testing.assert_array_equal(x[j], np.bincount(idx, minlength=n))

    def test_identity(self):
        audit = json.loads((ROOT / "report/audit.json").read_bytes())
        self.assertEqual(audit["inputs"]["protocol"], sha(HERE / "protocol.md"))
        self.assertEqual(audit["draws"], 250000)
        self.assertEqual(audit["natural_oos"], 0)
        self.assertEqual(audit["strict_pit"], "INCONCLUSIVE")
        for k, h in audit["tables"].items():
            self.assertEqual(sha(ROOT / "report" / (k + ".csv")), h)
            self.assertTrue(
                set(read(k)).isdisjoint(
                    {"code", "ts_code", "open", "close", "volume", "account"}
                )
            )
        self.assertEqual(len(pairs()), 745)

    def test_cohort(self):
        cover = read("coverage").query("pool=='ORIG'").set_index("clock")
        self.assertEqual(cover.loc["U0", "fixed"], 745)
        self.assertEqual(cover.loc["D0", "fixed_mature"], 170)
        self.assertEqual(cover.loc["U0", "eligible"], 746)
        a = read("breaks").query("pool=='ORIG'").set_index("group")
        self.assertEqual(a.loc["all", "n"], 745)
        self.assertEqual(a.loc["all", "recover"], 215)
        self.assertEqual(a.loc["all", "damage"], 396)
        self.assertTrue((a.higher + a.lower <= a.known10).all())
        b = read("starts").query("pool=='ORIG' and group=='all'").iloc[0]
        self.assertEqual((b.known20, b.hit10, b.late, b.long), (170, 16, 8, 14))

    def test_costs(self):
        a = read("wait")
        for p in ("5", "10", "15"):
            self.assertTrue(
                (a["hit" + p] == a["no" + p] + a["lost" + p] + a["kept" + p]).all()
            )
        np.testing.assert_allclose(
            a.original - a.loss + a.gain,
            (a.paired_after.fillna(0) * a.seen / a.n),
            atol=2e-7,
        )
        self.assertTrue((a.seen + a.missed == a.n).all())
        d = read("distribution")
        for k in ("", "_pred"):
            self.assertTrue(
                ((d["P5" + k] >= d["P10" + k]) & (d["P10" + k] >= d["P15" + k])).all()
            )

    def test_comparisons(self):
        t = read("tests")
        self.assertEqual(len(t), N * 3)
        self.assertTrue((t.strict_p == 1).all())
        for _, a in t.groupby("block"):
            g = a.sort_values("p")
            self.assertEqual(len(g), 680)
            np.testing.assert_allclose(
                np.minimum(1, np.maximum.accumulate(g.p * np.arange(HOLM, 4, -1))),
                g.holm684,
                atol=1e-8,
            )
            np.testing.assert_allclose(np.minimum(1, g.p * CUM), g.bound4477, atol=1e-8)
        m = read("models").query('sample=="peers"')
        self.assertTrue(m.groupby(["layer", "task"]).n.nunique().eq(1).all())
        out = t[t.block == 60]
        for ref, arm in CONTRASTS:
            g = out[(out.ref == ref) & (out.arm == arm)]
            a = g.merge(
                m[m.arm == ref][["layer", "task", "hits", "brier"]],
                on=["layer", "task"],
            ).merge(
                m[m.arm == arm][["layer", "task", "hits", "brier"]],
                on=["layer", "task"],
                suffixes=("_ref", "_arm"),
            )
            self.assertEqual(len(a), 340)
            expected = np.where(
                a.metric == "brier",
                100 * (1 - a.brier_arm / a.brier_ref),
                100 * (a.hits_arm - a.hits_ref) / a.positive,
            )
            np.testing.assert_allclose(expected, a.effect, atol=2e-7, equal_nan=True)

    @unittest.skipUnless(LOCAL, "private inputs")
    def test_locks(self):
        verify(ROOT, "eval")
        old = pd.read_parquet(Path(sys.argv[2]) / "events.parquet").query(
            "k==5 and i>=1219"
        )
        cur = pd.read_parquet(ROOT / "events.parquet").query("clock=='D0' and i>=1219")
        self.assertEqual(len(cur), len(old))
        self.assertEqual(len(cur), 10503)
        for col in (
            "i",
            "ordinary",
            "eligible",
            "s20",
            "Late",
            "First",
            "P5",
            "P10",
            "P15",
            "space",
        ):
            a = cur.set_index(["code", "watch"]).sort_index()
            b = old.set_index(["code", "watch"]).sort_index()
            self.assertTrue(a.index.equals(b.index))
            name = (
                "before20"
                if col == "space"
                else (col + "by20" if col.startswith("P") else col)
            )
            np.testing.assert_allclose(
                a[col], b[name], rtol=1e-9, atol=1e-10, equal_nan=True
            )
        for tag in ("dev", "eval"):
            f = pd.read_csv(ROOT / (tag + "_folds.csv"))
            self.assertTrue(((f.latest < f.cut) & (f.last_decision + 60 < f.cut)).all())
        d = pd.read_parquet(ROOT / "eval.parquet")
        self.assertFalse(d.duplicated(["code", "watch", "task", "layer"]).any())
        self.assertFalse(d.duplicated(["code", "i", "task", "layer"]).any())
        self.assertTrue(d.loc[d.ready.isna(), "target"].isna().all())

    @unittest.skipUnless(LOCAL, "private upstream streams")
    def test_budgets(self):
        d = pd.read_parquet(ROOT / "eval.parquet")
        for task, layer in [
            ("U5_H", "EXT90"),
            ("D0_Late", "BRIDGE"),
            ("U0_D", "EXT59"),
            ("DS_P10", "FIXED_ONLY"),
        ]:
            g = d[(d.layer == layer) & d.task.eq(task) & d.code.ne(MY)].reset_index(
                drop=True
            )
            fire, hit = alarms(g)
            for _, a in g.groupby("code"):
                for j, name in enumerate(ARMS):
                    f, h, _ = original(a, name)
                    np.testing.assert_array_equal(f, fire[a.index, j])
                    np.testing.assert_array_equal(h, hit[a.index, j])

    @unittest.skipUnless(LOCAL, "private inputs")
    def test_paths(self):
        ev, src = map(Path, sys.argv[3:])
        orig, _, _ = base.data89.inputs(ev)
        x = pd.read_parquet(src / "bars.parquet")
        x = x[~x.is_suspended].copy()
        for name in ("open", "close"):
            x[name] = x[name] * x.adj_factor
        panels = {**orig, **dict(tuple(x.groupby("code")))}
        e = pd.read_parquet(ROOT / "events.parquet", filters=[("i", ">=", SPLIT)])
        boundaries = []
        for code, g in e.groupby("code"):
            a = panels[code]
            a = a[a.i.between(0, END - 1)].reset_index(drop=True)
            c, o, i = [a[k].to_numpy() for k in ("close", "open", "i")]
            f = a.close.shift().rolling(5).min().to_numpy()
            s = np.log(a.close).diff().rolling(20).std(ddof=0).to_numpy()
            stops = np.flatnonzero(c < f)
            for r in g.itertuples():
                t, b, j = r.serial, i.searchsorted(r.anchor), i.searchsorted(r.i)
                self.assertEqual((i[t], j - b), (r.watch_i, r.lag))
                u = stops.searchsorted(t + 1)
                first = stops[u] if u < len(stops) else len(c)
                if r.kind == "D":
                    self.assertEqual(t + 5, b)
                    self.assertLess(j, first)
                    top = c[t : b + 1].max()
                    candidates = (
                        np.flatnonzero(c[b + 1 : min(first, b + 6)] > top) + b + 1
                    )
                    if r.clock == "DS":
                        self.assertEqual(candidates[0], j)
                    if b + 5 < len(c):
                        self.assertEqual(r.S, int(len(candidates) > 0))
                    limit = min(first, b + 21)
                else:
                    self.assertEqual(first, b)
                    if b + 5 < len(c):
                        self.assertEqual(
                            r.R,
                            int(np.max(c[b + 1 : b + 4]) >= f[b] and c[b + 5] >= f[b]),
                        )
                        self.assertEqual(
                            r.D,
                            int(
                                c[b + 5] < f[b]
                                and np.min(c[b : b + 6])
                                <= c[b - 1] * np.exp(-1.5 * s[b - 1])
                            ),
                        )
                    if b + 10 < len(c):
                        self.assertEqual(
                            r.H,
                            int(
                                np.max(c[b + 6 : b + 11]) > np.max(c[t:b])
                                and c[b + 10] >= f[b]
                            ),
                        )
                        self.assertEqual(
                            r.L,
                            int(
                                np.min(c[b + 6 : b + 11]) <= c[b] * np.exp(-1.5 * s[b])
                                and c[b + 10] < c[b]
                            ),
                        )
                    limit = b + 21
                if b + 20 >= len(c):
                    self.assertTrue(np.isnan(r.space))
                    continue
                self.assertEqual(i[b + 20], r.ready20)
                gain = max([1.0, *(c[j + 1 : limit] / o[j + 1])])
                self.assertAlmostEqual(r.space, np.log(gain), places=12)
                self.assertEqual(r.First, int(gain >= np.exp(3 * s[j])))
                for p in (5, 10, 15):
                    actual = getattr(r, "P" + str(p))
                    self.assertEqual(actual, int(np.log(gain) >= np.log1p(p / 100)))
                    if actual != int(gain >= 1 + p / 100):
                        self.assertEqual(gain, 1 + p / 100)
                        boundaries.append((r.cohort, r.clock, p))
        self.assertEqual(boundaries, [("EXT59", "U5", 15)] * 2)

    @unittest.skipUnless(LOCAL, "private inputs")
    def test_waits(self):
        e = pd.read_parquet(ROOT / "events.parquet", filters=[("i", ">=", SPLIT)])
        z = pd.read_parquet(ROOT / "waits.parquet")
        for rule in ("D3", "DS", "U3", "U5"):
            x = z[z.wait == rule].set_index(["code", "watch"])
            active = e[(e.clock == rule) & e.ordinary & e.space.notna()].set_index(
                ["code", "watch"]
            )
            self.assertEqual(set(x[x.seen].index), set(active.index))
            np.testing.assert_allclose(x.loc[active.index, "after"], active.space)
            self.assertTrue((x.before <= x.initial).all())

    @unittest.skipUnless(LOCAL, "private upstream streams")
    def test_direct_bootstrap(self):
        d = pd.read_parquet(ROOT / "eval.parquet")
        tests = read("tests")
        n = END - SPLIT
        selected = tests[(tests.metric == "brier") & (tests.block == 60)].nsmallest(
            1, "p"
        )
        for t in selected.itertuples():
            g = d[d.code.ne(MY) & d.layer.eq(t.layer) & d.task.eq(t.task)].dropna(
                subset=["target", t.ref, t.arm]
            )
            base = (g[t.ref] - g.target) ** 2
            delta = base * 0.99 - (g[t.arm] - g.target) ** 2
            series = np.zeros(n)
            np.add.at(series, g.i - SPLIT, delta)
            rng = np.random.default_rng(5301)
            count = 0
            for _ in range(DRAWS // 1000):
                start = rng.integers(0, n, (1000, (n + 59) // 60))
                idx = (start[:, :, None] + np.arange(60)).reshape(1000, -1)[:, :n] % n
                count += (
                    series[idx].sum(1) >= 2 * series.sum() - base.sum() * 1e-12
                ).sum()
            self.assertAlmostEqual(t.p, (1 + count) / (DRAWS + 1), places=9)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    unittest.main(argv=[sys.argv[0]], verbosity=2)

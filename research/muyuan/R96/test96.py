"""R96 independent tests: frozen cohorts, path order, timing and inference."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from data96 import (
    ARMS,
    CONTRASTS,
    CTRL,
    END,
    EXTRA,
    HERE,
    MY,
    SPLIT,
    data95,
    pairs,
    path,
    sha,
    snapshot,
    verify,
)
from fit95 import distribution
from score83 import signals as original
from score95 import alarms
from score96 import CUM, DRAWS, HOLM, N, weights

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
LOCAL = len(sys.argv) == 5


def read(name):
    return pd.read_csv(ROOT / "report" / (name + ".csv"))


class Checks(unittest.TestCase):
    def test_order(self):
        o = np.full(12, 100.0)
        c = o.copy()
        c[1:5] = [106, 91, 120, 101]
        a = path(c, o, 0, 4, 12, 106, 107, 0.02, 0.02)
        self.assertEqual(
            [a["order" + str(v)] for v in (5, 10, 15)], ["up", "risk", "risk"]
        )
        self.assertEqual((a["High"], a["New5"], a["first_lag"]), (1, 1, 3))
        self.assertAlmostEqual(a["post"], np.log(1.01))
        self.assertEqual(path(c, o, 0, 4, 2, 95, 110, 0.02, 0.02)["order10"], "risk")
        self.assertEqual(path(c, o, 0, 4, 1, 95, 110, 0.02, 0.02)["order5"], "X5")
        self.assertEqual(
            path(c, o, 0, 1, 12, 95, 110, 0.02, 0.02)["order10"], "timeout"
        )

    def test_high(self):
        o = np.full(8, 100.0)
        c = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 108.0, 110.0, 112.0])
        a = path(c, o, 0, 3, 8, 103, 104, 0.02, 0.02)
        self.assertEqual((a["Touch"], a["Over"], a["High"]), (1, 0, 0))
        b = path(c, o, 0, 5, 8, 103, 104, 0.02, 0.02)
        self.assertEqual((b["High"], b["New5"]), (1, 0))
        self.assertTrue(np.isnan(b["post"]))
        o[1] = 110
        b = path(c, o, 0, 7, 8, 103, 104, 0.02, 0.02)
        self.assertEqual(b["New5"], 0)

    def test_prefix(self):
        c = np.array([97.0, 104.0, 99.0, 106.0, 98.0, 140.0])
        for j in range(5):
            self.assertEqual(
                snapshot(c, 0, j, 100, 0.02), snapshot(c[: j + 1], 0, j, 100, 0.02)
            )
        self.assertFalse(
            set(CTRL + EXTRA)
            & {
                "case",
                "High",
                "New5",
                "Long",
                "space",
                "risk",
                "order5",
                "alive5",
                "post",
                "Win10",
                "drift",
                "winner",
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
        f = read("coverage").query("pool=='ORIG'").set_index("clock")
        self.assertEqual(f.loc["D0", "mature"], 170)
        self.assertEqual(f.loc["D3", "mature"], 98)
        self.assertEqual(f.loc["D3", "long_fixed"], 14)
        a = read("fourteen")
        self.assertEqual(len(a), a.case.nunique())
        self.assertEqual(len(a), 14)
        y = pairs().held.to_numpy()[a.case - 1]
        self.assertTrue((y >= 21).all())
        for r in read("long").query("cohort=='active'").itertuples():
            self.assertEqual(a[r.clock + "_" + r.arm].sum(), r.hits)
            self.assertEqual(r.pool_long, r.hits + r.miss)

    def test_race(self):
        a = read("races")
        self.assertTrue((a.up + a.risk + a.X5 + a.timeout == a.n).all())
        self.assertTrue((a.up + a.after_risk == a.full).all())
        b = read("peaks")
        self.assertTrue(
            ((b.touch >= b.over) & (b.over >= b.high) & (b.high >= b.new5)).all()
        )
        self.assertTrue((b.high == b.no_next + b.next).all())
        self.assertTrue((b.after5 <= b.next).all())

    def test_costs(self):
        w = read("waiting")
        for p in ("5", "10", "15"):
            self.assertTrue(
                (w["start" + p] == w["miss" + p] + w["lost" + p] + w["keep" + p]).all()
            )
            self.assertTrue((w["end" + p] == w["new" + p] + w["keep" + p]).all())
        np.testing.assert_allclose(w.initial - w.loss + w.gain, w.late, atol=1e-7)
        self.assertTrue((w.left + w.not_alive == w.n).all())

    def test_matched(self):
        x = read("matched")
        np.testing.assert_allclose(
            x.bias_contribution + x.variance_contribution, x.change, atol=2e-8
        )
        u = x[(x.layer == "BRIDGE") & x["sample"].eq("peers")]
        self.assertEqual(sorted(u.n.tolist()), [68] * 4 + [98] * 4)
        self.assertTrue(u.positive.eq(14).all())
        for r in u.itertuples():
            a = read("fourteen")
            for k in ("before", "after"):
                clock = r.from_clock if k == "before" else r.to_clock
                self.assertEqual(getattr(r, "hits_" + k), a[clock + "_" + r.arm].sum())

    def test_comparisons(self):
        t = read("tests")
        self.assertEqual(len(t), N * 3)
        self.assertTrue((t.strict_p == 1).all())
        for _, a in t.groupby("block"):
            g = a.sort_values("p")
            self.assertEqual(len(g), 600)
            np.testing.assert_allclose(
                np.minimum(1, np.maximum.accumulate(g.p * np.arange(HOLM, 4, -1))),
                g.holm604,
                atol=1e-8,
            )
            np.testing.assert_allclose(np.minimum(1, g.p * CUM), g.bound5081, atol=1e-8)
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
            self.assertEqual(len(a), 300)
            expected = np.where(
                a.metric == "brier",
                100 * (1 - a.brier_arm / a.brier_ref),
                100 * (a.hits_arm - a.hits_ref) / a.positive,
            )
            np.testing.assert_allclose(expected, a.effect, atol=2e-7, equal_nan=True)

    @unittest.skipUnless(LOCAL, "private inputs")
    def test_streams(self):
        verify(ROOT, "eval")
        old = pd.read_parquet(Path(sys.argv[2]) / "events.parquet")
        e = pd.read_parquet(ROOT / "events.parquet")
        k = ["code", "watch", "clock"]
        parent = old[old.clock.isin(["D0", "D3", "U3", "U5"])].set_index(k).sort_index()
        g = e[e.clock != "D5"].set_index(k).sort_index()
        self.assertTrue(g.index.equals(parent.index))
        np.testing.assert_allclose(g.full, parent.space, equal_nan=True, atol=1e-11)
        for col in ("s20", "ordinary", "eligible", "ready20", "i", "case"):
            np.testing.assert_array_equal(parent[col], g[col])
        for tag in ("dev", "eval"):
            f = pd.read_csv(ROOT / (tag + "_folds.csv"))
            self.assertTrue(((f.latest < f.cut) & (f.last_decision + 60 < f.cut)).all())
            p = pd.read_parquet(ROOT / (tag + ".parquet"))
            self.assertFalse(p.duplicated(["layer", "task", "code", "watch"]).any())
            self.assertTrue(p.loc[p.ready.isna(), "target"].isna().all())
            z = p[p.task.str.startswith(("TD_", "TU_"))]
            for kind in ("U", "D"):
                a = z[z.task.str.startswith("T" + kind)].merge(
                    e[e.clock == kind + "3"][["code", "watch", "i", "eligible"]],
                    on=["code", "watch"],
                    validate="m:1",
                )
                self.assertEqual(len(a), len(z[z.task.str.startswith("T" + kind)]))
                self.assertTrue((a.eligible & (a.i_x > a.i_y)).all())

    @unittest.skipUnless(LOCAL, "private upstream streams")
    def test_budgets(self):
        d = pd.read_parquet(ROOT / "eval.parquet")
        for task, layer in [
            ("TU_Win10", "EXT90"),
            ("D3_Long", "BRIDGE"),
            ("U3_Win5", "EXT59"),
            ("D5_High", "FIXED_ONLY"),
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
        orig, _, _ = data95.base.data89.inputs(ev)
        x = pd.read_parquet(src / "bars.parquet")
        x = x[~x.is_suspended].copy()
        for name in ("open", "close"):
            x[name] = x[name] * x.adj_factor
        panels = {**orig, **dict(tuple(x.groupby("code")))}
        e = pd.read_parquet(ROOT / "events.parquet", filters=[("i", ">=", SPLIT)])
        for code, group in e.groupby("code"):
            a = panels[code]
            a = a[a.i.between(0, END - 1)].reset_index(drop=True)
            c, o, i = (a[k].to_numpy() for k in ("close", "open", "i"))
            stops = np.flatnonzero(c < a.close.shift().rolling(5).min().to_numpy())
            for r in group.itertuples():
                t = r.serial
                b = i.searchsorted(r.anchor)
                j = b + r.lag
                self.assertEqual(i[j], r.i)
                if r.kind == "D":
                    ix = stops.searchsorted(t + 1)
                    end = stops[ix] if ix < len(stops) else len(c)
                    self.assertGreater(end, j)
                    if t + 20 < len(c):
                        self.assertEqual(r.Long, end > t + 20)
                    k = c[t : b + 1].max()
                else:
                    end = len(c)
                    k = c[t:b].max()
                if b + 20 >= len(c):
                    self.assertTrue(np.isnan(r.space))
                    continue
                sig = np.std(np.diff(np.log(c[b - 20 : b + 1])))
                self.assertAlmostEqual(r.anchor_sigma, sig)
                top = max(k, max(c[b : j + 1]))
                future = c[j + 1 : min(b + 21, end)]
                m = max(future, default=0.0)
                self.assertEqual(r.High, m > top)
                self.assertEqual(r.Touch, m >= k)
                self.assertEqual(r.Over, m > k)
                self.assertEqual(
                    r.New5, m > 0 and np.log(m / max(o[j + 1], top)) >= np.log1p(0.05)
                )
                for horizon in (b + 20, j + 15):
                    outcomes = {}
                    best = 0.0
                    for day in range(j + 1, horizon + 1):
                        rise = np.log(c[day] / o[j + 1])
                        if rise <= -1.5 * sig or day == end:
                            default = "risk" if rise <= -1.5 * sig else "X5"
                            break
                        best = max(best, rise)
                        for p in (5, 10, 15):
                            if rise >= np.log1p(p / 100):
                                outcomes[p] = "up"
                    else:
                        default = "timeout"
                    if horizon == b + 20:
                        self.assertAlmostEqual(r.space, best)
                        for p in (5, 10, 15):
                            self.assertEqual(
                                getattr(r, "order" + str(p)), outcomes.get(p, default)
                            )
                    else:
                        self.assertAlmostEqual(r.equal_space, best)

    @unittest.skipUnless(LOCAL, "private inputs")
    def test_milestones(self):
        a = pd.read_parquet(ROOT / "eval.parquet")
        for k in ("U3", "U5", "D3", "D5"):
            x = a[a.task.str.startswith(k + "_Win")]
            for arm in ARMS:
                p = x.pivot(
                    index=["layer", "code", "watch"], columns="task", values=arm
                ).dropna()
                self.assertTrue(
                    (
                        (p[k + "_Win5"] >= p[k + "_Win10"])
                        & (p[k + "_Win10"] >= p[k + "_Win15"])
                    ).all()
                )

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

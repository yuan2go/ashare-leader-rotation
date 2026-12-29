"""Regression and independent replay of the selected 250,000-draw contrasts."""

import json
import sys
import unittest
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
import pandas as pd
from data94 import (
    ARMS,
    CONTRASTS,
    END,
    HERE,
    MY,
    OLD,
    SPLIT,
    pairs,
    path,
    prev,
    sha,
    trigger,
    verify,
)
from fit94 import maps
from report94 import check_prior
from scipy.special import expit
from score83 import signals as original
from score94 import CUM, DRAWS, HOLM, N, alarms, weights

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
LOCAL = len(sys.argv) == 5


def read(name):
    return pd.read_csv(ROOT / "report" / (name + ".csv"))


class Checks(unittest.TestCase):
    def test_negative(self):
        x = np.arange(-5.0, 5.0)
        y = (x < 0).astype(float)
        v = maps(x, y)
        self.assertLess(v["Free"][1], 0)
        self.assertEqual(v["Mono"], (0.0, 0.0))
        for k in ["Raw", "Offset"]:
            a, b = v[k]
            self.assertTrue(np.all(np.diff(expit(a + b * x)) > 0))
        a, b = v["Offset"]
        self.assertAlmostEqual(expit(a + b * x).mean(), y.mean())
        v = maps(x, 1 - y)
        self.assertEqual(v["Mono"], v["Free"])
        self.assertGreater(v["Free"][1], 0)

    def test_trigger(self):
        c = np.full(55, 100.0)
        c[24] = 92.0
        c[30] = 96.0
        c[31] = 101.0
        c[35] = 100.0
        self.assertEqual(trigger(c, 30, len(c))["moving"], 1)
        self.assertEqual(trigger(c, 30, len(c))["outcome"], "recovered")
        self.assertEqual(trigger(c, 30, 35)["outcome"], "pending")
        c[31:36] = 84.0
        self.assertEqual(trigger(c, 30, len(c))["outcome"], "damaged")
        c[30] = 92.0
        self.assertEqual(trigger(c, 30, len(c))["moving"], 1)
        c[30] = 91.0
        self.assertEqual(trigger(c, 30, len(c))["moving"], 0)

    def test_acceleration(self):
        c = np.full(70, 100.0)
        o = c.copy()
        d = 35
        i = np.arange(len(c))
        c[d + 4 :] = 111.0
        f = path(c, o, i, d - 5, d, len(c), 0.02)
        self.assertTrue(f["ordinary"])
        self.assertEqual(f["Late"], 1)
        self.assertEqual(f["Late15"], 0)
        c[d + 3] = 105.1
        self.assertEqual(path(c, o, i, d - 5, d, len(c), 0.02)["Late"], 0)
        c[d + 3] = 104.0
        c[d + 4 : d + 15] = 104.0
        slow = path(c, o, i, d - 5, d, len(c), 0.02)
        self.assertEqual((slow["slow10"], slow["Late"]), (1, 0))
        c[d + 1] = 90.0
        self.assertEqual(path(c, o, i, d - 5, d, len(c), 0.02)["slow10"], 0)
        c[d + 1 :] = 115.0
        f2 = path(c, o, i, d - 5, d, d + 8, 0.02)
        for k in ["ordinary", "lift2", "lift3"]:
            self.assertEqual(f[k], f2[k])
        self.assertTrue(np.isnan(f2["Damage"]) and np.isnan(f2["Late"]))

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
        old = pd.read_csv(OLD / "report/long33.csv")
        new = read("long33")
        np.testing.assert_array_equal(new["case"], old["case"])
        for k in (1, 3, 5):
            for model in ("B", "Z"):
                np.testing.assert_array_equal(
                    new["Free" + model + str(k)], old[f"{model}{k}_alert"]
                )
        u = read("calls").query("k==0")
        for row in u.itertuples():
            self.assertEqual(
                new[[row.arm + str(k) for k in (1, 3, 5)]].any(axis=1).sum(), row.hits
            )

    def test_partitions(self):
        a = read("triggers")
        self.assertEqual(a.query('outcome=="all"').n.sum(), 745)
        self.assertEqual(a.query('outcome!="all"').n.sum(), 745)
        f = read("fixed745")
        self.assertTrue((f.groupby("k").n.sum() == 745).all())
        self.assertTrue((f[f["long"]].n == 33).all())
        b = read("mechanism")
        self.assertTrue((b.tech + b.damage + b.other == b.breaks).all())
        v = read("late")
        self.assertTrue(
            ((v.late <= v.slow10) & (v.slow10 <= v.hit10) & (v.hit10 <= v.n)).all()
        )

    def test_comparisons(self):
        t = read("tests")
        self.assertEqual(len(t), N * 3)
        self.assertTrue((t.strict_p == 1).all())
        for _, a in t.groupby("block"):
            g = a.sort_values("p")
            self.assertEqual(len(g), 1260)
            np.testing.assert_allclose(
                np.minimum(1, np.maximum.accumulate(g.p * np.arange(HOLM, 4, -1))),
                g.holm1264,
                atol=1e-8,
            )
            np.testing.assert_allclose(np.minimum(1, g.p * CUM), g.bound3793, atol=1e-8)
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
            self.assertEqual(len(a), 180)
            expected = np.where(
                a.metric == "brier",
                100 * (1 - a.brier_arm / a.brier_ref),
                100 * (a.hits_arm - a.hits_ref) / a.positive,
            )
            np.testing.assert_allclose(expected, a.effect, atol=2e-7, equal_nan=True)
        self.assertTrue((read("prior").maximum < 1e-8).all())

    def test_thresholds(self):
        # A quantile linearly interpolated on probabilities need not commute
        # with a log-odds shift. The D5 Long alerts must still match exactly.
        a = read("models")
        for model in ["Z", "B"]:
            cols = ["n", "hits", "false", "pending"]
            raw = a[a.arm == "Raw" + model].set_index(["layer", "task", "sample"])
            shift = a[a.arm == "Offset" + model].set_index(["layer", "task", "sample"])
            delta = (raw[cols] - shift[cols]).stack()
            self.assertEqual(
                delta[delta != 0].to_dict(),
                {
                    ("FIXED_ONLY", "3_Damage", "peers", "false"): 1,
                    ("FIXED_ONLY", "3_Break3", "MY", "hits"): 1,
                    ("FIXED_ONLY", "5_First", "peers", "hits"): -1,
                }
                if model == "Z"
                else {},
            )
        g = read("calls").query("k==0")
        self.assertTrue((g.nonlong == g.false + g.pending).all())

    @unittest.skipUnless(LOCAL, "private upstream streams")
    def test_interpolation(self):
        d = pd.read_parquet(ROOT / "eval.parquet")
        changes = d[(d.RawZ > d.gate_RawZ) != (d.OffsetZ > d.gate_OffsetZ)]
        self.assertEqual(len(changes), 3)
        self.assertTrue(changes.layer.eq("FIXED_ONLY").all())
        # Recover the two bracketing inner logits and interpolate by hand.
        import fit94

        brackets = {}

        def capture(s, y):
            params = maps(s, y)
            x = np.sort(s)
            j, w = divmod(9 * (len(x) - 1), 10)
            bounds = x[j : j + 2]
            p = expit(bounds)
            q = expit(bounds + params["Offset"][0])
            brackets[
                (
                    round(params["Free"][1], 10),
                    round((p[0] * (10 - w) + p[1] * w) / 10, 10),
                )
            ] = (bounds, (q[0] * (10 - w) + q[1] * w) / 10)
            return params

        with (
            TemporaryDirectory(dir=ROOT.parent) as tmp,
            patch.object(fit94, "ALL", ["FIXED_ONLY"]),
            patch.object(fit94, "maps", capture),
        ):
            folder = Path(tmp)
            for name in (
                "inputs.json",
                "events.parquet",
                "dev.parquet",
                "dev_folds.csv",
                "dev.lock",
                "power.csv",
                "power.lock",
            ):
                copyfile(ROOT / name, folder / name)
            for k in (3, 5):
                fit94.clock(Path(sys.argv[3]), folder, "eval", k)
        for r in changes.itertuples():
            bounds, q = brackets[round(r.betaZ, 10), round(r.gate_RawZ, 10)]
            self.assertLess(bounds[0], r.sZ)
            self.assertLess(r.sZ, bounds[1])
            self.assertAlmostEqual(r.gate_OffsetZ, q, places=12)

    def test_direction(self):
        a = read("within")
        for name in ("B", "Z"):
            c = a[a.arm.str.endswith(name)].pivot(
                index=["layer", "task"], columns="arm", values="auc"
            )
            np.testing.assert_allclose(
                c["Offset" + name], c["Raw" + name], equal_nan=True
            )

    @unittest.skipUnless(LOCAL, "private upstream streams")
    def test_frozen(self):
        verify(ROOT, "eval")
        check_prior(ROOT, Path(sys.argv[2]))
        d = pd.read_parquet(ROOT / "eval.parquet")
        late = d[d.task.str.endswith("_Late")]
        e = pd.read_parquet(ROOT / "events.parquet")
        key = ["code", "watch", "k"]
        v = late.merge(e[key + ["ordinary", "Late"]], on=key, validate="m:1")
        self.assertEqual(len(v), len(late))
        self.assertTrue(v.ordinary.all())
        np.testing.assert_array_equal(v.target, v.Late)
        for tag in ("dev", "eval"):
            f = pd.read_csv(ROOT / (tag + "_folds.csv"))
            self.assertTrue((f.latest < f.cut).all())

    @unittest.skipUnless(LOCAL, "private upstream streams")
    def test_budgets(self):
        d = pd.read_parquet(ROOT / "eval.parquet")
        for task, layer in [
            ("5_Long", "EXT90"),
            ("3_Late", "BRIDGE"),
            ("1_Damage", "EXT59"),
            ("1_Tech", "FIXED_ONLY"),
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

    @unittest.skipUnless(LOCAL, "private upstream streams")
    def test_replay(self):
        ev, src = map(Path, sys.argv[3:])
        orig, _, _ = prev.data89.inputs(ev)
        x = pd.read_parquet(src / "bars.parquet")
        x = x[~x.is_suspended].copy()
        for key in ["close", "open"]:
            x[key] = x[key] * x.adj_factor
        panels = {**orig, **dict(tuple(x.groupby("code")))}
        e = pd.read_parquet(ROOT / "events.parquet")
        for code, g in e[e.eligible & e.i.ge(SPLIT)].groupby("code"):
            raw = panels[code]
            a = raw[raw.i.between(0, END - 1)].reset_index(drop=True)
            o, c, i = (a[k].to_numpy() for k in ["open", "close", "i"])
            lines = a.close.shift().rolling(5).min().to_numpy()
            volatility = (
                np.log(a.close).diff().rolling(20).std(ddof=0).shift().to_numpy()
            )
            stops = np.flatnonzero(c < lines)
            for r in g.itertuples():
                d = i.searchsorted(r.i)
                t = d - r.k
                u = stops.searchsorted(d + 1)
                first = stops[u] if u < len(stops) else len(i)
                regular = max(c[t + 1 : d + 1]) < 1.05 * o[t + 1] and np.exp(
                    -r.s20
                ) <= c[d] / o[t + 1] <= np.exp(r.s20)
                self.assertEqual(r.ordinary, regular)
                if d + 8 < len(i):
                    self.assertEqual(i[d + 8], r.ready8)
                    tech = damage = False
                    if first <= d + 3:
                        fixed = c[first] >= lines[first - 1]
                        recovered = np.any(c[first + 1 : first + 4] >= lines[first])
                        sustained = c[first + 5] >= lines[first]
                        tech = fixed and recovered and sustained
                        damage = not sustained and np.min(c[first : first + 6]) <= c[
                            first - 1
                        ] * np.exp(-1.5 * volatility[first])
                    self.assertEqual(r.Tech, int(tech))
                    self.assertEqual(r.Damage, int(damage))
                else:
                    self.assertTrue(np.isnan(r.Tech) and np.isnan(r.Damage))
                if d + 20 >= len(i):
                    self.assertTrue(np.isnan(r.Late))
                    continue
                for target, column in [(1.10, "Late"), (1.15, "Late15")]:
                    hit = False
                    for j in range(4, 21):
                        if d + j >= first:
                            break
                        if c[d + j] / o[d + 1] >= target:
                            hit = max(c[d + 1 : d + 4]) / o[d + 1] < 1.05 and (
                                c[d + j] / c[d + 3]
                            ) ** 3 > (c[d + 3] / o[d + 1]) ** (j - 3)
                            break
                    self.assertEqual(getattr(r, column), int(hit))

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

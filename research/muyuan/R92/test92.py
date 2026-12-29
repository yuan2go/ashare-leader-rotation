"""Public checks, private event replay and a direct bootstrap index cross-check."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from data92 import (
    ARMS,
    BLOCKS,
    CONTROL,
    END,
    EXTRA,
    HERE,
    SPLIT,
    base,
    data89,
    geometry,
    pairs,
    recovery,
    relative,
    sha,
    verify,
)
from fit92 import ALL, CLOCKS, specifications
from lake92 import reference
from report83 import shifts
from report92 import shift_summary
from score83 import signals

BASE = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
LOCAL = len(sys.argv) == 4


def read(name):
    return pd.read_csv(BASE / "report" / (name + ".csv"))


class Checks(unittest.TestCase):
    def test_entry_clock(self):
        c = np.log(100 + np.arange(100) * 0.1 + np.sin(np.arange(100)))
        o = c + 0.002
        for k in CLOCKS:
            d = 66 + k
            f = geometry(c, o, d, k, 0.02)
            self.assertEqual(f, geometry(c[: d + 1], o[: d + 1], d, k, 0.02))
            b = geometry(c + 2, o + 2, d, k, 0.02)
            np.testing.assert_allclose(list(b.values()), list(f.values()), atol=1e-10)
            self.assertTrue(f["next_gap"] <= f["floor_gap"] + 1e-12)
        self.assertEqual(geometry(c, o, 67, 1, 0.02)["since_recovery"], 0.0)

    def test_low_rolls_off(self):
        c = np.zeros(71)
        c[-6:] = [-0.10, -0.04, -0.03, -0.02, -0.01, -0.04]
        f = geometry(c, c, 70, 3, 0.02)
        self.assertAlmostEqual(f["floor_gap"], 3.0)
        self.assertEqual(f["next_gap"], 0.0)
        self.assertEqual(f["at_low"], 1.0)
        self.assertEqual(geometry(c, c, 70, 3, 0), {})

    def test_pullback(self):
        self.assertEqual(recovery(np.array([0, 4, 2, 3, 4])), (1.0, 1.0, 0.5))
        self.assertEqual(recovery(np.array([0, 4, 2, 3])), (1.0, 0.5, 0.0))
        self.assertEqual(recovery(np.array([0, 4, 2])), (1.0, 0.0, 0.0))
        self.assertEqual(recovery(np.array([0, 4, 5, 6])), (0.0, 0.0, 0.0))
        # Later retest of the same low does not move the first valley.
        self.assertEqual(recovery(np.array([0, 4, 2, 2, 4])), (1.0, 1.0, 0.5))

    def test_peer(self):
        n = 26
        sector = np.zeros(n, dtype=int)
        keep = np.arange(n) > 0
        ret = np.arange(n, dtype=float)
        sample = np.array([0])
        sd = np.ones(n)
        ret[0] = 1e6
        ret[21:] = np.nan
        self.assertEqual(reference(keep, sector, ret, sd, sample)[0], 10.5)
        ret[20] = np.nan
        self.assertTrue(np.isnan(reference(keep, sector, ret, sd, sample)[0]))
        c = np.arange(6) * 0.02
        vals = relative(c, np.arange(6), 5, 3, 0.01, np.ones(6) * 0.01)
        np.testing.assert_allclose(vals, [np.sqrt(3), np.sqrt(5), 1])
        self.assertTrue(
            np.isnan(
                relative(c, np.array([0, 1, 2, 3, 4, 6]), 5, 3, 0.01, np.ones(7))
            ).all()
        )

    def test_groups(self):
        for layer in ALL:
            b, cols, idx = specifications(layer)
            self.assertEqual(len(cols), len(set(cols)))
            self.assertTrue(set(CONTROL) <= set(b))
            self.assertEqual(cols, b + EXTRA)
            for arm, indices in zip(ARMS, idx, strict=True):
                missing = set(cols) - {cols[j] for j in indices}
                self.assertEqual(
                    missing, set(EXTRA if arm == "B" else BLOCKS.get(arm, []))
                )

    def test_maturity(self):
        c = np.ones(30)
        o = np.ones(30)
        c[7] = 1.5
        for k in CLOCKS:
            row = base.outcomes(c, o, np.arange(30), 6, 26, {7}, 0.02, k)
            self.assertNotIn("First", row)
            self.assertFalse(row["Life"])
            row = base.outcomes(c, o, np.arange(30), 6, 27, {7}, 0.02, k)
            self.assertFalse(row["First"])
            self.assertEqual(row["readyLong"], 26 - k)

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
        a = read("tests")
        self.assertEqual(len(a), 1350)
        self.assertTrue(a.strict_p.eq(1).all())
        for _, g in a.groupby("block"):
            z = g.sort_values("p")
            v = np.minimum(
                1, np.maximum.accumulate(z.p.to_numpy() * np.arange(454, 4, -1))
            )
            np.testing.assert_allclose(v, z.holm454, atol=1e-8)
        u = read("comparisons")
        self.assertEqual(len(u), 225)
        self.assertTrue(u.groupby(["layer", "task"]).n.nunique().eq(1).all())
        self.assertTrue(
            (u.equal_fp <= u.base_false).all() and (u.equal_fp <= u.full_false).all()
        )
        b = a[a.block == 60].merge(u, on=["layer", "task", "arm"], validate="m:1")
        est = np.where(
            b.metric == "brier",
            100 * (1 - b.brier_full / b.brier_base),
            100 * (b.full_hits - b.base_hits) / b.events,
        )
        np.testing.assert_allclose(b.effect, est, atol=1e-6)
        self.assertEqual(len(b), 450)
        q = read("models").query('sample=="peers" and arm=="Z"')
        m = u[u.arm == "B"].merge(q, on=["layer", "task"], validate="1:1")
        self.assertTrue(
            (m.equal_B == m.equal_base).all() and (m.equal_arm == m.equal_full).all()
        )

    def test_cross_round_and_reader(self):
        keys = ["layer", "task"]
        matched = pd.read_csv(BASE / "matched.csv").query('sample=="peers"')
        annual = pd.read_csv(BASE / "annual.csv")
        cmp = read("comparisons").query('arm=="B"').set_index(keys).sort_index()
        for group in (matched, annual):
            total = group.groupby(keys)[["n", "positive"]].sum()
            np.testing.assert_array_equal(total.index.to_list(), cmp.index.to_list())
            np.testing.assert_array_equal(
                total.to_numpy(), cmp[["n", "events"]].to_numpy()
            )
        np.testing.assert_allclose(
            matched.set_index(keys).sort_index()[["brier_B", "brier_Z"]],
            cmp[["brier_base", "brier_full"]],
            atol=1e-9,
        )
        page = (BASE / "review.html").read_text("utf8")
        for key in ("ORIG", "EXT59", "EXT90", "MY"):
            self.assertIn(f'for="t{key}"', page)
            self.assertIn(f"#t{key}:checked~#p{key}", page)
            self.assertIn(f'<article id="p{key}">', page)
        union = read("union").query('arm=="Z" and layer=="BRIDGE"').iloc[0]
        self.assertEqual(page.count('class="miss"'), union.miss)
        self.assertEqual(page.count('class="hit"'), 33 - union.miss)
        self.assertIn(f"合计命中 {33 - union.miss} 笔，误报 {union.false} 笔", page)
        for text in ("<script", "http://", "https://", "nan%"):
            self.assertNotIn(text, page)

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
                self.assertAlmostEqual(
                    np.log(c[j] / c[j - 5 : j].min()) / sigma[j], r.floor_gap, places=8
                )
                self.assertAlmostEqual(
                    np.log(c[j] / c[j - 4 : j + 1].min()) / sigma[j],
                    r.next_gap,
                    places=8,
                )
                self.assertAlmostEqual(
                    np.log(c[j] / o[j - r.k + 1]), r.net_entry, places=10
                )
                self.assertAlmostEqual(
                    np.log(c[j - 4 : j + 1].min() / c[j - r.k - 4 : j - r.k + 1].min())
                    / sigma[j],
                    r.raise_line,
                    places=8,
                )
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
    def test_high_recall(self):
        # Independent chronological budget and direct calendar-index resampling.
        a = pd.read_parquet(BASE / "eval.parquet")
        g = a[a.code.ne(base.MY) & (a.layer == "BRIDGE") & (a.task == "5_First")]
        n = END - SPLIT
        timeline = np.zeros((n, 2))
        for _, rows in g.groupby("code"):
            for arm, sign in [("High", -1), ("Z", 1)]:
                alerts = []
                for r in rows.sort_values("i").itertuples():
                    if sign > 0 and r.target == 1:
                        timeline[r.i - SPLIT, 1] += 1
                    if not getattr(r, arm) > getattr(r, "gate_" + arm):
                        continue
                    if alerts and r.i - alerts[-1].i < 10:
                        continue
                    used = sum(
                        r.i - t.i < 242 and not (t.target == 1 and t.ready < r.i)
                        for t in alerts
                    )
                    if used < 8:
                        alerts.append(r)
                        if r.target == 1:
                            timeline[r.i - SPLIT, 0] += sign
        self.assertEqual(timeline.sum(0).tolist(), [11, 93])
        starts = np.random.default_rng(5301).integers(
            0, n, size=(10000, (n + 59) // 60)
        )
        dist = timeline[:, 0] - 0.01 * timeline[:, 1]
        count = 0
        for batch in np.array_split(starts, 50):
            indices = (batch[:, :, None] + np.arange(60)) % n
            total = dist[indices.reshape(len(batch), -1)[:, :n]].sum(1)
            count += (total >= 2 * dist.sum() - 1e-9).sum()
        ref = (
            read("tests")
            .query(
                'layer=="BRIDGE" and task=="5_First" and arm=="High" and metric=="recall" and block==60'
            )
            .iloc[0]
        )
        self.assertAlmostEqual((1 + count) / 10001, ref.p, places=10)

    @unittest.skipUnless(LOCAL, "requires local predictions")
    def test_offsets(self):
        a = pd.read_parquet(BASE / "eval.parquet")
        b = a[(a.layer == "BRIDGE") & a.task.eq("1_First") & a.code.ne(base.MY)].dropna(
            subset=["target", "B"]
        )
        for arm in ("B", "Relative"):
            g = b.assign(B=b[arm])
            ref = shifts(g)
            alt = shift_summary(g)
            self.assertAlmostEqual(ref[0]["gain_pct"], alt["observed"], places=8)
            self.assertEqual(
                sum(t["gain_pct"] >= ref[0]["gain_pct"] for t in ref[1:]),
                alt["as_good"],
            )
            self.assertEqual(np.median([t["overlap"] for t in ref[1:]]), alt["overlap"])
        f = pd.read_csv(BASE / "eval_folds.csv")
        self.assertTrue((f.latest < f.cut).all())


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    unittest.main(argv=[sys.argv[0]], verbosity=2)

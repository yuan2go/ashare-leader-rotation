"""Reconcile public R85/R86 results, fixed clocks and optional original observations."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from data87 import HERE, MY, R86, data86, inputs
from fit84 import verify

REPORT = Path(sys.argv[1]) / "report" if len(sys.argv) > 1 else HERE / "report"


def read(name, folder=REPORT):
    return pd.read_csv(folder / (name + ".csv"), dtype={"code": str})


class Test87(unittest.TestCase):
    def test_universe(self):
        z = read("universe")
        self.assertEqual(
            z.query("sample=='peers'").status.value_counts().to_dict(),
            {"ordinary": 20, "tail": 2, "eligible": 723},
        )
        q = z.query("status=='eligible'")
        old = read("intervals", R86 / "report")
        key = ["sample", "code", "day"]
        cols = ["chosen", "reset", "log_change", "span"]
        pd.testing.assert_frame_equal(
            q.set_index(key)[cols].sort_index(),
            old.set_index(key)[cols].sort_index(),
            check_dtype=False,
        )
        b = q.query("sample=='peers' and chosen==1")
        self.assertEqual(
            (len(b), b.reset.sum(), (b.log_change > 0).sum()), (172, 148, 131)
        )
        x = q.query("reset==1")
        np.testing.assert_allclose(
            x.pre + x.trigger + x.overnight, x.log_change, atol=1e-9
        )
        for t in read("decomposition").itertuples():
            a = q[q["sample"] == t.sample]
            win = a.log_change.gt(0).groupby(a.chosen).mean()
            self.assertAlmostEqual(t.mix + t.within, win[1] - win[0])

    def test_fixed(self):
        f = read("fixed").query("sample=='peers'")
        self.assertEqual(len(f), 723 * 3)
        self.assertTrue(f.query("mature==0").ret.isna().all())
        self.assertEqual(f.groupby("h").mature.sum().tolist(), [722, 721, 720])
        self.assertEqual(
            f.query("chosen==1")
            .groupby("h")
            .ret.apply(lambda x: (x > 0).sum())
            .tolist(),
            [80, 88, 97],
        )
        for t in (
            read("contrasts").query("sample=='peers' and metric=='ret'").itertuples()
        ):
            a = f[(f.h == t.h) & (f.mature == 1)].copy()
            a["bin"] = pd.cut(a.gap, [-1, 0.02, 0.05, 1])
            keys = ["code", "year"] + ([] if t.control == "base" else ["bin"])
            b = a.groupby(keys, observed=True)
            subset = a.chosen.eq(1)
            if t.control == "bin":
                subset &= b.chosen.transform("min").eq(0)
            self.assertEqual(subset.sum(), t.n)
            self.assertAlmostEqual(
                (a.ret - b.ret.transform("mean"))[subset].mean(), t.difference
            )

    def test_accounts(self):
        src = read("sources")
        ac = read("books").query("scene=='normal'")
        key = ["sample", "code", "arm"]
        cmp = src.merge(ac, on=key, validate="1:1")
        self.assertEqual(len(cmp), 22 * 8)
        np.testing.assert_allclose(
            cmp.large + cmp.small + cmp.rest, np.log1p(cmp.gross), atol=1e-8
        )
        waves = read("waves", R86 / "report")
        for row in cmp.query("arm!='Half'").itertuples():
            g = waves[
                (waves["sample"] == row.sample)
                & (waves.code == row.code)
                & (waves.arm == row.arm)
            ]
            big = g[g.rise >= 0.2]
            self.assertAlmostEqual(big.cover.sum(), row.big_sum)
            self.assertAlmostEqual((big.signed * big.width).sum(), row.large)
            self.assertAlmostEqual((g.signed * g.width).sum(), row.large + row.small)
        for t in read("timing").query("scene=='normal'").itertuples():
            a = cmp[(cmp["sample"] == t.sample) & (cmp.arm == t.arm)]
            self.assertAlmostEqual(t.log, a.total.mean())
            self.assertAlmostEqual(t.cover, a.big_sum.sum() / a.big.sum())
            if t.arm == "HOLD":
                self.assertAlmostEqual(t.log, t.log_mean)

    def test_bridge(self):
        # Recombine differences between two continuous accounts using disjoint intervals.
        a = read("universe").query("chosen==1 and status=='eligible'")
        books = (
            read("books")
            .query("scene=='normal'")
            .pivot(index=["sample", "code"], columns="arm", values="gross")
        )
        for arm, weight in [("R1", 1), ("Half", 0.5)]:
            expected = np.log1p(books[arm]) - np.log1p(books.E)
            got = (
                np.log1p(weight * np.expm1(a.log_change))
                .groupby([a["sample"], a.code])
                .sum()
            )
            np.testing.assert_allclose(
                got.reindex(expected.index, fill_value=0), expected, atol=1e-8
            )

    def test_inference(self):
        t = read("tests")
        self.assertEqual(t.groupby("block").size().to_dict(), {20: 24, 60: 24, 120: 24})
        self.assertTrue(t[["strict_p", "holm28"]].eq(1).all().all())
        a = read("models").query("sample=='peers'").set_index(["layer", "task", "arm"])
        for k in t[t.block == 60].itertuples():
            b = a.loc[k.layer, k.task, "B"]
            z = a.loc[k.layer, k.task, k.arm]
            value = (
                (1 - z.brier / b.brier)
                if k.metric == "brier"
                else (z.hits - b.hits) / b.events
            )
            self.assertAlmostEqual(k.effect, 100 * value, places=6)
        folds = read("folds")
        self.assertTrue((folds.latest < folds.cut).all())

    @unittest.skipUnless(len(sys.argv) > 2, "requires locked inputs")
    def test_private(self):
        dest, ev = map(Path, sys.argv[1:3])
        verify(dest, "eval")
        panels, rows, _ = inputs(ev)
        events = pd.read_parquet(dest / "events.parquet")
        p = pd.read_parquet(dest / "eval.parquet")
        self.assertTrue((p[p.target.notna()].ready < data86.prev.END).all())
        self.assertEqual(
            len(events[(events.code != MY) & (events.i >= data86.prev.SPLIT)]), 725
        )
        f = read("fixed").query("mature==1")
        for code, g in panels.items():
            c, o = g.close, g.open
            h = c.rolling(10).max()
            signal = c > h.shift()
            days = dict(zip(g.dt, range(len(g))))
            for t in events[events.code == code].itertuples():
                d = days[t.watch] + 1
                self.assertEqual(t.dt, g.dt.iat[d])
                self.assertFalse(signal.iat[d])
                self.assertAlmostEqual(t.width, np.log(c.iat[d] / h.iat[d]))
                self.assertEqual(t.recovered, c.iat[d] >= min(c.iloc[d - 6 : d - 1]))
                if d + 6 < len(g):
                    self.assertEqual(t.ready, g.i.iat[d + 6])
                    self.assertEqual(t.T, o.iat[d + 6] > o.iat[d + 1])
                    self.assertEqual(t.Y, signal.iloc[d + 1 : d + 6].any())
            for t in f[f.code == code].itertuples():
                i = days[t.day] + 2
                self.assertEqual(days[t.entry], i)
                self.assertEqual(days[t.end], i + t.h)
                self.assertAlmostEqual(t.ret, np.log(o.iat[i + t.h] / o.iat[i]))
                self.assertEqual(t.hit, signal.iloc[i : i + t.h].any())
        books = (
            read("books")
            .query("arm=='Half' and sample!='peers'")
            .set_index(["sample", "scene"])
        )
        for key, deals in read("half_fills").groupby(["sample", "scene"]):
            fills = {r.date: r for r in deals.itertuples()}
            cash, n = 40000000, 0
            for r in rows:
                date = r["date"]
                if key[0] == "MY_eval" and not "2023-01-03" <= date <= "2026-06-30":
                    continue
                cash += int(n * r["div"] * 100 + 0.5)
                n += int(n * r["bonus"] + 1e-9)
                if date in fills:
                    t = fills[date]
                    sell = t.target == 0
                    slip = (7 if key[1] == "slip7" else 2) / 10000
                    price = int(
                        r["open"] * 100 * (1 - slip if sell else 1 + slip) + 0.5
                    )
                    price = min(
                        max(price, round(r["lower"] * 100)), round(r["upper"] * 100)
                    )
                    value = price * t.qty
                    fee = max(500, (value * 25 + 50000) // 100000)
                    if sell:
                        self.assertEqual(t.qty, n)
                        divisor = 1000 if date < "2023-08-28" else 2000
                        fee += (value + divisor // 2) // divisor
                    else:
                        self.assertEqual(t.qty % 100, 0)
                        budget = cash // 2 if t.reason == "restore" else cash
                        self.assertLessEqual(value + fee, budget)
                        more = value + 100 * price
                        self.assertGreater(
                            more + max(500, (more * 25 + 50000) // 100000), budget
                        )
                    self.assertEqual(fee, round(100 * t.fee))
                    cash += (value if sell else -value) - fee
                    n += -t.qty if sell else t.qty
                total = cash + n * round(r["close"] * 100)
            self.assertEqual(total, round(books.loc[key, "equity"] * 100))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])

"""Public output checks and private signal-clock and settlement audits."""

import sys
import unittest
from pathlib import Path

import data88
import numpy as np
import pandas as pd
from data85 import END, MY, SPLIT
from data88 import HERE, PREV, inputs
from effects88 import read as csv
from fit84 import verify
from ledger88 import ARMS, schedule

REPORT = Path(sys.argv[1]) / "report" if len(sys.argv) > 1 else HERE / "report"


def read(name):
    return csv(REPORT, name)


class Tests(unittest.TestCase):
    def test_reference(self):
        ref = csv(PREV.parent / "R85/report", "trades").query(
            "arm=='I_X5' and scene=='normal'"
        )
        key = ["sample", "code", "entry", "exit", "held"]
        p = read("pairs")
        self.assertEqual(set(p.arm), set(ARMS))
        for _, x in p.groupby("arm"):
            m = x.merge(ref, on=key, validate="1:1")
            self.assertEqual(len(m), len(ref))
            np.testing.assert_allclose(m.base, m.gross_y, atol=1e-9)
            self.assertTrue(((m.early == 0) | (m.early < m.held)).all())
            b = m.query("sample=='peers'")
            self.assertEqual(
                (len(b), b.short.sum(), (b.query("short==1").base < 0).sum()),
                (745, 276, 273),
            )
        self.assertTrue((p.query("arm=='Exit5' and short==1").early == 0).all())
        self.assertTrue((p.query("restore==1").early > 0).all())

    def test_clock(self):
        z = read("risk")
        self.assertTrue(
            z[["efficiency", "kept", "stand_rate", "pressure"]].abs().le(1).all().all()
        )
        self.assertTrue(z[z.D.isna()].net.isna().all())
        self.assertFalse((z.weak + z.strong > 1).any())
        self.assertFalse(z.duplicated(["code", "watch", "k"]).any())
        p = read("pairs").query("sample=='peers'")
        for k in [1, 3, 5]:
            q = z.query("sample=='peers' and k==@k")
            b = p[p.arm == "Exit" + str(k)]
            j = b.merge(
                q,
                left_on=["code", "signal"],
                right_on=["code", "watch"],
                validate="1:1",
            )
            self.assertEqual(j.weak.sum(), b.early.gt(0).sum())
            self.assertTrue((j.weak * k == j.early).all())
            self.assertTrue((j.held > k).all())
        a = read("random").query("sample=='peers'")
        self.assertEqual(a.short_eligible.iloc[-1], 0)
        self.assertTrue((a.short_selected <= a.short_eligible).all())

    def test_accounts(self):
        a = read("accounts")
        self.assertEqual(len(a), 22 * 3 * len(ARMS))
        ref = csv(PREV / "report", "books").query("arm=='E'")
        k = ["sample", "code", "scene"]
        m = ref.merge(a[a.arm == "E"], on=k, validate="1:1")
        self.assertEqual(len(m), len(ref))
        for x in ["gross", "proxy", "exposure", "equity", "fees", "dd"]:
            np.testing.assert_allclose(
                m[x + "_x"], m[x + "_y"], atol=1e-9, equal_nan=True
            )
        s = read("summary").query("scene=='normal'")
        for t in s.itertuples():
            g = a[(a["sample"] == t.sample) & (a.scene == "normal") & (a.arm == t.arm)]
            self.assertAlmostEqual(t.retained, g.signed.sum() / g.width.sum())
            self.assertAlmostEqual(t.log, np.log1p(g.gross).mean())
            self.assertAlmostEqual(t.cover, g.captured.sum() / g.big.sum())
        self.assertTrue(a.exposure.between(0, 1).all())

    def test_stats(self):
        t = read("tests")
        self.assertEqual(t.groupby("block").size().to_dict(), {20: 24, 60: 24, 120: 24})
        self.assertTrue(t.strict_p.eq(1).all())
        m = read("models").query("sample=='peers'").set_index(["layer", "task", "arm"])
        for r in t[t.block == 60].itertuples():
            z = m.loc[r.layer, r.task, "Z"]
            b = m.loc[r.layer, r.task, "B"]
            val = (
                1 - z.brier / b.brier
                if r.metric == "brier"
                else (z.hits - b.hits) / b.events
            )
            self.assertAlmostEqual(val * 100, r.effect, places=6)
        f = read("folds")
        self.assertTrue((f.latest < f.cut).all())
        self.assertFalse((f.support & ((f.train < 1000) | (f.internal < 100))).any())

    def test_prefix(self):
        c = np.array([10.0] * 10 + [11.0, 9.0, 11.0, 10.0, 12.0, 8.0, 7.0])
        o = np.full_like(c, 10.5)
        t = 10
        seq = [{"t": t, "u": 15}]
        stops = {"X5": {15}, "X10": {16}}
        for arm in ARMS:
            a = schedule(c, o, seq, stops, len(c), arm)
            for end in range(t + 1, len(c) + 1):
                prefix = [{"t": t, "u": 15 if end > 15 else None}]
                b = schedule(c[:end], o[:end], prefix, stops, end, arm)
                self.assertEqual(b, {i: v for i, v in a.items() if i < end})
        back = schedule(c, o, seq, stops, len(c), "Back1")
        self.assertEqual((back[11][0], back[12][0], back[15][0]), (0, 1, 0))

    @unittest.skipUnless(len(sys.argv) > 2, "private evidence required")
    def test_private(self):
        dest, ev = map(Path, sys.argv[1:3])
        verify(dest, "eval")
        panels, rows, _ = inputs(ev)
        a = pd.read_parquet(dest / "events.parquet")
        p = pd.read_parquet(dest / "eval.parquet")
        self.assertTrue((p[p.target.notna()].ready < END).all())
        self.assertIn(MY, p.code.unique())
        for code, g in panels.items():
            c, o, v = g.close.to_numpy(), g.open.to_numpy(), g.amount.to_numpy()
            stop = (g.close < g.close.shift().rolling(5).min()).to_numpy()
            for z in a[a.code == code].itertuples():
                t = z.serial
                d = t + z.k
                self.assertEqual(z.dt, g.dt.iat[d])
                self.assertFalse(stop[t + 1 : d + 1].any())
                if z.i >= SPLIT:
                    vals = data88.quality(c[: d + 1], o[: d + 1], v[: d + 1], t, z.k)
                    for col, value in vals.items():
                        self.assertAlmostEqual(value, getattr(z, col))
                if d + 6 < len(c):
                    self.assertEqual(z.ready, g.i.iat[d + 6])
                    self.assertEqual(z.D, o[d + 6] < o[d + 1])
                    xs = np.flatnonzero(stop[d + 1 : d + 6])
                    self.assertEqual(z.F, bool(len(xs) and o[d + 2 + xs[0]] < o[d + 1]))
        books = (
            read("accounts")
            .query("sample!='peers'")
            .set_index(["sample", "scene", "arm"])
        )
        for key, deals in read("fills").groupby(["sample", "scene", "arm"]):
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
                    sell = t.target < 1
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
                        self.assertEqual(t.qty, n if t.target == 0 else n // 200 * 100)
                        divisor = 1000 if date < "2023-08-28" else 2000
                        fee += (value + divisor // 2) // divisor
                    else:
                        self.assertEqual(t.qty % 100, 0)
                        budget = cash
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

"""Public output checks and private signal-clock and settlement audits."""

import sys
import unittest
from pathlib import Path

import data89
import numpy as np
import pandas as pd
from data85 import END, MY, SPLIT
from data89 import HERE, PREV, inputs
from effects89 import read as csv
from fit84 import verify
from ledger89 import ARMS, schedule

REPORT = Path(sys.argv[1]) / "report" if len(sys.argv) > 1 else HERE / "report"


def read(name):
    return csv(REPORT.parent, name)


class Tests(unittest.TestCase):
    def test_identity(self):
        a = read("pairs")
        self.assertEqual(set(a.arm), set(ARMS))
        parent = csv(PREV, "pairs")
        keys = ["sample", "code", "signal", "entry", "exit", "held"]
        for arm, b in a.groupby("arm"):
            old = parent[
                parent.arm == (arm if arm in ["E", "All5", "Extend5"] else "E")
            ]
            j = b.merge(old, on=keys, validate="1:1")
            self.assertEqual(len(j), 915)
            np.testing.assert_allclose(j.base_x, j.base_y, atol=1e-9)
            if arm in ["E", "All5", "Extend5"]:
                np.testing.assert_allclose(j.gross_x, j.gross_y, atol=1e-9)
            self.assertTrue(b[b.active == 0].delta.abs().lt(1e-9).all())
            self.assertEqual(
                pd.cut(b.query("sample=='peers'").held, [0, 5, 10, 20, np.inf])
                .value_counts(sort=False)
                .tolist(),
                [276, 288, 148, 33],
            )
        x = a.query("sample=='peers' and active==1").pivot(
            index=["entry", "code"], columns="arm", values="gross"
        )
        np.testing.assert_allclose(x.Half, (x.All5 + x.E) / 2, atol=1e-8)
        self.assertEqual(len(x), 469)
        risk = read("risk")
        self.assertEqual(len(risk.query("sample=='peers' and active")), 470)
        self.assertFalse(risk.query("profit==0").G.notna().any())

    def test_accounting(self):
        f = read("effects")
        z = f.dropna(subset=["five"])
        np.testing.assert_allclose(
            z.gross - z.five, z.upside - z.principal - z.giveback, atol=1e-9
        )
        a = read("accounts")
        self.assertEqual(len(a), 22 * 3 * len(ARMS))
        old = csv(PREV, "accounts")
        j = a.merge(old, on=["sample", "code", "arm", "scene"], validate="1:1")
        self.assertEqual(len(j), 3 * 3 * 22)
        for c in [
            "gross",
            "gross_dd",
            "proxy",
            "equity",
            "net",
            "dd",
            "fees",
            "exposure",
        ]:
            np.testing.assert_allclose(
                j[c + "_x"], j[c + "_y"], atol=1e-9, equal_nan=True
            )
        b = read("balance").query("sample=='peers'")
        self.assertEqual(
            set(b[b.both == 1].arm), set(b[(b.retention >= 0.8) & (b.saved > 1e-9)].arm)
        )
        for t in b.itertuples():
            d = f.query("sample=='peers' and group=='duration' and arm==@t.arm")
            m = d[d.value == "6-10"].iloc[0]
            self.assertAlmostEqual(t.mean_mid, m.gross)
            self.assertAlmostEqual(t.giveback_mid, m.giveback)
            h = d[d.value == "21+"].iloc[0]
            self.assertAlmostEqual(t.retention, h.gross / h.base)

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
        c = np.r_[np.ones(10) * 10, 11, 11, 12, 13, 12, 12, 11.4, 11.2, 9.5, 9.0, 8.0]
        o = np.full_like(c, 10.0)
        seq = [{"t": 10, "u": 18}]
        stops = {"X5": {18, 19}, "X10": {19}}
        for arm in ARMS:
            expected = schedule(c, o, seq, stops, len(c), arm)
            for end in range(11, len(c) + 1):
                sub = [{"t": 10, "u": 18 if end > 18 else None}]
                self.assertEqual(
                    schedule(c[:end], o[:end], sub, stops, end, arm),
                    {i: v for i, v in expected.items() if i < end},
                )
        hybrid = schedule(c, o, seq, stops, len(c), "Hybrid")
        self.assertEqual(hybrid[15][0], 0.5)
        self.assertEqual(hybrid[16], (0.0, "trail"))
        c[15] = 11.5
        self.assertEqual(
            schedule(c, o, seq, stops, len(c), "Hybrid")[15], (0.0, "trail")
        )
        self.assertEqual(schedule(c, o, seq, stops, len(c), "AllExtend")[19][0], 0)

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
                d = t + 5
                i = d + 1
                self.assertEqual(z.dt, g.dt.iat[d])
                self.assertEqual(z.active, not stop[t + 1 : i].any())
                if z.i >= SPLIT:
                    vals = data89.additions(c[:i], o[:i], v[:i], t)
                    for col, value in vals.items():
                        self.assertAlmostEqual(value, getattr(z, col))
                if i + 5 < len(c):
                    self.assertEqual(z.short_ready, g.i.iat[i + 5])
                    if c[d] > o[t + 1]:
                        self.assertEqual(
                            z.G, o[i + 5] < o[i] and 2 * o[i + 5] < c[d] + o[t + 1]
                        )
                    else:
                        self.assertTrue(np.isnan(z.G))
                if i + 15 < len(c):
                    self.assertEqual(z.long_ready, g.i.iat[i + 15])
                    self.assertEqual(
                        z.T,
                        min(o[i + 5], o[i + 15]) > o[i]
                        and (c[t + 1 : i] < o[i + 15]).all(),
                    )
                    exits = np.flatnonzero(stop[i : i + 15])
                    j = i + int(exits[0]) + 1 if len(exits) else i + 15

                    def price(day, dates=g.dt, op=o):
                        return op[day] * (
                            1 - (14.5 if dates.iat[day] < "2023-08-28" else 9.5) / 10000
                        )

                    self.assertAlmostEqual(z.policy, np.log(price(j) / price(i)))
                    self.assertEqual(z.W, price(j) < price(i))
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

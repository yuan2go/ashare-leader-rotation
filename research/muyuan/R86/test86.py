"""Causal clocks, frozen trades, accounting, calibration and independent cash checks."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from data86 import HERE, PRIOR, inputs, outcome, prev
from event86 import ARMS, plan
from fit84 import verify
from ledger86 import audit, replay

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "report"


def read(name):
    return pd.read_csv(OUT / (name + ".csv"), dtype={"code": str})


class Checks(unittest.TestCase):
    def test_time(self):
        c = np.array([100.0] * 10 + [98, 100, 99] + [99.0] * 18)
        self.assertEqual(dict(plan(c, 10, "R1", 12)), {10: 0.0, 11: 1.0})
        self.assertEqual(dict(plan(c, 10, "C", 12)), {})
        o = np.full_like(c, 98.0)
        self.assertEqual(outcome(c, o, 5, 10, 31), "mixed")
        c[12] = 100
        self.assertEqual(outcome(c, o, 5, 10, 31), "pullback")
        self.assertEqual(outcome(c, o, 5, 10, 30), "pending")
        c[11:14] = 97
        c[14] = 100
        self.assertEqual(dict(plan(c, 10, "R3", 20)), {10: 0.0})
        self.assertEqual(dict(plan(c, 10, "PR3", 20)), {10: 0.5})
        self.assertEqual(dict(plan(c, 10, "R5", 20)), {10: 0.0, 14: 1.0})
        for arm in ARMS:
            for end in range(11, 31):
                self.assertEqual(
                    list(plan(c[:end], 10, arm, end)),
                    [(i, v) for i, v in plan(c, 10, arm, len(c)) if i < end],
                )

    def test_execution(self):
        g = pd.DataFrame(
            {
                "dt": np.arange(8),
                "open": [10, 10, 10, 10, 12, 12, 12, 12],
                "close": [10, 10, 10, 10, 12, 12, 12, 12],
                "blocked": False,
                "can_sell": True,
            }
        )
        orders = {0: (1.0, "enter"), 2: (0.5, "break"), 4: (1.0, "restore")}
        a, e, _ = replay(g, None, 0, len(g), orders, "normal")
        self.assertAlmostEqual(a["gross"], 0.1)
        self.assertEqual([x["date"] for x in e], [1, 3, 5])
        self.assertEqual(
            [x["date"] for x in replay(g, None, 0, len(g), orders, "delay")[1]],
            [2, 4, 6],
        )
        g.loc[3, "can_sell"] = False
        g.loc[5, "blocked"] = True
        a, e, _ = replay(g, None, 0, len(g), orders, "normal")
        self.assertEqual([x["date"] for x in e], [1, 4])
        self.assertEqual(a["blocks"], 2)

    def test_identity(self):
        a = read("events")
        z = a.query("sample=='peers'")
        self.assertEqual(len(z), 745 * 9)
        self.assertTrue((z.groupby(["code", "day"]).arm.nunique() == 9).all())
        prev_events = pd.read_csv(
            PRIOR / "report/opportunities.csv", dtype={"code": str}
        ).query("sample=='peers' and status=='closed'")
        self.assertEqual(
            set(
                zip(
                    prev_events.code,
                    prev_events.signal,
                    prev_events.break_day,
                    prev_events.decline,
                )
            ),
            set(zip(z.code, z.signal, z.day, z.old)),
        )
        self.assertTrue(a.loc[a.state == "pending", "ret"].isna().all())
        self.assertEqual(len(z.query("arm=='E' and state!='pending'")), 729)
        f = a[a.state != "pending"]
        np.testing.assert_allclose(f.ret - f.hold, f.save - f.miss, atol=1e-8)
        p = f.pivot(index=["sample", "code", "day"], columns="arm", values="ret")
        np.testing.assert_allclose(p.P50, p.H * 0.5, atol=1e-8)
        np.testing.assert_allclose(p.PR3, (p.R3 + p.H) * 0.5, atol=1e-8)
        r = f.query("arm=='R1' and can_buy==True")
        np.testing.assert_allclose(r.ret, r.recovered * r.after, atol=1e-8)

    def test_books(self):
        ac = read("accounts")
        audit(ac)
        self.assertEqual(len(ac), 286)
        w = read("waves")
        self.assertTrue(w.cover.between(0, 1).all())
        self.assertTrue(w[w.arm == "HOLD"].cover.eq(1).all())
        for t in read("summary").query("group=='all'").itertuples():
            d = w[(w["sample"] == t.sample) & w.arm.eq(t.arm) & (w.rise >= 0.2 - 1e-12)]
            self.assertEqual(len(d), t.big)
            self.assertAlmostEqual(d.cover.mean(), t.big_cover)
            self.assertAlmostEqual(np.average(d.signed, weights=d.width), t.signed)
        x = read("exposure").query("arm=='R1'").groupby("sample").change.mean()
        for t in read("bridge").query("comparison=='account'").itertuples():
            self.assertAlmostEqual(x[t.sample], t.observed)
        v = read("fills")
        self.assertTrue(
            (
                v[v.decision != "initial"].decision < v[v.decision != "initial"].date
            ).all()
        )
        self.assertTrue((v[v.target == 0.5].qty.dropna() % 100 == 0).all())

    def test_forecasts(self):
        t = read("tests")
        self.assertEqual(len(t), 72)
        self.assertTrue(t.strict_p.eq(1).all())
        f = read("folds")
        self.assertTrue((f.latest < f.cut).all())
        for _, g in t.groupby("block"):
            v = g.sort_values("p")
            np.testing.assert_allclose(
                v.holm28,
                np.minimum(
                    1, np.maximum.accumulate(v.p.to_numpy() * np.arange(28, 4, -1))
                ),
                atol=1e-8,
            )
        models = (
            read("models").query("sample=='peers'").set_index(["layer", "task", "arm"])
        )
        for a in t[t.block == 60].itertuples():
            b = models.loc[a.layer, a.task, "B"]
            k = models.loc[a.layer, a.task, a.arm]
            self.assertAlmostEqual(
                a.effect,
                k.gain if a.metric == "brier" else 100 * (k.hits - b.hits) / b.events,
            )
        for _, g in read("alerts").groupby(["code", "task", "layer", "arm"]):
            self.assertTrue((np.diff(prev.parent.CAL.searchsorted(g.date)) >= 10).all())
            bad = prev.parent.CAL.searchsorted(g[g.hit == 0].date)
            self.assertTrue((bad[8:] - bad[:-8] >= 242).all())

    @unittest.skipUnless(len(sys.argv) > 3, "private inputs required")
    def test_private(self):
        dest, ev = map(Path, sys.argv[2:4])
        verify(dest, "eval")
        p = pd.read_parquet(dest / "eval.parquet")
        self.assertTrue((p[p.target.notna()].ready < prev.END).all())
        panels, rows, _ = inputs(ev)
        e = pd.read_parquet(dest / "events.parquet")
        for code, g in panels.items():
            _, hi = prev.bounds(g)
            dates = {v: i for i, v in enumerate(g.dt)}
            for t in e[(e.code == code) & (e.i >= prev.SPLIT)].itertuples():
                j = dates[t.watch]
                self.assertEqual(t.dt, g.dt.iat[j + 1])
                line = g.close.iloc[j - 5 : j].min()
                self.assertEqual(t.recovered, g.close.iat[j + 1] >= line)
                if j + 20 >= hi:
                    continue
                self.assertEqual(t.ready, g.i.iat[j + 20])
                peak = g.close.iloc[t.serial : j + 1].max()
                next_open = g.open.iat[j + 2]
                self.assertEqual(
                    t.T,
                    g.close.iloc[j + 2 : j + 11].max() >= peak
                    and g.close.iat[j + 20] > next_open,
                )
                self.assertEqual(
                    t.Y,
                    max(g.close.iat[j + 10], g.close.iat[j + 20])
                    < min(line, next_open),
                )
        # Check gross traded quantities, fees, corporate actions and final value in cents.
        ac = (
            read("accounts")
            .query("sample!='peers'")
            .set_index(["sample", "arm", "scene"])
        )
        for (s, k, scene), g in (
            read("fills").query("sample!='peers'").groupby(["sample", "arm", "scene"])
        ):
            deals = {t.date: t for t in g.itertuples()}
            cash = 40000000
            n = 0
            for day in rows:
                date = day["date"]
                if s == "MY_eval" and not "2023-01-03" <= date <= "2026-06-30":
                    continue
                cash += int(n * day["div"] * 100 + 0.5)
                n += int(n * day["bonus"] + 1e-9)
                if date in deals:
                    tr = deals[date]
                    sell = tr.target < 1
                    size = int(tr.qty)
                    if sell:
                        self.assertEqual(size, n if tr.target == 0 else n // 200 * 100)
                    slip = (7 if scene == "slip7" else 2) / 10000
                    price = int(
                        day["open"] * 100 * (1 - slip if sell else 1 + slip) + 0.5
                    )
                    price = min(
                        max(price, round(day["lower"] * 100)), round(day["upper"] * 100)
                    )
                    value = price * size
                    fee = max(500, (value * 25 + 50000) // 100000)
                    if sell:
                        divisor = 1000 if date < "2023-08-28" else 2000
                        fee += (value + divisor // 2) // divisor
                    self.assertEqual(fee, round(tr.fee * 100))
                    cash += (value if sell else -value) - fee
                    n += -size if sell else size
                    self.assertGreaterEqual(min(n, cash), 0)
                total = cash + n * round(day["close"] * 100)
            self.assertEqual(total, round(ac.loc[(s, k, scene), "equity"] * 100))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])

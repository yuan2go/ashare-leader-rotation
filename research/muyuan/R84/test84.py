"""Boundary, prefix, cash and published evidence tests. Optional private-data replay."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from cash84 import CAP, SCENES
from data84 import END, HERE, MY, PARENT, RULES, identify, read_inputs
from fit84 import verify

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "report"
LOCAL = Path(sys.argv[2]) if len(sys.argv) > 2 else None
EV = Path(sys.argv[3]) if len(sys.argv) > 3 else None


def read(k):
    return pd.read_csv(ROOT / (k + ".csv"), dtype={"code": str})


def decision(*prices):
    return identify(np.array([110, 109, 107, 104, 103, 100, *prices], float), 5, 6)[0]


class Checks(unittest.TestCase):
    def test_middle(self):
        from trend84 import instructions, ledger, middle

        c = np.array([100.0, 121.0])
        o = np.array([100.0, 110.0])
        for held, expected in [([0, 0], 0), ([1, 0], 0.5), ([0, 1], 0.5), ([1, 1], 1)]:
            _, coverage, share = middle(c, o, np.asarray(held), 0, 1)
            self.assertAlmostEqual(coverage, expected)
            self.assertAlmostEqual(share, expected)
        x = np.array([100.0] * 20 + [104.0, 106.0, 108.0, 105.0, 99.0, 96.0, 97.0])
        g = pd.DataFrame(
            {
                "close": x,
                "open": x,
                "dt": np.arange(len(x)),
                "blocked": False,
                "can_sell": True,
            }
        )
        orders, exit5, _ = instructions(x, pd.DataFrame())
        self.assertEqual(orders["B10"], {20, 21, 22})
        for mode, entry, exit_day in [("normal", 21, 25), ("delay", 22, 26)]:
            _, _, closed = ledger(g, None, 0, len(g), "B10", orders["B10"], exit5, mode)
            self.assertEqual((closed[0]["entry"], closed[0]["exit"]), (entry, exit_day))
        g.loc[25, "can_sell"] = False
        self.assertEqual(
            ledger(g, None, 0, len(g), "B10", orders["B10"], exit5, "normal")[2][0][
                "exit"
            ],
            26,
        )
        g.loc[21, "blocked"] = True
        self.assertEqual(
            ledger(g, None, 0, len(g), "B10", orders["B10"], exit5, "normal")[2][0][
                "entry"
            ],
            22,
        )

    def test_trend_report(self):
        waves = read("waves")
        for name, g in waves.groupby(["sample", "arm"]):
            for group in ["all", "big"]:
                a = g if group == "all" else g[g.rise >= 0.20 - 1e-12]
                b = (
                    read("middle")
                    .set_index(["sample", "arm", "group"])
                    .loc[name[0], name[1], group]
                )
                self.assertEqual(len(a), b.waves)
                self.assertTrue(a.cover.between(0, 1).all())
                self.assertAlmostEqual(a.cover.mean(), b.mean_cover)
                self.assertAlmostEqual(
                    np.average(a.signed, weights=a.width), b.signed_share
                )
        self.assertTrue(waves.query("arm=='HOLD'").cover.eq(1).all())
        a = read("trend_accounts")
        t = read("trend_trades")
        self.assertEqual(len(a), 312)
        grouped = t.groupby(["sample", "code", "arm", "scene"])
        for (sample, code, arm, scene), g in grouped:
            self.assertTrue((g.entry < g.exit).all())
            self.assertTrue(np.all(g.exit.to_numpy()[:-1] < g.entry.to_numpy()[1:]))
            row = a[
                (a["sample"] == sample)
                & (a.arm == arm)
                & (a.code == code)
                & (a.scene == scene)
            ].iloc[0]
            self.assertEqual(row.closed, len(g))
            if sample != "peers" and not row.open:
                self.assertAlmostEqual(np.prod(1 + g.net) - 1, row.net, places=6)
        my = a[a["sample"].eq("MY_all") & a.arm.eq("B10")].set_index("scene")
        self.assertNotEqual(my.loc["normal", "equity"], my.loc["delay", "equity"])

    def test_edges(self):
        self.assertEqual(decision(102, 107, 103), {"I": 0})
        self.assertEqual(decision(102, 104)["V"], 1)
        self.assertNotIn("V", decision(102, 101, 105))
        self.assertEqual(decision(103, 100, 102)["D"], 2)
        self.assertNotIn("D", decision(102, 99, 102))
        self.assertEqual(decision(103, 97, 98, 99, 100)["R"], 4)
        self.assertNotIn("R", decision(103, 96, 101))
        self.assertNotIn("R", decision(103, 99, 98, 98, 99, 100))
        self.assertEqual(decision(103, 102, 103, 104)["H"], 3)
        self.assertNotIn("H", decision(106, 101, 103, 106.5))
        self.assertEqual(decision(103, 104, 103, 104, 105)["P"], 4)
        self.assertNotIn("P", decision(103, 104, 103, 104, 103, 104, 105))

    def test_frozen_cases(self):
        orig = pd.read_csv(PARENT / "report/cases.csv")
        g = read("cases")
        self.assertEqual(set(g.rule), set(RULES))
        self.assertEqual(len(g), 1120)
        for _, h in g.groupby("rule"):
            for left, right in [
                ("serial", "serial"),
                ("watch", "watch"),
                ("anchor", "anchor"),
                ("original", "confirm"),
            ]:
                self.assertEqual(list(h[left]), list(orig[right]))
            self.assertEqual(h.mature.sum(), 139)
            self.assertTrue(
                (h.loc[h.filled, "entry"] > h.loc[h.filled, "signal"]).all()
            )
            self.assertTrue(h.loc[~h.mature, "ret20"].isna().all())
            m = h[h.mature]
            np.testing.assert_allclose(
                m.ret20 - m.base20, m.saved20 - m.cost20, atol=1e-9
            )
        self.assertTrue((g.loc[g.rule.eq("R") & g.filled, "original"] == 0).all())
        self.assertTrue(
            (
                g[g.rule == "I"].ret20.fillna(0).to_numpy()
                == orig.r20_open.fillna(0).to_numpy()
            ).all()
        )
        for t in read("all140").itertuples():
            self.assertEqual(t.bought_false + t.excluded_false, 68)
            self.assertEqual(t.bought_true + t.missed_true, 72)
            self.assertEqual(t.bought, t.bought_true + t.bought_false)

    def test_measurement(self):
        for t in read("timing").itertuples():
            self.assertEqual(t.buys + t.no_pattern + t.rose + t.broke + t.blocked, t.n)
            self.assertAlmostEqual(t.missed_gain + t.late_cost, t.paid)
            self.assertAlmostEqual(t.skipped_loss + t.late_save, t.avoided)
            self.assertAlmostEqual(t.ret20 - t.base, t.avoided - t.paid)
            if t.buys:
                self.assertAlmostEqual(t.risk, t.again / t.buys)
        self.assertTrue((read("folds").latest < read("folds").cut).all())
        test = read("tests")
        self.assertEqual(len(test), 72)
        self.assertTrue((test.strict_p == 1).all())
        for _, part in test.groupby("block"):
            p = part.sort_values("p")
            np.testing.assert_allclose(
                np.minimum(
                    1, np.maximum.accumulate(p.p.to_numpy() * np.arange(28, 4, -1))
                ),
                p.holm28,
                atol=1e-8,
            )
        forecast = (
            read("models").query('sample=="peers"').set_index(["task", "layer", "arm"])
        )
        for a in test[test.block == 60].itertuples():
            b = forecast.loc[a.task, a.layer, "B"]
            z = forecast.loc[a.task, a.layer, a.arm]
            expected = (
                z.gain if a.metric == "brier" else 100 * (z.hits - b.hits) / b.events
            )
            self.assertAlmostEqual(a.effect, expected, places=6)
        for _, a in read("alerts").groupby(["layer", "task", "code", "arm"]):
            from data83 import CAL

            self.assertTrue((np.diff(CAL.searchsorted(a.date)) >= 10).all())
            bad = CAL.searchsorted(a[a.hit == 0].date)
            self.assertTrue((bad[8:] - bad[:-8] >= 242).all())

    @unittest.skipUnless(LOCAL, "private evidence required")
    def test_replay(self):
        verify(LOCAL, "eval")
        p = pd.read_parquet(LOCAL / "eval.parquet")
        self.assertTrue((p[p.target.notna()].ready < END).all())
        events = pd.read_parquet(LOCAL / "events.parquet")
        panels, rows = read_inputs(EV)
        pred = p.merge(
            events[["code", "watch", "stop", "stand", "y"]],
            on=["code", "watch"],
            validate="m:1",
        )
        self.assertEqual(len(pred), len(p))
        self.assertTrue(pred.loc[pred.task.str.endswith("Y"), "stop"].eq("open").all())
        for t in events.itertuples(index=False):
            a = panels[t.code]
            c = a.close.to_numpy()
            s = t.s
            for j in range(6):
                current = identify(c[: s + j + 1], t.low, s)[0]
                self.assertEqual(
                    current, {k: getattr(t, k) for k in RULES if getattr(t, k) <= j}
                )
            if np.isfinite(t.ready):
                start = a.open.iat[s + 6]
                expected = int(
                    all(v >= c[t.low] for v in c[s + 6 : s + 21])
                    and c[s + 10] > start
                    and c[s + 20] > start
                )
                self.assertEqual(expected, t.stand)
        for x in read("cases").query("filled and mature").itertuples():
            t = events[(events.code == MY) & (events.serial == x.serial)].iloc[0]
            j = int(t.s + getattr(t, x.rule) + 1)
            self.assertEqual(rows[j]["date"], x.entry)
            self.assertAlmostEqual(
                rows[int(t.s + 20)]["px"] / rows[j]["op"] - 1, x.ret20, places=8
            )
            self.assertEqual(
                min(r["px"] for r in rows[j : int(t.s + 21)]) < rows[int(t.low)]["px"],
                bool(x.break_low),
            )
        # Independently reconstruct amounts in cents from the trade dates, including dividends.
        calendar = {r["date"]: i for i, r in enumerate(rows)}
        for t in read("trades").query('state=="closed"').itertuples():
            bp, lag = SCENES[t.scene]
            i, j = calendar[t.entry], calendar[t.exit]
            self.assertGreaterEqual(j, calendar[t.watch] + 21 + lag)
            buy = min(
                round(rows[i]["upper"] * 100),
                int(rows[i]["open"] * 100 * (1 + bp / 10000) + 0.5),
            )
            sell = max(
                round(rows[j]["lower"] * 100),
                int(rows[j]["open"] * 100 * (1 - bp / 10000) + 0.5),
            )

            def comm(v):
                return max(500, (v * 25 + 50000) // 100000)

            n = CAP // (buy * 100) * 100
            while n * buy + comm(n * buy) > CAP:
                n -= 100
            cash = CAP - buy * n - comm(n * buy)
            for r in rows[i + 1 : j + 1]:
                cash += int(n * r["div"] * 100 + 0.5)
                n += int(n * r["bonus"] + 1e-9)
            tax = 1000 if t.exit < "2023-08-28" else 2000
            cash += n * sell - comm(n * sell) - (n * sell + tax // 2) // tax
            self.assertEqual(round((1 + t.net) * CAP), cash)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])

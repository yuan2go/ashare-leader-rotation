"""Public identities plus optional checks on the retained private snapshots."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from book81 import decide, execute, metrics
from source81 import CUT, MY, restore, signals
from stats81 import auc, project

ROOT = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "report"
EV = Path(sys.argv[2]) if len(sys.argv) > 2 else None


def table(k):
    return pd.read_csv(OUT / (k + ".csv"), dtype={"code": str, "group": str})


class Audit(unittest.TestCase):
    def test_state(self):
        sig = signals(np.arange(130, 0, -1))
        assert sig["X"][78] == -1 and sig["X"][79] == 3
        assert decide(sig, 79, "L", False, False) == "sell"
        sig["X"][80] = 2
        assert [decide(sig, 80, a, True, False) for a in "ISL"] == ["buy", "half", ""]
        assert decide(sig, 80, "S", True, True) == ""
        sig["repaired"][80] = True
        assert all(decide(sig, 80, a, True, False) == "buy" for a in "ISL")

    def test_rank(self):
        assert auc(np.array([0, 2, 2, 0])) == 1
        assert auc(np.array([1, 1, 1, 1])) == 0.5
        assert np.isnan(auc(np.array([0, 0, 1, 1])))
        assert metrics(np.array([1.0, 1.2, 0.6, 2, 0.99])) == 50.5

    def test_budget(self):
        w = np.array([[0.7, 0.3], [0.2, 0.4], [0.75, 0.99], [1, 0.2]])
        hv = np.arange(4)
        z, _ = project(w, hv)
        np.testing.assert_allclose(z.mean(0), 0.8, atol=1e-12)
        np.testing.assert_allclose((z - 0.8).T @ hv, 0, atol=1e-12)
        assert np.max(abs(z - 0.8)) < 0.150001
        m = table("matched")
        assert (m.avg == 80).all()
        assert (
            m.groupby(["period", "section", "scene", "projection"])
            .cost_bp.nunique()
            .max()
            == 1
        )
        assert table("nominal").fees.nunique() == 1

    def test_lock(self):
        w = table("waves")
        old = pd.read_csv(ROOT.parent / "R80/report/waves.csv")
        pd.testing.assert_frame_equal(
            w[old.columns.intersection(w.columns)],
            old[w.columns.intersection(old.columns)].reindex(
                columns=old.columns.intersection(w.columns)
            ),
        )
        a = w.query("fixed==1")
        assert (
            len(w) == 136 and len(a) == 86 and a.deep.sum() == 41 and a.fast.sum() == 25
        )
        assert len(table("direction").query("h==60 and group=='pool'")) == 1

    def test_accounting(self):
        m = table("accounts").query("period=='main' and capital==450000")
        assert (m.marked_delta == m.delta + m.capacity).all()
        assert not m.query("open_gap>0").double.any()
        g = m.query("scene=='base'").set_index("arm")
        dd = table("drawdowns").groupby("arm").dd.max()
        np.testing.assert_allclose(g.loc[dd.index, "dd"], dd, atol=0.000051)
        t = table("attribution")
        np.testing.assert_allclose(
            t.down + t.up_flat + t.initial - t.cost, t.net, atol=0.02
        )
        for row in t.itertuples():
            v = m[m.scene == row.scene].set_index("arm")
            self.assertAlmostEqual(v.nav["L"] - v.nav[row.versus], row.net, places=2)

    def test_holm(self):
        for _, g in table("tests").groupby("block"):
            assert len(g) == 7
            g = g.sort_values("p")
            np.testing.assert_allclose(
                g.holm,
                np.minimum(
                    1, np.maximum.accumulate(g.p.to_numpy() * np.arange(7, 0, -1))
                ),
            )
            assert (g.strict_p == 1).all()

    @unittest.skipUnless(EV, "private source path not supplied")
    def test_history(self):
        pack, _, sig, frame, _, _ = restore(EV)
        h = pack.h
        for b in [79, 233, 1466, 2113, h.idx[CUT]]:
            z = signals([x["px"] for x in h.rows[: b + 1]])
            for k in z:
                np.testing.assert_array_equal(z[k], sig[k][: b + 1])
            for mode in "ISL":
                path, _, _ = execute(h, z, 0, b, mode)
                whole, legs, _ = execute(h, sig, 0, h.idx[CUT], mode)
                assert whole[: b + 1] == path
                assert all(
                    x["signal"] < x["sale"]
                    and (not x["cover"] or x["sale"] < x["cover"])
                    for x in legs
                )
        c = frame.loc[frame.code == MY, "close"].to_numpy()
        assert len(c) == h.idx[CUT] + 1
        np.testing.assert_array_equal(sig["X"][: len(c)], signals(c)["X"])
        for row in table("direction").loc[lambda g: g.group == MY].itertuples():
            k = row.h
            y = c[79 + k :] / c[79:-k] <= {20: 0.9, 60: 0.85, 120: 0.8}[k]
            x = sig["X"][79 : len(c) - k]
            diff = x[y, None] - x[~y]
            self.assertAlmostEqual(
                ((diff > 0) + 0.5 * (diff == 0)).mean(), row.auc, places=8
            )


if __name__ == "__main__":
    assert __debug__
    unittest.main(argv=[sys.argv[0]])

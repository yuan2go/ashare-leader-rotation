"""Public checks plus independent alarm, outcome and chronology replication."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from fit82 import CAL, MY, OLD, labels, phase, sha
from freeze82 import check_power, verify
from score82 import cap, gate, lead

OUT = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else Path(__file__).resolve().parent / "report"
)
PRIVATE = Path(sys.argv[2]) if len(sys.argv) > 2 else None


def table(name):
    return pd.read_csv(OUT / (name + ".csv"), dtype={"code": str, "metric": str})


class Evidence(unittest.TestCase):
    def test_break(self):
        # A single shock plus a long decline is one event, not two.
        c = pd.Series([100.0] * 45 + [94.0] + [87.0] * 24)
        z = labels(c)
        assert z.fast.sum() == 1 and z.slow.sum() == 0 and z.fast.iloc[45] == 1
        assert z.y_fast.iloc[35] == 1 and z.y_fast.iloc[34] == 0
        z = labels(pd.Series([100.0] * 45 + list(range(99, 79, -1))))
        assert z.slow.sum() == 1 and z.fast.sum() == 0 and z.slow.iloc[54] == 1
        c.iloc[41] = np.nan
        assert pd.isna(labels(c).y_fast.iloc[35])

    def test_clocks(self):
        hits = np.zeros(300)
        hits[0] = 1
        assert cap([0, 10, 11, 30, 252, 253], hits, 1)[0].tolist() == [0, 11, 253]
        hits[0] = np.nan
        assert cap([0, 11, 241, 242], hits, 1)[0].tolist() == [0, 242]
        assert lead(np.array([3, 13]), np.array([3, 4, 13, 23, 24])).tolist() == [
            0,
            1,
            10,
            10,
            0,
        ]
        assert gate(np.r_[np.ones(61), 2])[0].tolist() == [61]

    def test_universe(self):
        waves = table("waves")
        prior = pd.read_csv(OLD / "report/waves.csv")
        assert len(waves) == 136 and waves.fixed.sum() == 86
        for field in ("wave", "fixed", "R", "turned", "sale", "deep", "fast"):
            pd.testing.assert_series_equal(waves[field], prior[field])
        folds = table("folds")
        assert len(folds) == 63 and (folds.ok == 1).all() and folds.n.min() >= 1000
        for name in ("fast", "slow"):
            assert min(folds[name].min(), (folds.n - folds[name]).min()) >= 50

    def test_multiplicity(self):
        for _, g in table("tests").groupby("block"):
            z = g.sort_values("p")
            assert len(z) == 20 and (z.strict_p == 1).all()
            np.testing.assert_allclose(
                z.holm,
                np.minimum(1, np.maximum.accumulate(z.p.values * np.arange(20, 0, -1))),
                atol=1e-9,
            )

    def test_books(self):
        a = table("attribution")
        np.testing.assert_allclose(
            a.avoided - a.missed + a.flat - a.incremental_cost, a.net, atol=0.0001
        )
        m = table("matched")
        assert (m.avg == 80).all() and m.groupby(
            ["period", "scene", "projection"]
        ).cost_bp.nunique().max() == 1
        ac = table("accounts")
        g = ac[(ac.capital == 450000) & (ac.period.isin(["eval", "dev"]))]
        for r in g[g.arm.isin(["B", "Z", "P"])].itertuples():
            d = table("cycles")
            v = d[(d.period == r.period) & (d.scene == r.scene) & (d.arm == r.arm)]
            assert len(v) == r.sales and v.change.isna().sum() == r.open_gap
            assert (v.signal < v.sale).all() and (
                v.dropna(subset=["cover"]).sale < v.dropna(subset=["cover"]).cover
            ).all()

    def test_scoreboard(self):
        e = table("events")
        s = table("summary")
        for v in s[(s.budget == 8) & (s.arm.isin(["B", "Z", "P"]))].itertuples():
            sub = e[(e.event == v.event) & (e.layer == v.layer) & (e.phase == v.phase)]
            mask = (sub.code == MY) if v.group == "MY" else (sub.code != MY)
            if v.group == "peers":
                mask &= sub.P.notna()
            times = sub.loc[mask, v.arm]
            assert (
                len(times) == v.events
                and v.matched + v.fp + v.unknown + v.pending == v.alerts
            )
            for k in [1, 3, 5, 10]:
                assert (times >= k).sum() == getattr(v, "at" + str(k))
                assert (times == k).sum() == getattr(v, "exact" + str(k))

    @unittest.skipUnless(PRIVATE, "supply the private R82 directory")
    def test_independent(self):
        check_power(PRIVATE)
        import json

        for f, digest in json.loads((OUT / "audit.json").read_text(encoding="utf8"))[
            "private"
        ].items():
            assert sha(PRIVATE / f) == digest
        alerts = table("alerts")
        for tag in ("dev", "eval"):
            verify(PRIVATE, tag)
            frame = pd.read_parquet(PRIVATE / (tag + ".parquet"))
            lo, hi = phase(tag)
            subset = (
                alerts[alerts.phase == tag]
                .groupby(["layer", "code", "event", "arm"])
                .date.apply(list)
                .to_dict()
            )
            for (layer, code), g in frame.groupby(["layer", "code"]):
                assert (g.i.values == np.arange(lo, hi)).all()
                for kind in ("fast", "slow", "any"):
                    for arm in ("B", "Z", "P") if code == MY else ("B", "Z"):

                        def get(prefix, g=g, kind=kind):
                            if kind == "any":
                                return np.minimum(
                                    1,
                                    g[prefix + "fast"].values
                                    + g[prefix + "slow"].values,
                                )
                            return g[prefix + kind].values

                        score = get(arm + "_")
                        y = get("y_")
                        events = get("")
                        past = []
                        issued = []
                        cut = (
                            pd.Series(score[np.isfinite(score)])
                            .rolling(120, min_periods=60)
                            .quantile(0.8)
                            .shift(1)
                            .to_numpy()
                        )
                        for i, p in enumerate(score):
                            if np.isfinite(y[i]):
                                assert i + 11 < hi - lo and y[i] == max(
                                    events[i + 1 : i + 11]
                                )
                            if not np.isfinite(p):
                                continue
                            q = cut[len(past)]
                            past.append(p)
                            if not p > q or (issued and i - issued[-1] < 10):
                                continue
                            if (
                                sum(
                                    i - j < 242 and (j + 11 > i or y[j] != 1)
                                    for j in issued
                                )
                                < 8
                            ):
                                issued.append(i)
                        assert list(
                            CAL[lo + np.array(issued, dtype=int)]
                        ) == subset.get((layer, code, kind, arm), [])


if __name__ == "__main__":
    assert __debug__
    unittest.main(argv=[sys.argv[0]])

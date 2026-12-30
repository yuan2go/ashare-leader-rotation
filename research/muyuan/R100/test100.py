"""Temporal tests and independent verification of all layers of the R100 replay."""

import json
import sys
from pathlib import Path

import data100 as c
import numpy as np
import pandas as pd
from book100 import policy
from data100 import d
from delay100 import admitted


def timing():
    g = pd.DataFrame(
        {
            "dt": pd.bdate_range("2025-01-01", periods=64).strftime("%Y-%m-%d"),
            "pool": "ORIG",
            "sector": "test",
            "sw": "test",
            "code": "dummy",
            "i": np.arange(64),
            "industry": 0.001,
            "close": 100.0 + np.arange(64) % 3,
            "open": 100.0,
            "eligible": True,
            "blocked": False,
            "can_sell": True,
        }
    )
    g.loc[30:37, "close"] = [108.0, 111.0, 112.0, 111.0, 112.0, 111.0, 109.0, 102.0]
    g.loc[31:38, "open"] = [110.0, 111.0, 112.0, 114.0, 114.0, 113.0, 109.0, 100.0]
    g.loc[37, "can_sell"] = False
    sig, x, shadow = c.clocks(g, 20)
    assert sig[30] and x[36] and not x[35]
    assert shadow[30][0] == 1 and shadow[37][0] == 0
    frame = pd.DataFrame(c.assemble(g, None, 20, "ORIG"))
    k = frame[(frame.t == 30) & (frame.clock == "K")].iloc[0]
    u = frame[(frame.t == 30) & (frame.clock == "U")].iloc[0]
    assert (
        k.order == "X_first"
        and u.j == 36
        and u.v == 37
        and u.delta == 0
        and u.space == 0
    )
    assert u.ready == 57 and u.readyW == 38
    g.loc[37, "can_sell"] = True
    point = c.decision(g, d.features(g), 30, 36, "U")
    z = c.assemble(g, None, 20, "ORIG")[1]
    assert z["delta"] < 0 and z["sale5"] == g.dt[37]
    for j in [30, 36]:
        before = g.iloc[: j + 1]
        a = c.decision(before, d.features(before), 30, j, "K" if j == 30 else "U")
        b = c.decision(g, d.features(g), 30, j, "K" if j == 30 else "U")
        for name in c.BASE + c.MORE + d.IND:
            np.testing.assert_allclose(a[name], b[name], atol=1e-12)
    assert point["stamp"] == g.dt[36]
    for arm in c.NEW:
        plan = policy(g, 20, shadow, x, arm, {36: False})
        assert plan[36][0] == 0 and 37 not in plan
        for j in range(25, len(g) + 1):
            prefix = g.iloc[:j]
            _, breaks, s = c.clocks(prefix, 20)
            assert policy(prefix, 20, s, breaks, arm, {36: False}) == {
                k: v for k, v in plan.items() if k < j
            }
            assert admitted(prefix, 20, s) == {
                k for k in admitted(g, 20, shadow) if k + 1 < j
            }
    g.loc[31, "blocked"] = True
    assert not c.assemble(g, None, 20, "ORIG")[0]["filled"]
    assert np.isnan(c.space({1: 0.12}, 0, 21, 0.0))
    assert c.space({1: 0.12}, 0, 22, 0.0) == 0.12


def check(o):
    c.verify(o)

    def read(k):
        return pd.read_parquet(o / "eval" / (k + ".parquet"))

    def report(k):
        return pd.read_csv(o / "report" / (k + ".csv"))

    audit = json.loads((o / "report/audit.json").read_bytes())
    for folder, key in [("report", "aggregates"), ("eval", "private")]:
        for k, v in audit[key].items():
            assert d.sha(o / folder / k) == v
    pair = read("paired")
    calls = read("choices")
    assert (calls.wait == ((calls.estimated > 0) | calls.estimated.isna())).all()
    ref = pair[pair.arm == "K7"]
    assert len(ref) == 5890 and sum(ref.order == "X_first") == 3679
    assert len(pair[pair.arm == "Peer"]) == 5886
    assert (ref.loc[ref.order.isin(["same", "D_first"]), "delta"].dropna() == 0).all()
    assert (ref[ref.order == "X_first"].draw > -0.07 - 1e-12).all()
    assert not pair.duplicated(["pool", "code", "entry", "arm"]).any()
    assert pair.selected.isna().equals(pair.exit.isna())
    assert read("fills").target.isin([0.0, 1.0]).all()
    z = report("buy_alignment").query('scene!="delay"')
    assert (z.n == z.same).all()
    assert len(report("fixed_delay")) == 22
    inf = report("inference")
    assert (
        len(inf) == 900
        and inf.formal_p.eq(1).all()
        and inf.groupby("width").size().eq(300).all()
    )
    assert report("power").shape[0] == 300
    forecast = read("forecast")
    assert not forecast.duplicated(["pool", "code", "stamp", "study", "task"]).any()
    assert (forecast.ready.dropna() > forecast.loc[forecast.ready.notna(), "i"]).all()
    assert not forecast[
        (forecast.study == "Lake") & forecast.pool.str.startswith("JUL")
    ].shape[0]
    k = read("events")
    assert (k.loc[k.clock == "U", "order"] == "X_first").all()
    assert k.ready.notna().equals(k.space.notna())
    assert k[k.clock == "K"].shape[0] == 6055
    for (pool, arm), q in pair.groupby(["pool", "arm"]):
        value = (
            report("summary")
            .query('pool==@pool and arm==@arm and scene=="normal"')
            .iloc[0]
        )
        assert abs(q.pnl.sum() / value.names - value.net) < 1e-9
        tx = q.dropna(subset=["late"])
        np.testing.assert_allclose(
            tx.selected - tx.late, np.where(tx.wait, 0, -tx.delta), atol=1e-12
        )
    assert report("routes").bought.sum() == 5890
    print(
        "PASS event, timing, membership, exits, cost, bootstraps, evidence digests",
        len(pair),
    )


if __name__ == "__main__":
    assert __debug__
    timing()
    print("PASS prefix and maturity fixtures")
    if len(sys.argv) > 1:
        check(Path(sys.argv[1]))

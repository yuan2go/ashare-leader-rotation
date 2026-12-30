"""Temporal tests and independent verification of all layers of the R101 replay."""

import json
import sys
from pathlib import Path

import data101 as c
import numpy as np
import pandas as pd
from book101 import policy
from data101 import d, prior
from delay101 import admitted
from fit101 import magnitude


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
    frame = pd.DataFrame(prior.assemble(g, None, 20, "ORIG"))
    rows = frame[frame.clock == "U"].to_dict("records")
    u = c.refresh(g, None, rows)[0]
    assert u["step"] == 0 and u["delta"] == 0 and u["space"] == 0
    assert u["readyW"] == 38 and u["readySpace"] == 57
    g.loc[37, "can_sell"] = True
    # No recovery after the first five-day break. The frozen line is 111.
    g.loc[37:40, "close"] = [110.0, 109.0, 108.0, 100.0]
    _, x, shadow = c.clocks(g, 20)
    assert shadow[40][0] == 0
    for j in range(36, 40):
        before = g.iloc[: j + 1]
        a = c.snapshot(before, d.features(before), 30, 36, j)
        b = c.snapshot(g, d.features(g), 30, 36, j)
        for name in (
            c.BASE + c.MORE + d.IND + ["support", "bounce", "above", "reclaimed"]
        ):
            np.testing.assert_allclose(a[name], b[name], atol=1e-12)
        assert b["reclaimed"] == 0
    for arm in c.NEW:
        signal = {37: False}
        plan = policy(g, 20, shadow, x, arm, signal)
        expected = {"R1": 37, "R2": 38, "R3": 39, "Refresh": 37, "Lake": 37}.get(
            arm, 40
        )
        assert plan[expected][0] == 0
        assert sum(t[0] == 0 for k, t in plan.items() if k <= 40) == 1
        for j in range(25, len(g) + 1):
            prefix = g.iloc[:j]
            _, breaks, s = c.clocks(prefix, 20)
            assert policy(prefix, 20, s, breaks, arm, signal) == {
                k: v for k, v in plan.items() if k < j
            }
            assert admitted(prefix, 20, s) == {
                k for k in admitted(g, 20, shadow) if k + 1 < j
            }
    for day in [37, 38, 39]:
        alt = g.copy()
        alt.loc[day, "close"] = 111.0
        _, x, s = c.clocks(alt, 20)
        for h in [1, 2, 3]:
            t = policy(alt, 20, s, x, "R" + str(h), {})
            assert t[40 if day <= 36 + h else 36 + h][0] == 0
    g.loc[36, "close"] = 97.0
    _, x, s = c.clocks(g, 20)
    assert x[36] and s[36][0] == 0
    for arm in c.NEW:
        assert policy(g, 20, s, x, arm, {36: True})[36] == s[36]
    g.loc[31, "blocked"] = True
    assert not prior.assemble(g, None, 20, "ORIG")[0]["filled"]
    np.testing.assert_allclose(
        magnitude(np.ones((4, 2)), np.array([0.2, 0.4, -0.1, 0]), np.zeros((1, 2))),
        [[0.3, 0.05, 0.125]],
    )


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
    assert len(pair[pair.arm == "Lake"]) == 5886
    assert (ref.loc[ref.order.isin(["same", "D_first"]), "delta"].dropna() == 0).all()
    assert not pair.duplicated(["pool", "code", "entry", "arm"]).any()
    assert pair.selected.isna().equals(pair.exit.isna())
    assert read("fills").target.isin([0.0, 1.0]).all()
    z = report("buy_alignment").query('scene!="delay"')
    assert (z.n == z.same).all()
    assert len(report("fixed_delay")) == 40
    inf = report("inference")
    assert (
        len(inf) == 1272
        and inf.formal_p.eq(1).all()
        and inf.groupby("width").size().eq(424).all()
    )
    assert report("power").shape[0] == 424
    forecast = read("forecast")
    assert not forecast.duplicated(["pool", "code", "stamp", "study", "task"]).any()
    assert (forecast.ready.dropna() > forecast.loc[forecast.ready.notna(), "i"]).all()
    assert not forecast[
        (forecast.study == "Lake") & forecast.pool.str.startswith("JUL")
    ].shape[0]
    k = read("events")
    assert k.groupby("step").size().tolist() == [3679, 3243, 2898, 2648]
    assert k.readySpace.notna().equals(k.space.notna()) and k.readyW.notna().equals(
        k.delta.notna()
    )
    assert k.adverse.dropna().ge(0).all() and k.space.dropna().ge(0).all()
    assert not set(c.BASE + c.MORE + d.IND).intersection(
        ["space", "adverse", "delta", "late", "early"]
    )
    y = read("updates")
    np.testing.assert_allclose(
        y.p * y.gain - (1 - y.p) * y.loss, y.ev, atol=1e-12, equal_nan=True
    )
    assert not y.full.any()
    for (pool, arm), q in pair.groupby(["pool", "arm"]):
        value = (
            report("summary")
            .query('pool==@pool and arm==@arm and scene=="normal"')
            .iloc[0]
        )
        assert abs(q.pnl.sum() / value.names - value.net) < 1e-9
        tx = q.dropna(subset=["late"])
        assert tx.loc[tx.sell_step.isna(), "selected"].equals(
            tx.loc[tx.sell_step.isna(), "late"]
        )
        first = tx[tx.sell_step == 0]
        np.testing.assert_allclose(first.selected, first.early, atol=1e-12)
        if arm in ["R1", "R2", "R3"]:
            assert tx.sell_step.dropna().eq(int(arm[1])).all()
            assert (tx.trigger == "recovered").equals(tx.first_back <= int(arm[1]))
    assert len(pair) == 58896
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

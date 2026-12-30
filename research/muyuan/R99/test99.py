"""R99 synthetic timing, account identities and complete private ledger audit."""

import json
import sys
from pathlib import Path

import core99 as c
import numpy as np
import pandas as pd


def sample(n=24):
    return pd.DataFrame(
        {
            "dt": pd.bdate_range("2025-01-01", periods=n).strftime("%Y-%m-%d"),
            "open": 100.0,
            "close": 100.0,
            "i": np.arange(n),
            "blocked": False,
            "can_sell": True,
        }
    )


def timing():
    g = sample()
    g.loc[2:4, "open"] = 106.0
    assert c.episode(g, 0, None)["Body"] == 1
    a = c.episode(g.iloc[:21], 0, None)
    assert a["run"] == 3 and np.isnan(a["Body"]) and np.isnan(a["Touch"])
    g.loc[3, "can_sell"] = False
    a = c.episode(g, 0, None)
    assert a["Touch"] == 1 and a["Body"] == 0 and a["run"] == 1
    g.loc[2:4, "open"] = 105.0
    assert c.episode(g, 0, None)["Touch"] == 0
    g.loc[2:4, "open"] = 106.0
    g.loc[1, "close"] = 93.0
    g.loc[2, "can_sell"] = False
    g.loc[21, "can_sell"] = False
    a = c.episode(g, 0, None)
    assert a["Touch"] == 0 and a["readyTrail7"] == 4 and a["readyFixed20"] == 22
    g.loc[1, "blocked"] = True
    a = c.episode(g, 0, None)
    assert not a["available"] and np.isnan(a["Body"])


def causality():
    g = sample(12)
    g["close"] = [
        100.0,
        101.0,
        108.0,
        109.0,
        108.0,
        100.0,
        98.0,
        108.0,
        112.0,
        114.0,
        99.0,
        100.0,
    ]
    g["open"] = g.close.shift().fillna(100.0)
    g.loc[6, "can_sell"] = False
    buy = np.zeros(len(g), bool)
    full, turns = c.segments(g.close.to_numpy())
    assert full == [(0, 2, 3, 5, 6), (6, 7, 9, 10, None)]
    for _, t, kind in turns:
        if kind == "low":
            buy[t] = True
    x5 = np.zeros_like(buy)
    x5[[5, 10]] = True
    for arm in c.NEW:
        plan = c.orders(g, 0, arm, buy, x5)
        assert list(plan) == [2, 5, 7, 10]
        for j in range(1, len(g) + 1):
            prefix = g.iloc[:j]
            assert c.segments(prefix.close.to_numpy())[1] == [
                s for s in turns if s[1] < j
            ]
            assert c.orders(prefix, 0, arm, buy[:j], x5[:j]) == {
                k: v for k, v in plan.items() if k < j
            }
        g2 = g.copy()
        g2.loc[3, "blocked"] = True
        assert list(c.orders(g2, 0, arm, buy, x5)) == [
            2,
            7,
            10,
        ]  # The blocked decision remains logged, no exit at 5.


def audit(o):
    c.verify(o)
    a = json.loads((o / "report/audit.json").read_bytes())
    for key, sub in [
        ("private", "eval"),
        ("aggregates", "report"),
        ("planning", "planning"),
        ("library", "library"),
    ]:
        for file, h in a[key].items():
            assert c.sha(o / sub / file) == h

    def tab(k, folder="eval"):
        return pd.read_parquet(o / folder / (k + ".parquet"))

    def rep(k):
        return pd.read_csv(o / "report" / (k + ".csv"))

    f = tab("labels")
    assert (f.Body.notna() == (f.available & (f.observed == 20))).all()
    assert (f.Body.dropna() == (f.run[f.Body.notna()] >= 3)).all()
    assert not f.duplicated(["pool", "code", "clock", "stamp"]).any()
    m = f.dropna(subset=["case"])
    assert m.truth.value_counts().to_dict() == {
        "sustained": 262,
        "mixed": 272,
        "failed": 204,
        "pending": 7,
    }
    assert len(m.dropna(subset=["E", "Body", "T"])) == 733
    assert (m.held >= 21).sum() == 33
    hist = tab("history")
    assert len(hist) == 15520 and hist.code.nunique() == 281
    assert (
        (hist.low < hist.start).all()
        and (hist.start <= hist.high).all()
        and (hist.high < hist.confirmed).all()
    )
    assert (hist.move >= 0.07 - 1e-12).all()
    assert (hist.next_low.dropna() > hist.loc[hist.next_low.notna(), "high"]).all()
    for view in ["planning", "library"]:
        w = tab("waves", view)
        assert not w.duplicated(["pool", "code", "arm", "serial"]).any()
        a = tab("attribution", view)
        np.testing.assert_allclose(
            a.initial + a.rise + a.post + a.open_tail, a.total, atol=1e-9
        )
        tx = tab("matched", view)
        assert not tx.duplicated(["pool", "code", "arm", "entry"]).any()
        assert len(tx) == len(
            tab("trades", "eval" if view == "library" else "dev").query(
                "scene=='normal'"
            )
        )
    assert len(w.query("pool=='ORIG' and band=='20plus' and arm=='E'")) == 114
    s = rep("summary").query("scene=='normal'").set_index(["pool", "arm"]).net
    v = rep("entry_bands").query("view=='library'").groupby(["pool", "arm"]).net.sum()
    np.testing.assert_allclose(s.sort_index(), v.sort_index(), atol=1e-9)
    z = rep("inference")
    assert (
        len(z) == 348
        and z.groupby("width").size().eq(116).all()
        and z.formal_p.eq(1).all()
    )
    assert tab("fills").target.isin([0.0, 1.0]).all()
    for group in ["JUL01", "JUL31"]:
        p = w.query("pool==@group and arm=='K5'")
        assert p[p.kind == "auto"].low.tolist() == p[p.kind != "auto"].low.tolist()
        assert p[p.kind == "auto"].high.tolist() == p[p.kind != "auto"].high.tolist()
    # Verify all closed K7 sales against independent decisions and liquidation grid.
    tx = (
        tab("matched", "library")
        .query("arm=='K7' and pool!='MY' and not pool.str.startswith('JUL')")
        .copy()
    )
    tx["capital"] = 1 + tx.groupby(["pool", "code"]).pnl.cumsum() - tx.pnl
    y = tx.merge(
        f[f.clock == "K"],
        left_on=["pool", "code", "signal", "entry"],
        right_on=["pool", "code", "stamp", "entry"],
        validate="1:1",
    )
    assert len(y) == len(tx) and y.exit.isna().equals(y.Trail7.isna())
    np.testing.assert_allclose(
        y.pnl[y.exit.notna()] / y.capital[y.exit.notna()], y.Trail7.dropna(), atol=1e-9
    )
    print(
        "PASS timing, prefixes, inventories, P&L, no partial targets, K7 checks", len(y)
    )


if __name__ == "__main__":
    assert __debug__
    timing()
    causality()
    if len(sys.argv) == 2:
        audit(Path(sys.argv[1]))
    else:
        assert len(sys.argv) == 1
        print(
            "Synthetic timing and prefix tests only. Supply the evidence directory for full audit."
        )

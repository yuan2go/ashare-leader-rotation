"""R103 frozen opportunity clock. Only completed prior shadow trades are visible at K."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R102"))
import data102 as prev
from data102 import clocks, d, manifest, sha, source

__all__ = ["clocks", "d", "manifest", "sha", "source"]
BASE = prev.BASE + prev.MORE
MORE = [
    "has_top",
    "fall",
    "old_high",
    "rise_time",
    "rise_eff",
    "has_sale",
    "prior_ret",
    "prior_age",
    "loss_count",
]
NEW = ["Wait1", "Wait3", "Skip", "Price", "Lake"]
ANCHORS = prev.ANCHORS
ARMS = ANCHORS + NEW
TASKS = {"KLoss": 0.0, "K20": 0.2, "K5": 0.05, "K10": 0.10, "K15": 0.15}
FAMILY = 324
CUM = 6885
DRAWS = 250000
PROTOCOL = "799d6e95ac03020ac7a0619b85ce39daed1013ba5cc9b07699272a31459cf0a7"


def verify(o):
    assert __debug__
    assert manifest(o) == json.loads((o / "report/lock.json").read_bytes())
    assert len(pd.read_csv(o / "report/power.csv")) == FAMILY - 4


def check(ev, sector, dev):
    assert __debug__ and sha(HERE / "protocol.md") == PROTOCOL
    p = ev / "R102/v1"
    a = p / "report/audit.json"
    assert (
        sha(a)
        == sha(HERE.parent / "R102/report/audit.json")
        == "38db8337c58a3305636d5668a99abe5b8aea636ace36c056d1daa5e3d35889bb"
    )
    assert (
        sha(p / "report/lock.json")
        == "307423a04de3496f69270136a731dde88f88e9a0c13f6ff1e3a3f5a1f377dba3"
    )
    prev.verify(p)
    z = json.loads(a.read_bytes())
    if not dev:
        for f, v in z["private"].items():
            assert sha(p / "eval" / f) == v
        for f, v in z["aggregates"].items():
            assert sha(p / "report" / f) == sha(HERE.parent / "R102/report" / f) == v
    audit = prev.check(ev, sector, dev)
    for k in ("lake", "industry", "external", "sw", "frozen"):
        assert z[k] == audit[k]
    audit.update(
        protocol=sha(HERE / "protocol.md"),
        R102=sha(a),
        prior_dev=sha(p / "report/lock.json"),
    )
    return audit


def paths(close):
    high = None
    for j, k, kind in d.L.swings(close):
        if kind == "high":
            high = j
        else:
            yield k, (j, high)


def snapshot(close, t, turn, sd, previous, streak):
    bottom, top = turn
    assert (top is None or top < bottom) and bottom < t
    scale = sd if sd > 0 else np.nan
    log = np.log(close[bottom : t + 1])
    return {
        "has_top": float(top is not None),
        "fall": np.log(close[top] / close[bottom]) / scale if top is not None else 0.0,
        "old_high": np.log(close[t] / close[top]) / scale if top is not None else 0.0,
        "rise_time": np.log1p(t - bottom),
        "rise_eff": (log[-1] - log[0]) / np.abs(np.diff(log)).sum(),
        "has_sale": float(previous is not None),
        "prior_ret": previous[1] if previous else 0.0,
        "prior_age": np.log1p(t - previous[0]) if previous else 0.0,
        "loss_count": streak,
    }


def build(ev, sec, o, dev):
    if not dev:
        verify(o)
    r = d.split(o, dev)
    r.mkdir(parents=True, exist_ok=False)
    (o / "report").mkdir(exist_ok=True)
    d.save(r / "identity.json", check(ev, sec, dev))
    k = (
        pd.read_parquet(d.split(ev / "R100/v1", dev) / "events.parquet")
        .query("clock=='K' and scheduled")
        .copy()
    )
    panel = pd.read_parquet(d.split(ev / "R98/v2", dev) / "panel.parquet")
    inputs = {
        (p, code): g for (p, code), g in panel.groupby(["pool", "code"], sort=False)
    }
    additions = []
    for (pool, code), group in k.groupby(["pool", "code"], sort=False):
        g = inputs["ORIG" if pool == "HIST" else pool, code]
        close, ids, dt = [g[name].to_numpy() for name in ["close", "i", "dt"]]
        turns = dict(paths(close))
        assert group.t.is_monotonic_increasing
        last = None
        streak = 0
        for v in group.itertuples():
            assert ids[v.t] == v.i and dt[v.t] == v.watch == v.stamp and v.t == v.j
            if last:
                assert last[0] <= v.t
            additions.append(
                dict(
                    idx=v.Index, **snapshot(close, v.t, turns[v.t], v.sd, last, streak)
                )
            )
            # The next scheduled K is necessarily after liquidation, including same-day open.
            if pd.notna(v.readyW):
                j = int(np.searchsorted(ids, v.readyW))
                assert j > v.t and dt[j] == v.sale7 and np.isfinite(v.late)
                last = (j, v.late)
                streak = streak + 1 if v.late < 0 else 0
    k = k.join(pd.DataFrame(additions).set_index("idx"), validate="1:1")
    k["payoff"] = k.late
    old = pd.read_parquet(d.split(ev / "R102/v1", dev) / "events.parquet").query(
        "clock=='K'"
    )
    pd.testing.assert_frame_equal(
        k[old.columns].reset_index(drop=True), old.reset_index(drop=True)
    )
    assert k.space.notna().equals(k.ready.notna()) and k.late.notna().equals(
        k.readyW.notna()
    )
    assert not k.duplicated(["pool", "code", "i"]).any()
    assert set(BASE + MORE + d.IND).isdisjoint(
        [
            "payoff",
            "readyW",
            "delta",
            "late",
            "space",
            "early",
            "order",
            "scheduled",
            "filled",
            "next",
        ]
    )
    k.to_parquet(r / "events.parquet", index=False)
    print(r.name, "K opportunities", len(k), "features matched R102", flush=True)


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ("dev", "eval")
    build(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

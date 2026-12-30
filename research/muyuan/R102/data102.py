"""R102 dependencies, frozen provenance and causal decision rows."""

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R101"))
import data101 as prev
from data101 import clocks, d, manifest, sha, source

__all__ = ["clocks", "d", "manifest", "sha", "source"]
BASE = prev.BASE
MORE = prev.MORE
NEW = ["Line", "High", "Shield", "Lake", "After"]
ANCHORS = ["E", "Hold", "K7", "Early", "Path", "Direct"]
ARMS = ANCHORS + NEW
TASKS = {"K20": 0.20, "U5": 0.05, "U10": 0.10, "U15": 0.15}
FAMILY = 292
CUM = 6561
DRAWS = 250000


def verify(o):
    assert __debug__
    assert manifest(o) == json.loads((o / "report/lock.json").read_bytes())
    assert len(pd.read_csv(o / "report/power.csv")) == FAMILY - 4


def check(ev, sector, dev):
    assert (
        __debug__
        and sha(HERE / "protocol.md")
        == "a494527a45081a15136256a62a478ec9720497418756b02cc6d7a0d47ffeb753"
    )
    p = ev / "R101/v1"
    a = p / "report/audit.json"
    assert (
        sha(a)
        == sha(HERE.parent / "R101/report/audit.json")
        == "fd3a75bb571c6d722037215ddc123fb49573b508c72af426b6fb185b556a8fa8"
    )
    assert (
        sha(p / "report/lock.json")
        == "5aa181bdcd9179ff1ea42f4a6ff87d395f950c1ec293d0e57a0955a68299414c"
    )
    prev.verify(p)
    z = json.loads(a.read_bytes())
    if not dev:
        for f, v in z["private"].items():
            assert sha(p / "eval" / f) == v
        for f, v in z["aggregates"].items():
            assert sha(p / "report" / f) == sha(HERE.parent / "R101/report" / f) == v
    audit = prev.check(ev, sector, dev)
    for k in ("lake", "industry", "external", "sw", "frozen"):
        assert z[k] == audit[k]
    audit.update(
        protocol=sha(HERE / "protocol.md"),
        R101=sha(a),
        prior_dev=sha(p / "report/lock.json"),
    )
    return audit


def build(ev, sec, o, dev):
    if not dev:
        verify(o)
    r = d.split(o, dev)
    r.mkdir(parents=True, exist_ok=False)
    (o / "report").mkdir(exist_ok=True)
    d.save(r / "identity.json", check(ev, sec, dev))
    g = pd.read_parquet(d.split(ev / "R100/v1", dev) / "events.parquet")
    k = g[(g.clock == "K") & g.scheduled].copy()
    u = g[g.clock == "U"].copy()
    assert u.scheduled.all() and u.filled.all() and (u.order == "X_first").all()
    # Maturity is the actual D liquidation even if a threshold was crossed earlier.
    k["payoff"] = k.late
    u["payoff"] = u.delta
    f = pd.concat([k, u], ignore_index=True)
    assert not f.duplicated(["pool", "code", "i", "clock"]).any()
    assert (
        f.readyW.notna().equals(f.payoff.notna())
        and (f.readyW.dropna() > f.loc[f.readyW.notna(), "i"]).all()
    )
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
        ]
    )
    cols = (
        [
            "pool",
            "code",
            "sector",
            "sw",
            "i",
            "j",
            "t",
            "watch",
            "stamp",
            "year",
            "clock",
            "payoff",
            "readyW",
            "filled",
        ]
        + BASE
        + MORE
        + d.IND
    )
    f[cols].to_parquet(r / "events.parquet", index=False)
    print(r.name, "K/U events", len(k), len(u), flush=True)


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ("dev", "eval")
    build(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

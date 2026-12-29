"""Observed recoveries and labels that begin after the recovery decision."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "R85"
sys.path.insert(0, str(PRIOR))
import data85 as prev


def inputs(ev):
    panels, rows, locked = prev.inputs(ev)
    locked["parent_protocol"] = locked.pop("protocol")
    file = HERE / "protocol.md"
    locked["protocol"] = prev.sha(file)
    assert (
        locked["protocol"]
        == "9d49b8f14c4c83160e8bc50de0f21f2fb259882830796de50cf37c137bde2e10"
    )
    for name in ("opportunities", "pairs", "accounts", "trades"):
        digest = prev.sha(PRIOR / "report" / (name + ".csv"))
        assert digest in file.read_text("utf8")
        locked["R85/" + name] = digest
    return panels, rows, locked


def outcome(c, o, t, u, end):
    if u + 20 >= end:
        return "pending"
    L = min(c[u - 5 : u])
    high = max(c[t : u + 1])
    if max(c[u + 2 : u + 11]) >= high and c[u + 20] > o[u + 2]:
        return "pullback"
    if max(c[u + 10], c[u + 20]) < min(L, o[u + 2]):
        return "damage"
    return "mixed"


def build(ev, dest):
    dest.mkdir(parents=True, exist_ok=False)
    panels, _, locked = inputs(ev)
    events = []
    for code, g in panels.items():
        c, o = g.close.to_numpy(), g.open.to_numpy()
        f = prev.features(g)
        split, end = prev.bounds(g)
        dev = g.i.searchsorted(prev.START)
        for lo, hi in [(0, dev), (dev, split), (split, end)]:
            for r in prev.baseline(g, lo, hi, lo == split):
                t, u = r["t"], r["u"]
                if u is None or u + 1 >= hi:
                    continue
                d = u + 1
                line = min(c[u - 5 : u])
                result = outcome(c, o, t, u, len(g))
                pending = result == "pending"
                events.append(
                    dict(
                        code=code,
                        watch=g.dt.iat[u],
                        watch_i=g.i.iat[u],
                        i=g.i.iat[d],
                        dt=g.dt.iat[d],
                        serial=t,
                        ready=g.i.iat[u + 20] if not pending else np.nan,
                        T=float(result == "pullback") if not pending else np.nan,
                        Y=float(result == "damage") if not pending else np.nan,
                        distance=c[d] / line - 1,
                        recovered=float(c[d] >= line),
                        **f.iloc[d].to_dict(),
                    )
                )
    e = pd.DataFrame(events)
    assert not e.duplicated(["code", "i"]).any()
    peer = e[e.code.ne(prev.MY) & e.i.ge(prev.SPLIT)]
    assert len(peer) == 745
    old = pd.read_csv(PRIOR / "report/opportunities.csv", dtype={"code": str}).query(
        "sample=='peers' and status=='closed'"
    )
    assert set(zip(peer.code, peer.watch)) == set(zip(old.code, old.break_day))
    e.to_parquet(dest / "events.parquet", index=False)
    locked["events"] = prev.sha(dest / "events.parquet")
    prev.save(dest / "inputs.json", locked)
    print(len(peer), "frozen first breaks verified", flush=True)

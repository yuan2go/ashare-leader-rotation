"""Refresh only the information known after U. Outcome columns never enter the order engine."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R100"))
import data100 as prior
from data100 import clocks, d, manifest, sha, source

__all__ = ["clocks", "d", "manifest", "source"]
FAMILY = 428
CUM = 6269
DRAWS = 250000
NEW = ["R1", "R2", "R3", "Dynamic", "Direct", "Refresh", "Lake"]
ANCHORS = ["E", "K5", "K7", "Early", "Path", "Hold"]
ARMS = ["E", "K5", "K7", "Early", "Path", *NEW, "Hold"]
TASKS = ["U0", "U1", "U2", "U3"]
BASE = prior.BASE
MORE = prior.MORE


def check(ev, sec, dev):
    assert (
        __debug__
        and sha(HERE / "protocol.md")
        == "e075ff03e2f1736394f915cff7d4e7dafbef3f16751d49135ec2f26b3ca632d6"
    )
    p = ev / "R100/v1"
    a = p / "report/audit.json"
    assert (
        sha(a)
        == sha(HERE.parent / "R100/report/audit.json")
        == "9c93cdb7af1352475b305d004ea0d4325b8ab1430ee360913f26384f024afa95"
    )
    assert (
        sha(p / "report/lock.json")
        == "75c3d9ebf13f93ec1393c65a9c4a61c98e53fb0587e3e004dbbdb72ece77ef5a"
    )
    prior.verify(p)
    locks = json.loads(a.read_bytes())
    for k, h in locks["aggregates"].items():
        assert sha(HERE.parent / "R100/report" / k) == sha(p / "report" / k) == h
    if not dev:
        for k, h in locks["private"].items():
            assert sha(p / "eval" / k) == h
    audit = prior.check(ev, sec, dev)
    assert audit["sw"] == locks["sw"]
    audit.update(
        protocol=sha(HERE / "protocol.md"),
        R100=sha(a),
        prior_dev=sha(p / "report/lock.json"),
    )
    return audit


def verify(o):
    assert manifest(o) == json.loads((o / "report/lock.json").read_bytes())
    assert len(pd.read_csv(o / "report/power.csv")) == FAMILY - 4


def snapshot(g, raw, t, u, j):
    # S is never recomputed on the post-break window.
    c = g.close.to_numpy()
    line = c[u - 5 : u].min()
    assert c[u] < line and t < u <= j <= u + 3
    f = prior.decision(g, raw, t, j, "U" + str(j - u))
    sd = f["sd"]
    f.update(
        support=np.log(c[j] / line) / sd if sd > 0 else np.nan,
        bounce=np.log(c[j] / c[u]) / sd if sd > 0 else np.nan,
        reclaimed=int(np.any(c[u : j + 1] >= line)),
        above=int(c[j] >= line),
    )
    return f


def refresh(g, rows, events):
    if not events:
        return []
    raw = d.features(g)
    dt = g.dt.to_numpy()
    out = []
    for z in events:
        u = int(z["j"])
        t = int(z["t"])
        v = int(z["v"]) if pd.notna(z["v"]) else len(g)
        last = int(np.searchsorted(dt, z["sale7"])) if pd.notna(z["sale7"]) else len(g)
        values = prior.grid(g, rows, t + 1, min(last + 1, len(g)))
        for j in range(u, min(u + 4, v, len(g))):
            f = snapshot(g, raw, t, u, j)
            e = next((k for k in values if k > j), None)
            early = values.get(e, np.nan)
            late = values.get(last, np.nan)
            ready = g.i.iat[last] if last < len(g) else np.nan
            complete = j + 21 < len(g) and e is not None and e <= j + 21
            returns = (
                [
                    (r - early) / (1 + early)
                    for day, r in values.items()
                    if j < day <= j + 21
                ]
                if complete
                else []
            )
            f.update(
                pool=z["pool"],
                code=z["code"],
                sector=z["sector"],
                watch=z["watch"],
                x_date=dt[u],
                entry=dt[t + 1],
                t=t,
                u=u,
                step=j - u,
                early=early,
                late=late,
                delta=late - early,
                readyW=ready,
                sale=dt[e] if e is not None else None,
                sale7=z["sale7"],
                space=max(returns) if returns else np.nan,
                adverse=-min(returns) if returns else np.nan,
                readySpace=g.i.iat[j + 21] if complete else np.nan,
            )
            if j == u:
                np.testing.assert_allclose(
                    [early, late, f["delta"], ready, f["space"]],
                    [z[k] for k in ["early", "late", "delta", "readyW", "space"]],
                    rtol=0,
                    atol=1e-11,
                    equal_nan=True,
                )
            out.append(f)
    return out


def build(ev, sec, o, dev):
    if not dev:
        verify(o)
    root = d.split(o, dev)
    root.mkdir(parents=True, exist_ok=False)
    (o / "report").mkdir(exist_ok=True)
    d.save(root / "identity.json", check(ev, sec, dev))
    base = d.split(ev / "R100/v1", dev)
    u = pd.read_parquet(base / "events.parquet").query('clock=="U"')
    groups = {key: q.to_dict("records") for key, q in u.groupby(["pool", "code"])}
    points = []
    for g, rows, lo, _, _ in source(ev, dev):
        pool, code = g.pool.iat[0], g.code.iat[0]
        if dev and pool == "ORIG":
            points += refresh(g.iloc[:lo], None, groups.get(("HIST", code), []))
        points += refresh(g, rows, groups.get((pool, code), []))
    f = pd.DataFrame(points)
    assert len(u) == sum(f.step == 0)
    # Prevent outcome / feature name collisions at the interface to R100.
    features = BASE + MORE + d.IND
    align = ["pool", "code", "watch"]
    a = f[f.step == 0].set_index(align)[features].sort_index()
    b = u.set_index(align)[features].sort_index()
    pd.testing.assert_frame_equal(a, b, check_exact=True)
    assert set(features).isdisjoint(["space", "adverse", "delta", "early", "late"])
    assert not f.duplicated(["pool", "code", "i", "clock"]).any()
    assert f.readyW.notna().equals(f.delta.notna())
    assert f.space.notna().equals(f.readySpace.notna())
    f.to_parquet(root / "events.parquet", index=False)
    print(
        root.name,
        "updated points",
        f[f.pool != "HIST"].clock.value_counts().to_dict(),
        flush=True,
    )


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ["dev", "eval"]
    build(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

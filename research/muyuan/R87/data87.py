"""Only decisions before the next ordinary breakout. Fixed open-to-open outcomes."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
R86 = HERE.parent / "R86"
sys.path.insert(0, str(R86))
import data86
from data85 import MY, START, baseline, bounds, features, save, sha


def inputs(ev):
    panels, rows, lock = data86.inputs(ev)
    doc = HERE / "protocol.md"
    lock["R86_protocol"] = lock.pop("protocol")
    lock["protocol"] = sha(doc)
    assert (
        lock["protocol"]
        == "44888fe55e9aaf57ea35def6113fba53e3e6973aec897f79a8c168602a669662"
    )
    for name in ["intervals", "events", "accounts"]:
        digest = sha(R86 / "report" / (name + ".csv"))
        assert digest in doc.read_text("utf8")
        lock["R86/" + name] = digest
    return panels, rows, lock


def levels(c, d):
    H = max(c[d - 9 : d + 1])
    return np.log(c[d] / H), np.log(H / max(c[d - 4 : d + 1]))


def next_cross(c, start, end):
    return next((i for i in range(start, end) if c[i] > max(c[i - 10 : i])), None)


def build(ev, dest):
    dest.mkdir(exist_ok=False, parents=True)
    panels, _, lock = inputs(ev)
    records = []
    for code, g in panels.items():
        c, o = g.close.to_numpy(), g.open.to_numpy()
        x = features(g)
        lo, hi = bounds(g)
        dev = g.i.searchsorted(START)
        for begin, end in [(0, dev), (dev, lo), (lo, hi)]:
            for r in baseline(g, begin, end, begin == lo):
                u = r["u"]
                if u is None or u + 1 >= end:
                    continue
                d = u + 1
                if c[d] > max(c[d - 10 : d]):
                    continue
                a = d + 1
                line = min(c[u - 5 : u])
                z = x.iloc[d].to_dict()
                z["width"], z["up"] = levels(c, d)
                mature = a + 5 < len(c)
                records.append(
                    dict(
                        code=code,
                        watch=g.dt.iat[u],
                        watch_i=g.i.iat[u],
                        dt=g.dt.iat[d],
                        i=g.i.iat[d],
                        serial=r["t"],
                        distance=c[d] / line - 1,
                        recovered=int(c[d] >= line),
                        ready=g.i.iat[a + 5] if mature else np.nan,
                        T=float(o[a + 5] > o[a]) if mature else np.nan,
                        Y=float(next_cross(c, a, a + 5) is not None)
                        if mature
                        else np.nan,
                        **z,
                    )
                )
    a = pd.DataFrame(records)
    assert not a.duplicated(["code", "i"]).any()
    p = a[(a.code != MY) & (a.i >= data86.prev.SPLIT)]
    old = pd.read_csv(R86 / "report/intervals.csv", dtype={"code": str}).query(
        "sample=='peers'"
    )
    assert set(zip(old.code, old.day)).issubset(set(zip(p.code, p.watch)))
    a.to_parquet(dest / "events.parquet", index=False)
    save(dest / "inputs.json", {**lock, "events": sha(dest / "events.parquet")})
    print("decision clocks verified", len(p), len(old), flush=True)

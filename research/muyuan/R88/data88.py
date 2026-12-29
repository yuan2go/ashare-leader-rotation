"""R88 risk sets, strictly at the close of entry sessions 1, 3 and 5."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "R87"
sys.path.insert(0, str(PREV))
import data87
from data84 import COLS, FEATURES
from data85 import START, baseline, bounds, features, rules, save, sha

CLOCKS = (1, 3, 5)
QUALITY = ["efficiency", "stand_rate", "kept", "pressure"]
CONTEXT = ["entry_gap", "line_gap", "pullback", "to_low", "gap", "location"]


def inputs(ev):
    panels, rows, lock = data87.inputs(ev)
    doc = HERE / "protocol.md"
    lock["R87_protocol"] = lock.pop("protocol")
    lock["protocol"] = sha(doc)
    assert (
        lock["protocol"]
        == "e618768a353fd733b01451d51dae9389e47a9a091e0070334fd28d13bdf7ae46"
    )
    lock["R87/books"] = sha(PREV / "report/books.csv")
    for k in ["R85/trades", "R85/opportunities", "R87/books"]:
        assert lock[k] in doc.read_text("utf8")
    return panels, rows, lock


def quality(c, o, amount, t, k):
    d = t + k
    p = o[t + 1]
    line = max(c[t - 10 : t])
    path = c[t + 1 : d + 1]
    diff = np.diff(np.log(np.r_[p, path]))
    vol = amount[t + 1 : d + 1]
    peak = max(p, max(path))
    move = np.abs(diff).sum()
    return {
        "entry_gap": np.log(c[d] / p),
        "line_gap": np.log(c[d] / line),
        "pullback": np.log(c[d] / peak),
        "to_low": np.log(c[d] / min(c[d - 5 : d])),
        "efficiency": diff.sum() / move if move else 0.0,
        "stand_rate": np.mean(path > line),
        "kept": max(c[d] - p, 0) / (peak - p) if peak > p else 0.0,
        "pressure": vol[diff < 0].sum() / vol.sum() if vol.sum() else 0.0,
        "weak": int(c[d] < min(line, p)),
        "strong": int(c[d] > max(line, p) and np.mean(path > line) >= 0.5),
    }


def build(ev, dest):
    dest.mkdir(parents=True, exist_ok=False)
    panels, _, lock = inputs(ev)
    records = []
    for code, g in panels.items():
        c, o, amount = [g[v].to_numpy(float) for v in ("close", "open", "amount")]
        x = features(g)
        lo, hi = bounds(g)
        dev = g.i.searchsorted(START)
        stops = rules(c)[1]["X5"]
        for begin, end in [(0, dev), (dev, lo), (lo, hi)]:
            for b in baseline(g, begin, end, begin == lo):
                t = b["t"]
                if b["entry"] is None:
                    continue
                for k in CLOCKS:
                    d = t + k
                    if d >= end or (b["u"] is not None and b["u"] <= d):
                        continue
                    a = d + 1
                    z = x.iloc[d].to_dict()
                    z.update(quality(c, o, amount, t, k))
                    ready = F = D = ret = net = np.nan
                    if a + 5 < len(g):
                        ready = g.i.iat[a + 5]
                        u = next((j for j in range(a, a + 5) if j in stops), None)
                        F = float(u is not None and o[u + 1] < o[a])
                        D = float(o[a + 5] < o[a])
                        ret = np.log(o[a + 5] / o[a])

                        def fee(j, g=g):
                            return np.log1p(
                                -(4.5 + (10 if g.dt.iat[j] < "2023-08-28" else 5))
                                / 10000
                            )

                        net = ret + fee(a + 5) - fee(a)
                    records.append(
                        dict(
                            code=code,
                            k=k,
                            watch=g.dt.iat[t],
                            watch_i=g.i.iat[t],
                            dt=g.dt.iat[d],
                            i=g.i.iat[d],
                            serial=t,
                            ready=ready,
                            F=F,
                            D=D,
                            ret=ret,
                            net=net,
                            **z,
                        )
                    )
    e = pd.DataFrame(records)
    assert not e.duplicated(["code", "i", "k"]).any()
    e.to_parquet(dest / "events.parquet", index=False)
    save(dest / "inputs.json", {**lock, "events": sha(dest / "events.parquet")})
    return e


def adapt(e):
    return e.rename(columns=dict(zip(CONTEXT + QUALITY, FEATURES[-6:] + COLS)))

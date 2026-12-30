"""Locked R98 inputs, ex-post wave catalogue and independently executable price paths."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
M = HERE.parent
sys.path.insert(0, str(M / "R98"))
import book98
import data98 as d
from inputs97 import CAP, export, r78, save, sha
from score98 import alarms, delete, equal_hit, independent, resample, roll, weights

__all__ = [
    "CAP",
    "alarms",
    "book98",
    "d",
    "delete",
    "equal_hit",
    "export",
    "independent",
    "r78",
    "resample",
    "roll",
    "save",
    "sha",
    "weights",
]
ARMS = ["E", "Wide", "Path", "Industry", "K5", "B7", "K7", "Hold"]
NEW = ["K5", "B7", "K7"]
REF = ["E", "Fixed20", "Trail7"]
POOLS = d.POOLS
FAMILY = 120
CUM = 5537
DRAWS = 250000
BANDS = ["7_10", "10_15", "15_20", "20plus"]


def check(ev, sec, dev):
    assert (
        __debug__
        and sha(HERE / "protocol.md")
        == "8791104c8e1d9e542c1aab59b121fa22c18898c49fd738ac3b800688c76d3e01"
    )
    prev = ev / "R98/v2"
    a = M / "R98/report/audit.json"
    assert (
        sha(a)
        == sha(prev / "report/audit.json")
        == "56e55084986c12b98af5e2462e1e7122c8a5014415d53a3baa8fde33ae501322"
    )
    assert (
        sha(prev / "report/lock.json")
        == "cba1aa45eff6330378a3dde7d3f787f4a478810328ab51f8d8a16fca3277138d"
    )
    d.verify(prev)
    audit = json.loads(a.read_bytes())
    assert (
        sha(sec / "industry.parquet") == audit["industry"]
        and sha(sec / "lake.json") == audit["lake"]
    )
    for k, key in audit["frozen"].items():
        assert sha(Path(k)) == key
    for k, key in audit["aggregates"].items():
        assert sha(M / "R98/report" / k) == key
    if not dev:
        for k, key in audit["private"].items():
            assert sha(prev / "eval" / k) == key
    for k, h in audit["source"].items():
        assert sha(ev / "R91/source" / k) == h
    for k in [
        "R62/v3/lake.parquet",
        "R34-verified/assets.csv.gz",
        "R83/build/panel.parquet",
        "R54/v1/governed.parquet",
    ]:
        assert sha(ev / k) == audit["inputs"][k]
    return {
        "protocol": sha(HERE / "protocol.md"),
        "R98": sha(a),
        "prior_dev": sha(prev / "report/lock.json"),
        "frozen": audit["frozen"],
        "industry": audit["industry"],
        "lake": audit["lake"],
        "external": audit["source"],
    }


def manifest(o):
    return {
        x.relative_to(o).as_posix(): sha(x)
        for x in sorted((o / "dev").iterdir()) + [o / "report/power.csv"]
    }


def verify(o):
    assert manifest(o) == json.loads((o / "report/lock.json").read_bytes())
    assert len(pd.read_csv(o / "report/power.csv")) == FAMILY - 4


def segments(c, lo=0):
    """Run the R84 automaton before slicing, retain right censoring separately."""
    turns = d.L.swings(c)
    full = []
    for j, (a, k, kind) in enumerate(turns[:-1]):
        if kind != "low" or a < lo:
            continue
        b, end, _ = turns[j + 1]
        nxt = turns[j + 2][0] if j + 2 < len(turns) else None
        assert a < k <= b < end and (nxt is None or nxt > b)
        full.append((a, k, b, end, nxt))
    return full, turns


def describe(g, seg, kind, serial):
    a, k, b, end, nxt = seg
    c = g.close.to_numpy()
    dt = g.dt.to_numpy()
    path = c[a : b + 1]
    move = c[b] / c[a] - 1
    mdd = (path / np.maximum.accumulate(path) - 1).min()
    n = b - a
    peer = g.industry.to_numpy()[a + 1 : b + 1]
    # R92 is based on log returns. Missing intervals cannot be counted as neutral.
    sector = peer.sum() if np.isfinite(peer).all() else np.nan
    return {
        "serial": serial,
        "kind": kind,
        "low": dt[a],
        "start": dt[k] if k is not None else None,
        "high": dt[b],
        "confirmed": dt[end] if end is not None else None,
        "next_low": dt[nxt] if nxt is not None else None,
        "move": move,
        "width": np.log1p(move),
        "days": n,
        "per_day": np.log1p(move) / n,
        "mdd": mdd,
        "to_confirm": k - a if k is not None else None,
        "from_peak": end - b if end is not None else None,
        "industry_log": sector,
        "excess": np.log1p(move) - sector,
        "band": BANDS[np.searchsorted([0.10, 0.15, 0.20], move + 1e-12, side="right")],
        "length": ["1_10", "11_20", "21_40", "41plus"][
            np.searchsorted([10, 20, 40], n)
        ],
        "pull": ["lt3", "3_5", "5plus"][
            np.searchsorted([0.03, 0.05], -mdd + 1e-12, side="right")
        ],
    }


def archive(g, key):
    full, turns = segments(g.close.to_numpy())
    out = [dict(**key, **describe(g, s, "history", j)) for j, s in enumerate(full, 1)]
    edge = dict(
        **key,
        first=g.dt.iat[0],
        last=g.dt.iat[-1],
        sessions=len(g),
        waves=len(full),
        head="left_truncated" if turns and turns[0][-1] == "high" else "no_prior_cycle",
        tail="rising_unconfirmed_peak"
        if turns and turns[-1][-1] == "low"
        else "seeking_low"
        if turns
        else "no_confirmed_turn",
        last_turn=g.dt.iat[turns[-1][0]] if turns else None,
        last_confirmation=g.dt.iat[turns[-1][1]] if turns else None,
    )
    return out, edge


def orders(g, lo, arm, signal, x5):
    """Next-open state, no access to target flags or terminal turns."""
    c, o, block, sell = [
        g[k].to_numpy() for k in ["close", "open", "blocked", "can_sell"]
    ]
    pending = None
    holding = False
    plan = {}
    for j in range(lo, len(g)):
        if pending == "buy":
            if not block[j]:
                holding = True
                peak = o[j]
            pending = None
        elif pending == "exit":
            if not sell[j]:
                continue
            holding = False
            pending = None
        if not holding:
            if signal[j]:
                plan[j] = (1.0, "enter")
                pending = "buy"
        else:
            peak = max(peak, c[j])
            if x5[j] if arm == "K5" else c[j] <= 0.93 * peak:
                pending = "exit"
                plan[j] = (0.0, "break" if arm == "K5" else "drawdown")
    return plan


def episode(g, t, rows, capital=1.0):
    """Liquidation grid is a future outcome only. No simulated strategy trades on it."""
    c, op, sell, dt, i = [
        g[k].to_numpy() for k in ["close", "open", "can_sell", "dt", "i"]
    ]
    n = len(g)
    a = t + 1
    out = {
        "available": False,
        "entry": None,
        "ready": np.nan,
        "Touch": np.nan,
        "Body": np.nan,
        "first_touch": None,
        "third": None,
        "run": 0,
        "Fixed20": np.nan,
        "Trail7": np.nan,
        "readyFixed20": np.nan,
        "readyTrail7": np.nan,
        "broken": None,
        "observed": 0,
    }
    if a >= n or g.blocked.iat[a]:
        return out
    if rows:
        cash = initial = round(CAP * capital)
        qty = r78.e.can_buy(r78.e.open_price(rows[a], False, 2), cash, dt[a])
        assert qty > 0
        cash += r78.fill(rows[a], qty, False, 2)[0]
    out.update(available=True, entry=dt[a])
    top = op[a]
    broken = False
    run = 0
    for j in range(a + 1, n):
        top = max(top, c[j - 1])
        if not broken and c[j - 1] <= 0.93 * top:
            out["broken"] = dt[j - 1]
            broken = True
        if rows:
            cash += r78.e.rounded(qty * rows[j]["div"] * 100)
            qty = r78.increase(qty, rows[j]["bonus"])
        net = np.nan
        if sell[j]:
            if rows:
                net = (cash + r78.fill(rows[j], qty, True, 2)[0]) / initial - 1
            else:
                tax = 10 if dt[j] < "2023-08-28" else 5
                net = op[j] / op[a] * (1 - 4.5 / 1e4) * (1 - (4.5 + tax) / 1e4) - 1
            if broken and not np.isfinite(out["Trail7"]):
                out.update(Trail7=net, readyTrail7=i[j])
            if j >= a + 20 and not np.isfinite(out["Fixed20"]):
                out.update(Fixed20=net, readyFixed20=i[j])
        if j <= a + 20:
            out["observed"] += 1
            run = run + 1 if not broken and net >= 0.05 - 1e-12 else 0
            out["run"] = max(out["run"], run)
            if run == 1 and out["first_touch"] is None:
                out["first_touch"] = dt[j]
            if run == 3 and out["third"] is None:
                out["third"] = dt[j]
            if j == a + 20:
                out.update(
                    Touch=float(out["run"] >= 1),
                    Body=float(out["run"] >= 3),
                    ready=i[j],
                )
        if np.isfinite(out["Fixed20"]) and np.isfinite(out["Trail7"]):
            break
    return out

"""R98 evidence locks, shadow cycles and post-decision labels."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
M = HERE.parent
sys.path.insert(0, str(M / "R97"))
import inputs97 as old
import ledger97 as ledger
from batch97 import align, window
from data85 import label
from infer97 import draw, levels
from inputs97 import START, L, export, save, sha
from report97 import dd, metrics, shifts, wave_stats

sys.path.insert(0, str(M / "R96"))
import data96  # noqa: F401
from fit94 import enough, maps, project, train

__all__ = [
    "START",
    "L",
    "align",
    "dd",
    "draw",
    "enough",
    "export",
    "ledger",
    "levels",
    "maps",
    "metrics",
    "project",
    "save",
    "sha",
    "shifts",
    "train",
    "wave_stats",
    "window",
]
POOLS = ledger.POOLS
ARMS = ["E", "Start", "Stay", "End", "Base", "Path", "Industry", "Wide", "Hold"]
TASKS = {"T": "T", "F": "T", "C5": "C5", "P": "U", "D": "U"}
N = 250000
FAMILY = 248
CUM = 5417
BASE = ["sd", "r1", "r5", "r20", "h", "l5", "l10", "peak", "age"]
MORE = [
    "eff",
    "breadth",
    "up",
    "down",
    "turn",
    "mdd",
    "age_high",
    "recovery",
    "gap_day",
]
IND = ["sector1", "sector5", "sector10", "relative", "sync"]


def locked(ev):
    assert (
        __debug__
        and sha(HERE / "protocol.md")
        == "1140c1a5df5d55298c8dee0fb14ebf67983c8eea8fe8c0bdf8a9057fe86dee80"
    )
    base = ev / "R97/v1"
    f = M / "R97/report/audit.json"
    assert (
        sha(f)
        == sha(base / "report/audit.json")
        == "c70396175afc39f30b8987e28d6db1293aa7811b3ac9f7182cfa829f294dc3c8"
    )
    u = json.loads(f.read_bytes())
    for group, folder in [("private", base / "eval"), ("aggregate", M / "R97/report")]:
        for file, key in u[group].items():
            assert sha(folder / file) == key
    return sha(f)


def split(o, dev):
    return o / ("dev" if dev else "eval")


def locks(o):
    return {
        f.relative_to(o).as_posix(): sha(f)
        for f in sorted((o / "dev").iterdir()) + [o / "report/power.csv"]
    }


def verify(o):
    assert locks(o) == json.loads((o / "report/lock.json").read_bytes())
    assert len(pd.read_csv(o / "report/power.csv")) == 244


def shadow(g, lo, hi):
    buys, x5, x10 = ledger.masks(g, lo, hi)
    orders = ledger.plans(g, lo, hi, "E", buys["E"], x5, x10)
    exits = np.flatnonzero(x5[:hi])
    seq = []
    for t, (v, _) in orders.items():
        if v != 1:
            continue
        filled = t + 1 < hi and not g.blocked.iat[t + 1]
        idx = exits.searchsorted(t + 1)
        u = int(exits[idx]) if filled and idx < len(exits) else None
        seq.append((t, filled, u))
    return seq, orders, buys, x5, x10


def features(g):
    lc = np.log(g.close)
    r = lc.diff()
    op = np.log(g.open)
    v = r.rolling(20).std(ddof=1)
    ref = g.industry
    ten = r.rolling(10)
    m = lc.to_numpy()
    windows = np.lib.stride_tricks.sliding_window_view(m, 20)
    p = 19 - np.argmax(windows[:, ::-1], axis=1)
    z = np.full(len(g), np.nan)
    z[19:] = (19 - p) / 19.0
    low = np.full(len(g), np.nan)
    low[19:] = (windows - np.maximum.accumulate(windows, axis=1)).min(1)
    return pd.DataFrame(
        {
            "sd": v,
            "r1": r / v,
            "r5": lc.diff(5) / v,
            "r20": lc.diff(20) / v,
            "l5": (lc - lc.shift().rolling(5).min()) / v,
            "l10": (lc - lc.shift().rolling(10).min()) / v,
            "eff": ten.sum() / r.abs().rolling(10).sum(),
            "breadth": r.gt(0).rolling(10).mean(),
            "up": ten.max().clip(lower=0) / v,
            "down": ten.min().clip(upper=0) / v,
            "turn": (lc.diff(5) - lc.diff(5).shift(5)) / v,
            "mdd": low / v,
            "age_high": z,
            "recovery": (lc - lc.rolling(10).min()) / v,
            "gap_day": ((op - lc.shift()) - (lc - op)).rolling(5).sum() / v,
            "sector1": ref / v,
            "sector5": ref.rolling(5).sum() / v,
            "sector10": ref.rolling(10).sum() / v,
            "relative": (ten.sum() - ref.rolling(10).sum()) / v,
            "sync": (np.sign(r) * np.sign(ref)).rolling(10).mean(),
        }
    ).replace([np.inf, -np.inf], np.nan)


def opportunities(g, lo, hi, seq, code, pool, sector):
    if not seq:
        return []
    c, o, dt, i = [g[k].to_numpy() for k in ["close", "open", "dt", "i"]]
    raw = features(g)
    info = raw.to_numpy()
    names = list(raw)
    sector_id = g.l1_code.to_numpy() if "l1_code" in g else g.sw.to_numpy()
    rows = []
    for t, filled, u in seq:
        nodes = [("T", t)]
        if filled and t + 5 < hi and (u is None or u > t + 5):
            nodes.append(("C5", t + 5))
        if u is not None:
            nodes.append(("U", u))
        for clock, j in nodes:
            peak = c[t : j + 1].max()
            ready = i[j + 20] if j + 20 < hi else np.nan
            if clock == "C5":
                truth = (
                    "pending"
                    if not np.isfinite(ready)
                    else (
                        "advance"
                        if min(c[j + 10], c[j + 20]) > o[j + 1] and c[j + 20] > peak
                        else "stall"
                    )
                )
            else:
                truth = label(c, o, t, j, clock, hi)
            row = dict(zip(names, info[j]))
            vol = row["sd"]
            row.update(
                pool=pool,
                code=code,
                sector=sector,
                sw=sector_id[j],
                watch=dt[t],
                stamp=dt[j],
                year=int(dt[j][:4]),
                i=i[j],
                clock=clock,
                t=t,
                j=j,
                truth=truth,
                ready=ready,
                h=np.log(c[j] / max(c[t - 10 : t])) / vol if vol > 0 else np.nan,
                peak=np.log(c[j] / peak) / vol if vol > 0 else np.nan,
                age=np.log1p(j - t),
            )
            rows.append(row)
    return rows


def build(ev, sec, o, dev):
    parent = locked(ev)
    if dev:
        (o / "report").mkdir(parents=True, exist_ok=False)
    else:
        verify(o)
    root = split(o, dev)
    root.mkdir()
    tickers, _days, cal, audit, _orig, peers, _fl = old.collect(ev, sec, not dev)
    _first, _last = window("ORIG", cal, dev)
    sw = pd.read_parquet(
        ev / "R62/v3/REVISED_PROXY.parquet", columns=["code", "i", "sector"]
    )
    if not dev:
        my = next(t for t in tickers if t[0] == "MY")
        tickers += [(k, *my[1:]) for k in ["JUL01", "JUL31"]]
    tables = []
    data = []
    cases = []
    for pool, code, group, g in tickers:
        a, b = window(pool, cal, dev)
        g = g.copy()
        if "l1_code" not in g:
            g["sw"] = g.i.map(sw[sw.code == code].set_index("i").sector)
        keep = [
            "dt",
            "open",
            "close",
            "i",
            "eligible",
            "can_sell",
            "blocked",
            "industry",
            "sw" if "sw" in g else "l1_code",
        ]
        g = g.loc[g.i < b, keep].reset_index(drop=True)
        if len(g) < 20:
            raise ValueError(code)
        lo = int(g.i.searchsorted(a))
        hi = len(g)
        seq, orders, _, _, _ = shadow(g, lo, hi)
        if dev and pool == "ORIG":
            pre = shadow(g, 0, lo)[0]
            data += opportunities(g, 0, lo, pre, code, "HIST", group)
        data += opportunities(g, lo, hi, seq, code, pool, group)
        if not dev and pool == "ORIG":
            _s, e, _ = L.replay(g, None, lo, hi, orders, "normal")
            for entry, exit_ in zip(e[::2], e[1::2]):
                cases.append([code, entry["decision"], entry["date"], exit_["date"]])
        g["pool"] = pool
        g["code"] = code
        g["sector"] = group
        tables.append(g)
    df = pd.DataFrame(data)
    if not dev:
        assert (
            cases == peers[["code", "signal", "entry", "exit"]].values.tolist()
            and len(cases) == 745
        )
        sub = df[df.pool == "ORIG"].merge(
            peers[["code", "signal", "case", "held"]],
            left_on=["code", "watch"],
            right_on=["code", "signal"],
        )
        assert sub[sub.clock == "T"].truth.value_counts().to_dict() == {
            "sustained": 262,
            "failed": 204,
            "mixed": 272,
            "pending": 7,
        }
        assert sub[sub.clock == "U"].truth.value_counts().to_dict() == {
            "pullback": 203,
            "damage": 249,
            "mixed": 277,
            "pending": 16,
        }
        assert len(sub[(sub.clock == "T") & (sub.held >= 21)]) == 33
        sub.to_parquet(root / "legacy.parquet", index=False)
    df.to_parquet(root / "events.parquet", index=False)
    pd.concat(tables, ignore_index=True).to_parquet(root / "panel.parquet", index=False)
    save(root / "calendar.json", list(map(str, cal)))
    # Use R79 rows by reference during accounting. Only market dates in this file.
    audit["parent"] = parent
    audit["protocol98"] = sha(HERE / "protocol.md")
    save(root / "input.json", audit)
    print(root.name, len(df), "events", len(tickers), "accounts", flush=True)


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ["dev", "eval"]
    build(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

"""Price paths and ex-ante prediction clocks. No account or order logic."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "R89"))
import data89
from data84 import CAL, END, FEATURES, LAYERS, MY, RICH, SPLIT, START, save, sha
from data85 import baseline, rules
from fit84 import verify

EXT = ("EXT59", "EXT90")
ALL = (*LAYERS, "BRIDGE", *EXT)
TASKS = ("Space", "Life", "Race")
H = (5, 10, 20, 60)
VOL = [
    "s5",
    "s10",
    "s20",
    "s60",
    "s_up",
    "s_down",
    "s_abs",
    "s_ew",
    "short_ratio",
    "long_ratio",
]
EXTRA = [
    "advance",
    "retrace",
    "speed",
    "floor_gap",
    "new_share",
    "direct",
    "concentration",
    "fit_r2",
]
WIDE = FEATURES[:-6] + RICH


def ratio(x, y):
    return x / y if y else 0.0


def factors(c, o, d):
    if d < 60:
        return {}
    r = np.diff(np.log(c[d - 60 : d + 1]))
    s = [r[-j:].std() for j in (5, 10, 20, 60)]
    v = s[2]
    if v <= 0:
        return {}
    tail = r[-20:]
    vol = s + [
        np.sqrt(np.mean(np.maximum(tail, 0) ** 2)),
        np.sqrt(np.mean(np.minimum(tail, 0) ** 2)),
        abs(tail).max(),
        np.sqrt(np.average(r**2, weights=0.94 ** np.arange(59, -1, -1))),
        s[0] / v,
        ratio(v, s[3]),
    ]
    x = np.log(np.r_[o[d - 4], c[d - 4 : d + 1]])
    move = np.diff(x)
    up = np.maximum(move, 0)
    time = np.arange(6) - 2.5
    z = x - x.mean()
    path = [
        (x[-1] - x[0]) / v,
        (x.max() - x[-1]) / v,
        (move[-2:].mean() - move[:3].mean()) / v,
        np.log(c[d] / min(c[d - 5 : d])) / v,
        (x[1:] > np.maximum.accumulate(x[:-1])).mean(),
        ratio(move.sum(), abs(move).sum()),
        ratio(up.max(), up.sum()),
        ratio((time @ z) ** 2, (time @ time) * (z @ z)),
    ]
    return dict(zip(VOL + EXTRA, vol + path, strict=True))


def passage(r, upper, lower):
    u = np.flatnonzero(r >= upper)
    b = np.flatnonzero(r <= lower)
    if not (len(u) or len(b)):
        return 0
    return 1 if len(u) and (not len(b) or u[0] < b[0]) else -1


def path(c, o, i, d, end, stops, s):
    """Even early hits remain masked until the full horizon is observed."""
    n = min(end - d - 1, 60)
    life = next((j for j in range(1, n + 1) if d + j in stops), n + 1)
    z = {"observed": min(n, life), "broken": int(life <= n), "available": n}
    if n == 0:
        return z
    r = np.log(c[d + 1 : d + 1 + n] / o[d + 1])
    for h in H:
        if h > n:
            break
        z[f"ready{h}"] = i[d + h]
        z[f"U{h}"] = max(0.0, r[:h].max())
        z[f"D{h}"] = max(0.0, -r[:h].min())
        z[f"survive{h}"] = int(life > h)
        z[f"before{h}"] = max(0.0, r[: min(h, life - 1)].max(initial=0.0))
    if n >= 10:
        z["Life"] = z["survive10"]
    if n >= 20 and s > 0:
        z["norm"] = z["U20"] / s
        z["Space"] = int(z["norm"] >= 3)
        z["first"] = passage(r[:20], 2 * s, -2 * s)
        z["Race"] = int(z["first"] == 1)
        z["asym"] = passage(r[:20], np.log1p(0.10), np.log1p(-0.05))
    return z


def original(ev, doc):
    old = ev / "R89/v1"
    verify(old, "eval")
    audit = json.loads((ROOT / "R89/report/audit.json").read_bytes())
    assert all(sha(Path(k)) == v for k, v in audit["frozen"].items())
    assert all(sha(old / k) == v for k, v in audit["private"].items())
    panels, _, checks = data89.inputs(ev)
    checks["events"] = sha(old / "events.parquet")
    assert checks == audit["inputs"] and checks["events"] in doc
    p = ROOT / "R88/report/pairs.csv"
    q = ROOT / "R89/report/risk.csv"
    assert sha(p) in doc and sha(q) in doc
    pairs = pd.read_csv(p, dtype={"code": str}).query('sample=="peers" and arm=="E"')
    assert len(pairs) == 745 and (pairs.held <= 5).sum() == 276
    oldevents = pd.read_parquet(old / "events.parquet")
    risk = pd.read_csv(q, dtype={"code": str})
    idx = ["code", "watch", "dt", "active"]
    assert set(map(tuple, risk[idx].values)) == set(
        map(tuple, oldevents.loc[oldevents.i >= SPLIT, idx].values)
    )
    assert len(risk.query('sample=="peers" and active')) == 470
    assert len(risk.query('sample=="MY" and active')) == 25
    rows = []
    for code, g in panels.items():
        c, o, i = [g[k].to_numpy() for k in ["close", "open", "i"]]
        stop = rules(c)[1]["X5"]
        for row in oldevents[oldevents.code == code].itertuples(index=False):
            d = row.serial + 5
            assert i[d] == row.i and row.active == all(
                j not in stop for j in range(d - 4, d + 1)
            )
            end = i.searchsorted(SPLIT if row.i < SPLIT else END)
            f = factors(c, o, d)
            label = path(c, o, i, d, end, stop, f.get("s20", np.nan))
            rows.append(dict(code=code, i=row.i, **f, **label))
    base = oldevents[
        [
            "code",
            "i",
            "watch",
            "watch_i",
            "dt",
            "serial",
            "active",
            *[k for k in FEATURES[:-6] if k in oldevents],
            *RICH,
        ]
    ]
    joined = base.merge(pd.DataFrame(rows), on=["code", "i"], validate="1:1")
    assert len(joined) == len(oldevents) and len(panels) == 21 and MY in panels
    return joined.assign(cohort="ORIG", eligible=True), audit


def outside(x, sectors):
    allowed = sectors.dropna(subset=["sector"]).groupby("i").sector.agg(set)
    collect = []
    for code, raw in x.groupby("code"):
        g = raw.loc[raw.is_suspended.eq(False)].copy().reset_index(drop=True)
        g["blocked"] = ~(
            g.is_st.eq(False)
            & g.is_suspended_at_open.eq(False)
            & (g.open < g.up_limit)
            & (g.open > g.down_limit)
        )
        g["can_sell"] = g.is_suspended_at_open.eq(False) & (g.open > g.down_limit)
        g["open"] = g.open * g.adj_factor
        g["close"] = g.close * g.adj_factor
        c, o, i = [g[k].to_numpy() for k in ["close", "open", "i"]]
        assert (np.diff(i) > 0).all() and np.array_equal(g.dt, CAL[i])
        stop = rules(c)[1]["X5"]
        for lo, hi in [(START, SPLIT), (SPLIT, END)]:
            start, end = i.searchsorted([lo, hi])
            for b in baseline(g, start, end, True):
                t = b["t"]
                d = t + 5
                if (
                    b["entry"] is None
                    or d >= end
                    or (b["u"] is not None and b["u"] <= d)
                ):
                    continue
                s = g.l1_code.iat[d]
                flags = [
                    pd.notna(s),
                    g.is_st.iat[d] == False,
                    pd.notna(g.is_suspended_at_open.iat[d]),
                ]
                reason = "ok"
                if (
                    not all(pd.notna(v) and bool(v) for v in flags)
                    or i[d] not in allowed
                ):
                    reason = "status"
                elif s in allowed[i[d]]:
                    reason = "overlap"
                f = factors(c, o, d)
                label = path(c, o, i, d, end, stop, f.get("s20", np.nan))
                collect.append(
                    dict(
                        cohort=g.cohort.iat[d],
                        code=code,
                        watch=g.dt.iat[t],
                        watch_i=i[t],
                        dt=g.dt.iat[d],
                        i=i[d],
                        serial=t,
                        active=True,
                        sector=s,
                        reason=reason,
                        eligible=reason == "ok",
                        **f,
                        **label,
                    )
                )
    return pd.DataFrame(collect)


def build(ev, ext, dest):
    if not __debug__:
        raise RuntimeError("requires assertions")
    protocol = HERE / "protocol.md"
    assert (
        sha(protocol)
        == "004b693276221c64cf58c8e30f62aac8c14991a75f7e152f779743a8161aa125"
    )
    src = json.loads((ext / "source.json").read_bytes())
    assert all(sha(ext / k) == v for k, v in src["digests"].items())
    x = pd.read_parquet(ext / "bars.parquet")
    sample = pd.read_parquet(ext / "sample.parquet")
    orig, parent = original(ev, protocol.read_text("utf8"))
    assert len(sample) == sample.code.nunique() == 260 and not set(orig.code) & set(
        sample.code
    )
    assert set(x.code) <= set(sample.code)
    sectors = pd.read_parquet(
        ev / "R62/v3/REVISED_PROXY.parquet", columns=["i", "sector"]
    )
    more = outside(x, sectors)
    data = pd.concat([orig, more], ignore_index=True)
    assert not data.duplicated(["code", "i"]).any() and data.i.max() < END
    assert data.loc[data.i < SPLIT, "ready60"].dropna().lt(SPLIT).all()
    dest.mkdir(parents=True, exist_ok=False)
    data.to_parquet(dest / "events.parquet", index=False)
    save(
        dest / "inputs.json",
        {
            "protocol": sha(protocol),
            "R89": parent,
            "source": src,
            "events": sha(dest / "events.parquet"),
        },
    )
    print("events", data.groupby("cohort").size().to_dict(), flush=True)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))

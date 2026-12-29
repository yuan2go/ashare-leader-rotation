"""Three frozen landmark risk sets. Stop-time and label-time clocks are separate."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "R90"
sys.path.insert(0, str(PRIOR))
import data90
from data90 import (
    CAL,
    END,
    EXTRA,
    MY,
    ROOT,
    SPLIT,
    START,
    VOL,
    WIDE,
    baseline,
    data89,
    path,
    ratio,
    rules,
    save,
    sha,
    verify,
)

ALL, EXT, LAYERS = data90.ALL, data90.EXT, data90.LAYERS

CLOCKS = (1, 3, 5)
TASKS = ("First", "Life", "Long")


def factors(c, o, d, k):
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
    x = np.log(np.r_[o[d - k + 1], c[d - k + 1 : d + 1]])
    move = np.diff(x)
    up = np.maximum(move, 0)
    m = k // 2
    time = np.arange(k + 1) - k / 2
    z = x - x.mean()
    path = [
        (x[-1] - x[0]) / v,
        (x.max() - x[-1]) / v,
        (move[-m:].mean() - move[:-m].mean()) / v if m else 0.0,
        np.log(c[d] / min(c[d - 5 : d])) / v,
        (x[1:] > np.maximum.accumulate(x[:-1])).mean(),
        ratio(move.sum(), abs(move).sum()),
        ratio(up.max(), up.sum()),
        ratio((time @ z) ** 2, (time @ time) * (z @ z)) if k > 1 else 0.0,
    ]
    return dict(zip(VOL + EXTRA, vol + path, strict=True))


def outcomes(c, o, i, d, end, stop, s, k):
    z = path(c, o, i, d, end, stop, s)
    # R90 controls are retained only for the fifth-day reconciliation.
    n = z["available"]
    if n >= 20 - k:
        z["readyLong"] = i[d + 20 - k]
        z["Long"] = float(not z["broken"] or z["observed"] > 20 - k)
    if n >= 10:
        z["restricted"] = min(z["observed"], 10)
    if n >= 20 and s > 0:
        z["scale"] = z["before20"] / s
        z["First"] = float(z["before20"] >= 3 * s)
        z["none"] = float(z["survive20"] and not z["First"])
    return z


def pairs():
    p = (
        pd.read_csv(ROOT / "R88/report/pairs.csv", dtype={"code": str})
        .query('sample=="peers" and arm=="E"')
        .copy()
    )
    assert (
        len(p) == 745
        and (p.held >= 21).sum() == 33
        and not p.duplicated(["code", "signal"]).any()
    )
    return p.rename(columns={"signal": "watch"})[
        ["code", "watch", "entry", "exit", "held"]
    ]


def original(ev, old, doc):
    info = json.loads((PRIOR / "report/audit.json").read_bytes())
    verify(old, "eval")
    assert all(sha(old / k) == v for k, v in info["private"].items())
    v = ev / "R88/v1"
    verify(v, "eval")
    parent = json.loads((ROOT / "R88/report/audit.json").read_bytes())
    assert all(sha(v / k) == h for k, h in parent["private"].items())
    assert all(sha(Path(k)) == h for k, h in parent["frozen"].items())
    panels, _, checks = data89.inputs(ev)
    assert all(info["inputs"]["R89"]["inputs"][k] == h for k, h in checks.items())
    assert sha(v / "events.parquet") == parent["inputs"]["events"]
    for name in [
        v / "events.parquet",
        ROOT / "R88/report/risk.csv",
        ROOT / "R88/report/pairs.csv",
        PRIOR / "report/audit.json",
    ]:
        assert sha(name) in doc
    e = pd.read_parquet(v / "events.parquet")
    keys = ["code", "watch", "dt", "k"]
    risk = pd.read_csv(ROOT / "R88/report/risk.csv", dtype={"code": str})
    assert set(map(tuple, e.loc[e.i >= SPLIT, keys].values)) == set(
        map(tuple, risk[keys].values)
    )
    base = e[
        [
            "code",
            "watch",
            "watch_i",
            "dt",
            "serial",
            "i",
            "k",
            *[k for k in WIDE if k in e],
        ]
    ]
    rows = []
    closed = []
    for code, g in panels.items():
        c, o, i = [g[k].to_numpy() for k in ["close", "open", "i"]]
        stop = rules(c)[1]["X5"]
        lo, hi = i.searchsorted([SPLIT, END])
        if code != MY:
            for b in baseline(g, lo, hi, True):
                if b["exit"] is not None:
                    closed.append(
                        {
                            "code": code,
                            "watch": g.dt.iat[b["t"]],
                            "entry": g.dt.iat[b["entry"]],
                            "exit": g.dt.iat[b["exit"]],
                            "held": b["exit"] - b["entry"],
                        }
                    )
        for row in base[base.code == code].itertuples(index=False):
            k = row.k
            t = row.serial
            d = t + k
            assert i[d] == row.i and all(j not in stop for j in range(t + 1, d + 1))
            end = lo if row.i < SPLIT else hi
            f = factors(c, o, d, k)
            label = outcomes(c, o, i, d, end, stop, f.get("s20", np.nan), k)
            rows.append(dict(code=code, i=row.i, k=k, **f, **label))
    key = ["code", "watch"]
    pd.testing.assert_frame_equal(
        pd.DataFrame(closed).sort_values(key).reset_index(drop=True),
        pairs().sort_values(key).reset_index(drop=True),
    )
    a = base.merge(pd.DataFrame(rows), on=["code", "i", "k"], validate="1:1")
    assert len(a) == len(e) and a.code.nunique() == 21
    return a.assign(cohort="ORIG", eligible=True, reason="ok"), info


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
        normal = g.is_st.eq(False).to_numpy()
        for lo, hi in [(START, SPLIT), (SPLIT, END)]:
            start, end = i.searchsorted([lo, hi])
            for b in baseline(g, start, end, True):
                t = b["t"]
                for k in CLOCKS:
                    d = t + k
                    if (
                        b["entry"] is None
                        or d >= end
                        or (b["u"] is not None and b["u"] <= d)
                    ):
                        continue
                    s = g.l1_code.iat[d]
                    flags = [
                        pd.notna(s),
                        normal[d],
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
                    f = factors(c, o, d, k)
                    label = outcomes(c, o, i, d, end, stop, f.get("s20", np.nan), k)
                    collect.append(
                        dict(
                            cohort=g.cohort.iat[d],
                            code=code,
                            watch=g.dt.iat[t],
                            watch_i=i[t],
                            dt=g.dt.iat[d],
                            i=i[d],
                            serial=t,
                            k=k,
                            sector=s,
                            reason=reason,
                            eligible=reason == "ok",
                            **f,
                            **label,
                        )
                    )

    return pd.DataFrame(collect)


def build(ev, old, ext, dest):
    assert (
        sha(HERE / "protocol.md")
        == "4c22e8f26e9085647a1065e807602ca228f99098d7c70b64d3220d7b66b9e173"
    )
    doc = (HERE / "protocol.md").read_text("utf8")
    orig, info = original(ev, old, doc)
    print("original and all 745 trades reconciled", flush=True)
    assert sha(ext / "source.json") in doc
    src = json.loads((ext / "source.json").read_bytes())
    assert src == info["inputs"]["source"] and all(
        sha(ext / k) == v for k, v in src["digests"].items()
    )
    x = pd.read_parquet(ext / "bars.parquet")
    sample = pd.read_parquet(ext / "sample.parquet")
    assert len(sample) == sample.code.nunique() == 260 and not set(orig.code) & set(
        sample.code
    )
    sectors = pd.read_parquet(
        ev / "R62/v3/REVISED_PROXY.parquet", columns=["i", "sector"]
    )
    more = outside(x, sectors)
    data = pd.concat([orig, more], ignore_index=True)
    assert not data.duplicated(["code", "watch", "k"]).any() and data.i.max() < END
    prev = pd.read_parquet(old / "events.parquet").query("active")
    keys = [
        "code",
        "i",
        "watch",
        "serial",
        "eligible",
        "cohort",
        *VOL,
        *EXTRA,
        "before20",
        "observed",
        "broken",
        "Life",
    ]

    def ordered(g):
        return g[keys].sort_values(["code", "i"]).reset_index(drop=True)

    pd.testing.assert_frame_equal(
        ordered(data[data.k == 5]), ordered(prev), check_exact=True
    )
    assert (
        data.loc[data.i < SPLIT, ["ready10", "ready20", "readyLong"]]
        .fillna(0)
        .lt(SPLIT)
        .all()
        .all()
    )
    dest.mkdir(parents=True, exist_ok=False)
    data.to_parquet(dest / "events.parquet", index=False)
    save(
        dest / "inputs.json",
        {
            "protocol": sha(HERE / "protocol.md"),
            "R90": sha(PRIOR / "report/audit.json"),
            "source": src,
            "daily": {
                k: v
                for k, v in info["inputs"]["R89"]["inputs"].items()
                if k.startswith("R62/")
            },
            "frozen": info["inputs"]["R89"]["frozen"],
            "R88_events": sha(ev / "R88/v1/events.parquet"),
            "events": sha(dest / "events.parquet"),
        },
    )
    print("events", data.groupby("cohort").size().to_dict(), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path, sys.argv[1:]))

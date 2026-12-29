"""R96: import locked R95 clocks, rebuild D5 and resolve first competing closes."""

import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "R95"
sys.path.insert(0, str(PREV))
import data95
from data95 import (
    CAL,
    END,
    RICH,
    SPLIT,
    START,
    pairs,
    prev,
    save,
    sha,
    verify,
)

ALL, EXT, LAYERS = data95.ALL, data95.EXT, data95.LAYERS
ARMS, CONTRASTS, MY = data95.ARMS, data95.CONTRASTS, data95.MY
CTRL = data95.CTRL + ["anchor_sigma"]
EXTRA = data95.EXTRA + [
    "lift_peak",
    "gap_best",
    "share_above",
    "age_record",
    "crossings",
]
CLOCKS = ("D0", "D3", "D5", "U3", "U5")
MILESTONES = ("Win5", "Win10", "Win15")
RACES = ("First", *MILESTONES, "High", "New5")
TASKS = {
    "D0": ("Long",),
    "D3": ("Long", *RACES),
    "D5": ("Long", *RACES),
    "U3": RACES,
    "U5": RACES,
    "TD": ("Long", "Win10"),
    "TU": ("Win10",),
}
assert sum(map(len, TASKS.values())) == 30
IDS = ["code", "watch"]


def inputs(ev, r91, r94, old, src, sector):
    doc = HERE / "protocol.md"
    assert (
        sha(doc) == "8dc504131237e58997d597ce914b35d452e2e91320ff13f01ed29622a6530a6f"
    )
    audit = PREV / "report/audit.json"
    info = json.loads(audit.read_bytes())
    verify(old, "eval")
    assert all(sha(old / k) == v for k, v in info["private"].items())
    assert all(
        sha(PREV / "report" / (k + ".csv")) == v for k, v in info["tables"].items()
    )
    paths = [
        audit,
        PREV / "report/starts.csv",
        PREV / "report/wait.csv",
        old / "events.parquet",
        old / "waits.parquet",
        old / "eval.parquet",
        HERE.parent / "R88/report/pairs.csv",
    ]
    ids = {p.name: sha(p) for p in paths}
    ids["R94_events"] = sha(r94 / "events.parquet")
    assert all(v in doc.read_text("utf8") for v in ids.values())
    panels, sw, fixed, prior = data95.inputs(ev, r91, r94, src, sector)
    assert prior["upstream"] == info["inputs"]["upstream"]
    return (
        panels,
        sw,
        fixed,
        {"protocol": sha(doc), "ids": ids, "upstream": prior["upstream"]},
    )


def snapshot(c, b, j, k, sigma):
    """Only the old peak and closes through the current decision are visible."""
    y = c[b : j + 1]
    top = max(k, max(y))
    flags = y > k
    stamps = np.flatnonzero(y > np.maximum.accumulate(np.r_[k, y[:-1]]))
    return {
        "lift_peak": np.log(top / k) / sigma,
        "gap_best": np.log(y[-1] / top) / sigma,
        "share_above": flags.mean(),
        "age_record": j - b - stamps[-1] if len(stamps) else j - b + 1,
        "crossings": int(np.count_nonzero(np.diff(flags))),
    }


def path(c, o, j, last, u, k, m, sigma, scale):
    """last is inclusive. A risk hit at X5 is counted; no upside at X5."""
    stop = min(last + 1, u)
    start = o[j + 1]
    raw = c[j + 1 : stop]
    all_r = np.log(c[j + 1 : min(u, last) + 1] / start)
    loss = np.flatnonzero(all_r <= -1.5 * sigma)
    risk = j + 1 + int(loss[0]) if len(loss) else last + 1
    full = data95.room(c, o, j, stop)
    safe = data95.room(c, o, j, min(risk, stop))
    peak = max(raw) if len(raw) else 0.0
    breaks = np.flatnonzero(raw > m)
    z = {
        "space": safe,
        "full": full,
        "First": float(safe >= 3 * scale) if scale > 0 else np.nan,
        "risk": float(risk <= last),
        "cut": float(u <= last and risk > last),
        "Touch": float(peak >= k),
        "Over": float(peak > k),
        "High": float(peak > m),
        "New5": float(peak > 0 and np.log(peak / max(start, m)) >= np.log1p(0.05)),
        "over_gain": max(0.0, peak / k - 1),
        "fresh_gain": max(0.0, peak / max(start, m) - 1),
        "post": np.nan,
        "leap": np.nan,
        "first_lag": np.nan,
    }
    if len(breaks):
        h = j + 1 + int(breaks[0])
        z.update(first_lag=h - j, leap=c[h] / m - 1)
        if h + 1 < stop:
            z["post"] = data95.room(c, o, h, stop)
    for p in (5, 10, 15):
        q = np.log1p(p / 100)
        z["Win" + str(p)] = float(safe >= q)
        z["order" + str(p)] = (
            "up"
            if safe >= q
            else "risk"
            if z["risk"]
            else "X5"
            if z["cut"]
            else "timeout"
        )
    return z


def later(g, c, o, i, t, b, j, k, sig, peers, forbidden, external):
    """Append the R95-style fifth day after ordinary-open screening at b."""
    f = data95.prefix(
        c, o, np.log(c), np.log(o), t, b, j, False, k, min(c[b - 5 : b]), sig
    )
    if not external:
        f.update({name: g[name].iat[j] for name in RICH})
    if "s20" in f:
        for name, peer in peers.items():
            rel = prev.relative(np.log(c), i, j, 5, f["s20"], peer)
            f.update(
                {
                    name + key: v
                    for key, v in zip(prev.BLOCKS["Relative"], rel, strict=True)
                }
            )
            f[name + "sync"] = peer[i[b]] / sig if i[b] - i[b - 1] == 1 else np.nan
            f[name + "solo"] = f["motion"] - f[name + "sync"]

    def status(q):
        if not external:
            return True
        group = g.l1_code.iat[q]
        return (
            pd.notna(group)
            and pd.notna(g.is_st.iat[q])
            and not g.is_st.iat[q]
            and pd.notna(g.is_suspended_at_open.iat[q])
            and i[q] in forbidden
            and group not in forbidden[i[q]]
        )

    return {
        **f,
        "i": i[j],
        "dt": CAL[i[j]],
        "clock": "D5",
        "lag": 5,
        "sector": g.l1_code.iat[j] if external else None,
        "eligible": status(b) and status(j),
    }


def identity(df):
    d = df[df.case.gt(0)]
    fixed = pairs().reset_index(drop=True)
    hashes = {}
    for clock, count, n in (("U0", 745, 33), ("D0", 170, 14), ("D3", 98, 14)):
        x = d[d.clock == clock]
        if clock != "U0":
            x = x[x.ordinary & x.ready20.notna()]
        v = x.case.sort_values()
        key = sha256(",".join(map(str, v)).encode()).hexdigest()
        assert (
            v.nunique() == len(v) == count and (fixed.held.iloc[v - 1] >= 21).sum() == n
        )
        assert key in (HERE / "protocol.md").read_text("utf8")
        hashes[clock] = key
    return hashes


def build(ev, r91, r94, old, src, sector, dest):
    panels, sw, fixed, info = inputs(ev, r91, r94, old, src, sector)
    sectors = pd.read_parquet(
        ev / "R62/v3/REVISED_PROXY.parquet", columns=["i", "sector"]
    )
    forbidden = sectors.dropna().groupby("i").sector.agg(set).to_dict()
    hist = pd.read_parquet(old / "events.parquet")
    info["samples"] = identity(hist)
    info["R95_rows"] = len(hist)
    old5 = pd.read_parquet(
        r94 / "events.parquet",
        filters=[("k", "=", 5)],
        columns=IDS + ["Long", "readyLong"],
    )
    known = old5.set_index(IDS)
    rows = []
    basecols = [
        *IDS,
        "watch_i",
        "cohort",
        "case",
        "kind",
        "anchor",
        "ordinary",
        "serial",
    ]
    factors = [
        "i",
        "dt",
        "clock",
        "lag",
        "sector",
        "eligible",
        *RICH,
        *data95.CTRL,
        *[v for v in data95.EXTRA if v in hist],
        *[v for v in hist if v.startswith(("sw_", "fx_"))],
    ]
    for num, (code, h) in enumerate(hist[hist.clock.isin(CLOCKS)].groupby("code")):
        g = panels[code]
        g = g[g.i.between(0, END - 1)].reset_index(drop=True)
        c, o, i = (g[v].to_numpy() for v in ("close", "open", "i"))
        assert np.array_equal(CAL[i], g.dt)
        external = code not in fixed
        peers = {"sw_": sw[code].to_numpy()}
        if not external:
            peers["fx_"] = fixed[code].to_numpy()
        lines = g.close.shift().rolling(5).min().to_numpy()
        stops = np.flatnonzero(c < lines)
        vol = np.log(g.close).diff().rolling(20).std(ddof=0).to_numpy()
        dev, split = i.searchsorted([START, SPLIT])
        for r in h.itertuples(index=False):
            t = r.serial
            b = i.searchsorted(r.anchor)
            j = b + r.lag
            assert i[t] == r.watch_i and i[j] == r.i
            end = dev if r.i < START else split if r.i < SPLIT else len(i)
            w = stops.searchsorted(t + 1)
            first = stops[w] if w < len(stops) else len(i)
            is_u = r.kind == "U"
            assert (is_u and first == b) or (not is_u and b == t + 5 and j < first)
            k = max(c[t:b]) if is_u else max(c[t : b + 1])
            sig = np.diff(np.log(c[b - 20 : b + 1])).std() if b >= 20 else np.nan
            shared = {name: getattr(r, name) for name in basecols}
            shared.update(
                anchor_sigma=sig, readyLong=np.nan, Long=np.nan, ready20=np.nan
            )
            if not is_u and t + 20 < end:
                shared.update(readyLong=i[t + 20], Long=float(first > t + 20))
                assert known.at[(code, r.watch), "Long"] == shared["Long"]
            if b + 20 < end:
                shared["ready20"] = i[b + 20]
                assert shared["ready20"] == r.ready20
            choices = [{name: getattr(r, name) for name in factors}]
            if r.clock == "D3" and b + 5 < first and b + 5 < end:
                choices.append(
                    later(g, c, o, i, t, b, b + 5, k, sig, peers, forbidden, external)
                )
            for feat in choices:
                j = b + feat["lag"]
                scale = feat.get("s20", np.nan)
                z = {**shared, **feat, "above": int(c[j] > k), "at_old": int(c[j] >= k)}
                if scale > 0:
                    assert abs(vol[j] - scale) < 1e-9
                    z.update(snapshot(c, b, j, k, scale))
                if b + 20 < end and sig > 0:
                    u = end if is_u else first
                    peak = max(k, max(c[b : j + 1]))
                    outcome = path(c, o, j, b + 20, u, k, peak, sig, scale)
                    if feat["clock"] != "D5":
                        assert abs(outcome["full"] - r.space) < 1e-11
                    equal = path(c, o, j, j + 15, u, k, peak, sig, scale)
                    for a in ("full", "space", "risk", "cut", "Win5", "Win10", "Win15"):
                        outcome["equal_" + a] = equal[a]
                    if feat["lag"] == 3:
                        outcome["during"] = data95.room(c, o, j, min(b + 6, u))
                        outcome["drift"] = (
                            o[b + 6] / o[j + 1] - 1 if u > b + 5 else np.nan
                        )
                        outcome["alive5"] = int(u > b + 5)
                    z.update(outcome)
                rows.append(z)
        if num % 60 == 0:
            print("paths", num, len(rows), flush=True)
    d = pd.DataFrame(rows)
    assert (
        not d.duplicated(IDS + ["clock"]).any()
        and not d.duplicated(["code", "i", "clock"]).any()
    )
    f = d[d.case.gt(0) & d.clock.eq("D3") & d.ordinary & d.ready20.notna()]
    assert len(f) == 98 and f.Long.sum() == 14
    v = d[d.case.gt(0) & d.Long.notna()]
    assert np.array_equal(v.Long, pairs().held.to_numpy()[v.case - 1] >= 21)
    assert ((d.Win15 <= d.Win10) & (d.Win10 <= d.Win5) | d.space.isna()).all()
    dest.mkdir(parents=True, exist_ok=False)
    d.to_parquet(dest / "events.parquet", index=False)
    save(
        dest / "inputs.json",
        dict(**info, events=sha(dest / "events.parquet"), rows=len(d)),
    )
    print("verified", len(d), len(f), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path, sys.argv[1:]))

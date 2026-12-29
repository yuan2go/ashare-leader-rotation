"""R93. Align immutable R92 decisions and replay the future at three cutoffs."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "R92"
sys.path.insert(0, str(OLD))
import data92 as prev
from data92 import CAL, END, MY, SPLIT, pairs, save, sha, verify

WINDOWS = (3, 10, 20)
TARGETS = (5, 10, 15)
ARMS = ("B", "Z", "Peak", "Raise", "Peer")
TASKS = (
    ["First", "Long"]
    + [f"Break{h}" for h in WINDOWS]
    + [f"P{x}by{h}" for h in WINDOWS for x in TARGETS]
)


def labels(c, o, i, d):
    """Effective-day clock, before the first strict X5 only."""
    assert (d >= 5).all()
    low = pd.Series(c).shift().rolling(5).min().to_numpy()
    x5 = c < low
    j = np.arange(1, 21)
    grid = d[:, None] + j
    safe = grid.clip(max=len(c) - 1)
    future = (grid < len(c)) & ((i[d, None] >= SPLIT) | (i[safe] < SPLIT))
    life = np.where(future & x5[safe], j, 21).min(1)
    ret = np.log(c[safe] / o[safe[:, 0], None])
    path = np.maximum.accumulate(
        np.where(j < life[:, None], ret, 0).clip(min=0), axis=1
    )
    result = {}
    last = 0
    for h in WINDOWS:
        ok = future[:, h - 1]
        u = np.where(ok, path[:, h - 1], np.nan)
        result[f"ready{h}"] = np.where(ok, i[safe[:, h - 1]], np.nan)
        result[f"before{h}"] = u
        result[f"Break{h}"] = np.where(ok, (life > last) & (life <= h), np.nan)
        for x in TARGETS:
            result[f"P{x}by{h}"] = np.where(ok, u >= np.log1p(x / 100), np.nan)
        last = h
    return result


def build(ev, r91, old, ext, sector, dest):
    doc = HERE / "protocol.md"
    assert (
        sha(doc) == "02fe8a6df5e5d80f62502520cdac07d4f99ad0c2f2ec3ace2566d4231aa00625"
    )
    audit = OLD / "report/audit.json"
    locked = json.loads(audit.read_bytes())
    verify(old, "eval")
    assert all(sha(old / k) == v for k, v in locked["private"].items())
    ids = {
        name: sha(p)
        for name, p in {
            "audit": audit,
            "events": old / "events.parquet",
            "91": r91 / "eval.parquet",
            "92": old / "eval.parquet",
            "pairs": HERE.parent / "R88/report/pairs.csv",
            "long33": OLD / "report/long33.csv",
        }.items()
    }
    assert all(v in doc.read_text(encoding="utf8") for v in ids.values())
    assert all(
        sha(OLD / "report" / (k + ".csv")) == v for k, v in locked["tables"].items()
    )
    panels, ref, fixed, info = prev.inputs(ev, r91, ext, sector)
    assert dict(info, events=ids["events"]) == locked["inputs"]
    e = pd.read_parquet(old / "events.parquet")
    chunks = []
    for code, g in e.groupby("code"):
        raw = panels[code]
        a = raw[raw.i.between(0, END - 1)]
        c, o, i = (a[col].to_numpy() for col in ["close", "open", "i"])
        d = (g.serial + g.k).to_numpy(dtype=int)
        assert np.array_equal(i[d], g.i) and np.array_equal(CAL[i[d]], g.dt)
        f = labels(c, o, i, d)
        for col in ("before10", "before20", "ready10", "ready20"):
            np.testing.assert_allclose(f.pop(col), g[col], atol=1e-12, equal_nan=True)
        for prefix, frame in [("sw_", ref), ("fixed_", fixed)]:
            if code not in frame:
                continue
            peer = frame[code].to_numpy()
            monthly = peer[i[d, None] + np.arange(-4, 1)]
            relative = (np.log(c[d] / c[d - 5]) - monthly.sum(1)) / (
                g.s20.to_numpy() * np.sqrt(5)
            )
            use = g[prefix + "excess5"].notna()
            np.testing.assert_allclose(
                relative[use], g.loc[use, prefix + "excess5"], atol=1e-10
            )
        chunks.append(pd.DataFrame(f, index=g.index))
    data = e.join(pd.concat(chunks), validate="1:1")
    a = data[data.eligible & data.i.ge(SPLIT)]
    assert len(a) == 21754 and len(a.drop_duplicates(["code", "watch"])) == 8816
    assert len(pairs()) == 745 and len(a[a.code == MY]) == 99
    assert ((data.Break3 + data.Break10 + data.Break20).dropna() <= 1).all()
    dest.mkdir(parents=True, exist_ok=False)
    data.to_parquet(dest / "events.parquet", index=False)
    save(
        dest / "inputs.json",
        {
            "protocol": sha(doc),
            "prior": ids,
            "upstream": info,
            "events": sha(dest / "events.parquet"),
        },
    )
    print("checked", len(data), len(a), sha(dest / "events.parquet"), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path, sys.argv[1:]))

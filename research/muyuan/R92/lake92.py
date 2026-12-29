"""Leave all 281 subjects out of the daily cross-industry reference universe."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("research/muyuan")
sys.path.insert(0, str(ROOT / "R57"))
from inputs57 import CAL, POOL, daily_inputs, digest, save


def reference(keep, sector, returns, sd, subjects):
    n = int(max(sector.max() + 1, 1))
    valid = keep & (sector >= 0)
    use = valid & np.isfinite(returns) & np.isfinite(sd) & (sd > 0)
    size = np.bincount(sector[valid], minlength=n)
    count = np.bincount(sector[use], minlength=n)
    total = np.bincount(sector[use], weights=returns[use], minlength=n)
    mean = np.full(n, np.nan)
    ok = (count >= 20) & (count >= 0.8 * size)
    mean[ok] = total[ok] / count[ok]
    assert not keep[subjects].any()
    # The R57 factorization is local to one month. Resolve it before leaving the date.
    return np.where(sector[subjects] >= 0, mean[sector[subjects]], np.nan)


def build(lake, ext, out):
    prev = json.loads((ROOT / "R91/report/audit.json").read_bytes())["inputs"]["source"]
    for name, identity in prev["manifests"].items():
        folder = "step1b_catalogs" if name[0].isdigit() else "sidecars"
        assert digest(lake / folder / name / "snapshot_manifest.json") == identity
    assert digest(ext / "sample.parquet") == prev["digests"]["sample.parquet"]
    held = sorted([*POOL, *pd.read_parquet(ext / "sample.parquet").code])
    assert len(set(held)) == len(held) == 281
    audit = {"files": 0, "sw_clock": [], "vintages": [], "manifests": prev["manifests"]}
    end = CAL.get_loc(pd.Timestamp("2026-06-30")) + 1
    series = np.full((end, len(held)), np.nan)
    ids = None
    for i, codes, _, valid, sector, _, past, today in daily_inputs(lake, audit):
        if i >= end or len(past) < 20:
            continue
        if ids is not codes:
            ids = codes
            pos = codes.get_indexer(held)
            keep = ~codes.isin(held)
            found = pos >= 0
        series[i, found] = reference(
            valid & keep, sector, today, past[-20:].std(axis=0, ddof=1), pos[found]
        )
    assert audit["files"] == 408 and audit["sw_clock"] == ["sw2021_backfilled_interval"]
    out.mkdir(parents=True, exist_ok=False)
    df = pd.DataFrame(series, columns=held)
    df.to_parquet(out / "industry.parquet", index=False)
    save(
        out / "lake.json",
        dict(
            **audit,
            subjects=len(held),
            end=int(end),
            industry=digest(out / "industry.parquet"),
        ),
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path, sys.argv[1:]))

"""Reconstruct two disjoint evaluation cohorts from checksum-verified Alpha Lake partitions."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R59"))
import lake59 as lakeops

EXT = ("EXT59", "EXT90")


def stratify(pool):
    rng = np.random.default_rng(9001)
    pieces = []
    for _, a in pool.groupby("l1_code", sort=True):
        a = a.sort_values(["circ_mv", "ts_code"]).copy()
        assert len(a) >= 5
        a["bucket"] = 5 * np.arange(len(a)) // len(a)
        for _, b in a.groupby("bucket", sort=True):
            pieces.append(b.iloc[[rng.integers(len(b))]])
    return pd.concat(pieces, ignore_index=True)


def select(ev, lake):
    # Capture the exact eligible frame passed to R59's sampler without changing it.
    cohorts = []
    draw = lakeops.draw

    def capture(pool):
        a = draw(pool)
        b = stratify(pool[~pool.code.isin(a.code)])
        cohorts.extend([a.assign(cohort=EXT[0]), b.assign(cohort=EXT[1])])
        return a

    with patch.object(lakeops, "draw", capture):
        prior, info = lakeops.select(lake)
    old = ev / "R59/v2/selection.parquet"
    assert lakeops.digest(old) in (HERE / "protocol.md").read_text("utf8")
    pd.testing.assert_frame_equal(
        pd.read_parquet(old), prior, check_dtype=False, check_exact=True
    )
    sample = pd.concat(cohorts, ignore_index=True)
    assert info["universe"] == 3074 and len(sample) == sample.code.nunique() == 260
    assert not set(lakeops.POOL) & set(sample.code)
    assert (sample.groupby(["cohort", "l1_code"]).bucket.nunique() == 5).all()
    return sample, info


def pull(lake, sample):
    sources = json.loads((HERE.parent / "R59/report/manifest.json").read_bytes())[
        "sources"
    ]
    meta = {}
    for split in ("is", "oos"):
        path = lakeops.files(lake, split)[0]
        for folder in [path, lake / "sidecars" / ("sw2021_industry_" + split)]:
            meta[folder.name] = lakeops.digest(folder / "snapshot_manifest.json")
            assert meta[folder.name] == sources[folder.name]
    keys = ["trade_date", "ts_code"]
    bars = []
    seen = 0
    for yr in range(2019, 2027):
        _, read, sw = lakeops.files(lake, "is" if yr < 2023 else "oos")
        sectors = sw(f"year={yr}/part-000.parquet", "trade_date ts_code l1_code")
        sectors = sectors.loc[sectors.ts_code.isin(sample.ts_code)].set_index(
            keys, verify_integrity=True
        )
        seen += 1
        for mo in range(1, 7 if yr == 2026 else 13):
            parts = []
            for folder, cols in [
                ("raw_daily_bars", "open close adj_factor is_suspended"),
                ("daily_stk_limit", "up_limit down_limit"),
                ("pit_st_status", "is_st is_suspended_at_open"),
            ]:
                name = f"{folder}/year={yr}/month={mo:02d}/part-000.parquet"
                df = read(name, "trade_date ts_code " + cols)
                parts.append(
                    df[df.ts_code.isin(sample.ts_code)].set_index(
                        keys, verify_integrity=True
                    )
                )
                seen += 1
            bars.append(parts[0].join([*parts[1:], sectors], how="left"))
        print(yr, seen, flush=True)
    x = pd.concat(bars, verify_integrity=True).reset_index()
    x["i"] = lakeops.CAL.get_indexer(x.trade_date)
    assert x.i.between(0, 2789).all() and seen == 278
    x = x.merge(sample[["ts_code", "code", "cohort"]], on="ts_code", validate="m:1")
    x["dt"] = x.trade_date.dt.strftime("%Y-%m-%d")
    good = x.is_suspended.eq(False)
    assert (x.loc[good, ["open", "close", "adj_factor"]] > 0).all().all()
    return x.sort_values(["code", "i"]).reset_index(drop=True), meta


def main(ev, lake, out):
    if not __debug__:
        raise RuntimeError("requires assertions")
    sample, info = select(ev, lake)
    x, meta = pull(lake, sample)
    out.mkdir(parents=True, exist_ok=False)
    sample.to_parquet(out / "sample.parquet", index=False)
    x.to_parquet(out / "bars.parquet", index=False)
    lakeops.save(
        out / "source.json",
        {
            "manifests": meta,
            "sampling": info,
            "partitions": 278,
            "rows": len(x),
            "digests": {
                k: lakeops.digest(out / k) for k in ["sample.parquet", "bars.parquet"]
            },
        },
    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

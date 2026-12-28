"""Compare ALR input keys with Alpha Lake's sealed monthly bars and flow sidecars."""

import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def extract(lake, dest):
    bars, flows, specs = {}, {}, {}
    for part, suffix in (("is", "0c4932fcbede084b"), ("oos", "8ba027d4663de16e")):
        cat = next((lake / "step1b_catalogs").glob("*-" + suffix))
        for source, group in [
            (cat, bars),
            (lake / "sidecars" / ("moneyflow_" + part), flows),
        ]:
            meta = source / "snapshot_manifest.json"
            specs[source.name] = {"manifest": sha(meta), "partitions": 0}
            for item in json.loads(meta.read_bytes())["files"]:
                if not item["path"].startswith(
                    "raw_daily_bars/" if group is bars else "year="
                ):
                    continue
                path = source / item["path"]
                assert sha(path) == item["sha256"], path.name
                assert pq.ParquetFile(path).metadata.num_rows == item["rows"]
                specs[source.name]["partitions"] += 1
                t = pq.read_table(
                    path, filters=[("ts_code", "=", "002714.SZ")], use_threads=False
                )
                for row in t.to_pylist():
                    date = str(row["trade_date"])[:10]
                    assert date not in group
                    group[date] = row
    assert len(bars) > 2400 and len(flows) > 2400
    dest.write_text(
        json.dumps(
            {"bars": bars, "flows": flows, "specs": specs}, sort_keys=True, default=str
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    import sys

    extract(*map(Path, sys.argv[1:]))

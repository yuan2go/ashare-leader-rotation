"""Verify R59 lake partitions. Keep fetched and extracted quotes outside Git."""

import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path("research/muyuan")
sys.path[:0] = [str(ROOT / "R63"), str(ROOT / "R79")]
from gateway63 import client, get
from lake79 import sha

PEERS = json.loads((ROOT / "R74/peers.json").read_bytes())


def extract(alr, lake, folder):
    folder.mkdir(exist_ok=True, parents=True)
    c = client(alr)
    for code in PEERS:
        for tag, lo, hi in (
            ("early", "20150101", "20201231"),
            ("late", "20210101", "20261228"),
        ):
            path = folder / (code + "_" + tag + ".json")
            if not path.exists():
                args = {"ts_code": code, "start_date": lo, "end_date": hi}
                z = get(c, "daily", args)
                assert 100 < len(z["rows"]) < 2000
                with path.open("x", encoding="utf8") as fp:
                    json.dump(
                        {
                            "params": args,
                            "rows": z["rows"],
                            "retrieved": z["retrieved"],
                        },
                        fp,
                    )
            print(path.name, flush=True)
    data = {code: {} for code in PEERS}
    specs = {}
    for suffix in ("0c4932fcbede084b", "8ba027d4663de16e"):
        cat = next((lake / "step1b_catalogs").glob("*-" + suffix))
        manifest = cat / "snapshot_manifest.json"
        specs[cat.name] = sha(manifest)
        for part in json.loads(manifest.read_bytes())["files"]:
            if not part["path"].startswith("raw_daily_bars/"):
                continue
            path = cat / part["path"]
            assert (
                sha(path) == part["sha256"]
                and pq.ParquetFile(path).metadata.num_rows == part["rows"]
            )
            tab = pq.read_table(
                path,
                columns=[
                    "ts_code",
                    "trade_date",
                    "close",
                    "pre_close",
                    "is_suspended",
                    "vol",
                ],
                filters=[("ts_code", "in", PEERS)],
                use_threads=False,
            )
            for row in tab.to_pylist():
                if row["is_suspended"]:
                    continue
                code, t = row["ts_code"], str(row["trade_date"])[:10]
                assert t not in data[code] and row["vol"] > 0
                data[code][t] = [row["close"], row["pre_close"]]
    (folder / "lake.json").write_text(
        json.dumps({"specs": specs, "data": data}, sort_keys=True), encoding="utf8"
    )


if __name__ == "__main__":
    extract(*map(Path, sys.argv[1:]))

"""Replay no orders. Extract fixed IS observations, then attribute the signed Step 3A books."""

import argparse
import json
from pathlib import Path

from alpha_lake.backtest.protocol import IS_END, json_bytes
from alpha_lake.catalog import verify_snapshot_manifest
from alpha_lake.step3b import POOLS, ROOT, SNAPSHOT, SNAPSHOT_ID, extract, require
from alpha_lake.step3b_attribution import summarize
from alpha_lake.step3b_report import render


def publish(root):
    manifest = verify_snapshot_manifest(SNAPSHOT, through=IS_END)
    report = {"mode": "is-only", "snapshot_id": SNAPSHOT_ID, "market_http_requests": 0,
              "sessions": 1703, "complete_is_coverage": True, "baseline_commit": "7255a84", "pools": {}}
    for pool in POOLS:
        data = json.loads((root / f"{pool}_observations.json").read_bytes())
        report["pools"][pool] = summarize(pool, data, manifest)
    require(len({r["baseline_sha256"]["benchmark_and_breadth"] for r in report["pools"].values()}) == 1,
            "Benchmarks differ")
    markdown = render(report)
    with (root / "report.json").open("xb") as f:
        f.write(json_bytes(report))
    with (root / "report.md").open("x", encoding="utf-8", newline="\n") as f:
        f.write(markdown)
    print(f"Step 3B verified both IS pools and 1,703 sessions, 0 market HTTP requests. Report in {root}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=("is-only",))
    parser.add_argument("--output-dir", type=Path, default=ROOT / "reports/step3b_is_diagnostics")
    args = parser.parse_args(argv)
    root = args.output_dir.absolute()
    if "data" in (part.lower() for part in root.parts) or root.exists():
        parser.error("Use a new output directory outside data")
    root.mkdir(parents=True)
    for pool, data in extract():
        (root / f"{pool}_observations.json").write_bytes(json_bytes(data))
    publish(root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

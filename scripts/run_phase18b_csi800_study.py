
"""Run the Phase 18B factor court and L3 study from signed local inputs only."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.run_phase5a_multi_shadow import forbid_http

DATA = ROOT / "data/pit_phase18b"
OUT = ROOT / "reports/phase18b_csi800_and_muyuan_t"


def run(args, guard):
    from research.pit import pit_csi800_dataset as ds
    from research.pit import pit_dataset as pit

    dest = args.data / "compiled"
    evidence = dict(market_http_requests=0, production_replay=False)
    release_path = args.output / "phase18b_manifest.json"
    release = None
    if release_path.is_file():
        release = json.loads(release_path.read_bytes())
        for name, digest in release["before"].items():
            relative = Path(name)
            pit.require(not relative.is_absolute() and ".." not in relative.parts and
                        pit.digest((ROOT / relative).read_bytes()) == digest,
                        f"Phase18B 保护资产摘要不符 {name}")
    try:
        manifest = ds.verify(dest)
    except (OSError, ValueError, KeyError):
        collection = ds.status(args.data)
        progress = collection.get("progress", {})
        record = dict(evidence, status="blocked", verdict=None,
                      reason="CSI500/800 编译输入缺失或摘要未验收", collection_status=collection.get("status"),
                      progress=progress, stock_issues=None, etf_issues=None, etf_coverage={},
                      observed_gates={}, evaluation_completed=False)
        pit.write_json(args.output / "phase18b_verdict.json", record)
        print("CSI500/800 编译输入未验收。因子法庭、L3 和 OOS 裁决未运行。", file=sys.stderr)
        return 2
    sha = pit.digest((dest / ds.MANIFEST).read_bytes())
    from research.v2.phase18b_csi800_study import IS, run as study
    from scripts.run_phase18b_muyuan_t_study import write_csv

    def save_lock(selected, rows):
        lock = dict(status="locked", dates=list(IS), capital=450000, level=3, selection=selected,
                    ordering="IS Calmar, IS Sharpe, preregistered enumeration",
                    cadence_calibration="QF_BASE", compiled_manifest_sha256=sha)
        pit.write_json(args.output / "phase18b_is_lock.json", lock)
        write_csv(args.output / "csi800_is_selection.csv", rows)

    results = study(ROOT, dest, manifest, save_lock)
    products = {
        "court": "csi800_factor_court.csv", "correlation": "csi800_factor_rank_corr.csv",
        "summary": "csi800_l3_summary.csv", "distribution": "csi800_paired_summary.csv",
        "draws": "csi800_paired_draws.csv",
    }
    for field, filename in products.items():
        write_csv(args.output / filename, results[field])
    coverage = json.loads((dest / ds.AUDIT).read_bytes())
    reference = results["reference_coverage"]
    record = dict(evidence, status="evaluated", evaluation_completed=True, verdict=results["verdict"],
                  selection=results["selection"], judgment=results["judgment"], coverage=coverage,
                  stock_issues=coverage["stock_issues"], etf_issues=reference["etf_issues"],
                  etf_coverage=reference["etf_coverage"], compiled_manifest_sha256=sha,
                  paired_blocks=results["distribution"], stock_units=results["stock_units"],
                  alpha_p_upper_max=.05, blend_p_upper_max=.15,
                  report_sha256={name: pit.digest((args.output / name).read_bytes()) for name in products.values()})
    assert guard["attempts"] == 0
    decision = args.output / "phase18b_verdict.json"
    pit.write_json(decision, record)
    if release is not None:
        report_sha = dict(record["report_sha256"])
        for name in (decision.name, "phase18b_is_lock.json", "csi800_is_selection.csv"):
            report_sha[name] = pit.digest((args.output / name).read_bytes())
        release["report_sha256"].update(report_sha)
        release["csi800_evaluation"] = dict(status="evaluated", verdict=record["verdict"],
                                           compiled_manifest_sha256=sha, coverage=coverage,
                                           report_sha256=report_sha, market_http_requests=guard["attempts"])
        pit.write_json(release_path, release)
    print(f"CSI500/800 汇总 {len(results['summary'])} 条，{results['verdict']}，market_http_requests=0")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args(argv)
    with forbid_http() as guard:
        try:
            return run(args, guard)
        finally:
            assert guard["attempts"] == 0


if __name__ == "__main__":
    raise SystemExit(main())

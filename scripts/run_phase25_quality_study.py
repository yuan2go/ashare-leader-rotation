"""Offline Phase 25 PIT quality and repurchase research from local Parquet."""

import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
import pyarrow.parquet as pq

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.services.phase19_offline import forbid_http
from core.integrity import require_runtime_guard, verify_frozen_locks
from research.lake.catalog import connect
from research.lake.cn_pit_financials import SCHEMAS, register_pit_financials, saved_path
from research.lake.offline import digest, dump, load
from research.lake.phase21_storage import register_phase20
from research.lake.schemas import lake_root
from research.v2.phase25_quality_and_buyback import (
    FACTORS, SPANS, adjudicate, factor_court, lock_model, open_market, read_frames, run_models, trap_audit,
)
from research.v2.signed_baselines import rebuild_signed_baselines

ROOT = Path(__file__).resolve().parents[1]
REPORT = Path("reports/phase25_pit_quality")
ARTIFACTS = ("phase25_is_lock.json", "phase25_verdict.json", "phase25_report.md",
             "phase25_factor_court.csv", "phase25_rank_correlation.csv", "phase25_value_trap_audit.csv")


def write_text(path, contents):
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("x", encoding="utf-8", newline="") as stream:
        stream.write(contents)
    temp.replace(path)


def write_table(path, rows):
    from io import StringIO

    with StringIO(newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        write_text(path, stream.getvalue())


def native(value):
    if isinstance(value, dict):
        return {key: native(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [native(item) for item in value]
    return value.item() if isinstance(value, np.generic) else value


def coverage(frames):
    return {"sessions": len(frames), "observations": {
        factor: sum(int(np.isfinite(frame[field]).sum()) for frame in frames.values() if field in frame)
        for factor, field in FACTORS.items()
    }}


def display(value):
    return "—" if value is None else f"{value:.4f}"


def markdown(lock, result, audit):
    lines = ["# Phase 25 PIT 财报现金流质量与回购研究", "",
             f"裁决 **{result['verdict']}**。IS 锁定 **{lock['winner']}**。选拔口径为 45 万元 IS Calmar，净收益为并列裁定。",
             "财报和回购自实际公告后的首个交易日开盘可见。财报使用合并首发版，回购进度按计划累计金额的新增部分计入。",
             "缺少明确计划编号时使用披露到期日分组。无到期日披露仅计入超过已识别计划累计金额的部分。",
             "净股东回报使用上一交易日总市值与股息率。Q4 独立袖子年度复位，归因表为底层袖子各自交易盈亏。",
             "以下 OOS 结果沿用已锁定参数。通过需要两档净收益为正，且相对两个签发基准 Calmar 均改善、单侧 p ≤ 0.05。",
             "", "## 样本外结果", "",
             "| 组合 | 资金（元） | 收益 % | 最大回撤 % | 对 E4M p | 对三柱 p |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for case, variants in result["cases"].items():
        for capital, row in variants.items():
            oos, comparisons = row["windows"]["OOS"], row["comparisons"]
            lines.append(f"| {case} | {capital} | {display(oos['net_return_pct'])} | {display(oos['max_dd_pct'])} | "
                         f"{display(comparisons['E4M']['p_upper'])} | "
                         f"{display(comparisons['THREE_PILLAR_60_40']['p_upper'])} |")
    lines += ["", "## 价值陷阱归因", "", "| 标的 | 组合 | 资金（元） | 相对 E4M 盈亏差（元） |",
              "| --- | --- | ---: | ---: |"]
    lines.extend(f"| {r['name']} | {r['case']} | {r['capital']} | {r['pnl_change_rmb']:.2f} |" for r in audit)
    lines += ["", "因子法庭和秩相关矩阵见同目录 CSV。置换使用 200 次、20 交易日配对区块。", ""]
    return "\n".join(lines)


def run(repo, lake):
    with forbid_http() as network:
        before = verify_frozen_locks(repo)
        out = (repo / REPORT).resolve()
        if not out.is_relative_to(repo.resolve()) or out != repo.resolve() / REPORT:
            raise ValueError("Phase 25 report directory must be inside its own research folder")
        if any((out / name).is_symlink() or (out / (name + ".tmp")).exists() for name in ARTIFACTS):
            raise ValueError("Phase 25 report artifacts must be regular files")
        lock_path, verdict_path = (out / name for name in ARTIFACTS[:2])
        if verdict_path.exists():
            raise ValueError("Phase 25 verdict already recorded for this worktree")
        raw = {name: saved_path(lake, name) for name in SCHEMAS}
        if (not all(path.is_file() for path in raw.values())
                or not all(pq.ParquetFile(path).metadata.num_rows for name, path in raw.items() if name != "repurchase")):
            raise ValueError("Phase 25 requires local PIT financial, valuation and repurchase inputs")
        market, industries = open_market(repo)
        out.mkdir(parents=True, exist_ok=True)
        with connect() as conn:
            register_phase20(conn, lake)
            register_pit_financials(conn, lake)
            prefix = read_frames(conn, market, *SPANS["IS"])
            in_sample, _, _, _ = run_models(market, industries, prefix, SPANS["IS"])
            lock = native(lock_model(market, in_sample)) | {"pool": "PIT300_ex688", "is_coverage": coverage(prefix)}
            del in_sample
            if lock_path.is_file():
                if load(lock_path) != lock:
                    raise ValueError("Phase 25 IS lock differs from the existing lock")
            else:
                dump(lock_path, lock)
            suffix = read_frames(conn, market, *SPANS["OOS"])
        oos_coverage = coverage(suffix)
        if not oos_coverage["observations"]["FCF_YIELD"]:
            raise ValueError("Phase 25 requires OOS cash-flow and valuation observations")
        frames = prefix | suffix
        books, proposals, base, veto = run_models(market, industries, frames, SPANS["W1"])
        days, benchmarks = rebuild_signed_baselines(repo)
        if days != market.days:
            raise ValueError("Phase 25 and signed baseline sessions differ")
        result = adjudicate(market, books, benchmarks, lock)
        audit = trap_audit(market, books, benchmarks, proposals, base, veto)
        court, matrix = [], []
        for window, span in SPANS.items():
            factors, correlations = factor_court(market, frames, span, window)
            court.extend(factors)
            matrix.extend(correlations)
        if verify_frozen_locks(repo) != before or network["market_http_requests"] != 0:
            raise ValueError("Phase 25 integrity or offline check failed")
        for name, rows in zip(ARTIFACTS[3:], (court, matrix, audit), strict=True):
            write_table(out / name, rows)
        write_text(out / ARTIFACTS[2], markdown(lock, result, audit))
        dump(verdict_path, native(result | {
            "is_lock_sha256": digest(lock_path), "is_winner": lock["winner"], "oos_coverage": oos_coverage,
            "input_sha256": {name: digest(path) for name, path in raw.items()}, "windows": SPANS,
            "signed_coverage": market.coverage, "production_replay": "not_executed", "market_http_requests": 0,
        }))
        return {"status": "ok", "verdict": result["verdict"], "winner": lock["winner"], "market_http_requests": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lake-root", type=Path, default=lake_root(ROOT))
    args = parser.parse_args()
    require_runtime_guard()
    print(json.dumps(run(ROOT, args.lake_root), ensure_ascii=False))


if __name__ == "__main__":
    main()

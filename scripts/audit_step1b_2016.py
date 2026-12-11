"""Audit the accepted 2016 Step 1B checkpoint and its raw event receipts offline."""

import json
from collections import Counter
from datetime import date

from alpha_lake.catalog import register_parquet_views, verify_snapshot_manifest
from alpha_lake.config import load_settings
from alpha_lake.schemas import DATASETS, MONTHLY_PROXY
from alpha_lake.step1b import _local_path, _write_report
from alpha_lake.step1b_backfill import _calendar
from alpha_lake.step1b_events import DATASET, quarterly_requests, report_periods
from alpha_lake.step1b_source import CAPS, Archive, EvidenceError, digest, vendor_day


YEAR = 2016
MONTHS = tuple(f"{YEAR}-{month:02d}" for month in range(1, 13))
FIRST, LAST = date(YEAR, 1, 1), date(YEAR, 12, 31)
OUTPUT = "step1b_2016_full_year_acceptance"


def _read(settings, path):
    return json.loads(_local_path(settings, path).read_bytes())


def _event_audit(archive):
    _, leaves = quarterly_requests(archive, report_periods(LAST))
    quarters = {}
    for leaf in leaves:
        entry = quarters.setdefault((leaf.period, leaf.api), {
            "fiscal_period": leaf.period.isoformat(), "api": leaf.request.api,
            "raw_rows": 0, "pages": [], "documented_row_cap": CAPS.get(leaf.request.api),
            "outside_sh_sz_rows": 0, "within_page_exact_duplicates": 0,
        })
        receipt = archive.get(leaf.request)
        if receipt is None or not leaf.verified_page:
            raise EvidenceError("A 2016 event quarter is missing or incompletely paginated")
        entry["raw_rows"] += len(receipt.items)
        entry["pages"].append({
            "offset": int(dict(leaf.request.args).get("offset", 0)),
            "rows": len(receipt.items), "truncated": receipt.truncated, "response_sha256": receipt.response_sha256,
        })
        entry["within_page_exact_duplicates"] += len(receipt.items) - len({digest(item) for item in receipt.items})
        for row in receipt.rows("ts_code", "end_date", allow_truncated=True):
            if vendor_day(row["end_date"]) != leaf.period:
                raise EvidenceError("A raw event row escapes its fiscal period")
            entry["outside_sh_sz_rows"] += int(str(row["ts_code"]).endswith(".BJ"))
    if len(quarters) != 15:
        raise EvidenceError("Expected the 15 raw quarterly endpoint families through 2016Q4")
    return [value for _, value in sorted(quarters.items())]


def _keys(db, files):
    duplicated = {}
    for dataset in sorted({entry["dataset"] for entry in files}):
        keys = ", ".join(DATASETS[dataset].primary_key)
        duplicated[dataset] = db.execute(
            f"SELECT count(*) FROM (SELECT {keys} FROM {dataset} GROUP BY {keys} HAVING count(*) > 1)"
        ).fetchone()[0]
    return duplicated


def _membership(db):
    rows = db.execute("""
        SELECT strftime(trade_date, '%Y-%m'), index_code, count(DISTINCT trade_date), count(*),
               min(source_snapshot_date), max(source_snapshot_date), count(source_asof),
               count(*) FILTER (WHERE membership_tier <> 'monthly_lagged_proxy'
                   OR provenance_mode <> 'historical_reconstruction'
                   OR date_trunc('month', source_snapshot_date) >= date_trunc('month', trade_date))
        FROM pit_index_members GROUP BY 1, 2 ORDER BY 1, 2
    """).fetchall()
    report = [
        {"month": month, "index_code": index, "sessions": sessions, "rows": count,
         "source_snapshot_date": source.isoformat(), "source_last": last.isoformat(),
         "source_publication_clocks": clocks, "invalid_tier_rows": invalid}
        for month, index, sessions, count, source, last, clocks, invalid in rows
    ]
    daily = db.execute("""
        SELECT trade_date, index_code, count(*) FROM pit_index_members
        GROUP BY trade_date, index_code ORDER BY trade_date, index_code
    """).fetchall()
    return report, daily


def audit(settings):
    state = _read(settings, settings.reports_dir / f"step1b_backfill_{FIRST}_{LAST}.json")
    summary = {"status": "blocked", "year": YEAR, "audit_market_http_requests": 0,
               "backfill_market_http_attempts": state["total_market_http_attempts"],
               "backfill_failed_attempts": state["failed_attempts"],
               "months": {month: {"status": "pending"} for month in MONTHS},
               "reviewed_suspension_conflicts": [], "relabelled_suspension_notices": 0}
    for month, ref in state["months"].items():
        report = _read(settings, settings.reports_dir / ref["report"])
        manifest = verify_snapshot_manifest(_local_path(settings, settings.root / ref["snapshot"]))
        if manifest["snapshot_id"] != ref["snapshot_id"] or report["snapshot_id"] != ref["snapshot_id"]:
            raise EvidenceError("A monthly manifest does not match the acceptance record")
        for day in report["session_issues"]:
            summary["reviewed_suspension_conflicts"].extend(day.get("reviewed_suspension_conflicts", []))
            summary["relabelled_suspension_notices"] += len(day.get("relabelled_suspension_notices", []))
        summary["months"][month] = {
            key: report[key] for key in ("status", "verified_dual_index_sessions", "market_coverage",
                                         "blocking_issues", "row_counts", "unverified_code_change_candidates")
        }
    candidate_path = settings.reports_dir / "unverified_code_change_candidates.json"
    summary["unverified_code_change_candidates"] = [
        row for row in _read(settings, candidate_path)["candidates"] if row["trade_date"].startswith(f"{YEAR}-")
    ] if candidate_path.exists() else []
    if state["status"] != "accepted" or set(state["months"]) != set(MONTHS):
        summary["stop_reason"] = state.get("stop_reason")
        blocked = [month for month, payload in summary["months"].items() if payload["status"] != "accepted"]
        summary["unaccepted_months"] = blocked
        if blocked:
            failed_path = settings.reports_dir / f"step1b_backfill_month_{blocked[0]}.json"
            if failed_path.exists():
                failed = _read(settings, failed_path)
                if failed["status"] == "blocked":
                    summary["months"][blocked[0]] = {
                        key: failed[key] for key in ("status", "verified_dual_index_sessions", "market_coverage",
                                                    "blocking_issues", "row_counts", "unverified_code_change_candidates")
                    }
        return summary

    archive = Archive(_local_path(settings, settings.raw_root / "step1b" / state["scope"]["archive"]),
                      settings.tushare_token)
    expected = [day for day in _calendar(archive) if FIRST <= day <= LAST]
    summary["quarter_receipts"] = _event_audit(archive)
    yearly = state["years"][str(YEAR)]
    root = _local_path(settings, settings.root / yearly["snapshot"])
    manifest = verify_snapshot_manifest(root)
    if manifest["snapshot_id"] != yearly["snapshot_id"]:
        raise EvidenceError("The yearly manifest does not match the checkpoint")
    with register_parquet_views(root) as db:
        calendar = [row[0] for row in db.execute("""
            SELECT trade_date FROM trading_sessions WHERE in_snapshot_window ORDER BY trade_date
        """).fetchall()]
        coverage, daily = _membership(db)
        keys = _keys(db, manifest["files"])
        raw_bars, matched = db.execute("""
            SELECT count(*), count(*) FILTER (WHERE s.limit_status = 'bounded'
                AND isfinite(s.up_limit) AND isfinite(s.down_limit) AND s.up_limit > s.down_limit AND s.down_limit > 0)
            FROM raw_daily_bars b LEFT JOIN daily_stk_limit s USING (ts_code, trade_date)
            WHERE NOT b.is_suspended AND right(b.ts_code, 3) IN ('.SH', '.SZ')
        """).fetchone()
        events = {}
        for dataset in DATASET.values():
            counts = db.execute(f"""
                SELECT fiscal_period, count(*), count(*) FILTER (WHERE ts_precision <> 'date_only_conservative'
                    OR first_tradable_session <= ann_date OR first_tradable_window <> '09:30')
                FROM {dataset} GROUP BY fiscal_period ORDER BY fiscal_period
            """).fetchall()
            if any(invalid for _, _, invalid in counts):
                raise EvidenceError("A yearly event row violates the PIT clock")
            events[dataset] = {fiscal.isoformat(): count for fiscal, count, _ in counts}
    index_sizes = {"000905.SH": 500, "000852.SH": 1000}
    by_month = Counter(day.strftime("%Y-%m") for day in expected)
    coverage_valid = (len(coverage) == 24
                      and all(row["sessions"] == by_month[row["month"]]
                              and row["source_snapshot_date"] == row["source_last"]
                              and row["invalid_tier_rows"] == row["source_publication_clocks"] == 0 for row in coverage)
                      and [(day, index, index_sizes[index]) for day in expected for index in sorted(index_sizes)] == daily)
    monthly_raw = sum(month["market_coverage"]["sh_sz_daily_rows"] for month in summary["months"].values())
    monthly_matched = sum(month["market_coverage"]["sh_sz_matched_boards"] for month in summary["months"].values())
    checks = {"calendar_244_sessions": calendar == expected and len(expected) == 244,
              "dual_index_monthly_lag_continuity": coverage_valid,
              "zero_duplicate_primary_keys": not any(keys.values()),
              "board_counts_match_months": (raw_bars, matched) == (monthly_raw, monthly_matched),
              "event_counts_match_months": all(sum(events[name].values()) == sum(
                  month["row_counts"][name] for month in summary["months"].values()
              ) for name in DATASET.values()),
              "all_months_accepted": all(month["status"] == "accepted" and not month["blocking_issues"]
                                        for month in summary["months"].values())}
    summary.update(status="accepted" if all(checks.values()) else "blocked", checks=checks,
                   snapshot=yearly["snapshot"], snapshot_id=manifest["snapshot_id"],
                   parquet_files=len(manifest["files"]), calendar_sessions=len(calendar),
                   membership_tier=MONTHLY_PROXY, membership_coverage=coverage,
                   duplicate_primary_key_groups=keys, sh_sz_active_bars=raw_bars, sh_sz_bounded_bars=matched,
                   sh_sz_board_match_rate=matched / raw_bars if raw_bars else None, event_rows_by_fiscal_period=events)
    return summary


def markdown(summary):
    lines = ["# 2016 全年 Step 1B 验收", "",
             f"状态为 `{summary['status']}`。本轮全年回填累计尝试 "
             f"{summary['backfill_market_http_attempts']:,} 次市场请求，独立验收使用 0 次市场 HTTP。", "",
             "| 月份 | 验收状态 | 双指数覆盖交易日 | 沪深双边板价 |",
             "| --- | --- | ---: | ---: |"]
    for month, info in summary["months"].items():
        coverage = info.get("market_coverage", {})
        limits = (f"{coverage['sh_sz_matched_boards']:,}/{coverage['sh_sz_daily_rows']:,}"
                  if "sh_sz_daily_rows" in coverage else "待验收")
        lines.append(f"| {month} | {info['status']} | {info.get('verified_dual_index_sessions', '待验收')} | {limits} |")
    candidates = summary["unverified_code_change_candidates"]
    lines.extend(("", f"未核验改码候选共 {len(candidates)} 个。"))
    for row in candidates:
        lines.append(f"- {row['trade_date']}，{row['code_with_boards']} / {row['code_without_boards']}。"
                     f"对应月份验收状态为 `{summary['months'][row['trade_date'][:7]]['status']}`，"
                     f"该候选阻断成分板价验收为 {row.get('blocks_member_board_acceptance', '待核对')}。")
    reviewed = summary["reviewed_suspension_conflicts"]
    if reviewed:
        lines.extend(("", "已核验的日线与停牌冲突保留双方原始回执哈希，仍逐条核验双边板价。"))
    for item in reviewed:
        decision = ("按盘中停牌保留开盘资格" if item["resolution"] == "retain_observed_daily_bar_verified_intraday_halt"
                    else "开盘状态证据有分歧，保守排除开盘资格")
        lines.append(f"- {item['trade_date']}，{item['ts_code']}，{decision}。"
                     f"[公告依据]({item['opening_notice']})")
    if summary["relabelled_suspension_notices"]:
        lines.extend(("", f"按已核验的代码生效日期归位 {summary['relabelled_suspension_notices']} 条停牌通知。"
                      "[中航地产停牌公告](https://static.cninfo.com.cn/finalpage/2016-07-07/1202455887.PDF)"))
    if "checks" in summary:
        count, matched = summary["sh_sz_active_bars"], summary["sh_sz_bounded_bars"]
        lines.extend(("", f"年度目录覆盖 {summary['calendar_sessions']} 个交易日，沪深有效日线双边板价为 "
                      f"{matched:,}/{count:,}（{summary['sh_sz_board_match_rate']:.2%}）。年度清单校验通过，"
                      f"共 {summary['parquet_files']} 个 Parquet 文件。",
                      "", f"年度 DuckDB 源目录为 `{summary['snapshot']}`。"
                      f"主清单 ID 为 `{summary['snapshot_id']}`。", "",
                      "| 报告期 | 接口 | 原始行 | 分页数 | 截断回执 |",
                      "| --- | --- | ---: | ---: | ---: |"))
        for row in summary["quarter_receipts"]:
            pages = row["pages"]
            lines.append(f"| {row['fiscal_period']} | {row['api']} | {row['raw_rows']:,} | "
                         f"{len(pages)} | {sum(page['truncated'] for page in pages)} |")
        events = summary["event_rows_by_fiscal_period"]
        lines.extend(("", "年度入库预告、快报和财报披露分别为 " + "、".join(
            f"{sum(events[name].values()):,}" for name in DATASET.values()
        ) + " 条。各月事件版本冲突阻断均见结构化验收结果。"))
    else:
        lines.extend(("", f"年度验收待完成，当前停止原因为 `{summary.get('stop_reason')}`。"))
    return "\n".join(lines) + "\n"


def main():
    settings = load_settings()
    try:
        summary = audit(settings)
        _write_report(settings, OUTPUT, summary, markdown(summary))
    except (ValueError, OSError) as error:
        print(f"2016 offline acceptance blocked ({type(error).__name__})")
        return 2
    print(f"2016 offline acceptance {summary['status']}, market_http_requests=0", flush=True)
    return 0 if summary["status"] == "accepted" else 2


if __name__ == "__main__":
    raise SystemExit(main())

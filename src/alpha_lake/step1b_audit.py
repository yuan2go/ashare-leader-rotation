"""Source-level coverage and research-report diagnostics."""

from collections import Counter
from datetime import date, datetime
from math import isfinite

from .config import SHANGHAI
from .step1b_source import Archive, EvidenceError, audit_chunks, code_of, daily_chunk, number, vendor_day


def _day_rows(archive: Archive, api: str, day: date) -> tuple[dict, str]:
    receipt = archive.get(daily_chunk(api, day))
    if receipt is None:
        return {}, "not_collected"
    if not receipt.usable:
        return {}, "possible_truncation" if receipt.truncated else receipt.status
    rows = {}
    for row in receipt.rows("ts_code", "trade_date"):
        symbol = code_of(row["ts_code"])
        if vendor_day(row["trade_date"]) != day or symbol in rows:
            raise EvidenceError(f"Duplicate or misdated {api} rows in coverage audit")
        rows[symbol] = row
    return rows, receipt.status


def _valid_bounds(row: dict) -> bool:
    upper, lower = number(row.get("up_limit")), number(row.get("down_limit"))
    return upper is not None and lower is not None and 0 < lower < upper


def _update_bucket(report_date: date, value: object) -> str:
    if not isinstance(value, str) or len(value.strip()) <= 10:
        return "missing_time"
    try:
        timestamp = datetime.fromisoformat(value)
    except ValueError:
        return "invalid_time"
    local = timestamp.astimezone(SHANGHAI) if timestamp.utcoffset() is not None else timestamp
    days = (local.date() - report_date).days
    if days < 0:
        return "before_report_date"
    if days == 0:
        return "same_day"
    if days == 1:
        return "next_calendar_day"
    return "later_than_next_calendar_day"


def diagnostics(archive: Archive, *, full_year: bool = False) -> dict:
    plan, sessions = audit_chunks(archive, full_year=full_year)
    coverage = []
    venues: dict[str, Counter] = {}
    for day in sessions:
        limits, limit_status = _day_rows(archive, "stk_limit", day)
        daily, daily_status = _day_rows(archive, "daily", day)
        bounded_codes = {symbol for symbol, row in limits.items() if _valid_bounds(row)}
        verified = limit_status in {"ok", "empty"} and daily_status in {"ok", "empty"}
        active = set(daily)
        if verified:
            for symbol in active:
                venue = symbol.rsplit(".", 1)[-1]
                counts = venues.setdefault(venue, Counter())
                counts["daily_codes"] += 1
                counts["with_boards" if symbol in bounded_codes else "without_boards"] += 1
        coverage.append({
            "date": day.isoformat(), "limit_response": limit_status, "daily_response": daily_status,
            "limit_codes": len(limits), "valid_board_codes": len(bounded_codes), "daily_codes": len(daily),
            "daily_codes_with_boards": len(active & bounded_codes) if verified else None,
            "daily_codes_without_boards": len(active - bounded_codes) if verified else None,
            "daily_board_coverage": len(active & bounded_codes) / len(active) if verified and active else None,
        })
    proportions = [row["daily_board_coverage"] for row in coverage if row["daily_board_coverage"] is not None]
    only_complete = all(value == 1 for value in proportions)
    rc_info = {
        "status": "not_collected", "rows": 0, "finite_np_rows": 0, "np_and_eps_rows": 0,
        "report_years": {}, "np_by_report_year": {}, "provider_update_buckets": {},
        "parent_profit_scope_verified": False,
        "historical_first_visible_at_verified": False,
        "pit_admitted_rows": 0,
    }
    if sessions:
        rc_receipt = archive.get(plan[-1])
        if rc_receipt is not None:
            rc_info["status"] = "possible_truncation" if rc_receipt.truncated else rc_receipt.status
            if rc_receipt.usable:
                years, np_years, updates = Counter(), Counter(), Counter()
                for row in rc_receipt.rows("ts_code", "report_date", "np", "eps", "create_time"):
                    if row["ts_code"] != "600000.SH":
                        raise EvidenceError("Research-report diagnostic escaped its single-symbol scope")
                    day = vendor_day(row["report_date"])
                    if not date(2016, 1, 1) <= day <= date(2025, 12, 31):
                        raise EvidenceError("Research-report date escaped its requested range")
                    years[str(day.year)] += 1
                    np_value = number(row["np"])
                    eps = number(row["eps"])
                    if np_value is not None and isfinite(np_value):
                        np_years[str(day.year)] += 1
                        if eps is not None:
                            rc_info["np_and_eps_rows"] += 1
                    updates[_update_bucket(day, row["create_time"])] += 1
                rc_info.update(rows=sum(years.values()), finite_np_rows=sum(np_years.values()),
                               report_years=dict(sorted(years.items())), np_by_report_year=dict(sorted(np_years.items())),
                               provider_update_buckets=dict(sorted(updates.items())))
    paired = len(proportions)
    return {
        "mode": "all_2016_sessions" if full_year else "2016_first_open_and_month_end_samples",
        "planned_requests": len(plan),
        "selected_sessions": len(sessions),
        "compared_sessions": paired,
        "fully_covered_compared_sessions": sum(value == 1 for value in proportions),
        "full_year_coverage_verified": bool(full_year and sessions and paired == len(sessions) and only_complete),
        "stock_limit_coverage": coverage,
        "coverage_by_vendor_venue": {
            venue: {key: counts[key] for key in ("daily_codes", "with_boards", "without_boards")}
            for venue, counts in sorted(venues.items())
        },
        "report_rc": rc_info,
    }


def diagnostic_markdown(report: dict) -> str:
    fetch = report["fetch"]
    rc = report["report_rc"]
    lines = [
        "# Step 1B 数据源核查", "",
        f"本次行情 HTTP 请求 {fetch['market_http_requests']} 次，上限 {fetch['max_requests']} 次。",
        "",
        "## 2016 年涨跌停覆盖", "",
        f"已对齐双板价和同日未复权日线的会话 {report['compared_sessions']}/{report['selected_sessions']}。"
        f"已对齐的会话中，日线证券全部有双板价的会话 {report['fully_covered_compared_sessions']} 个。",
        "",
        "| 核查日 | 双板价证券 | 日线证券 | 日线有双板价 | 日线缺双板价 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in report["stock_limit_coverage"]:
        cells = [row[key] if row[key] is not None else "待核" for key in (
            "date", "valid_board_codes", "daily_codes", "daily_codes_with_boards", "daily_codes_without_boards",
        )]
        lines.append("| " + " | ".join(map(str, cells)) + " |")
    if not report["stock_limit_coverage"]:
        lines.append("| 待导入交易日历 | — | — | — | — |")
    lines.extend([
        "", "分母是同日有未复权日线的证券，分子按证券代码逐日匹配有效双板价。"
        "缺板价保留为缺失，月末样本不外推全年。", "",
        "| 供应商代码后缀 | 日线证券日 | 有双板价 | 缺双板价 |",
        "| --- | ---: | ---: | ---: |",
    ])
    for venue, row in report["coverage_by_vendor_venue"].items():
        lines.append(f"| {venue} | {row['daily_codes']} | {row['with_boards']} | {row['without_boards']} |")
    if not report["coverage_by_vendor_venue"]:
        lines.append("| 待核查 | — | — | — |")
    if "BJ" in report["coverage_by_vendor_venue"]:
        lines.extend(["", "2016 年原始日线已经含有供应商标成 `.BJ` 的记录。"
                      "需独立核对当时的代码与市场归属，再将对应数据用于历史统计。"
                      "[北交所开市日期](https://www.bse.cn/company/introduce.html)"])
    lines.extend([
        "",
        "## 研报净利润预测", "",
        f"浦发银行 2016–2025 样本 {rc['rows']} 行，有限数值 `np` {rc['finite_np_rows']} 行，"
        f"同时含有限数值 `eps` {rc['np_and_eps_rows']} 行。当前 PIT 准入 {rc['pit_admitted_rows']} 行。",
        f"供应商更新时间相对报告日的分布为 `{json_bucket(rc['provider_update_buckets'])}`。", "",
        "接口文档给出的 `np` 是预测净利润（万元），`create_time` 是供应商数据更新时间。"
        "归母口径需核对研报原文或字段字典，历史首次可见时点需逐版本的原始发布与收包证据。"
        "例行更新时间无法还原单条历史版本的首次见证。"
        "[Tushare 券商盈利预测字段说明](https://tushare.pro/document/2?doc_id=292)", "",
    ])
    return "\n".join(lines)


def json_bucket(counts: dict) -> str:
    return " / ".join(f"{key}={value}" for key, value in counts.items()) or "未观察到"

"""Independently verify backfill checkpoints and publish acceptance summaries offline."""

import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from alpha_lake.catalog import combine_snapshots, open_snapshot_views, verify_snapshot_manifest
from alpha_lake.config import load_settings
from alpha_lake.step1b import _local_path, _write_report
from alpha_lake.step1b_backfill import _accepted_months, _calendar, _published
from alpha_lake.step1b_source import Archive, EvidenceError, digest, month_windows

from audit_step1b_2016 import _keys
from step1b_legacy_boards import project_legacy_limit_rows, verify_legacy_limit_placeholders


IS_RANGE = date(2016, 1, 1), date(2022, 12, 31)
OOS_RANGE = date(2023, 1, 1), date(2026, 11, 30)
DUCKDB_CONFIG = {"autoinstall_known_extensions": "false", "autoload_known_extensions": "false"}
IPO_NOTICE = {
    "688": "https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml",
    "30": "https://www.szse.cn/aboutus/trends/news/t20200821_580924.html",
    "60": "https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml",
    "00": "https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18",
}
DELIST_NOTICE = {
    "601198.SH": "https://big5.sse.com.cn/site/cht/www.sse.com.cn/disclosure/announcement/listing/stock/c/c_20261012_10834560.shtml",
    "000982.SZ": "https://disc.static.szse.cn/download/disc/disk03/finalpage/2024-08-12/c552bbd6-8940-49ef-bbd0-c2c83a3ece6d.PDF#page=1",
    "600297.SH": "https://static.cninfo.com.cn/finalpage/2024-08-22/1220939004.PDF#page=1",
    "000540.SZ": "https://static.cninfo.com.cn/finalpage/2023-07-07/1217260200.PDF#page=1",
    "601258.SH": "https://static.cninfo.com.cn/finalpage/2023-06-22/1217116389.PDF#page=1",
    "600068.SH": "https://www.sse.com.cn/disclosure/announcement/listing/stock/c/c_20210909_82957014.shtml",
    "000748.SZ": "https://www.szse.cn/aboutus/trends/news/t20170118_518883.html",
    "000979.SZ": "https://disc.static.szse.cn/download/disc/disk01/finalpage/2018-12-28/c0f86b35-1ad0-4f00-af09-3e491ccd1164.PDF",
    "600270.SH": "https://www.sse.com.cn/disclosure/announcement/general/c/c_20181225_4698811.shtml",
    "000418.SZ": "https://static.cninfo.com.cn/finalpage/2019-06-19/1206364715.PDF",
}


def _read(settings, path):
    return json.loads(_local_path(settings, path).read_bytes())


def _verify_catalog_window(db, manifest, first, through):
    invalid, = db.execute("""
        SELECT count(*) FROM instruments_all
        WHERE greatest(list_date, delist_date, code_valid_from, code_valid_through) > ?
    """, (through,)).fetchone()
    scope = [entry for entry in manifest["files"] if entry["dataset"] != "instruments_all"]
    events = {"events_forecast", "events_express", "events_disclosure"}
    earlier_allowed = {"trading_sessions", "daily_basic"} | events
    if invalid or any(row["last_date"] > through.isoformat() or
                      (row["dataset"] not in earlier_allowed and row["first_date"] < first.isoformat())
                      for row in scope):
        raise EvidenceError("An isolated catalog contains dated data outside its boundary")
    for dataset in sorted(events & {row["dataset"] for row in scope}):
        outside, = db.execute(f"""
            SELECT count(*) FROM {dataset} e
            LEFT JOIN trading_sessions t ON e.first_tradable_session = t.trade_date
            WHERE NOT coalesce(t.in_snapshot_window, false)
        """).fetchone()
        if outside:
            raise EvidenceError("An isolated catalog contains events admitted outside its trading window")


def _catalog_stats(settings, reference, expected, *, verify_express=False, through=None):
    root = _local_path(settings, settings.root / reference["snapshot"])
    with duckdb.connect(":memory:", config=DUCKDB_CONFIG) as db:
        _, manifest = open_snapshot_views(root, db)
        if manifest["snapshot_id"] != reference["snapshot_id"] or any(_keys(db, manifest["files"]).values()):
            raise EvidenceError("Catalog manifest differs from accepted checkpoint or contains duplicate keys")
        admitted = tuple(day for day, in db.execute(
            "SELECT trade_date FROM trading_sessions WHERE in_snapshot_window ORDER BY 1"
        ).fetchall())
        if not admitted or admitted != expected:
            raise EvidenceError("Catalog sessions differ from the archived exchange calendar")
        if through is not None:
            _verify_catalog_window(db, manifest, expected[0], through)
        rules, rule_sessions = db.execute("SELECT count(*), count(DISTINCT trade_date) FROM v_rule_mid_small_universe").fetchone()
        if rule_sessions != len(expected):
            raise EvidenceError("Rule universe does not cover each admitted session")
        index_sessions, = db.execute("""
            SELECT count(*) FROM (
                SELECT trade_date FROM pit_index_members GROUP BY trade_date HAVING count(DISTINCT index_code) = 2
            )
        """).fetchone()
        if index_sessions != len(expected):
            raise EvidenceError("Catalog dual-index membership has gaps")
        legacy = verify_legacy_limit_placeholders(settings, db)
        if through is not None and legacy:
            raise EvidenceError("An isolated catalog still contains a legacy board-price placeholder")
        bars, bounded, notice, ipo, rule_derived = db.execute("""
            SELECT count(*),
                   count(*) FILTER (WHERE l.limit_status = 'bounded'
                       AND isfinite(l.up_limit) AND isfinite(l.down_limit) AND l.up_limit > l.down_limit AND l.down_limit > 0),
                   count(*) FILTER (WHERE l.limit_status = 'unbounded' AND l.limit_source = 'exchange_notice'
                       AND l.up_limit IS NULL AND l.down_limit IS NULL),
                   count(*) FILTER (WHERE l.limit_status = 'unbounded' AND l.limit_source = 'exchange_ipo_rule'
                       AND l.up_limit IS NULL AND l.down_limit IS NULL AND s.is_suspended_at_open),
                   count(*) FILTER (WHERE l.limit_status = 'bounded' AND l.limit_source = 'derived_rule')
            FROM raw_daily_bars b LEFT JOIN daily_stk_limit l USING (trade_date, ts_code)
            LEFT JOIN pit_st_status s USING (trade_date, ts_code)
            WHERE NOT b.is_suspended AND right(b.ts_code, 3) IN ('.SH', '.SZ')
        """).fetchone()
        bounded -= len(legacy)
        notice += len(legacy)
        if not bars or bounded + notice + ipo != bars:
            raise EvidenceError("Catalog has unmatched eligible SH/SZ board rows")
        result = {**reference, "sessions": len(admitted), "first_session": admitted[0].isoformat(),
                  "last_session": admitted[-1].isoformat(), "bars": bars, "bounded": bounded, "notice_unbounded": notice,
                  "ipo_unbounded": ipo, "rule_derived_boards": rule_derived, "rule_universe_rows": rules, "rule_universe_sessions": rule_sessions,
                  "parquet_files": len(manifest["files"]), "duplicate_primary_keys": 0,
                  "legacy_verified_unbounded": legacy}
        if verify_express:
            result["express"] = _express_stats(db)
        return result


def _express_stats(db):
    tables = {name for name, in db.execute("SHOW TABLES").fetchall()}
    if "events_express" not in tables:
        return dict.fromkeys(("rows", "current", "prior", "direct", "derived"), 0)
    values = db.execute("""
        SELECT count(*), count(*) FILTER (WHERE isfinite(net_profit)),
               count(*) FILTER (WHERE isfinite(yoy_net_profit)),
               count(*) FILTER (WHERE isfinite(net_profit_yoy_pct)),
               count(*) FILTER (WHERE net_profit_yoy_pct IS NULL AND isfinite(net_profit)
                  AND yoy_net_profit > 0 AND isfinite(yoy_net_profit)
                  AND isfinite((net_profit - yoy_net_profit) / nullif(yoy_net_profit, 0) * 100))
        FROM events_express
    """).fetchone()
    return dict(zip(("rows", "current", "prior", "direct", "derived"), values, strict=True))


def _seal_catalog(settings, first, last, refs):
    roots = [_local_path(settings, settings.root / ref["snapshot"]) for ref in refs]
    manifests = [verify_snapshot_manifest(root) for root in roots]
    ids = [manifest["snapshot_id"] for manifest in manifests]
    if ids != [ref["snapshot_id"] for ref in refs]:
        raise EvidenceError("Isolated catalog inputs differ from the verified annual manifests")
    legacy = [ref.get("legacy_verified_unbounded", []) for ref in refs]
    recipe = {"inputs": ids, "through": last.isoformat(), "physical_copy": True}
    if any(legacy):
        recipe["legacy_limit_evidence"] = legacy
    identity = digest(recipe)
    destination = _local_path(settings, settings.lake_root / "step1b_catalogs" / f"{first}-{last}-{identity[:16]}")
    if any(legacy) and not destination.exists():
        with TemporaryDirectory(prefix=".legacy-boards-", dir=destination.parent) as temp:
            sources = [project_legacy_limit_rows(root, doc, Path(temp) / str(index), proofs) if proofs else root
                       for index, (root, doc, proofs) in enumerate(zip(roots, manifests, legacy, strict=True))]
            manifest = combine_snapshots(destination, sources, physical_copy=True, instrument_as_of=last)
    else:
        manifest = combine_snapshots(destination, roots, physical_copy=True, instrument_as_of=last)
    return {"snapshot": destination.relative_to(settings.root).as_posix(), "snapshot_id": manifest["snapshot_id"]}


def _year_summary(settings, year, scopes, stored_calendar, refreshed):
    first, last = date(year, 1, 1), date(year, 11, 30) if year == 2026 else date(year, 12, 31)
    expected = tuple(day for day in stored_calendar if first <= day <= last)
    path = settings.reports_dir / f"step1b_backfill_{first}_{last}.json"
    state = _read(settings, path) if path.is_file() else {}
    summary = {"year": year, "status": state.get("status", "pending"), "attempts": state.get("total_market_http_attempts"),
               "failed_attempts": state.get("failed_attempts"), "expected_sessions": len(expected),
               "expected_months": last.month, "accepted_months": len(state.get("months", {})),
               "stop_reason": state.get("evidence_error") or state.get("stop_reason"),
               "month_reports": [], "blocked": {month: info for month, info in scopes.items() if month.startswith(f"{year}-")}}
    counts = Counter()
    for lower, upper in month_windows(first, last):
        month = f"{lower:%Y-%m}"
        detail_path = settings.reports_dir / f"step1b_backfill_month_{month}.json"
        if not detail_path.is_file():
            if state.get("status") == "accepted":
                raise EvidenceError(f"{month} is missing its monthly acceptance report")
            continue
        detail = _read(settings, detail_path)
        summary["month_reports"].append(detail)
        if detail["status"] != "accepted":
            summary["blocked"].setdefault(month, {"report": detail_path.name, "blocking_issues": detail["blocking_issues"]})
        else:
            checkpoint = state.get("months", {}).get(month)
            if (detail["first"] != lower.isoformat() or detail["last"] != upper.isoformat()
                    or detail["blocking_issues"] or (not checkpoint and state.get("status") == "accepted")
                    or (checkpoint and any(detail[key] != checkpoint.get(key) for key in ("snapshot", "snapshot_id")))):
                raise EvidenceError(f"{month} report differs from its acceptance checkpoint")
            counts.update(detail["market_coverage"])
    ref = refreshed.get(str(year)) or state.get("catalog")
    # A single multi-year invocation keeps one range checkpoint. In that case
    # assemble each year from the complete set of signed monthly references.
    if not state and not summary["blocked"] and len(summary["month_reports"]) == last.month:
        refs = _accepted_months(settings, first, last)
        ref = ref or _published(settings, str(year) if last.month == 12 else f"{first}-{last}", refs)
        summary.update(status="accepted", accepted_months=len(refs))
    if summary["status"] == "accepted" and ref and not summary["blocked"] and summary["accepted_months"] == last.month:
        if str(year) not in refreshed and ref.get("inputs") != [m["snapshot_id"] for m in summary["month_reports"]]:
            raise EvidenceError(f"{year} catalog does not reference the accepted monthly snapshots in order")
        summary["catalog"] = _catalog_stats(settings, ref, expected, verify_express=True)
        actual = summary["catalog"]
        preserved_placeholders = len(actual["legacy_verified_unbounded"])
        if ((counts["sh_sz_daily_rows"], counts["sh_sz_matched_boards"], counts["sh_sz_verified_unbounded_rows"],
             counts["sh_sz_rule_derived_boards"])
                != (actual["bars"], actual["bounded"] + preserved_placeholders,
                    actual["notice_unbounded"] + actual["ipo_unbounded"] - preserved_placeholders,
                    actual["rule_derived_boards"])):
            raise EvidenceError(f"{year} annual board totals differ from the monthly audit")
    return summary


def _markdown(summaries, catalogs, refresh=None, refresh_receipts=None):
    lines = ["# Step 1B 历史回填验收", ""]
    unfinished = [s for s in summaries if "catalog" not in s]
    if unfinished:
        lines.extend(["## 未完成验收", ""])
        for s in unfinished:
            if s["blocked"]:
                for month, entry in s["blocked"].items():
                    issues = "、".join(f"`{key}` × {n}" for key, n in sorted(entry["blocking_issues"].items()))
                    extra = f"。{entry['evidence_error']}" if entry.get("evidence_error") else ""
                    lines.append(f"- {month} {issues}{extra}。 [月度证据]({entry['report']})")
            else:
                why = s["stop_reason"] or s["status"]
                lines.append(f"- {s['year']} 已验收 {s['accepted_months']}/{s['expected_months']} 个月，当前状态为 `{why}`。")
        lines.append("")
    lines.extend(["## 年度汇总", "",
                  "市场请求数含失败尝试。沪深板价分母为有涨跌幅限制的日线。"
                  "快报衍生同比以全部入库快报为分母，要求直接同比为空、两期金额有限且上年同期净利润为正。", "",
                  "| 年份 | 交易日 | 验收月数 | 市场请求数 | 双边板价 | 已核验无板价 | 快报衍生同比 | 年度目录 |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"])
    for s in summaries:
        cat = s.get("catalog")
        prefix = f"| {s['year']} | {cat['sessions'] if cat else '待验收'} | {s['accepted_months']}/{s['expected_months']} | "
        tries = f"{s['attempts']:,}" if s["attempts"] is not None else "—"
        if not cat:
            lines.append(prefix + f"{tries} | — | — | — | — |")
            continue
        express = cat["express"]
        derived = f"{express['derived']:,}/{express['rows']:,}（{express['derived']/express['rows']:.2%}）" if express["rows"] else "—"
        proven = cat["rule_derived_boards"]
        raw_detail = f"，其中 {proven:,} 条按交易所规则复原" if proven else ""
        lines.append(prefix + f"{tries} | {cat['bounded']:,}/{cat['bounded']:,}（100%{raw_detail}） | "
                     f"{cat['notice_unbounded'] + cat['ipo_unbounded']:,} | {derived} | `{cat['snapshot']}` |")
    lines.extend(["", "## 逐项核验事件", "",
                  "事件明细及原始行 SHA-256 保存在关联的月度 JSON。摘牌日期取已归档交易所证券名录。", ""])
    non_equity_seen = set()
    for s in summaries:
        for event in s.get("catalog", {}).get("legacy_verified_unbounded", []):
            lines.append(f"- {event['trade_date']} {event['ts_code']} 的旧年库保留供应商占位值。"
                         f"按当时的首日申报制度单列，封存 IS 时在独立副本登记无日涨跌幅并限制开盘撮合。 "
                         f"[首日交易制度]({event['limit_notice']}) [开盘临停公告]({event['opening_notice']})")
        for month in s["month_reports"]:
            if month["status"] != "accepted":
                continue
            label = month["first"][:7]
            detail = f"[{label} 月度审计](step1b_backfill_month_{label}.json)"
            for entry in month.get("instrument_intake", {}).get("verified_non_equity_name_rows", []):
                if entry["ts_code"] in non_equity_seen:
                    continue
                non_equity_seen.add(entry["ts_code"])
                lines.append(f"- `{entry['ts_code']}` {entry['name']}是非上市主体的名称参考记录。 "
                             f"{detail} [官方披露]({entry['source_ref']})")
            for event in month.get("mid_month_delisted_exclusions", []):
                source = DELIST_NOTICE.get(event["ts_code"])
                link = f" [摘牌公告]({source})" if source else ""
                lines.append(f"- {event['ts_code']} 自 {event['first_excluded_session']} 从 {event['index_code']} "
                             f"剔除 {event['excluded_sessions']} 个交易日。 {detail}{link}")
            for event in month.get("mid_month_code_transitions", []):
                lines.append(f"- {event['old_code']} → {event['new_code']}，{event['effective_date']} 生效，"
                             f"涵盖 {event['switched_sessions']} 个代理池交易日。 {detail} [改码公告]({event['source_ref']})")
            for event in month.get("reviewed_event_aliases", []):
                lines.append(f"- {event['ann_date']} `{event['event_id']}` 的双代码摘要版本已对账。 "
                             f"{detail} [原始业绩公告]({event['source_ref']})")
            for event in month.get("reviewed_outside_market_events", []):
                listed = (f" A 股上市日为 {event['listed_from']}。 [上市公告]({event['listing_source_ref']})"
                          if "listed_from" in event else "")
                lines.append(f"- {event['ann_date']} `{event['ts_code']}` 对应 `{event['listed_code']}` 的业绩公告，"
                             f"原始回执已登记。 {detail} [交易所披露]({event['source_ref']}){listed}")
            ipo_sources = Counter()
            rule_boards = []
            timed_halts = 0
            for day in month.get("session_issues", []):
                rule_boards.extend(day.get("verified_rule_board_reconstructions", []))
                timed_halts += len(day.get("observed_intraday_halts", []))
                for event in day.get("ipo_unbounded_sessions", []):
                    code = event["ts_code"]
                    ipo_sources["688" if code.startswith("688") else code[:2]] += 1
                for event in day.get("verified_unbounded_sessions", []):
                    opening = (f" [开盘或交易安排公告]({event['opening_notice']})"
                               if event['opening_notice'] != event['limit_notice'] else "")
                    lines.append(f"- {event['trade_date']} {event['ts_code']} 无涨跌幅限制。 {detail} "
                                 f"[交易公告]({event['limit_notice']}){opening}")
                for event in day.get("reviewed_suspension_conflicts", []):
                    lines.append(f"- {event['trade_date']} {event['ts_code']} 停复牌冲突已核验。 {detail} "
                                 f"[停复牌公告]({event['opening_notice']})")
                for event in day.get("reviewed_full_day_halt_conflicts", []):
                    followup = (f" [后续公告]({event['intraday_record']})"
                                if event["intraday_record"] != event["opening_notice"] else "")
                    lines.append(f"- {event['trade_date']} {event['ts_code']} 核验为全日停牌。 {detail} "
                                 f"[停牌公告]({event['opening_notice']}){followup}")
            for board, count in sorted(ipo_sources.items()):
                lines.append(f"- {label} 注册制 `{board}` 新股无板价 {count} 条。 "
                             f"{detail} [交易所规则]({IPO_NOTICE[board]})")
            if rule_boards:
                source = rule_boards[0]["source_refs"][0]
                lines.append(f"- {label} {len(rule_boards)} 条原始板价为供应商占位值。以前收、复权和交易所规定核验"
                             f"双边限价，并标记为规则复原。 {detail} [上交所科创板交易特别规定]({source})")
            if timed_halts:
                lines.append(f"- {label} 按原始时间字段归类的有成交盘中临停 {timed_halts} 条。 {detail} "
                             "[上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · "
                             "[深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)")
    if refresh:
        lines.extend(["", "## 早期快报重投影", "", "五个早期报告期均有单独的新版原始回执。"
                      "月度重投影对快报准入主键、可见性时钟和其余数据集做原样对账。"
                      " [重投影明细](step1b_early_express_reprojection.json)"])
        if refresh_receipts:
            lines.append(f"刷新使用 {refresh_receipts['market_http_requests']} 次市场请求，重投影新增请求为 0。 "
                         "[请求与回执](step1b_early_express_refresh.json)")
        lines.append("")
        for year, evidence in sorted(refresh["years"].items()):
            lines.append(f"- {year} 年可用衍生同比由 {evidence['before_derived_rows']:,} 条增至 "
                         f"{evidence['after_derived_rows']:,} 条。")
    lines.extend(["", "## IS / OOS 目录", ""])
    if not catalogs:
        lines.append("待全时段验收通过后封存。")
    else:
        lines.append("两目录各自持有只读 Parquet 文件和主清单。窗口起始前的日历和月末市值用于规则池预热。"
                     "公告按首次可交易日核验归属，首个交易日保留此前已披露的公告。OOS 核验限于入库质量。")
        lines.append("")
    for name, catalog in catalogs.items():
        lines.append(f"- {name} `{catalog['snapshot']}`，主清单 ID `{catalog['snapshot_id']}`，"
                     f"{catalog['sessions']:,} 个交易日，重复主键 {catalog['duplicate_primary_keys']} 组，"
                     f"适用双边板价 {catalog['bounded']:,}/{catalog['bounded']:,}，"
                     f"规则池覆盖 {catalog['rule_universe_sessions']:,} 个交易日。")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-year", type=int, default=2016)
    parser.add_argument("--end-year", type=int, default=2026)
    parser.add_argument("--build-is-oos", action="store_true")
    args = parser.parse_args(argv)
    if not 2016 <= args.start_year <= args.end_year <= 2026:
        parser.error("Years must be ordered within 2016..2026")
    if args.build_is_oos and (args.start_year, args.end_year) != (2016, 2026):
        parser.error("IS/OOS sealing requires the complete 2016–2026 span")
    settings = load_settings()
    reports = settings.reports_dir
    calendar = _calendar(Archive(_local_path(settings, settings.raw_root / "step1b" / "v1")))
    if not calendar:
        raise EvidenceError("Archived exchange calendar is unavailable")
    blocked = reports / "backfill_blocked_months.json"
    blocked = _read(settings, blocked)["months"] if blocked.exists() else {}
    refresh = reports / "step1b_early_express_reprojection.json"
    refresh = _read(settings, refresh) if refresh.exists() else {}
    refresh_report = reports / "step1b_early_express_refresh.json"
    refresh_receipts = _read(settings, refresh_report) if refresh and refresh_report.exists() else {}
    if refresh:
        for year in ("2016", "2017"):
            expected_ids = [refresh["months"][f"{year}-{month:02d}"]["snapshot_id"] for month in range(1, 13)]
            if refresh["years"][year]["inputs"] != expected_ids:
                raise EvidenceError(f"{year} catalog does not reference the reprojected monthly snapshots in order")
    if refresh_receipts:
        verified = {period: entry["response_sha256"] for period, entry in refresh_receipts["periods"].items()}
        if verified != refresh["source_sha256"]:
            raise EvidenceError("Early express refresh and reprojection cite different receipts")
    summaries = [_year_summary(settings, year, blocked, calendar, refresh.get("years", {}))
                 for year in range(args.start_year, args.end_year + 1)]
    complete = all("catalog" in s for s in summaries)
    catalog_pairs = {}
    if args.build_is_oos and complete:
        for label, (first, last) in (("IS", IS_RANGE), ("OOS", OOS_RANGE)):
            refs = [s["catalog"] for s in summaries if first.year <= s["year"] <= last.year]
            reference = _seal_catalog(settings, first, last, refs)
            dates = tuple(day for day in calendar if first <= day <= last)
            catalog_pairs[label] = _catalog_stats(settings, reference, dates, through=last)
    master = (args.start_year, args.end_year) == (2016, 2026)
    suffix = "2026_11" if args.end_year == 2026 else str(args.end_year)
    span = suffix if args.start_year == args.end_year else f"{args.start_year}_{suffix}"
    name = "step1b_2016_2026_master_acceptance" if master and catalog_pairs else f"step1b_{span}_acceptance"
    result = {"years": [{k: v for k, v in s.items() if k != "month_reports"} for s in summaries],
              "catalogs": catalog_pairs, "offline_market_http_requests": 0}
    if refresh_receipts:
        result["early_express_refresh"] = refresh_receipts
    _write_report(settings, name, result, _markdown(summaries, catalog_pairs, refresh, refresh_receipts))
    print(f"Independent audit {name}: {sum('catalog' in s for s in summaries)}/{len(summaries)} annual catalogs, "
          f"{len(catalog_pairs)} isolated catalogs, 0 market HTTP requests", flush=True)
    return 0 if complete and (not args.build_is_oos or catalog_pairs) else 2


if __name__ == "__main__":
    raise SystemExit(main())

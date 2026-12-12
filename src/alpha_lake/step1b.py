"""Offline-first Step 1B planning, collection and acceptance entry point."""

import argparse
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
import json
import os
import re

import pyarrow as pa

from .catalog import create_snapshot_manifest, register_parquet_views, verify_snapshot_manifest, write_partition
from .config import Settings, load_settings
from .schemas import DATASETS, MONTHLY_PROXY, OFFICIAL_MEMBERSHIP, SCHEMAS
from .step1b_audit import diagnostic_markdown, diagnostics
from .step1b_daily import (
    IndexRelease, archived_delist_dates, build_daily_rows, daily_requests, earlier_cached_membership, index_inventory,
    lagged_membership_audit, listing_chunks, member_codes, membership_by_session, membership_chunks, read_index_evidence,
)
from .step1b_events import EventWindow, QuarterEvent, build_event_rows, event_requests, quarterly_requests
from .step1b_source import (
    MAX_REQUESTS, Archive, Chunk, EvidenceError, audit_chunks, calendar_chunk,
    check_window, daily_chunk, digest, fetch_chunks, paged_chunks, read_calendar, vendor_day,
)


@dataclass
class LakePlan:
    chunks: list[Chunk]
    calendar: tuple[date, ...]
    sessions: tuple[date, ...]
    membership: dict
    index_evidence_candidates: list[dict]
    membership_gaps: list[dict]
    event_leaves: list[EventWindow | QuarterEvent]
    rule_calendar: tuple[date, ...] = ()
    ranking_anchor: date | None = None
    tier: str = OFFICIAL_MEMBERSHIP
    shared_names: list[Chunk] | None = None


def lake_plan(
    archive: Archive, first: date, last: date, releases: tuple[IndexRelease, ...],
    tier: str = OFFICIAL_MEMBERSHIP, *, calendar_override: tuple[date, ...] | None = None,
    shared_names: list[Chunk] | None = None, periods: tuple[date, ...] | None = None,
    event_archive: Archive | None = None,
) -> LakePlan:
    check_window(first, last)
    calendar_first, calendar_last = first - timedelta(days=40), last + timedelta(days=40)
    index_chunks = membership_chunks(first, last, releases)
    calendar_chunks = [calendar_chunk(calendar_first, calendar_last)] if calendar_override is None else []
    chunks = [*calendar_chunks, *listing_chunks(archive)[0], *index_chunks]
    calendar = read_calendar(archive, calendar_first, calendar_last) if calendar_override is None else calendar_override
    snapshots, candidates = index_inventory(archive, index_chunks)
    if calendar is None:
        return LakePlan(chunks, (), (), {}, candidates, [], [], tier=tier)
    sessions = tuple(day for day in calendar if first <= day <= last)
    before = max((day for day in calendar if day < first), default=None)
    if before is None or (calendar_override is None and not any(day > last for day in calendar)):
        raise EvidenceError("Trading calendar must bracket the monthly admission window")
    rule_calendar = ()
    anchor = None
    membership_calendar = calendar
    if tier == MONTHLY_PROXY:
        if calendar_override is not None:
            rule_calendar = calendar_override
        else:
            history_first, history_last = first - timedelta(days=240), calendar_first - timedelta(days=1)
            chunks.append(calendar_chunk(history_first, history_last))
            history = read_calendar(archive, history_first, history_last)
            if history:
                rule_calendar = (*history, *calendar)
        anchor = max(day for day in calendar if day < first.replace(day=1))
        for api in ("daily", "daily_basic"):
            chunks.extend(paged_chunks(archive, daily_chunk(api, anchor))[0])
        older_chunks, older_snapshots, older_candidates, membership_calendar = earlier_cached_membership(
            archive, anchor, snapshots, rule_calendar or calendar,
        )
        chunks.extend(older_chunks)
        snapshots.update(older_snapshots)
        candidates.extend(older_candidates)
    delist_dates = archived_delist_dates(archive) if tier == MONTHLY_PROXY and snapshots else None
    membership, gaps = membership_by_session(sessions, releases, snapshots, tier=tier, calendar=membership_calendar,
                                             delist_dates=delist_dates)
    leaves = []
    if membership:
        all_symbols = set().union(*(member_codes(day) for day in membership.values()))
        events, leaves = (event_requests(archive, before, last, all_symbols) if periods is None
                          else quarterly_requests(event_archive or archive, periods))
        if event_archive is None:
            chunks.extend(events)
    # Collect every full-market session even when a constituent gap prevents
    # membership-dependent requests. The gap still blocks publication.
    daily_scope = ({day: membership.get(day, {}) for day in sessions}
                   if tier == MONTHLY_PROXY and calendar_override is not None else membership)
    if daily_scope:
        chunks.extend(daily_requests(archive, daily_scope, full_market=tier == MONTHLY_PROXY,
                                     shared_names=shared_names is not None))
    return LakePlan(chunks, calendar, sessions, membership, candidates, gaps, leaves, rule_calendar, anchor, tier, shared_names)


def _local_path(settings: Settings, path: Path) -> Path:
    resolved = path.resolve()
    if not resolved.is_relative_to(settings.root.resolve()):
        raise EvidenceError("Step 1B inputs and artifacts must stay in the new project")
    return resolved


def _fingerprint(first: date, last: date, rows: dict, evidence: tuple[IndexRelease, ...]) -> str:
    value = {
        "first": first.isoformat(), "last": last.isoformat(),
        "rows": {name: [{key: value.isoformat() if isinstance(value, date) else value for key, value in row.items()}
                        for row in values] for name, values in rows.items()},
        "evidence": sorted((item.index_code, item.snapshot_sha256, item.snapshot_date.isoformat(),
                            item.effective_from.isoformat(), item.valid_through.isoformat(),
                            item.published_at.isoformat(), item.source_ref) for item in evidence),
    }
    return digest(value)


def _publish_lake(
    settings: Settings, first: date, last: date, rows: dict, evidence: tuple[IndexRelease, ...],
    *, verify_candidate: Callable[[Path], None] | None = None,
) -> tuple[str, str]:
    directory = _local_path(settings, settings.lake_root / "step1b")
    directory.mkdir(parents=True, exist_ok=True)
    identity = _fingerprint(first, last, rows, evidence)
    destination = directory / f"{first}-{last}-{identity[:16]}"
    if destination.exists():
        manifest = verify_snapshot_manifest(destination)
        if verify_candidate is not None:
            verify_candidate(destination)
        return destination.relative_to(settings.root).as_posix(), manifest["snapshot_id"]
    with TemporaryDirectory(prefix=".step1b-", dir=directory) as temporary:
        candidate = Path(temporary) / "snapshot"
        for dataset, collection in rows.items():
            contract = DATASETS[dataset]
            partitions = defaultdict(list)
            for row in collection:
                day = row[contract.date_field]
                partition = ({"exchange": row["exchange"]} if "exchange" in contract.partition_keys
                             else {"year": f"{day.year:04d}", "month": f"{day.month:02d}"})
                partitions[tuple(partition.items())].append(row)
            for key, partition_rows in partitions.items():
                table = pa.Table.from_pylist(partition_rows, schema=SCHEMAS[dataset])
                write_partition(candidate, dataset, dict(key), table)
        manifest = create_snapshot_manifest(candidate)
        verify_snapshot_manifest(candidate)
        if verify_candidate is not None:
            verify_candidate(candidate)
        try:
            candidate.rename(destination)
        except OSError:
            if not destination.is_dir():
                raise
            manifest = verify_snapshot_manifest(destination)
            if verify_candidate is not None:
                verify_candidate(destination)
    return destination.relative_to(settings.root).as_posix(), manifest["snapshot_id"]


def acceptance(
    archive: Archive, plan: LakePlan, settings: Settings, first: date, last: date, releases: tuple[IndexRelease, ...],
    *, event_archive: Archive | None = None,
) -> dict:
    issues = Counter()
    if not plan.calendar:
        issues["missing_verified_calendar_chunk"] += 1
    elif not plan.sessions:
        issues["no_trading_sessions_in_build_window"] += 1
    if plan.membership_gaps:
        issues["incomplete_dual_index_pit_membership"] += len(plan.membership_gaps)
    if plan.tier == MONTHLY_PROXY and len([day for day in plan.rule_calendar if day < first]) < 120:
        issues["missing_rule_calendar_lookback"] += 1
    membership_audit = lagged_membership_audit(plan.membership)
    event_version_audit = {}
    if plan.membership:
        daily, daily_issues, day_counts, intake = build_daily_rows(
            archive, plan.membership, ranking_anchor=plan.ranking_anchor, shared_names=plan.shared_names,
            calendar=plan.rule_calendar or plan.calendar,
        )
        event, event_issues, event_excluded = build_event_rows(
            event_archive or archive, plan.event_leaves, plan.membership, plan.calendar, audit=event_version_audit,
        )
        issues.update(daily_issues)
        issues.update(event_issues)
        rows = daily | event
        if plan.rule_calendar:
            rows["trading_sessions"] = [
                {"trade_date": day, "in_snapshot_window": day in plan.sessions} for day in plan.rule_calendar if day <= last
            ]
    else:
        rows, day_counts, event_excluded, intake = {}, [], {}, {}
    market_counts = Counter()
    for day in day_counts:
        market_counts.update(day.get("market_coverage", {}))
        market_counts["daily_bj_excluded"] += day["bj_excluded"].get("daily", 0)
        market_counts["duplicate_daily_codes_excluded"] += len(day["code_changes"])
    matched = market_counts["sh_sz_matched_boards"]
    market_rows = market_counts["sh_sz_daily_rows"]
    unbounded = market_counts["sh_sz_verified_unbounded_rows"]
    board_applicable = market_rows - unbounded
    result = {"status": "blocked" if issues else "accepted",
              "first": first.isoformat(), "last": last.isoformat(),
              "calendar_sessions": len(plan.sessions), "verified_dual_index_sessions": len(plan.membership),
              "membership_tier": plan.tier, "market_coverage": dict(market_counts),
              "sh_sz_board_match_rate": matched / board_applicable if board_applicable else None,
              "instrument_intake": intake,
              "membership_gaps": plan.membership_gaps, "candidate_constituent_snapshots": plan.index_evidence_candidates,
              "blocking_issues": dict(issues), "session_issues": day_counts,
              "event_exclusions": dict(event_excluded), **event_version_audit,
              "row_counts": {name: len(data) for name, data in rows.items()},
              "snapshot": None, "snapshot_id": None, **membership_audit}

    def verify_candidate(snapshot_path: Path) -> None:
        with register_parquet_views(snapshot_path) as db:
            counts = db.execute("""
                SELECT count(*) FROM (
                    SELECT trade_date FROM pit_index_members
                    GROUP BY trade_date HAVING count(DISTINCT index_code) = 2
                )
            """).fetchone()[0]
            delisted = db.execute("SELECT count(*) FROM instruments_all WHERE list_status = 'D'").fetchone()[0]
            daily_count, matched_count, notices, ipos = db.execute("""
                SELECT count(*), count(*) FILTER (WHERE limits.limit_status = 'bounded'),
                       count(*) FILTER (WHERE limits.limit_status = 'unbounded'
                                        AND limits.limit_source = 'exchange_notice'),
                       count(*) FILTER (WHERE limits.limit_status = 'unbounded'
                                        AND limits.limit_source = 'exchange_ipo_rule'
                                        AND risk.is_suspended_at_open)
                FROM raw_daily_bars bars LEFT JOIN daily_stk_limit limits USING (ts_code, trade_date)
                LEFT JOIN pit_st_status risk USING (ts_code, trade_date)
                WHERE NOT bars.is_suspended AND right(bars.ts_code, 3) IN ('.SH', '.SZ')
            """).fetchone()
            unbounded_count = notices + ipos
            if (notices, ipos) != (market_counts["sh_sz_notice_unbounded_rows"], market_counts["sh_sz_ipo_unbounded_rows"]):
                raise EvidenceError("Unbounded sources or IPO opening eligibility differ from the audit")
            if counts != len(plan.sessions):
                raise EvidenceError("Published constituent coverage differs from the calendar")
            if plan.tier == MONTHLY_PROXY:
                actual = db.execute("""
                    SELECT strftime(trade_date, '%Y-%m-%d'), index_code, count(*)
                    FROM pit_index_members GROUP BY 1, 2 ORDER BY 1, 2
                """).fetchall()
                expected = [(row["trade_date"], row["index_code"], row["active_member_count"])
                            for row in membership_audit["membership_conservation"]]
                if actual != expected:
                    raise EvidenceError("Published constituent counts differ from the conservation audit")
            if plan.ranking_anchor and (daily_count, matched_count, unbounded_count) != (market_rows, matched, unbounded):
                raise EvidenceError("Published daily board coverage differs from the audit")
            summary = {"dual_index_sessions": counts, "delisted_instruments": delisted,
                       "sh_sz_active_bars": daily_count, "sh_sz_bounded_bars": matched_count,
                       "duplicate_primary_keys": 0, "manifest_verified": True}
            if unbounded_count:
                summary["sh_sz_verified_unbounded_bars"] = unbounded_count
                summary["sh_sz_notice_unbounded_bars"] = notices
                summary["sh_sz_ipo_unbounded_bars"] = ipos
            if plan.rule_calendar:
                summary["rule_universe_rows"], summary["rule_universe_sessions"] = db.execute(
                    "SELECT count(*), count(DISTINCT trade_date) FROM v_rule_mid_small_universe"
                ).fetchone()
            result["duckdb_verification"] = summary

    if not issues:
        result["snapshot"], result["snapshot_id"] = _publish_lake(
            settings, first, last, rows, releases, verify_candidate=verify_candidate,
        )
    return result


def _write_report(settings: Settings, name: str, data: dict, markdown: str | None = None) -> None:
    directory = _local_path(settings, settings.reports_dir)
    directory.mkdir(exist_ok=True)
    outputs = {f"{name}.json": json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"}
    if markdown is not None:
        outputs[f"{name}.md"] = markdown
    for filename, content in outputs.items():
        if settings.tushare_token and settings.tushare_token in content:
            raise EvidenceError("Reflected credential prevents writing a report")
        target = directory / filename
        if target.is_symlink() or target.resolve().parent != directory:
            raise EvidenceError("Linked report files are forbidden")
        with NamedTemporaryFile(dir=directory, prefix=".step1b-report-", delete=False) as handle:
            pending = Path(handle.name)
            handle.write(content.encode("utf-8"))
        try:
            os.replace(pending, target)
        finally:
            pending.unlink(missing_ok=True)


def main(argv: list[str] | None = None, *, settings: Settings | None = None, session=None) -> int:
    parser = argparse.ArgumentParser(description="Plan, collect and accept Step 1B PIT data. Default: offline plan.")
    parser.add_argument("--start", type=date.fromisoformat, default=date(2016, 1, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2016, 1, 31))
    parser.add_argument("--index-evidence", type=Path, help="Local JSON of evidenced index releases")
    parser.add_argument("--membership-tier", choices=(MONTHLY_PROXY, OFFICIAL_MEMBERSHIP),
                        help="Defaults to the lagged historical tier unless --index-evidence is supplied")
    parser.add_argument("--archive", default="v1", help="Raw evidence namespace inside data/raw/step1b")
    parser.add_argument("--diagnostics", action="store_true", help="2016 board-price and report_rc diagnostics only")
    parser.add_argument("--full-year", action="store_true", help="Compare every 2016 session in diagnostics mode")
    parser.add_argument("--fetch", action="store_true", help="Allow a bounded, non-retrying market HTTP batch")
    parser.add_argument("--max-requests", type=int, choices=range(1, MAX_REQUESTS + 1), default=MAX_REQUESTS,
                        metavar=f"1..{MAX_REQUESTS}")
    parser.add_argument("--build", action="store_true", help="Accept verified cached inputs and publish a snapshot")
    args = parser.parse_args(argv)
    if args.diagnostics and (args.build or args.index_evidence):
        parser.error("Diagnostics do not publish snapshots or consume index evidence")
    if args.full_year and not args.diagnostics:
        parser.error("--full-year requires --diagnostics")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", args.archive):
        parser.error("Invalid archive name")
    tier = args.membership_tier or (OFFICIAL_MEMBERSHIP if args.index_evidence else MONTHLY_PROXY)
    if args.index_evidence and tier != OFFICIAL_MEMBERSHIP:
        parser.error("--index-evidence applies to daily_official_weightnextday")
    fetch = {"market_http_requests": 0, "max_requests": args.max_requests, "stop_reason": None, "outcomes": []}
    try:
        settings = settings or load_settings()
        archive = Archive(_local_path(settings, settings.raw_root / "step1b" / args.archive), settings.tushare_token)
        if args.diagnostics:
            if args.fetch:
                fetch = fetch_chunks(archive, lambda: audit_chunks(archive, full_year=args.full_year)[0],
                                     settings, args.max_requests, session=session)
            report = diagnostics(archive, full_year=args.full_year) | {"fetch": fetch}
            name = "step1b_2016_full_year_limits_and_np" if args.full_year else "step1b_2016_limits_and_np"
            if not args.fetch:
                name += "_offline"
            _write_report(settings, name, report, diagnostic_markdown(report))
            print(f"Step 1B diagnostics: market_http_requests={fetch['market_http_requests']}, "
                  f"compared_sessions={report['compared_sessions']}/{report['selected_sessions']}")
            return 2 if fetch["stop_reason"] else 0

        evidence = _local_path(settings, args.index_evidence) if args.index_evidence is not None else None
        releases = read_index_evidence(evidence)
        if args.fetch:
            fetch = fetch_chunks(archive, lambda: lake_plan(archive, args.start, args.end, releases, tier).chunks,
                                 settings, args.max_requests, session=session)
        present_plan = lake_plan(archive, args.start, args.end, releases, tier)
        if args.build:
            result = acceptance(archive, present_plan, settings, args.start, args.end, releases) | {"fetch": fetch}
            _write_report(settings, f"step1b_acceptance_{args.start}_{args.end}", result)
            print(f"Step 1B {result['status']}: market_http_requests={fetch['market_http_requests']}, "
                  f"verified_sessions={result['verified_dual_index_sessions']}/{result['calendar_sessions']}")
            return 0 if result["status"] == "accepted" and not fetch["stop_reason"] else 2

        pending = [item.request for item in present_plan.chunks if archive.get(item) is None]
        result = {"first": args.start.isoformat(), "last": args.end.isoformat(),
                  "calendar_sessions": len(present_plan.sessions), "verified_dual_index_sessions": len(present_plan.membership),
                  "candidate_constituent_snapshots": present_plan.index_evidence_candidates,
                  "membership_gaps": present_plan.membership_gaps, "pending_requests": pending, "fetch": fetch}
        _write_report(settings, "step1b_plan", result)
        print(f"Step 1B plan: market_http_requests={fetch['market_http_requests']}, pending_requests={len(pending)}")
        return 2 if fetch["stop_reason"] else 0
    except EvidenceError as error:
        message = str(error)
        if settings is not None and settings.tushare_token:
            message = message.replace(settings.tushare_token, "[redacted]")
        print(f"Step 1B blocked: {message}")
        return 2
    except Exception as error:
        # Vendor row values, endpoint errors and environment exceptions stay private.
        print(f"Step 1B blocked: {type(error).__name__}")
        return 2

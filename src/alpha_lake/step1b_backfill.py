"""Resumable Step 1B backfill with shared historical receipts and verified catalogs."""

import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from functools import partial
import json
import math
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from time import monotonic, sleep

import duckdb

from .catalog import _linked, combine_snapshots, verify_snapshot_manifest
from .config import SHANGHAI, Settings, load_settings
from .schemas import MONTHLY_PROXY
from .step1b import _local_path, _write_report, acceptance, lake_plan
from .step1b_daily import daily_requests, listing_chunks, membership_chunks, namechange_chunks
from .step1b_events import quarterly_requests, report_periods
from .step1b_source import (
    DAILY_APIS, MAX_REQUESTS, Archive, EvidenceError, calendar_chunk, daily_chunk,
    days, digest, fetch_chunks, month_windows, read_calendar,
)

CALENDAR_SPANS = ((date(2015, 5, 1), date(2015, 10, 31)), (date(2015, 11, 1), date(2026, 12, 31)))
STATE_VERSION = 1
PAUSED = 75
RESUMABLE_STOPS = {"budget_exhausted", "offline_missing_receipts", "rate_limited",
                   "transport_error", "upstream_unavailable"}


def _atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, prefix=".backfill-", delete=False) as handle:
        temporary = Path(handle.name)
        handle.write((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"))
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def _run_lock(path: Path):
    """An OS-level lock is released even if the collector process crashes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and _linked(path):
        raise EvidenceError("Linked backfill locks are forbidden")
    with path.open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt

                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise EvidenceError("Another backfill is running in this project") from None
        yield


def _calendar(archive: Archive) -> tuple[date, ...]:
    calendars = [read_calendar(archive, lo, hi) for lo, hi in CALENDAR_SPANS]
    if any(part is None for part in calendars):
        return ()
    return tuple(day for part in calendars for day in part)


def _shared(archive: Archive, end: date, periods: tuple[date, ...]):
    names, name_leaves = namechange_chunks(archive, end, shared=True)
    events, _ = quarterly_requests(archive, periods)
    parts = [*(calendar_chunk(a, b) for a, b in CALENDAR_SPANS),
             *listing_chunks(archive)[0], *names, *events]
    return parts, name_leaves


def _throttle(interval: float):
    next_start = 0.0

    def before_request():
        nonlocal next_start
        delay = next_start - monotonic()
        if delay > 0:
            sleep(delay)
        next_start = monotonic() + interval

    return before_request


def _pending(archive: Archive, parts) -> list:
    return [part for part in dict.fromkeys(parts) if archive.get(part) is None]


def _published(settings: Settings, label: str, references: list[dict]) -> dict:
    ids = [ref["snapshot_id"] for ref in references]
    directory = settings.lake_root / "step1b_catalogs"
    destination = _local_path(settings, directory / f"{label}-{digest(ids)[:16]}")
    roots = [_local_path(settings, settings.root / ref["snapshot"]) for ref in references]
    manifest = combine_snapshots(destination, roots)
    return {"snapshot": destination.relative_to(settings.root).as_posix(),
            "snapshot_id": manifest["snapshot_id"], "inputs": ids, "parquet_files": len(manifest["files"])}


def _record_candidates(settings: Settings, first: date, result: dict) -> int:
    name = "unverified_code_change_candidates"
    path = _local_path(settings, settings.reports_dir / f"{name}.json")
    previous = json.loads(path.read_bytes())["candidates"] if path.exists() else []
    prefix = first.strftime("%Y-%m")
    candidates = [row for day in result.get("session_issues", []) for row in day.get("unverified_code_changes", [])]
    previous = [row for row in previous if not row["trade_date"].startswith(prefix)]
    _write_report(settings, name, {"candidates": sorted(previous + candidates, key=lambda row: (
        row["trade_date"], row["code_with_boards"], row["code_without_boards"],
    ))})
    return len(candidates)


def _completed_windows(first: date, end: date, as_of: date) -> list[tuple[date, date]]:
    return [(lo, hi) for lo, hi in month_windows(first, end) if hi <= end and hi < as_of]


def _scope(first: date, end: date, archive_name: str) -> dict:
    return {"first": first.isoformat(), "end": end.isoformat(), "archive": archive_name}


def estimate(archive: Archive, windows: list[tuple[date, date]], names_through: date, periods: tuple[date, ...]) -> dict:
    first, end = windows[0][0], windows[-1][1]
    calendar = _calendar(archive)
    if not calendar:
        years = [read_calendar(archive, date(year, 1, 1), date(year, 12, 31))
                 for year in range(first.year, end.year + 1)]
        if all(years):
            calendar = tuple(day for year in years for day in year)
    sessions = [day for day in calendar if first <= day <= end] if calendar else [
        day for day in days(first, end) if day.weekday() < 5
    ]
    shared, _ = _shared(archive, names_through, periods)
    index = membership_chunks(first, end, ())
    daily = [daily_chunk(api, day) for day in sessions for api in (*DAILY_APIS, "stock_st")]
    first_anchor = max((day for day in calendar if day < first), default=None)
    if first_anchor is not None:
        daily.extend(daily_chunk(api, first_anchor) for api in ("daily", "daily_basic"))
    else:
        # This is an upper estimate for the first ranking anchor when the prior month is unverified.
        anchor = first - timedelta(days=1)
        while anchor.weekday() >= 5:
            anchor -= timedelta(days=1)
        daily.extend(daily_chunk(api, anchor) for api in ("daily", "daily_basic"))
    by_api = Counter(part.api for part in _pending(archive, [*shared, *index, *daily]))
    return {"start": first.isoformat(), "end": end.isoformat(), "sessions": len(sessions),
            "calendar_verified": bool(calendar), "estimated_base_requests": sum(by_api.values()),
            "remaining_by_api": dict(sorted(by_api.items())),
            "conditional_requests": "Market depth pages, new quarter pages and unresolved daily gaps"}


def run(
    settings: Settings, first: date, end: date, as_of: date | None, archive_name: str, budget: int,
    rate: float, *, fetch: bool, resume: bool, session=None,
) -> tuple[int, dict]:
    scope = _scope(first, end, archive_name)
    state_dir = _local_path(settings, settings.raw_root / "step1b" / "backfill_state")
    checkpoint = state_dir / f"{first}-{end}-{archive_name}.json"
    archive_path = _local_path(settings, settings.raw_root / "step1b" / archive_name)
    report_name = f"step1b_backfill_{first}_{end}"
    with _run_lock(state_dir / "collector.lock"):
        if checkpoint.exists():
            if _linked(checkpoint):
                raise EvidenceError("Linked checkpoints are forbidden")
            if not resume:
                raise EvidenceError("Checkpoint exists; pass --resume to continue")
            state = json.loads(checkpoint.read_bytes())
            if state.get("scope") != scope or state.get("version") != STATE_VERSION:
                raise EvidenceError("Checkpoint identity or version mismatch")
            pinned = date.fromisoformat(state["as_of"])
            if as_of is not None and pinned != as_of:
                raise EvidenceError("Resume must use the checkpoint's original as-of date")
            as_of = pinned
        else:
            as_of = as_of or datetime.now(SHANGHAI).date()
            state = {"version": STATE_VERSION, "scope": scope, "as_of": as_of.isoformat(),
                     "months": {}, "years": {}, "total_market_http_attempts": 0, "failed_attempts": 0}
        windows = _completed_windows(first, end, as_of)
        if not windows:
            raise EvidenceError("There are no completed natural months by the as-of date")
        completed_horizon = _completed_windows(first, date(end.year, 12, 31), as_of)[-1][1]
        fiscal_horizon = min(date(end.year, 12, 31), as_of - timedelta(days=1))
        periods = report_periods(fiscal_horizon)
        before_request = _throttle(rate)
        remaining = budget
        starting_attempts = state["total_market_http_attempts"]
        state["last_batch_sizes"] = []
        state["deferred_months"] = [lo.strftime("%Y-%m") for lo, hi in month_windows(first, end) if hi >= as_of]
        state.pop("error_type", None)
        state.pop("evidence_error", None)
        state.update(status="running", stop_reason=None, last_run_market_http_requests=0)
        _atomic_json(checkpoint, state)

        def persist_progress(part, status):
            state["total_market_http_attempts"] += 1
            state["failed_attempts"] += int(status not in {"ok", "empty", "permission_denied"})
            state["last_attempt"] = {"request_key": part.key, "api": part.api, "status": status}
            _atomic_json(checkpoint, state)

        def finish(status, reason=None):
            attempts = state["total_market_http_attempts"] - starting_attempts
            state.update(status=status, stop_reason=reason, last_run_market_http_requests=attempts)
            _atomic_json(checkpoint, state)
            _write_report(settings, report_name, state)
            print(f"Step 1B backfill {status} ({reason or 'complete'}): market_http_requests={attempts}, "
                  f"months={len(state['months'])}/{len(windows)}", flush=True)
            return (0 if status == "accepted" else PAUSED if status == "paused" else 2), state

        def collect(archive, planner):
            nonlocal remaining
            while _pending(archive, planner()):
                if not fetch or remaining == 0:
                    return "budget_exhausted" if fetch else "offline_missing_receipts"
                result = fetch_chunks(
                    archive, planner, settings, min(MAX_REQUESTS, remaining), session=session,
                    before_request=before_request, stop_on_transport_error=True, progress=persist_progress,
                )
                attempts = result["market_http_requests"]
                remaining -= attempts
                state["last_batch_sizes"].append(attempts)
                _atomic_json(checkpoint, state)
                if result["stop_reason"] or not attempts:
                    return result["stop_reason"] or "no_progress"
            return None

        try:
            common_archive = Archive(archive_path, settings.tushare_token)
            reason = collect(common_archive, lambda: _shared(common_archive, completed_horizon, periods)[0])
            if reason:
                return finish("paused" if reason in RESUMABLE_STOPS else "blocked", reason)
            calendar = _calendar(common_archive)
            _, names = _shared(common_archive, completed_horizon, periods)
            if not calendar:
                return finish("blocked", "missing_shared_calendar")
            _, event_leaves = quarterly_requests(common_archive, periods)
            shared_leaves = [*listing_chunks(common_archive)[1], *names]
            if any(not common_archive.get(part).usable for part in shared_leaves):
                return finish("blocked", "unavailable_shared_reference_data")
            if not event_leaves or any(not leaf.verified_page for leaf in event_leaves):
                return finish("blocked", "unavailable_quarterly_events")
            for lower, upper in windows:
                month = lower.strftime("%Y-%m")
                if month in state["months"]:
                    existing = state["months"][month]
                    manifest = verify_snapshot_manifest(_local_path(settings, settings.root / existing["snapshot"]))
                    if manifest["snapshot_id"] != existing["snapshot_id"]:
                        raise EvidenceError("Monthly snapshot differs from the checkpoint")
                else:
                    archive = Archive(archive_path, settings.tushare_token)
                    planner = partial(lake_plan, archive, lower, upper, (), MONTHLY_PROXY,
                                      calendar_override=calendar, shared_names=names, periods=periods)
                    reason = collect(archive, lambda: planner().chunks)
                    if reason:
                        return finish("paused" if reason in RESUMABLE_STOPS else "blocked", reason)
                    result = acceptance(archive, planner(), settings, lower, upper, ())
                    candidates = _record_candidates(settings, lower, result)
                    result["unverified_code_change_candidates"] = candidates
                    report = f"step1b_backfill_month_{month}"
                    _write_report(settings, report, result)
                    if candidates:
                        print(f"{month}: {candidates} unverified code-change candidates", flush=True)
                    if result["status"] != "accepted":
                        return finish("blocked", "monthly_acceptance_failed")
                    state["months"][month] = {key: result[key] for key in ("snapshot", "snapshot_id")}
                    state["months"][month]["report"] = f"{report}.json"
                    _atomic_json(checkpoint, state)
                    print(f"{month}: accepted ({result['verified_dual_index_sessions']} sessions)", flush=True)
                year = lower.year
                year_key = str(year)
                months = [f"{year}-{month:02d}" for month in range(1, 13)]
                if upper.month == 12 and set(months) <= state["months"].keys() and year_key not in state["years"]:
                    state["years"][year_key] = _published(settings, year_key, [state["months"][key] for key in months])
                    _write_report(settings, f"step1b_backfill_year_{year}", state["years"][year_key])
                    _atomic_json(checkpoint, state)
            references = list(state["years"].values()) + [
                ref for month, ref in state["months"].items() if month[:4] not in state["years"]
            ]
            if len(references) > 1:
                state["catalog"] = _published(settings, f"{first}-{windows[-1][1]}", references)
            else:
                reference = references[0]
                manifest = verify_snapshot_manifest(_local_path(settings, settings.root / reference["snapshot"]))
                if manifest["snapshot_id"] != reference["snapshot_id"]:
                    raise EvidenceError("Catalog snapshot differs from the checkpoint")
                state["catalog"] = reference
            return finish("accepted")
        except KeyboardInterrupt:
            return finish("paused", "interrupted")
        except (ValueError, OSError, duckdb.Error) as error:
            state["error_type"] = type(error).__name__
            if isinstance(error, EvidenceError):
                message = str(error)
                if settings.tushare_token:
                    message = message.replace(settings.tushare_token, "[redacted]")
                state["evidence_error"] = message
            return finish("blocked", "evidence_or_io_error")


def main(argv: list[str] | None = None, *, settings: Settings | None = None) -> int:
    parser = argparse.ArgumentParser(description="Backfill Step 1B from an immutable shared cache; offline by default.")
    parser.add_argument("--start-year", type=int, default=2016)
    parser.add_argument("--end-year", type=int, default=2026)
    parser.add_argument("--month", help="Restrict the run to YYYY-MM")
    parser.add_argument("--as-of", type=date.fromisoformat, help="Only admit completed months before this date")
    parser.add_argument("--archive", default="v1")
    parser.add_argument("--max-requests", type=int, default=500)
    parser.add_argument("--rate-limit-sec", type=float, default=0.35)
    parser.add_argument("--fetch", action="store_true", help="Allow market HTTP up to the invocation budget")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--estimate", action="store_true", help="Count outstanding base requests offline")
    parser.add_argument("--compare-legacy", action="store_true", help="January 2016 offline reconciliation from archived receipts")
    args = parser.parse_args(argv)
    if not 2016 <= args.start_year <= args.end_year <= 2026:
        parser.error("Years must be ordered within 2016..2026")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", args.archive):
        parser.error("Invalid archive name")
    if args.max_requests < 1 or not math.isfinite(args.rate_limit_sec) or args.rate_limit_sec < 0:
        parser.error("Invalid request budget or minimum interval")
    first, end = date(args.start_year, 1, 1), date(args.end_year, 12, 31)
    if args.month:
        if not re.fullmatch(r"20(?:1[6-9]|2[0-6])-(?:0[1-9]|1[0-2])", args.month):
            parser.error("Month must be YYYY-MM within 2016..2026")
        first = date.fromisoformat(f"{args.month}-01")
        end = next(month_windows(first, first))[1]
    if (args.estimate or args.compare_legacy) and args.fetch:
        parser.error("Estimates and legacy reconciliation are offline")
    if args.compare_legacy and args.month != "2016-01":
        parser.error("Legacy reconciliation requires --month 2016-01")
    try:
        settings = settings or load_settings()
        archive = Archive(_local_path(settings, settings.raw_root / "step1b" / args.archive), settings.tushare_token)
        if args.compare_legacy:
            from .step1b_reconcile import compare_january

            result = compare_january(settings, archive)
            _write_report(settings, "step1b_backfill_jan2016_reconciliation", result)
            print(json.dumps(result, ensure_ascii=False), flush=True)
            return 0 if result["passed"] else 2
        if args.estimate:
            as_of = args.as_of or datetime.now(SHANGHAI).date()
            windows = _completed_windows(first, end, as_of)
            if not windows:
                raise EvidenceError("There are no completed months to estimate")
            horizon = min(date(end.year, 12, 31), as_of - timedelta(days=1))
            names_through = _completed_windows(first, date(end.year, 12, 31), as_of)[-1][1]
            result = estimate(archive, windows, names_through, report_periods(horizon))
            print(json.dumps(result, ensure_ascii=False), flush=True)
            return 0
        return run(settings, first, end, args.as_of, args.archive, args.max_requests,
                   args.rate_limit_sec, fetch=args.fetch, resume=args.resume)[0]
    except (ValueError, OSError) as error:
        message = str(error) if isinstance(error, EvidenceError) else type(error).__name__
        if settings and settings.tushare_token:
            message = message.replace(settings.tushare_token, "[redacted]")
        print(f"Step 1B backfill blocked: {message}")
        return 2

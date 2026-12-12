"""PIT membership evidence, per-session collection plans and daily admission checks."""

from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
import json
import math
import re

from .config import SHANGHAI
from .schemas import INDEX_CODES, MONTHLY_PROXY, OFFICIAL_MEMBERSHIP
from .step1b_non_equity import verified_non_equity_name
from .step1b_rule_boards import NO_BOARD_PAIRS, reviewed_rule_boards
from .step1b_source import (
    DAILY_APIS, INDEX_SIZE, Archive, Chunk, EvidenceError, Receipt, chunk, code_of, compact,
    calendar_chunk, daily_chunk, digest, month_windows, number, optional_day, paged_chunks, read_calendar, vendor_day,
)

PRICE_FIELDS = ("open", "high", "low", "close", "pre_close")
BASIC_FIELDS = ("turnover_rate", "turnover_rate_f", "volume_ratio", "pe_ttm", "pb", "total_mv", "circ_mv")
ST_MARK = re.compile(r"^(?:S\*?ST|\*?ST)(?![A-Z])", re.I)
BSE_FIRST_SESSION = date(2021, 11, 15)
REGISTRATION_IPO = (
    (("688",), ".SH", date(2019, 7, 22)),
    (("300", "301"), ".SZ", date(2020, 8, 24)),
    (("60",), ".SH", date(2023, 4, 10)),
    (("00",), ".SZ", date(2023, 4, 10)),
)
HALT_INTERVAL = re.compile(r"([01]?[0-9]|2[0-3]):([0-5][0-9])\s*[-–—至]\s*([01]?[0-9]|2[0-3]):([0-5][0-9])")
FULL_HALT_MARKS = {"全天", "全天停牌", "全日", "全日停牌"}
HALF_HALT_MARKS = {"上午", "下午", "半日", "半天"}
VERIFIED_FULL_DAY_HALT = "retain_verified_full_day_halt"


def load_code_changes(path: Path) -> tuple:
    registry = json.loads(path.read_bytes())
    changes, seen = [], set()
    for entry in registry:
        old, new = (code_of(entry[key]) for key in ("old_code", "new_code"))
        effective = date.fromisoformat(entry["effective_date"])
        name, source = entry["old_name"], entry["source_ref"]
        if (old == new or seen & {old, new} or old[-3:] != new[-3:]
                or old[-3:] not in (".SH", ".SZ") or not name.strip() or not source.startswith("https://")):
            raise EvidenceError("Invalid or overlapping verified code change")
        changes.append((old, new, effective, name, source))
        seen.update((old, new))
    return tuple(changes)


CODE_CHANGES = load_code_changes(Path(__file__).with_name("verified_code_changes.json"))
VENUE_SUFFIXES = {"SSE": ".SH", "SZSE": ".SZ"}


def suspension_conflict(day: date, symbol: str, daily: dict, suspension: dict) -> dict | None:
    reviewed = SUSPENSION_CONFLICTS.get((day.isoformat(), symbol))
    if (reviewed and reviewed.get("resolution") != VERIFIED_FULL_DAY_HALT
            and reviewed["daily_sha256"] == digest(daily)
            and reviewed["suspension_sha256"] == digest(suspension)):
        return reviewed
    return None


def _load_suspension_conflicts() -> dict:
    path = Path(__file__).with_name("verified_suspension_conflicts.json")
    entries = {}
    for item in json.loads(path.read_bytes()):
        key = (date.fromisoformat(item["trade_date"]).isoformat(), code_of(item["ts_code"]))
        if (key in entries or item["resolution"] not in {
                "retain_observed_daily_bar_block_opening_eligibility", "retain_observed_daily_bar_verified_intraday_halt",
                VERIFIED_FULL_DAY_HALT,
        } or not all(re.fullmatch(r"[a-f0-9]{64}", item[field]) for field in ("daily_sha256", "suspension_sha256"))
                or ("resumption_sha256" in item and not re.fullmatch(r"[a-f0-9]{64}", item["resumption_sha256"]))
                or not all(item[field].startswith("https://") for field in ("opening_notice", "intraday_record"))):
            raise EvidenceError("Invalid reviewed suspension conflict")
        if item["resolution"] == VERIFIED_FULL_DAY_HALT and (
            item["daily_sha256"] != digest({}) or not item.get("resumption_sha256")
            or not item.get("daily_receipt_sha256")
            or not all(re.fullmatch(r"[a-f0-9]{64}", value) for value in item["daily_receipt_sha256"])
        ):
            raise EvidenceError("Incomplete evidence for reviewed full-day suspension")
        entries[key] = item
    return entries


SUSPENSION_CONFLICTS = _load_suspension_conflicts()


def _load_unbounded_sessions() -> dict:
    path = Path(__file__).with_name("verified_unbounded_sessions.json")
    entries = {}
    for item in json.loads(path.read_bytes()):
        key = date.fromisoformat(item["trade_date"]), code_of(item["ts_code"])
        if (key in entries or not isinstance(item["suspended_at_open"], bool)
                or not isinstance(item.get("block_opening", False), bool)
                or not isinstance(item.get("legacy_catalog_placeholder", False), bool)
                or (item.get("legacy_catalog_placeholder") and "suspension_sha256" not in item)
                or ("suspension_sha256" in item and not re.fullmatch(r"[a-f0-9]{64}", item["suspension_sha256"]))
                or not all(re.fullmatch(r"[a-f0-9]{64}", item[field]) for field in ("daily_sha256", "limit_sha256"))
                or not all(item[field].startswith("https://") for field in ("limit_notice", "opening_notice"))):
            raise EvidenceError("Invalid verified unbounded session")
        entries[key] = item
    return entries


UNBOUNDED_SESSIONS = _load_unbounded_sessions()


def historical_code(symbol: str, day: date) -> str:
    for old, new, effective, _, _ in CODE_CHANGES:
        if symbol in (old, new):
            return old if day < effective else new
    return symbol


@dataclass(frozen=True)
class LaggedMembership:
    snapshot_date: date
    snapshot_sha256: str
    source_member_count: int
    delisted: tuple[tuple[str, date], ...] = ()
    forward_changes: tuple[tuple[str, str, date, str, str], ...] = ()
    published_at: None = None


@dataclass(frozen=True)
class IndexRelease:
    index_code: str
    snapshot_date: date
    effective_from: date
    valid_through: date
    published_at: datetime
    snapshot_sha256: str
    source_ref: str


def read_index_evidence(path: Path | None) -> tuple[IndexRelease, ...]:
    if path is None:
        return ()
    document = json.loads(path.read_bytes())
    if not isinstance(document, list):
        raise EvidenceError("Index evidence must be a JSON list")
    releases = []
    for row in document:
        if not isinstance(row, dict) or not {
            "index_code", "snapshot_date", "effective_from", "valid_through", "published_at", "snapshot_sha256", "source_ref",
        }.issubset(row):
            raise EvidenceError("Incomplete index publication evidence")
        stamp = row["published_at"]
        if not isinstance(stamp, str) or len(stamp) <= 10:
            raise EvidenceError("Index publication clock must include an explicit offset")
        published = datetime.fromisoformat(stamp)
        if published.utcoffset() is None:
            raise EvidenceError("Index publication clock must include an explicit offset")
        release = IndexRelease(row["index_code"], vendor_day(row["snapshot_date"]), vendor_day(row["effective_from"]),
                               vendor_day(row["valid_through"]), published.astimezone(SHANGHAI),
                               row["snapshot_sha256"], row["source_ref"])
        if (release.index_code not in INDEX_CODES or release.valid_through < release.effective_from
                or release.snapshot_date > release.effective_from
                or not isinstance(release.source_ref, str) or not release.source_ref.strip()
                or not re.fullmatch(r"[0-9a-f]{64}", release.snapshot_sha256)):
            raise EvidenceError("Invalid index release evidence")
        releases.append(release)
    if len(set(releases)) != len(releases):
        raise EvidenceError("Duplicate index release evidence")
    return tuple(releases)


def listing_chunks(archive: Archive) -> tuple[list[Chunk], list[Chunk]]:
    requests, leaves = [], []
    for status in ("L", "D", "P"):
        whole_market = chunk("stock_basic", list_status=status)
        requests.append(whole_market)
        receipt = archive.get(whole_market)
        if receipt is not None and receipt.truncated:
            split = [chunk("stock_basic", list_status=status, exchange=venue) for venue in VENUE_SUFFIXES]
            requests.extend(split)
            leaves.extend(split)
        else:
            leaves.append(whole_market)
    return requests, leaves


def membership_chunks(first: date, last: date, releases: tuple[IndexRelease, ...]) -> list[Chunk]:
    default_months = month_windows(first.replace(day=1) - timedelta(days=1), last)
    all_months = {(index, start, end) for start, end in default_months for index in INDEX_CODES}
    for release in releases:
        if release.effective_from <= last and release.valid_through >= first:
            all_months.update((release.index_code, start, end)
                              for start, end in month_windows(release.snapshot_date, release.snapshot_date))
    return [chunk("index_weight", index_code=index, start_date=compact(start), end_date=compact(end))
            for index, start, end in sorted(all_months)]


def index_inventory(archive: Archive, items: list[Chunk]) -> tuple[dict, list[dict]]:
    snapshots = {}
    inventory = []
    for item in items:
        receipt = archive.get(item)
        if receipt is None or not receipt.usable:
            continue
        params = dict(item.args)
        first, last = vendor_day(params["start_date"]), vendor_day(params["end_date"])
        index = params["index_code"]
        by_day = defaultdict(dict)
        for row in receipt.rows("index_code", "trade_date", "con_code", "weight"):
            day = vendor_day(row["trade_date"])
            symbol, weight = code_of(row["con_code"]), number(row["weight"])
            if row["index_code"] != index or not first <= day <= last or symbol in by_day[day] or weight is None or weight <= 0:
                raise EvidenceError("Malformed, misdated or duplicate constituent row")
            by_day[day][symbol] = weight
        for day, weights in sorted(by_day.items()):
            fingerprint = digest(sorted(weights.items()))
            early_bj = sum(code.endswith(".BJ") for code in weights) if day < BSE_FIRST_SESSION else 0
            complete = (len(weights) == INDEX_SIZE[index] and math.isclose(sum(weights.values()), 100, abs_tol=0.5)
                        and all(code.endswith((".SH", ".SZ")) for code in weights))
            inventory.append({"index_code": index, "snapshot_date": day.isoformat(), "members": len(weights),
                              "weight_sum": round(sum(weights.values()), 6), "snapshot_sha256": fingerprint,
                              "pre_opening_bse_labels": early_bj, "complete_candidate": complete})
            if complete:
                snapshots[(index, day)] = (fingerprint, weights)
    return snapshots, inventory


def earlier_cached_membership(
    archive: Archive, previous_month_end: date, snapshots: dict, calendar: tuple[date, ...],
) -> tuple[list[Chunk], dict, list[dict], tuple[date, ...]]:
    """Resolve older archived snapshots when the immediate prior month is incomplete."""
    missing = {index for index in INDEX_CODES if (index, previous_month_end) not in snapshots}
    requests, found, candidates = [], {}, []
    trading_dates = set(calendar)
    if not missing:
        return requests, found, candidates, calendar
    earlier_end = previous_month_end.replace(day=1) - timedelta(days=1)
    for first, last in reversed(tuple(month_windows(date(1990, 1, 1), earlier_end))):
        for index in sorted(missing):
            part = chunk("index_weight", index_code=index, start_date=compact(first), end_date=compact(last))
            inventory, detail = index_inventory(archive, [part])
            if not inventory:
                continue
            covered = min(calendar) <= last < max(calendar)
            if not covered:
                next_week = last + timedelta(days=10)
                requests.append(calendar_chunk(first, next_week))
                older = read_calendar(archive, first, next_week)
                if older is None:
                    # Verify the newer archived candidate before considering any older one.
                    missing.remove(index)
                    continue
                trading_dates.update(older)
            actual_end = max((day for day in trading_dates if first <= day <= last), default=None)
            if (index, actual_end) in inventory:
                found[index, actual_end] = inventory[index, actual_end]
                candidates.extend(detail)
                missing.remove(index)
        if not missing:
            break
    return list(dict.fromkeys(requests)), found, candidates, tuple(sorted(trading_dates))


def membership_by_session(
    sessions: tuple[date, ...], releases: tuple[IndexRelease, ...], inventory: dict, *,
    tier: str = OFFICIAL_MEMBERSHIP, calendar: tuple[date, ...] = (), delist_dates: dict[str, date] | None = None,
) -> tuple[dict, list]:
    result, issues = {}, []
    delist_dates = {} if delist_dates is None else delist_dates
    month_ends = {day.replace(day=1): day for day in sorted(calendar)}
    for month, day in tuple(month_ends.items()):
        if not any(later.replace(day=1) > month for later in calendar):
            del month_ends[month]
    for day in sessions:
        cutoff = datetime.combine(day, time(9, 15), SHANGHAI)
        accepted = {}
        for index in INDEX_CODES:
            if tier == MONTHLY_PROXY:
                month = day.replace(day=1)
                prior = [stamp for code, stamp in inventory
                         if code == index and stamp < month and stamp == month_ends.get(stamp.replace(day=1))]
                if not prior:
                    issues.append({"date": day.isoformat(), "index_code": index, "reason": "missing_lagged_month_end"})
                    continue
                stamp = max(prior)
                checksum, weights = inventory[index, stamp]
                canonical = {historical_code(code, day): weight for code, weight in weights.items()}
                if len(canonical) != len(weights):
                    issues.append({"date": day.isoformat(), "index_code": index, "reason": "duplicate_security_in_snapshot"})
                    continue
                delisted = tuple(sorted((code, delist_dates[code]) for code in canonical
                                        if code in delist_dates and day >= delist_dates[code]))
                for code, _ in delisted:
                    del canonical[code]
                # Historical exports can label the previous month-end with the later ticker.
                # The effective date still controls both the reconstructed code and its audit.
                forward = tuple((old, new, effective, source, old if old in weights else new)
                                for old, new, effective, _, source in CODE_CHANGES
                                if stamp < effective <= day and (old in weights or new in weights) and new in canonical)
                if len(canonical) + len(delisted) != len(weights):
                    raise EvidenceError("Lagged membership does not conserve source constituents")
                if not canonical:
                    issues.append({"date": day.isoformat(), "index_code": index, "reason": "empty_active_lagged_index"})
                    continue
                accepted[index] = (LaggedMembership(stamp, checksum, len(weights), delisted, forward), canonical)
                continue
            candidates = [release for release in releases if release.index_code == index
                          and release.effective_from <= day <= release.valid_through and release.published_at < cutoff]
            if len(candidates) != 1:
                issues.append({"date": day.isoformat(), "index_code": index,
                               "reason": "missing_pit_release" if not candidates else "overlapping_pit_releases"})
                continue
            release = candidates[0]
            snapshot = inventory.get((index, release.snapshot_date))
            if snapshot is None or snapshot[0] != release.snapshot_sha256:
                issues.append({"date": day.isoformat(), "index_code": index, "reason": "unverified_snapshot_digest"})
                continue
            accepted[index] = (release, snapshot[1])
        if len(accepted) == len(INDEX_CODES):
            result[day] = accepted
    return result, issues


def lagged_membership_audit(membership: dict) -> dict:
    exclusions, transitions, conservation = {}, {}, []
    for day, indices in sorted(membership.items()):
        for index, (release, active) in sorted(indices.items()):
            if not isinstance(release, LaggedMembership):
                continue
            excluded = {code for code, _ in release.delisted}
            if (len(excluded) != len(release.delisted) or excluded.intersection(active)
                    or len(active) + len(excluded) != release.source_member_count):
                raise EvidenceError("Lagged membership audit does not conserve source constituents")
            conservation.append({"trade_date": day.isoformat(), "index_code": index,
                                 "source_snapshot_date": release.snapshot_date.isoformat(),
                                 "source_snapshot_member_count": release.source_member_count,
                                 "active_member_count": len(active), "delisted_excluded_count": len(excluded)})
            for code, delisted in release.delisted:
                entry = exclusions.setdefault((index, code, delisted), {
                    "index_code": index, "ts_code": code, "delist_date": delisted.isoformat(),
                    "first_excluded_session": day.isoformat(), "excluded_sessions": 0,
                })
                entry["excluded_sessions"] += 1
            for old, new, effective, source, archived_code in release.forward_changes:
                entry = transitions.setdefault((index, old, new), {
                    "index_code": index, "old_code": old, "new_code": new, "effective_date": effective.isoformat(),
                    "source_snapshot_code": archived_code, "source_ref": source, "first_switched_session": day.isoformat(),
                    "switched_sessions": 0,
                })
                entry["switched_sessions"] += 1
    return {"mid_month_delisted_exclusions": list(exclusions.values()),
            "mid_month_code_transitions": list(transitions.values()), "membership_conservation": conservation}


def member_codes(day: dict) -> set[str]:
    return set().union(*(weights for _, weights in day.values()))


def _by_symbol(archive: Archive, part: Chunk, day: date, symbols: set[str] | None, api: str) -> dict[str, dict]:
    receipt = archive.get(part)
    return _market_symbols([receipt], day, symbols, api) if receipt is not None and receipt.usable else {}


def _market_symbols(
    receipts: list[Receipt], day: date, symbols: set[str] | None, api: str,
    *, daily_rows: dict[str, dict] | None = None, daily_receipts: tuple[str, ...] = (),
    resolved: list[dict] | None = None,
) -> dict[str, dict]:
    result = {}
    for row in (row for receipt in receipts for row in receipt.rows("ts_code", "trade_date", allow_truncated=True)):
        symbol = code_of(row["ts_code"])
        if vendor_day(row["trade_date"]) != day:
            raise EvidenceError(f"Misdated {api} response")
        if not symbol.endswith((".SH", ".SZ")) or (symbols is not None and symbol not in symbols):
            continue
        if symbol in result:
            previous = result[symbol]
            if previous == row:
                continue
            # Different partial intraday notices must never establish a full suspension.
            if api == "suspend_d":
                # A resumption record can coexist with a separate, timed intraday halt.
                if {previous.get("suspend_type"), row.get("suspend_type")} == {"R", "S"}:
                    halt, resumption = (row, previous) if row["suspend_type"] == "S" else (previous, row)
                    daily = (daily_rows or {}).get(symbol, {})
                    reviewed = SUSPENSION_CONFLICTS.get((day.isoformat(), symbol))
                    if (reviewed and reviewed["suspension_sha256"] == digest(halt)
                            and reviewed.get("resumption_sha256") == digest(resumption)
                            and reviewed["daily_sha256"] == digest(daily)):
                        if reviewed["resolution"] == VERIFIED_FULL_DAY_HALT:
                            if (daily_rows is not None and not daily and _full_suspension(halt)
                                    and tuple(reviewed["daily_receipt_sha256"]) == daily_receipts):
                                result[symbol] = halt
                                if resolved is not None:
                                    resolved.append(reviewed)
                                continue
                        elif _traded_daily(daily):
                            result[symbol] = halt
                            continue
                    if _intraday_halt(halt) is not None:
                        result[symbol] = halt
                        continue
                partial_previous, partial_current = _intraday_halt(previous), _intraday_halt(row)
                if partial_previous is not None and partial_current is not None:
                    if partial_current and not partial_previous:
                        result[symbol] = row
                    continue
            raise EvidenceError(f"Conflicting {api} rows for one session and symbol")
        result[symbol] = row
    return result


def _full_suspension(row: dict) -> bool:
    timing = str(row.get("suspend_timing") or "").strip()
    if row.get("suspend_type") in FULL_HALT_MARKS or timing in FULL_HALT_MARKS:
        return True
    if row.get("suspend_type") != "S" or "suspend_timing" not in row:
        return False
    if not timing:
        return True
    intervals = _halt_intervals(timing)
    return bool(intervals) and all(any(start <= minute < end for start, end in intervals)
                                   for minute in (*range(570, 690), *range(780, 900)))


def _halt_intervals(timing: str) -> list[tuple[int, int]]:
    intervals = []
    for part in re.split(r"[,，;；、]+", timing):
        match = HALT_INTERVAL.fullmatch(part.strip())
        if match is None:
            return []
        h1, m1, h2, m2 = map(int, match.groups())
        start, end = h1 * 60 + m1, h2 * 60 + m2
        if start >= end:
            return []
        intervals.append((start, end))
    return intervals


def _intraday_halt(row: dict) -> bool | None:
    """Return whether an explicitly partial halt blocks the open, or None without partial evidence."""
    if not row or _full_suspension(row):
        return None
    kind = str(row.get("suspend_type") or "").strip()
    timing = str(row.get("suspend_timing") or "").strip()
    if not timing:
        if not kind or kind == "S":
            return None
        return kind.removesuffix("停牌") in {"上午", "半日", "半天"}
    half = timing.removesuffix("停牌")
    if half in HALF_HALT_MARKS:
        return half != "下午"
    intervals = _halt_intervals(timing)
    if intervals:
        return any(start <= 570 < end for start, end in intervals)
    instant = re.fullmatch(r"([01]?[0-9]|2[0-3]):([0-5][0-9])", timing)
    if instant:
        return int(instant[1]) * 60 + int(instant[2]) <= 570
    return True  # A timed halt with an uncertain start cannot establish opening eligibility.


def _traded_daily(row: dict) -> bool:
    volume = number(row.get("vol"))
    prices = [number(row.get(field)) for field in PRICE_FIELDS[:4]]
    if volume is None or volume <= 0 or any(value is None or value <= 0 for value in prices):
        return False
    opening, high, low, close = prices
    return low <= min(opening, close) <= max(opening, close) <= high


def _registration_ipo_sessions(symbol: str, listed: date, calendar: tuple[date, ...]) -> tuple[date, ...]:
    if not any(symbol.startswith(prefixes) and symbol.endswith(venue) and listed >= effective
               for prefixes, venue, effective in REGISTRATION_IPO):
        return ()
    offset = bisect_left(calendar, listed)
    if offset >= len(calendar) or calendar[offset] != listed:
        return ()
    return calendar[offset:offset + 5]


def _board_prices(row: dict) -> tuple[float | None, float | None]:
    up, down = number(row.get("up_limit")), number(row.get("down_limit"))
    if (up, down) in NO_BOARD_PAIRS:
        # The provider emits this exact pair on sessions without exchange price limits.
        # The session still needs independent evidence to qualify as unbounded.
        return None, None
    return (up, down) if up is not None and down is not None and 0 < down < up else (None, None)


def _market_day(
    archive: Archive, day: date, symbols: set[str], *, full_market: bool = False, audit: dict | None = None,
) -> tuple[list[Chunk], dict]:
    bulk = {api: daily_chunk(api, day) for api in DAILY_APIS}
    parts, feeds = [], {}
    changed = {code for old, new, _, _, _ in CODE_CHANGES for code in (old, new) if {old, new} & symbols}
    requested = None if full_market else symbols | changed
    for api, part in bulk.items():
        if full_market:
            pages, receipts = paged_chunks(archive, part)
        else:
            receipt = archive.get(part)
            pages, receipts = [part], [receipt] if receipt is not None and receipt.usable else None
        parts.extend(pages)
        feeds[api] = receipts
    records = {api: _market_symbols(receipts, day, requested, api) if receipts else {}
               for api, receipts in feeds.items() if api != "suspend_d"}
    verified_halts = []
    records["suspend_d"] = (_market_symbols(
        feeds["suspend_d"], day, requested, "suspend_d",
        daily_rows=records["daily"] if feeds["daily"] else None,
        daily_receipts=tuple(receipt.response_sha256 for receipt in feeds["daily"] or ()),
        resolved=verified_halts,
    ) if feeds["suspend_d"] else {})
    duplicates = _deduplicate_codes(day, records)
    suspension_aliases = _canonicalize_suspension_codes(day, records["suspend_d"])
    if audit is not None:
        audit["code_changes"] = duplicates
        if verified_halts:
            audit["reviewed_full_day_halt_conflicts"] = verified_halts
        if suspension_aliases:
            audit["relabelled_suspension_notices"] = suspension_aliases
        audit["unverified_code_changes"] = code_change_candidates(day, records) if full_market else []
        audit["bj_excluded"] = {
            api: sum(str(row["ts_code"]).endswith(".BJ") for receipt in receipts
                     for row in receipt.rows("ts_code", allow_truncated=True))
            for api, receipts in feeds.items() if receipts
        }
        audit["incomplete_market_feeds"] = [api for api, receipts in feeds.items() if receipts is None]
    for api in ("suspend_d", "daily", "adj_factor", "daily_basic", "stk_limit"):
        receipt = archive.get(bulk[api])
        if receipt is None or receipt.status == "permission_denied" or (full_market and not feeds[api]):
            continue
        if full_market and (not feeds["daily"] or not feeds["suspend_d"]):
            continue
        # An independently verified full-day suspension accounts for an absent daily bar.
        if api == "suspend_d":
            targets = symbols if receipt.truncated else symbols - records["daily"].keys()
        else:
            targets = symbols - {
                code for code, row in records["suspend_d"].items()
                if _full_suspension(row) and not suspension_conflict(day, code, records["daily"].get(code, {}), row)
            }
        for symbol in sorted(set(targets) - records[api].keys()):
            leaf = daily_chunk(api, day, symbol)
            parts.append(leaf)
            records[api].update(_by_symbol(archive, leaf, day, {symbol}, api))
    return parts, records


def _canonicalize_suspension_codes(day: date, notices: dict[str, dict]) -> list[dict]:
    """A dated suspension can be backfilled under a verified later ticker."""
    audit = []
    for old, new, effective, _, source in CODE_CHANGES:
        active, alias = (old, new) if day < effective else (new, old)
        if alias not in notices:
            continue
        raw = notices[alias]
        normalized = {**raw, "ts_code": active}
        if active in notices and notices[active] != normalized:
            raise EvidenceError(f"Verified code aliases carry conflicting suspension notices on {day.isoformat()}")
        notices[active] = normalized
        del notices[alias]
        audit.append({"trade_date": day.isoformat(), "kept": active, "reported_as": alias,
                      "source_ref": source, "suspension_sha256": digest(raw)})
    return audit


def _deduplicate_codes(day: date, records: dict) -> list[dict]:
    audit = []
    daily = records["daily"]
    for old, new, effective, _, source in CODE_CHANGES:
        kept, duplicate = (old, new) if day < effective else (new, old)
        if kept not in daily or duplicate not in daily:
            continue
        fields = (*PRICE_FIELDS, "vol", "amount")
        left = tuple(number(daily[kept].get(field)) for field in fields)
        right = tuple(number(daily[duplicate].get(field)) for field in fields)
        if left != right or None in left:
            raise EvidenceError("Inconsistent daily prices for an officially renamed code")
        audit.append({"trade_date": day.isoformat(), "kept": kept, "excluded": duplicate,
                      "effective": effective.isoformat(), "source_ref": source,
                      "daily_row_sha256": digest(daily[duplicate])})
        for api, rows in records.items():
            old_row = rows.pop(duplicate, None)
            if old_row is None:
                continue
            if kept not in rows and api in {"adj_factor", "daily_basic"}:
                rows[kept] = {**old_row, "ts_code": kept}
                audit[-1].setdefault("relabelled_sources", []).append(api)
            if (api == "stk_limit" and left[-2] > 0 and left[-1] > 0
                    and _board_prices(rows.get(kept, {}))[0] is None and _board_prices(old_row)[0] is not None):
                rows[kept] = {**old_row, "ts_code": kept}
                audit[-1].setdefault("relabelled_sources", []).append(api)
                audit[-1]["relabelled_stk_limit_sha256"] = digest(old_row)
    return audit


def code_change_candidates(day: date, records: dict) -> list[dict]:
    """Flag matching traded bars when exactly one code has evidence of both limits."""
    groups = defaultdict(list)
    for code, row in records["daily"].items():
        bar = tuple(number(row.get(key)) for key in (*PRICE_FIELDS, "vol", "amount"))
        if None not in bar and bar[-2] > 0 and bar[-1] > 0:
            groups[bar].append(code)
    results = []
    for codes in groups.values():
        if len(codes) < 2:
            continue
        bounded, missing = [], []
        for code in sorted(codes):
            up, _ = _board_prices(records["stk_limit"].get(code, {}))
            (bounded if up is not None else missing).append(code)
        for backed in bounded:
            for unmatched in missing:
                results.append({
                    "trade_date": day.isoformat(), "code_with_boards": backed, "code_without_boards": unmatched,
                    "daily_sha256": {code: digest(records["daily"][code]) for code in (backed, unmatched)},
                    "status": "requires_verification",
                })
    return results


def namechange_chunks(archive: Archive, last: date, *, shared: bool = False) -> tuple[list[Chunk], list[Chunk]]:
    requests, leaves = [], []

    def visit(first: date, end: date) -> None:
        item = chunk("namechange", start_date=compact(first), end_date=compact(end))
        requests.append(item)
        reply = archive.get(item)
        if reply and (reply.truncated or len(reply.items) >= 2000) and first < end:
            pivot = first + (end - first) // 2
            visit(first, pivot)
            visit(pivot + timedelta(days=1), end)
        else:
            leaves.append(item)

    last = next(month_windows(last, last))[1]
    for year in range(1990, last.year + 1):
        first, end = date(year, 1, 1), min(date(year, 12, 31), last)
        jan_end = date(2016, 1, 31)
        if shared and year == 2016 and end > jan_end and archive.get(
            chunk("namechange", start_date=compact(first), end_date=compact(jan_end))
        ) is not None:
            visit(first, jan_end)
            first = jan_end + timedelta(days=1)
        visit(first, end)
    return requests, leaves


def daily_requests(
    archive: Archive, membership: dict, *, full_market: bool = False, shared_names: bool = False,
) -> list[Chunk]:
    requests, codes = [], set()
    for day, membership_today in membership.items():
        active = member_codes(membership_today)
        codes.update(active)
        try:
            requests.extend(_market_day(archive, day, active, full_market=full_market)[0])
        except EvidenceError:
            if not full_market:
                raise
            # Finish archiving bulk receipts. Monthly admission still checks the conflicting rows.
            for api in DAILY_APIS:
                requests.extend(paged_chunks(archive, daily_chunk(api, day))[0])
        if full_market:
            requests.append(daily_chunk("stock_st", day))
    if shared_names:
        return requests
    if full_market:
        requests.extend(namechange_chunks(archive, max(membership))[0])
    else:
        requests.extend(chunk("namechange", ts_code=symbol) for symbol in sorted(codes))
    return requests


def _read_listings(archive: Archive, outputs: dict, issues: Counter, audit: Counter) -> dict:
    listings = {}
    _, leaves = listing_chunks(archive)
    for part in leaves:
        reply = archive.get(part)
        params = dict(part.args)
        status = params["list_status"]
        if reply is None or not reply.usable:
            issues[f"incomplete_stock_basic_{status}"] += 1
            continue
        for row in reply.rows("ts_code", "symbol", "name", "exchange", "market", "list_status", "list_date", "delist_date"):
            if isinstance(row["ts_code"], str) and re.fullmatch(r"T[0-9]{6}[.](SH|SZ)", row["ts_code"]):
                audit["instruments_temporary_codes_excluded"] += 1
                continue
            symbol = code_of(row["ts_code"])
            if symbol.endswith(".BJ"):
                audit["instruments_bj_excluded"] += 1
                continue
            row = dict(row)
            if VENUE_SUFFIXES.get(row["exchange"]) != symbol[-3:]:
                raise EvidenceError("Instrument exchange disagrees with security code")
            if row["list_status"] != status or symbol in listings or (
                "exchange" in params and row["exchange"] != params["exchange"]
            ):
                raise EvidenceError("Conflicting instrument status")
            row["list_date"] = vendor_day(row["list_date"])
            row["delist_date"] = optional_day(row["delist_date"])
            listings[symbol] = row
    for old, new, effective, old_name, source in CODE_CHANGES:
        if new in listings and old not in listings:
            listings[old] = {**listings[new], "ts_code": old, "symbol": old[:6], "name": old_name, "code_change_source_ref": source}
            audit["historical_alias_instruments"] += 1
        if old in listings:
            listings[old]["code_valid_through"] = effective - timedelta(days=1)
            listings[old]["code_change_source_ref"] = source
        if new in listings:
            listings[new]["code_valid_from"] = effective
            listings[new]["code_change_source_ref"] = source
    outputs["instruments_all"] = list(listings.values())
    return listings


def archived_delist_dates(archive: Archive) -> dict[str, date]:
    listings = _read_listings(archive, {}, Counter(), Counter())
    return {code: row["delist_date"] for code, row in listings.items() if row["delist_date"] is not None}


def _name_history(archive: Archive, symbols: set[str], bulk: list[Chunk] | None = None, *,
                  reviewed_exclusions: list[dict] | None = None) -> dict:
    histories = defaultdict(list)
    parts = bulk if bulk is not None else [chunk("namechange", ts_code=symbol) for symbol in sorted(symbols)]
    for part in parts:
        receipt = archive.get(part)
        if receipt is None or not receipt.usable:
            continue
        params = dict(part.args)
        for row in receipt.rows("ts_code", "name", "start_date", "end_date", "ann_date"):
            if bulk is not None and (excluded := verified_non_equity_name(row, receipt.response_sha256)):
                if reviewed_exclusions is not None:
                    reviewed_exclusions.append(excluded)
                continue
            source_code = code_of(row["ts_code"])
            if ("ts_code" in params and source_code != params["ts_code"]
                    or not isinstance(row["name"], str) or not row["name"].strip()):
                raise EvidenceError("Invalid name interval")
            start = optional_day(row["start_date"])
            announced = optional_day(row["ann_date"])
            if start is None:
                continue
            symbol = historical_code(source_code, start) if bulk is not None else source_code
            if symbol not in symbols:
                continue
            if bulk is not None and (announced is None
                    or not vendor_day(params["start_date"]) <= announced <= vendor_day(params["end_date"])):
                raise EvidenceError("Name change response escapes its requested announcement window")
            end = optional_day(row["end_date"])
            if end is not None and end < start:
                continue  # Malformed interval cannot supply historical name evidence.
            histories[symbol].append((start, end, announced, row["name"], row.get("change_reason")))
    return histories


def _st_row(symbol: str, day: date, history: list) -> dict | None:
    intervals = [(start, announced, name, reason) for start, end, announced, name, reason in history
                 if start <= day and (end is None or day <= end)]
    if not intervals:
        return None
    latest = max(start for start, _, _, _ in intervals)
    candidates = [(announced, name, reason) for start, announced, name, reason in intervals if start == latest]
    if any(announced is None or announced >= day for announced, _, _ in candidates):
        return None
    names = {(name, reason) for _, name, reason in candidates}
    if len(names) != 1:
        return None
    name, reason = names.pop()
    is_st = bool(ST_MARK.match(name))
    return {"ts_code": symbol, "trade_date": day, "is_st": is_st,
            "st_reason": reason if is_st else None, "name_asof": name, "status_source": "namechange"}


def _bar_row(key: dict, daily: dict, factor: dict, suspended: bool) -> dict | None:
    prices = {name: number(daily.get(name)) for name in PRICE_FIELDS}
    adj = number(factor.get("adj_factor"))
    volume, amount = number(daily.get("vol")), number(daily.get("amount"))
    if suspended:
        return {**key, **dict.fromkeys(PRICE_FIELDS), "adj_factor": adj if adj and adj > 0 else None,
                "vol": None, "amount": None, "is_suspended": True}
    if (any(value is None or value <= 0 for value in prices.values()) or adj is None or adj <= 0
            or volume is None or volume < 0 or amount is None or amount < 0):
        return None
    if (prices["high"] < max(prices["open"], prices["close"], prices["low"])
            or prices["low"] > min(prices["open"], prices["close"])):
        raise EvidenceError("Invalid raw daily OHLC bounds")
    return {**key, **prices, "adj_factor": adj, "vol": volume * 100, "amount": amount * 1000, "is_suspended": False}


def build_daily_rows(
    archive: Archive, membership: dict, *, ranking_anchor: date | None = None, shared_names: list[Chunk] | None = None,
    calendar: tuple[date, ...] = (),
) -> tuple[dict, Counter, list[dict], dict]:
    outputs = {name: [] for name in ("instruments_all", "pit_index_members", "raw_daily_bars", "daily_basic",
                                    "daily_stk_limit", "pit_st_status")}
    issues = Counter()
    detail = []
    symbols = set().union(*(member_codes(today) for today in membership.values()))
    intake = Counter()
    listings = _read_listings(archive, outputs, issues, intake)
    ipo_sessions = {code: sessions for code, listing in listings.items()
                    if (sessions := _registration_ipo_sessions(code, listing["list_date"], calendar))}
    previous_sessions = dict(zip(calendar[1:], calendar[:-1], strict=True))
    full_market = ranking_anchor is not None
    name_leaves = shared_names
    if full_market and name_leaves is None:
        name_leaves = namechange_chunks(archive, max(membership))[1]
    if name_leaves is not None:
        issues["incomplete_namechange_windows"] += sum(
            (receipt := archive.get(part)) is None or not receipt.usable or len(receipt.items) >= 2000
            for part in name_leaves
        )
    non_equity_names = []
    name_history = _name_history(archive, symbols, name_leaves, reviewed_exclusions=non_equity_names)
    if ranking_anchor is not None:
        anchor_records = {}
        for api in ("daily", "daily_basic"):
            _, receipts = paged_chunks(archive, daily_chunk(api, ranking_anchor))
            anchor_records[api] = _market_symbols(receipts, ranking_anchor, None, api) if receipts else {}
        if not all(anchor_records.values()):
            issues["missing_previous_month_market_cap"] += 1
        _deduplicate_codes(ranking_anchor, anchor_records)
        # Daily basic has a market cap only when the provider has a usable snapshot for that code.
        outputs["daily_basic"].extend(_basic_row(code, ranking_anchor, values)
                                      for code, values in sorted(anchor_records["daily_basic"].items())
                                      if code in listings and _eligible(listings[code], ranking_anchor))
    for day, today in membership.items():
        scoped = member_codes(today)
        cleanup = {}
        parts, records = _market_day(archive, day, scoped, full_market=full_market, audit=cleanup)
        rule_boards = reviewed_rule_boards(archive, day, previous_sessions.get(day), records, ipo_sessions)
        if rule_boards:
            cleanup["verified_rule_board_reconstructions"] = list(rule_boards.values())
        audit = Counter()
        trading_codes = scoped
        verified_unbounded = {}
        ipo_unbounded = {}
        partial_halts = {}
        for symbol, daily in records["daily"].items():
            listing = listings.get(symbol)
            if listing is None or not _eligible(listing, day):
                continue
            bounds = records["stk_limit"].get(symbol, {})
            notice = records["suspend_d"].get(symbol, {})
            if notice and _traded_daily(daily) and (at_open := _intraday_halt(notice)) is not None:
                partial_halts[symbol] = at_open
                cleanup.setdefault("observed_intraday_halts", []).append({
                    "trade_date": day.isoformat(), "ts_code": symbol,
                    "resolution": "retain_observed_daily_bar_intraday_halt",
                    "suspend_type": notice.get("suspend_type"), "suspend_timing": notice.get("suspend_timing"),
                    "suspended_at_open": at_open, "daily_sha256": digest(daily), "suspension_sha256": digest(notice),
                })
            evidence = UNBOUNDED_SESSIONS.get((day, symbol))
            if evidence is None:
                sessions = ipo_sessions.get(symbol, ())
                if (day in sessions and "stk_limit" not in cleanup["incomplete_market_feeds"]
                        and _board_prices(bounds)[0] is None):
                    ipo_unbounded[symbol] = {
                        "trade_date": day.isoformat(), "ts_code": symbol, "list_date": sessions[0].isoformat(),
                        "listing_session": sessions.index(day) + 1, "daily_sha256": digest(daily),
                        "limit_sha256": digest(bounds), "suspended_at_open": True,
                    }
                    placeholder = (number(bounds.get("up_limit")), number(bounds.get("down_limit")))
                    if placeholder in NO_BOARD_PAIRS:
                        ipo_unbounded[symbol]["provider_no_board_pair"] = list(placeholder)
                continue
            if (digest(daily) != evidence["daily_sha256"]
                    or digest(bounds) != evidence["limit_sha256"]
                    or ("suspension_sha256" in evidence and digest(notice) != evidence["suspension_sha256"])):
                raise EvidenceError("Raw rows differ from the verified unbounded session")
            verified_unbounded[symbol] = evidence
        if verified_unbounded:
            cleanup["verified_unbounded_sessions"] = [verified_unbounded[code] for code in sorted(verified_unbounded)]
        if ipo_unbounded:
            cleanup["ipo_unbounded_sessions"] = [ipo_unbounded[code] for code in sorted(ipo_unbounded)]
        opening_stops = set(ipo_unbounded) | {code for code, at_open in partial_halts.items() if at_open}
        opening_stops.update(
            code for code, evidence in verified_unbounded.items()
            if evidence["suspended_at_open"] or evidence.get("block_opening", False)
        )
        if full_market:
            st_part = daily_chunk("stock_st", day)
            st_reply = archive.get(st_part)
            full_stops = {
                historical_code(symbol, day) for symbol, row in records["suspend_d"].items()
                if _full_suspension(row) and (
                    suspension_conflict(day, symbol, records["daily"].get(symbol, {}), row) or {}
                ).get("resolution") != "retain_observed_daily_bar_verified_intraday_halt"
            }
            trading_codes = scoped | records["daily"].keys() | full_stops
            opening_stops.update(full_stops)
            if st_reply is None or not st_reply.usable or not st_reply.items:
                audit["unavailable_market_st_status"] += 1
            else:
                stock_st = {historical_code(code, day): row
                            for code, row in _by_symbol(archive, st_part, day, None, "stock_st").items()}
                outputs["pit_st_status"].extend(_market_st_rows(listings, name_history, stock_st, opening_stops, day))
        for api in DAILY_APIS:
            part = next(part for part in parts if part.api == api)
            reply = archive.get(part)
            if (reply is None or reply.status == "permission_denied"
                    or (full_market and api in cleanup["incomplete_market_feeds"])):
                audit[f"unavailable_{api}"] += 1
        for index, (release, weights) in today.items():
            outputs["pit_index_members"].extend(
                {"index_code": index, "trade_date": day, "con_code": symbol,
                 "weight": weight, "source_asof": release.published_at, "source_snapshot_date": release.snapshot_date,
                 "snapshot_sha256": release.snapshot_sha256, "provenance_mode": "historical_reconstruction",
                 "membership_tier": MONTHLY_PROXY if isinstance(release, LaggedMembership) else OFFICIAL_MEMBERSHIP}
                for symbol, weight in sorted(weights.items())
            )
        coverage = Counter()
        coverage["sh_sz_ipo_unbounded_rows"] = len(ipo_unbounded)
        coverage["sh_sz_notice_unbounded_rows"] = len(verified_unbounded)
        missing_member_boards = set()
        for symbol in sorted(trading_codes):
            key = {"ts_code": symbol, "trade_date": day}
            listing = listings.get(symbol)
            if listing is None or not _eligible(listing, day):
                if symbol in scoped:
                    audit["unknown_or_ineligible_listing"] += 1
                coverage["unknown_or_ineligible_listing"] += 1
                continue
            daily = records["daily"].get(symbol, {})
            suspension = records["suspend_d"].get(symbol, {})
            full_stop = _full_suspension(suspension)
            if daily and full_stop:
                reviewed = suspension_conflict(day, symbol, daily, suspension)
                if reviewed:
                    # Keep trading observations for the day. Opening status above still follows
                    # the conservative full-stop evidence until the first halt time is settled.
                    full_stop = False
                    cleanup.setdefault("reviewed_suspension_conflicts", []).append(reviewed)
                elif _traded_daily(daily) or symbol in scoped:
                    audit["conflicting_suspension_and_bar"] += 1
                    cleanup.setdefault("unverified_suspension_conflict_codes", []).append(symbol)
            bar = _bar_row(key, daily, records["adj_factor"].get(symbol, {}), full_stop and not daily)
            if bar is None:
                coverage["missing_daily_or_adj_factor"] += 1
                if symbol in scoped:
                    audit["missing_daily_or_adj_factor"] += 1
            else:
                outputs["raw_daily_bars"].append(bar)
            basic = records["daily_basic"].get(symbol)
            if basic is not None:
                outputs["daily_basic"].append(_basic_row(symbol, day, basic))
            elif not full_stop and symbol in scoped:
                audit["missing_daily_basic"] += 1
            unbounded = symbol in verified_unbounded or symbol in ipo_unbounded
            reconstructed = rule_boards.get(symbol)
            if unbounded:
                up, down = None, None
            elif reconstructed:
                up, down = reconstructed["up_limit"], reconstructed["down_limit"]
            else:
                up, down = _board_prices(records["stk_limit"].get(symbol, {}))
            bounded = up is not None
            outputs["daily_stk_limit"].append({**key,
                                               "up_limit": up,
                                               "down_limit": down,
                                               "limit_status": "unbounded" if unbounded else "bounded" if bounded else "missing",
                                               "limit_source": "exchange_ipo_rule" if symbol in ipo_unbounded
                                               else "exchange_notice" if unbounded
                                               else "derived_rule" if reconstructed
                                               else "official" if bounded else None})
            if daily:
                coverage["sh_sz_daily_rows"] += 1
                coverage["sh_sz_matched_boards"] += int(bounded)
                if reconstructed:
                    coverage["sh_sz_rule_derived_boards"] += 1
                if unbounded:
                    coverage["sh_sz_verified_unbounded_rows"] += 1
            if not (bounded or unbounded or full_stop) and (symbol in scoped or daily):
                audit["missing_board_for_active_member" if symbol in scoped else "missing_board_for_other_traded_security"] += 1
                if symbol in scoped:
                    missing_member_boards.add(symbol)
                bounds = records["stk_limit"].get(symbol, {})
                cleanup.setdefault("missing_boards", []).append({
                    "ts_code": symbol, "active_member": symbol in scoped, "daily_sha256": digest(daily),
                    "limit_sha256": digest(bounds),
                })
            if not full_market:
                risk = _st_row(symbol, day, name_history.get(symbol, []))
                if risk is None:
                    audit["missing_pit_st_interval"] += 1
                else:
                    if symbol in opening_stops:
                        risk["is_suspended_at_open"] = True
                    outputs["pit_st_status"].append(risk)
        for candidate in cleanup["unverified_code_changes"]:
            candidate["blocks_member_board_acceptance"] = candidate["code_without_boards"] in missing_member_boards
        detail.append({"date": day.isoformat(), "members": len(scoped),
                       "issues": dict(+audit), "market_coverage": dict(coverage), **cleanup})
        issues.update(audit)
    intake_summary = dict(intake)
    if non_equity_names:
        intake_summary["verified_non_equity_name_rows"] = non_equity_names
    return outputs, +issues, detail, intake_summary


def _market_st_rows(listings: dict, history: dict, stock_st: dict, full_stops: set[str], day: date):
    # The opening view uses listing and effective notices independently of same-day bar availability.
    for symbol, listing in sorted(listings.items()):
        if not _eligible(listing, day):
            continue
        marked = stock_st.get(symbol)
        historical_name = _st_row(symbol, day, history.get(symbol, []))
        yield {"ts_code": symbol, "trade_date": day, "is_st": marked is not None,
               "st_reason": marked.get("type_name") if marked else None,
               "name_asof": marked.get("name") if marked else (historical_name or {}).get("name_asof"),
               "status_source": "stock_st", "is_suspended_at_open": symbol in full_stops}


def _eligible(listing: dict, day: date) -> bool:
    return (listing["list_date"] <= day
            and (listing["list_status"] != "D" or listing["delist_date"] is not None)
            and (listing["delist_date"] is None or day < listing["delist_date"])
            and listing.get("code_valid_from", date.min) <= day <= listing.get("code_valid_through", date.max))


def _basic_row(symbol: str, day: date, values: dict) -> dict:
    return {"ts_code": symbol, "trade_date": day, **{name: number(values.get(name)) for name in BASIC_FIELDS}}

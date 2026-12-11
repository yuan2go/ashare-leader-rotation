"""Historical event intake with date-only admission and explicit version ambiguity."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
import json
from pathlib import Path
import re
from typing import Iterable

from .pit_rules import map_event_tradable_clock
from .step1b_daily import CODE_CHANGES, historical_code, member_codes
from .step1b_source import CODE, Archive, Chunk, EvidenceError, chunk, code_of, compact, days, digest, number, optional_day, paged_chunks, vendor_day

EVENT_APIS = ("forecast", "express", "disclosure_date")
STAGE = {"forecast": "forecast", "express": "express", "disclosure_date": "financial"}
DATASET = {"forecast": "events_forecast", "express": "events_express", "disclosure_date": "events_disclosure"}


def _load_reviewed_event_aliases() -> dict:
    registry = Path(__file__).with_name("verified_event_aliases.json")
    reviewed = {}
    for item in json.loads(registry.read_bytes()):
        key = item["api"], item["event_id"], date.fromisoformat(item["ann_date"]).toordinal()
        rows = item["variants"]
        if (key in reviewed or key[0] not in DATASET or len(rows) != 2
                or len({row["ts_code"] for row in rows}) != 2
                or len({row["raw_sha256"] for row in rows}) != 2
                or item["keep_sha256"] not in {row["raw_sha256"] for row in rows}
                or not all(re.fullmatch(r"[0-9a-f]{64}", row[field]) for row in rows
                           for field in ("raw_sha256", "response_sha256"))
                or not item["source_ref"].startswith("https://")):
            raise EvidenceError("Invalid reviewed event alias evidence")
        reviewed[key] = item
    return reviewed


REVIEWED_EVENT_ALIASES = _load_reviewed_event_aliases()


def _load_outside_market_events() -> dict:
    registry = Path(__file__).with_name("verified_outside_market_events.json")
    reviews = {}
    for entry in json.loads(registry.read_bytes()):
        key = entry["api"], entry["ts_code"], entry["raw_sha256"], entry["response_sha256"]
        if (key in reviews or key[0] not in DATASET or CODE.fullmatch(key[1])
                or not entry["listed_code"].strip() or not entry["source_ref"].startswith("https://")
                or not all(re.fullmatch(r"[0-9a-f]{64}", value) for value in key[2:])):
            raise EvidenceError("Invalid reviewed outside-market event")
        if "listed_from" in entry and (
            date.fromisoformat(entry["listed_from"]) <= date.fromisoformat(entry["ann_date"])
            or not entry.get("listing_source_ref", "").startswith("https://")
        ):
            raise EvidenceError("An outside-market IPO event needs a verified later listing date")
        reviews[key] = entry
    return reviews


OUTSIDE_MARKET_EVENTS = _load_outside_market_events()


def _outside_malformed_event_window(api, row, lower, upper) -> bool:
    if lower is None or upper is None:
        return False
    try:
        stamp = optional_day(row.get("actual_date")) if api == "disclosure_date" else vendor_day(row["ann_date"])
    except ValueError:
        return False
    return stamp is not None and not lower <= stamp < upper


def _reviewed_event_alias(key, sources, payloads):
    entry = REVIEWED_EVENT_ALIASES.get(key)
    if not entry:
        return None
    observed = {(sha, code, response) for sha, (code, _, response) in sources.items()}
    verified = {(row["raw_sha256"], row["ts_code"], row["response_sha256"]) for row in entry["variants"]}
    if observed != verified or sources[entry["keep_sha256"]][0] != payloads[entry["keep_sha256"]]["ts_code"]:
        return None
    codes = {row["ts_code"] for row in entry["variants"]}
    if any(codes == {old, new} for old, new, _, _, _ in CODE_CHANGES):
        return entry
    return None


@dataclass(frozen=True)
class EventWindow:
    api: str
    start: date
    end: date
    symbol: str | None = None
    disclosure_filter: str = "actual_date"
    exact_announcement_date: bool = False

    @property
    def request(self) -> Chunk:
        if self.api == "disclosure_date":
            params = {self.disclosure_filter: compact(self.start)}
            if self.symbol is not None:
                params["ts_code"] = self.symbol
            return chunk(self.api, **params)
        params = ({"ann_date": compact(self.start)} if self.exact_announcement_date
                  else {"start_date": compact(self.start), "end_date": compact(self.end)})
        if self.symbol is not None:
            params["ts_code"] = self.symbol
        return chunk(self.api + "_vip" if self.symbol is None else self.api, **params)


@dataclass(frozen=True)
class QuarterEvent:
    api: str
    period: date
    request: Chunk
    verified_page: bool = False


def report_periods(through: date) -> tuple[date, ...]:
    ends = ((3, 31), (6, 30), (9, 30), (12, 31))
    return tuple(period for year in range(2015, through.year + 1) for month, last in ends
                 if date(2015, 12, 31) <= (period := date(year, month, last)) <= through)


def quarterly_requests(archive: Archive, periods: tuple[date, ...]) -> tuple[list[Chunk], list[QuarterEvent]]:
    requests, leaves = [], []
    for period in periods:
        for api in EVENT_APIS:
            item = (chunk(api, end_date=compact(period)) if api == "disclosure_date"
                    else chunk(f"{api}_vip", period=compact(period)))
            parts, receipts = paged_chunks(archive, item)
            requests.extend(parts)
            if receipts is None:
                leaves.append(QuarterEvent(api, period, parts[-1]))
            else:
                leaves.extend(QuarterEvent(api, period, part, verified_page=True) for part in parts)
    return requests, leaves


def _roots(start: date, end: date) -> Iterable[EventWindow]:
    for left in days(start, end):
        if (left - start).days % 7 == 0:
            for api in ("forecast", "express"):
                yield EventWindow(api, left, min(end, left + timedelta(days=6)))
        yield EventWindow("disclosure_date", left, left)
        yield EventWindow("disclosure_date", left, left, disclosure_filter="ann_date")


def event_requests(
    archive: Archive, start: date, end: date, symbols: set[str],
) -> tuple[list[Chunk], list[EventWindow]]:
    """Partition announcements by date, then by security at a cap or VIP denial."""
    requests: list[Chunk] = []
    leaves: list[EventWindow] = []

    def visit(window: EventWindow) -> None:
        item = window.request
        requests.append(item)
        reply = archive.get(item)
        if reply is not None and reply.truncated and window.start < window.end:
            middle = window.start + (window.end - window.start) // 2
            visit(EventWindow(window.api, window.start, middle, window.symbol))
            visit(EventWindow(window.api, middle + timedelta(days=1), window.end, window.symbol))
        elif (reply is not None and window.symbol is None and symbols
              and (reply.truncated or (reply.status == "permission_denied" and window.api != "disclosure_date"))):
            for symbol in sorted(symbols):
                visit(EventWindow(window.api, window.start, window.end, symbol, window.disclosure_filter,
                                  window.exact_announcement_date))
        else:
            leaves.append(window)

    roots = tuple(_roots(start, end))
    express_ranges = [window for window in roots if window.api == "express"]
    force_exact_express = any(_express_range_mismatch(archive, window) for window in express_ranges)
    for window in roots:
        if force_exact_express and window.api == "express":
            # Range responses from some providers select fiscal periods instead of publication dates.
            for day in days(window.start, window.end):
                visit(EventWindow("express", day, day, exact_announcement_date=True))
        else:
            visit(window)
    return requests, leaves


def _express_range_mismatch(archive: Archive, window: EventWindow) -> bool:
    reply = archive.get(window.request)
    if reply is None or not reply.usable:
        return False
    for row in reply.rows("ann_date"):
        try:
            day = optional_day(row.get("ann_date"))
        except ValueError:
            continue
        if day is not None and not window.start <= day <= window.end:
            return True
    return False


def _normalize_values(api: str, row: dict) -> dict:
    if api == "forecast":
        lower, upper = number(row.get("net_profit_min")), number(row.get("net_profit_max"))
        return {
            "forecast_type": row.get("type"),
            "p_change_min": number(row.get("p_change_min")),
            "p_change_max": number(row.get("p_change_max")),
            "net_profit_min": lower * 10_000 if lower is not None else None,
            "net_profit_max": upper * 10_000 if upper is not None else None,
            "summary": row.get("summary"),
        }
    if api == "express":
        return {
            "revenue": number(row.get("revenue")),
            "net_profit": number(row.get("n_income")),
            "deducted_net_profit": None,
            # Tushare names the prior-year restated amount yoy_net_profit.
            "yoy_net_profit": number(row.get("yoy_net_profit")),
            "net_profit_yoy_pct": number(row.get("yoy_dedu_np")),
            "eps": number(row.get("diluted_eps")),
            "summary": row.get("perf_summary"),
        }
    revisions = row.get("modify_date")
    if isinstance(revisions, str) and "," in revisions:
        # Empty separators represent an absent revision, like an empty scalar date.
        dates = (value.strip() for value in revisions.split(","))
        last_revision = max((vendor_day(value) for value in dates if value), default=None)
    else:
        last_revision = optional_day(revisions)
    return {
        "scheduled_disclosure_date": optional_day(row.get("pre_date")),
        "actual_disclosure_date": optional_day(row.get("actual_date")),
        "disclosure_revision_date": last_revision,
    }


def build_event_rows(
    archive: Archive, leaves: list[EventWindow | QuarterEvent], membership: dict, calendar: tuple[date, ...],
    *, audit: dict | None = None,
) -> tuple[dict, Counter, Counter]:
    admitted = {dataset: [] for dataset in DATASET.values()}
    issues, excluded = Counter(), Counter()
    members = {day: member_codes(value) for day, value in membership.items()}
    scope = set().union(*members.values())
    lower = max((day for day in calendar if members and day < min(members)), default=None)
    upper = max(members, default=None)
    for old, new, _, _, _ in CODE_CHANGES:
        if {old, new} & scope:
            scope.update((old, new))
    versions: dict[tuple, dict[str, dict]] = defaultdict(dict)
    quarterly_disclosures = set()
    alias_versions = defaultdict(dict)
    for leaf in leaves:
        receipt = archive.get(leaf.request)
        quarterly = isinstance(leaf, QuarterEvent)
        if receipt is None or (not leaf.verified_page if quarterly else not receipt.usable):
            issues[f"unavailable_or_truncated_{leaf.api}"] += 1
            continue
        for row in receipt.rows("ts_code", "ann_date", "end_date", allow_truncated=quarterly):
            if quarterly and vendor_day(row["end_date"]) != leaf.period:
                raise EvidenceError("Event response escapes its requested fiscal period")
            # Bulk quarters can include provider-specific Beijing identifiers outside both indices.
            if quarterly and isinstance(row["ts_code"], str) and row["ts_code"].endswith(".BJ"):
                excluded["outside_sh_sz_event_venue"] += 1
                continue
            source_code = row["ts_code"]
            if quarterly and isinstance(source_code, str) and not CODE.fullmatch(source_code):
                if _outside_malformed_event_window(leaf.api, row, lower, upper):
                    excluded["malformed_code_outside_announcement_window"] += 1
                    continue
                key = leaf.api, source_code, digest(row), receipt.response_sha256
                if (reviewed := OUTSIDE_MARKET_EVENTS.get(key)) is not None:
                    excluded["reviewed_outside_market_events"] += 1
                    if audit is not None:
                        audit.setdefault("reviewed_outside_market_events", []).append(reviewed)
                    continue
            symbol = code_of(row["ts_code"])
            if not quarterly and leaf.symbol is not None and symbol != leaf.symbol:
                raise EvidenceError("Single-symbol event chunk returned another security")
            if symbol not in scope:
                excluded["outside_universe_union"] += 1
                continue
            try:
                disclosure = leaf.api == "disclosure_date"
                actual = optional_day(row.get("actual_date"))
                if quarterly and disclosure and actual is None:
                    excluded["schedule_only"] += 1
                    continue
                ann = actual if quarterly and disclosure else vendor_day(row["ann_date"])
                if quarterly and (lower is None or upper is None or not lower <= ann < upper):
                    continue
                fiscal = vendor_day(row["end_date"])
                payload = _normalize_values(leaf.api, row)
                if quarterly and disclosure:
                    schedule_ann = optional_day(row.get("ann_date"))
                    revision = payload["disclosure_revision_date"]
                    if schedule_ann is None or schedule_ann > actual or (revision is not None and revision > actual):
                        # The actual disclosure is separate from the provider's latest schedule metadata.
                        payload["scheduled_disclosure_date"] = None
                        payload["disclosure_revision_date"] = None
            except ValueError:
                issues[f"ambiguous_{leaf.api}_date_or_version"] += 1
                continue
            if leaf.api == "disclosure_date" and actual is None:
                # A schedule has no earnings disclosure event.
                excluded["schedule_only"] += 1
                continue
            if not quarterly:
                request_date = actual if leaf.api == "disclosure_date" and leaf.disclosure_filter == "actual_date" else ann
                if not leaf.start <= request_date <= leaf.end:
                    raise EvidenceError("Event response date escapes its requested chunk")
                if leaf.api == "disclosure_date":
                    ann = max(stamp for stamp in (ann, actual, payload["disclosure_revision_date"]) if stamp is not None)
            if (leaf.api == "express" and fiscal > ann) or (leaf.api == "disclosure_date" and fiscal > actual):
                issues["financial_event_before_fiscal_close"] += 1
                continue
            # Historical detail beyond the known calendar must wait for another window.
            if ann >= calendar[-1]:
                excluded["after_available_calendar"] += 1
                continue
            clock = map_event_tradable_clock(ann_date=ann, ts_precision="date_only_conservative",
                                             trading_calendar=calendar)
            effective = clock.first_tradable_session
            symbol = historical_code(symbol, effective)
            if effective not in members or symbol not in members[effective]:
                excluded["outside_admissible_membership"] += 1
                continue
            stage = STAGE[leaf.api]
            event_id = f"{stage}:{symbol}:{fiscal.isoformat()}"
            fingerprint = digest(row)
            # An announcement date is the stable revision key across independent monthly builds.
            key = (leaf.api, event_id, ann.toordinal())
            if quarterly and leaf.api == "disclosure_date":
                quarterly_disclosures.add(key)
            alias_versions[key][fingerprint] = (row["ts_code"], digest({**row, "ts_code": symbol}), receipt.response_sha256)
            versions[key][fingerprint] = {
                "event_id": event_id, "ts_code": symbol, "fiscal_period": fiscal, "stage": stage,
                "revision_seq": ann.toordinal(), "ann_date": ann,
                "exchange_published_at": None, "provider_received_at": None, "first_seen_at": None, "admitted_at": None,
                "ts_precision": "date_only_conservative", "provenance_mode": "historical_reconstruction",
                "first_tradable_session": effective, "first_tradable_window": clock.first_tradable_window,
                "raw_sha256": fingerprint, **payload,
            }
    for key, payloads in sorted(versions.items()):
        api = key[0]
        if len(payloads) == 1:
            admitted[DATASET[api]].append(next(iter(payloads.values())))
        elif len({identity for _, identity, _ in alias_versions[key].values()}) == 1:
            # Historical code mapping is independently verified. Preserve the raw row with the
            # contemporaneous code when all other vendor fields are identical.
            chosen = min(payloads, key=lambda sha: (alias_versions[key][sha][0] != payloads[sha]["ts_code"], sha))
            admitted[DATASET[api]].append(payloads[chosen])
            excluded["duplicate_verified_code_change_event"] += len(payloads) - 1
        elif (entry := _reviewed_event_alias(key, alias_versions[key], payloads)) is not None:
            admitted[DATASET[api]].append(payloads[entry["keep_sha256"]])
            excluded["reviewed_duplicate_event_alias"] += len(payloads) - 1
            if audit is not None:
                audit.setdefault("reviewed_event_aliases", []).append(entry)
        elif key in quarterly_disclosures:
            # Schedule variants describe the same actual disclosure. Keep the actual event
            # and withhold any disputed schedule metadata.
            row = payloads[min(payloads)].copy()
            for field in ("scheduled_disclosure_date", "disclosure_revision_date"):
                if len({value[field] for value in payloads.values()}) > 1:
                    row[field] = None
            admitted[DATASET[api]].append(row)
            excluded["duplicate_disclosure_schedule_variants"] += len(payloads) - 1
        else:
            issues["conflicting_same_day_event_versions"] += 1
            if audit is not None:
                audit.setdefault("blocked_event_variants", []).append({
                    "api": api, "event_id": key[1], "ann_date": date.fromordinal(key[2]).isoformat(),
                    "variants": [
                        {"raw_sha256": sha, "ts_code": code, "response_sha256": response}
                        for sha, (code, _, response) in sorted(alias_versions[key].items())
                    ],
                })
    return admitted, issues, excluded

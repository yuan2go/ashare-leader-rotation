"""Historical event intake with date-only admission and explicit version ambiguity."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable

from .pit_rules import map_event_tradable_clock
from .step1b_daily import CODE_CHANGES, historical_code, member_codes
from .step1b_source import Archive, Chunk, EvidenceError, chunk, code_of, compact, days, digest, number, optional_day, vendor_day

EVENT_APIS = ("forecast", "express", "disclosure_date")
STAGE = {"forecast": "forecast", "express": "express", "disclosure_date": "financial"}
DATASET = {"forecast": "events_forecast", "express": "events_express", "disclosure_date": "events_disclosure"}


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
            "eps": number(row.get("diluted_eps")),
            "summary": row.get("perf_summary"),
        }
    revisions = row.get("modify_date")
    last_revision = (max(vendor_day(value.strip()) for value in revisions.split(","))
                     if isinstance(revisions, str) and "," in revisions else optional_day(revisions))
    return {
        "scheduled_disclosure_date": optional_day(row.get("pre_date")),
        "actual_disclosure_date": optional_day(row.get("actual_date")),
        "disclosure_revision_date": last_revision,
    }


def build_event_rows(
    archive: Archive, leaves: list[EventWindow], membership: dict, calendar: tuple[date, ...],
) -> tuple[dict, Counter, Counter]:
    admitted = {dataset: [] for dataset in DATASET.values()}
    issues, excluded = Counter(), Counter()
    members = {day: member_codes(value) for day, value in membership.items()}
    scope = set().union(*members.values())
    for old, new, _, _, _ in CODE_CHANGES:
        if {old, new} & scope:
            scope.update((old, new))
    versions: dict[tuple, dict[str, dict]] = defaultdict(dict)
    for leaf in leaves:
        receipt = archive.get(leaf.request)
        if receipt is None or not receipt.usable:
            issues[f"unavailable_or_truncated_{leaf.api}"] += 1
            continue
        for row in receipt.rows("ts_code", "ann_date", "end_date"):
            symbol = code_of(row["ts_code"])
            if leaf.symbol is not None and symbol != leaf.symbol:
                raise EvidenceError("Single-symbol event chunk returned another security")
            if symbol not in scope:
                excluded["outside_universe_union"] += 1
                continue
            try:
                actual = optional_day(row.get("actual_date"))
                ann = vendor_day(row["ann_date"])
                fiscal = vendor_day(row["end_date"])
                payload = _normalize_values(leaf.api, row)
            except ValueError:
                issues[f"ambiguous_{leaf.api}_date_or_version"] += 1
                continue
            if leaf.api == "disclosure_date" and actual is None:
                # A schedule has no earnings disclosure event.
                excluded["schedule_only"] += 1
                continue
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
            versions[key][fingerprint] = {
                "event_id": event_id, "ts_code": symbol, "fiscal_period": fiscal, "stage": stage,
                "revision_seq": ann.toordinal(), "ann_date": ann,
                "exchange_published_at": None, "provider_received_at": None, "first_seen_at": None, "admitted_at": None,
                "ts_precision": "date_only_conservative", "provenance_mode": "historical_reconstruction",
                "first_tradable_session": effective, "first_tradable_window": clock.first_tradable_window,
                "raw_sha256": fingerprint, **payload,
            }
    for (api, _, _), payloads in sorted(versions.items()):
        if len(payloads) == 1:
            admitted[DATASET[api]].append(next(iter(payloads.values())))
        else:
            issues["conflicting_same_day_event_versions"] += 1
    return admitted, issues, excluded

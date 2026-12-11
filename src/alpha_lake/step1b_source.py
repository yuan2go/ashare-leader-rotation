"""Resumable Tushare chunks for Step 1B. Importing this module never starts HTTP."""

from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from typing import Callable, Iterable
import json
import math
import re

from .catalog import _linked, _publish_new
from .config import RESEARCH_START, Settings
from .probe import MAX_REQUESTS, TushareProbe
from .schemas import INDEX_CODES

INDEX_SIZE = dict(zip(INDEX_CODES, (500, 1000), strict=True))
CODE = re.compile(r"[0-9]{6}\.(?:SH|SZ|BJ)")
DIAGNOSTIC_YEAR = 2016
DAILY_APIS = ("daily", "adj_factor", "daily_basic", "stk_limit", "suspend_d")
# Only documented row ceilings. A below-cap response still needs scope reconciliation.
CAPS = {"stock_st": 1000, "stock_basic": 6000, "daily": 6000, "daily_basic": 6000, "stk_limit": 5800, "suspend_d": 5000,
        "forecast": 3500, "forecast_vip": 3500, "disclosure_date": 6000, "report_rc": 3000}
LEGACY_EXPRESS_FIELDS = "ts_code,ann_date,end_date,revenue,n_income,diluted_eps,perf_summary"
FIELDS = {
    "stock_st": "ts_code,trade_date,name,type,type_name",
    "stock_basic": "ts_code,symbol,name,exchange,market,list_status,list_date,delist_date",
    "index_weight": "index_code,con_code,trade_date,weight",
    "trade_cal": "exchange,cal_date,is_open",
    "daily": "ts_code,trade_date,open,high,low,close,pre_close,vol,amount",
    "adj_factor": "ts_code,trade_date,adj_factor",
    "daily_basic": "ts_code,trade_date,turnover_rate,turnover_rate_f,volume_ratio,pe_ttm,pb,total_mv,circ_mv",
    "stk_limit": "ts_code,trade_date,up_limit,down_limit",
    "suspend_d": "ts_code,trade_date,suspend_type,suspend_timing",
    "namechange": "ts_code,name,start_date,end_date,ann_date,change_reason",
    "forecast": "ts_code,ann_date,end_date,type,p_change_min,p_change_max,net_profit_min,net_profit_max,first_ann_date,summary",
    "express": LEGACY_EXPRESS_FIELDS + ",yoy_net_profit,yoy_dedu_np",
    "disclosure_date": "ts_code,ann_date,end_date,pre_date,actual_date,modify_date",
    "report_rc": "ts_code,report_date,quarter,np,eps,create_time",
}


class EvidenceError(ValueError):
    """The current inputs cannot support a deterministic PIT build."""


def encode(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value: object) -> str:
    return sha256(encode(value)).hexdigest()


def vendor_day(value: object) -> date:
    text = str(value)
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not re.fullmatch(r"[0-9]{8}|[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        raise EvidenceError("Missing or malformed vendor date")
    return date.fromisoformat(text)


def optional_day(value: object) -> date | None:
    return vendor_day(value) if value not in (None, "") else None


def number(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        parsed = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return parsed if math.isfinite(parsed) else None


def code_of(value: object) -> str:
    if not isinstance(value, str) or not CODE.fullmatch(value):
        raise EvidenceError("Malformed A-share security code")
    return value


def compact(day: date) -> str:
    return day.strftime("%Y%m%d")


def days(first: date, last: date) -> Iterable[date]:
    return (first + timedelta(days=index) for index in range((last - first).days + 1))


def month_windows(first: date, last: date) -> Iterable[tuple[date, date]]:
    left = first.replace(day=1)
    while left <= last:
        following = (left.replace(day=28) + timedelta(days=4)).replace(day=1)
        yield left, following - timedelta(days=1)
        left = following


@dataclass(frozen=True)
class Chunk:
    api: str
    args: tuple[tuple[str, str], ...]
    fields_override: str | None = None

    @property
    def fields(self) -> str:
        return self.fields_override or FIELDS[self.api.removesuffix("_vip")]

    @property
    def request(self) -> dict:
        return {"api": self.api, "params": dict(self.args), "fields": self.fields}

    @property
    def key(self) -> str:
        return digest(self.request)


def chunk(api: str, **params: str) -> Chunk:
    return Chunk(api, tuple(sorted(params.items())))


@dataclass(frozen=True)
class Receipt:
    status: str
    captured_at: str
    truncated: bool
    response_sha256: str
    fields: tuple[str, ...]
    items: tuple[tuple, ...] = field(repr=False)
    request_fields: str | None = None

    @property
    def usable(self) -> bool:
        return self.status in {"ok", "empty"} and not self.truncated

    def rows(self, *required: str, allow_truncated: bool = False) -> Iterable[dict]:
        if not self.usable and not (allow_truncated and self.status == "ok" and self.truncated):
            raise EvidenceError("Chunk denied or possibly truncated")
        if self.items and not set(required).issubset(self.fields):
            raise EvidenceError("Vendor response is missing required fields")
        return (dict(zip(self.fields, row, strict=True)) for row in self.items)


class Archive:
    """Immutable, hash-verified raw rows and capture receipts keyed by request."""

    def __init__(self, directory: Path, token: str | None = None):
        self.directory = directory
        self.token = token
        self._loaded: dict[str, Receipt] = {}

    def get(self, item: Chunk) -> Receipt | None:
        if item.key in self._loaded:
            return self._loaded[item.key]
        path = self.directory / f"{item.key}.json"
        if not path.exists():
            if (item.api in {"express", "express_vip"} and item.fields_override is None
                    and "offset" not in dict(item.args)):
                # Resume from the original signed request when older evidence exists.
                return self.get(replace(item, fields_override=LEGACY_EXPRESS_FIELDS))
            return None
        if _linked(self.directory) or _linked(path):
            raise EvidenceError("Linked archive files are forbidden")
        data = json.loads(path.read_bytes())
        if not isinstance(data, dict):
            raise EvidenceError("Invalid raw archive receipt")
        uri = data.pop("receipt_sha256", None)
        response = data.get("response")
        if (uri != digest(data) or data.get("request") != item.request or not isinstance(response, dict)
                or data.get("response_sha256") != digest(response)):
            raise EvidenceError("Raw archive hash or request identity mismatch")
        fields = response.get("fields")
        items = response.get("items")
        if (not isinstance(fields, list) or any(not isinstance(name, str) for name in fields)
                or len(set(fields)) != len(fields) or not isinstance(items, list)
                or any(not isinstance(row, list) or len(row) != len(fields) for row in items)
                or data.get("status") not in {"ok", "empty", "permission_denied"}
                or type(data.get("truncated")) is not bool):
            raise EvidenceError("Malformed archived response")
        capture = datetime.fromisoformat(data["captured_at"])
        if capture.utcoffset() != timedelta(0):
            raise EvidenceError("Raw capture clock must be UTC")
        result = Receipt(data["status"], data["captured_at"], data["truncated"],
                         data["response_sha256"], tuple(fields), tuple(map(tuple, items)), item.fields)
        self._loaded[item.key] = result
        return result

    def save(
        self, item: Chunk, *, status: str, fields: Iterable[str] = (), items: Iterable[Iterable] = (),
        provider_has_more: bool = False, captured_at: datetime | None = None,
    ) -> Receipt:
        fields = list(fields)
        items = [list(row) for row in items]
        if (status not in {"ok", "empty", "permission_denied"} or (status == "ok") != bool(items)
                or any(not isinstance(name, str) for name in fields) or len(set(fields)) != len(fields)
                or any(len(row) != len(fields) for row in items) or (items and not fields)):
            raise EvidenceError("Invalid response for raw archive")
        capture = captured_at or datetime.now(UTC)
        if capture.utcoffset() != timedelta(0):
            raise EvidenceError("Raw capture clock must be UTC")
        cap = CAPS.get(item.api)
        response = {"fields": fields, "items": items}
        saved = {"request": item.request, "status": status, "captured_at": capture.isoformat(),
                 "truncated": bool(provider_has_more or (cap and len(items) >= cap)),
                 "response_sha256": digest(response), "response": response}
        data = encode({**saved, "receipt_sha256": digest(saved)})
        if self.token and self.token.encode("utf-8") in data:
            raise EvidenceError("Provider response contains a reflected credential")

        self.directory.mkdir(parents=True, exist_ok=True)
        if _linked(self.directory):
            raise EvidenceError("Linked archive directories are forbidden")
        target = self.directory / f"{item.key}.json"
        try:
            _publish_new(target, lambda pending: pending.write_bytes(data + b"\n"))
        except FileExistsError:
            existing = self.get(item)
            if existing is None or existing.response_sha256 != saved["response_sha256"] or existing.status != status:
                raise EvidenceError("Conflicting source versions require a separate raw archive")
            return existing
        return self.get(item)


def paged_chunks(archive: Archive, root: Chunk) -> tuple[list[Chunk], list[Receipt] | None]:
    """Follow offset windows only after a cap, and reject overlapping or ignored pages."""
    parts, receipts = [root], []
    receipt = archive.get(root)
    if receipt is None or receipt.status == "permission_denied":
        return parts, None
    if not receipt.truncated:
        return parts, [receipt]
    width = CAPS.get(root.api, len(receipt.items))
    requested_fields = receipt.request_fields or root.fields
    seen = set()
    offset = 0
    while receipt is not None and receipt.status != "permission_denied":
        if receipts and receipt.items and receipt.fields != receipts[0].fields:
            raise EvidenceError(f"{root.api} pagination fields changed")
        keys = {digest(row) for row in receipt.items}
        if seen & keys:
            raise EvidenceError(f"{root.api} pagination returned overlapping rows")
        seen.update(keys)
        receipts.append(receipt)
        if not receipt.truncated:
            return parts, receipts
        if not receipt.items or width < 1:
            raise EvidenceError(f"{root.api} signalled truncation without rows")
        offset += len(receipt.items)
        page = chunk(root.api, **dict(root.args), limit=str(width), offset=str(offset))
        if requested_fields != page.fields:
            page = replace(page, fields_override=requested_fields)
        parts.append(page)
        receipt = archive.get(page)
        if receipt is None and root.api == "express_vip" and requested_fields != root.fields:
            # A complete legacy series is reusable. New pages must start from a full-field root.
            return [replace(root, fields_override=root.fields)], None
    return parts, None


def fetch_chunks(
    archive: Archive, plan: Callable[[], Iterable[Chunk]], settings: Settings, budget: int, *, session=None,
    before_request: Callable[[], None] | None = None, stop_on_transport_error: bool = False,
    progress: Callable[[Chunk, str], None] | None = None,
) -> dict:
    """Visit distinct missing chunks only, with the Step 1A hard HTTP ceiling."""
    if not 1 <= budget <= MAX_REQUESTS:
        raise EvidenceError(f"Request budget must be 1 through {MAX_REQUESTS}")
    if not settings.token_configured or not settings.endpoint_configured:
        raise EvidenceError("Explicit fetch requires valid local gateway configuration")
    probe = TushareProbe(settings, fetch=True, session=session)
    attempted = set()
    try:
        while probe.request_count < budget and not probe.stop_reason:
            previous_count = probe.request_count
            for item in plan():
                if probe.request_count >= budget or probe.stop_reason:
                    break
                if item.key in attempted or archive.get(item) is not None:
                    continue
                attempted.add(item.key)
                if before_request:
                    before_request()
                result = probe.call("step1b", item.api, dict(item.args), item.fields)
                if result.record["status"] in {"ok", "empty", "permission_denied"}:
                    try:
                        archive.save(item, status=result.record["status"], fields=result.fields, items=result.rows,
                                     provider_has_more=result.record.get("provider_has_more", False))
                    except (EvidenceError, OSError, ValueError):
                        probe.stop_reason = "raw_archive_rejected"
                elif stop_on_transport_error and not probe.stop_reason:
                    status = result.record["status"]
                    http_status = result.record["http_status"]
                    if status == "http_error" and http_status is not None and (http_status == 408 or http_status >= 500):
                        status = "upstream_unavailable"
                    probe.stop_reason = status
                if progress:
                    progress(item, result.record["status"])
            if previous_count == probe.request_count:
                break
    finally:
        if session is None and probe.session is not None:
            probe.session.close()
    return {"market_http_requests": probe.request_count, "max_requests": budget,
            "stop_reason": probe.stop_reason, "outcomes": [
                {"api": record["api"], "params": record["params"], "status": record["status"],
                 "provider_status": record["provider_status"], "rows": record["rows"]}
                for record in probe.records
            ]}


def calendar_chunk(first: date, last: date) -> Chunk:
    return chunk("trade_cal", exchange="SSE", start_date=compact(first), end_date=compact(last))


def read_calendar(archive: Archive, first: date, last: date) -> tuple[date, ...] | None:
    receipt = archive.get(calendar_chunk(first, last))
    if receipt is None:
        return None
    calendar = {}
    for row in receipt.rows("exchange", "cal_date", "is_open"):
        day = vendor_day(row["cal_date"])
        if day in calendar or row["exchange"] != "SSE" or str(row["is_open"]) not in {"0", "1"}:
            raise EvidenceError("Invalid or duplicate exchange calendar row")
        calendar[day] = str(row["is_open"]) == "1"
    if set(calendar) != set(days(first, last)):
        raise EvidenceError("Calendar chunk does not cover its full natural date span")
    return tuple(sorted(day for day, opened in calendar.items() if opened))


def audit_chunks(archive: Archive, *, full_year: bool = False) -> tuple[list[Chunk], tuple[date, ...]]:
    start, end = date(DIAGNOSTIC_YEAR, 1, 1), date(DIAGNOSTIC_YEAR, 12, 31)
    parts = [calendar_chunk(start, end)]
    sessions = read_calendar(archive, start, end)
    if sessions is None:
        return parts, ()
    if full_year:
        targets = sessions
    else:
        if {day.month for day in sessions} != set(range(1, 13)):
            raise EvidenceError("2016 calendar lacks at least one open session in a month")
        targets = tuple(sorted({sessions[0], *(max(day for day in sessions if day.month == month)
                                               for month in range(1, 13))}))
    parts += [chunk(api, trade_date=compact(day)) for day in targets for api in ("stk_limit", "daily")]
    parts.append(chunk("report_rc", ts_code="600000.SH", start_date="20160101", end_date="20251231"))
    return parts, targets


def daily_chunk(api: str, day: date, symbol: str | None = None) -> Chunk:
    params = {"trade_date": compact(day)}
    if symbol is not None:
        params["ts_code"] = symbol
    return chunk(api, **params)


def check_window(first: date, last: date) -> None:
    if first < RESEARCH_START or last < first or first.month != last.month or first.year != last.year:
        raise EvidenceError("A Step 1B build window must be within one research calendar month")

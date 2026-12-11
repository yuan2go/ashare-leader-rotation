"""PIT membership evidence, per-session collection plans and daily admission checks."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
import json
import math
import re

from .config import SHANGHAI
from .schemas import INDEX_CODES
from .step1b_source import (
    DAILY_APIS, INDEX_SIZE, Archive, Chunk, EvidenceError, chunk, code_of, compact,
    daily_chunk, digest, month_windows, number, optional_day, vendor_day,
)

PRICE_FIELDS = ("open", "high", "low", "close", "pre_close")
BASIC_FIELDS = ("turnover_rate", "turnover_rate_f", "volume_ratio", "pe_ttm", "pb", "total_mv", "circ_mv")
ST_MARK = re.compile(r"^(?:S\*?ST|\*?ST)(?![A-Z])", re.I)
BSE_FIRST_SESSION = date(2021, 11, 15)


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
            split = [chunk("stock_basic", list_status=status, exchange=venue) for venue in ("SSE", "SZSE", "BSE")]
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
                        and not early_bj)
            inventory.append({"index_code": index, "snapshot_date": day.isoformat(), "members": len(weights),
                              "weight_sum": round(sum(weights.values()), 6), "snapshot_sha256": fingerprint,
                              "pre_opening_bse_labels": early_bj, "complete_candidate": complete})
            if complete:
                snapshots[(index, day)] = (fingerprint, weights)
    return snapshots, inventory


def membership_by_session(sessions: tuple[date, ...], releases: tuple[IndexRelease, ...], inventory: dict) -> tuple[dict, list]:
    result, issues = {}, []
    for day in sessions:
        cutoff = datetime.combine(day, time(9, 15), SHANGHAI)
        accepted = {}
        for index in INDEX_CODES:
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


def member_codes(day: dict) -> set[str]:
    return set().union(*(weights for _, weights in day.values()))


def _by_symbol(archive: Archive, part: Chunk, day: date, symbols: set[str], api: str) -> dict[str, dict]:
    receipt = archive.get(part)
    if receipt is None or not receipt.usable:
        return {}
    result = {}
    for row in receipt.rows("ts_code", "trade_date"):
        symbol = code_of(row["ts_code"])
        if vendor_day(row["trade_date"]) != day:
            raise EvidenceError(f"Misdated {api} response")
        if symbol not in symbols:
            continue
        if symbol in result:
            if result[symbol] == row:
                continue
            # Different partial intraday notices must never establish a full suspension.
            if api == "suspend_d" and all(previous.get("suspend_timing") for previous in (result[symbol], row)):
                continue
            raise EvidenceError(f"Conflicting {api} rows for one session and symbol")
        result[symbol] = row
    return result


def _full_suspension(row: dict) -> bool:
    return row.get("suspend_type") == "S" and "suspend_timing" in row and row["suspend_timing"] in (None, "")


def _market_day(archive: Archive, day: date, symbols: set[str]) -> tuple[list[Chunk], dict]:
    bulk = {api: daily_chunk(api, day) for api in DAILY_APIS}
    parts = list(bulk.values())
    records = {api: _by_symbol(archive, part, day, symbols, api) for api, part in bulk.items()}
    for api in ("suspend_d", "daily", "adj_factor", "daily_basic", "stk_limit"):
        receipt = archive.get(bulk[api])
        if receipt is None or receipt.status == "permission_denied":
            continue
        if api == "suspend_d":
            targets = symbols if receipt.truncated else symbols - records["daily"].keys()
        else:
            targets = symbols - {code for code, row in records["suspend_d"].items() if _full_suspension(row)}
        for symbol in sorted(set(targets) - records[api].keys()):
            leaf = daily_chunk(api, day, symbol)
            parts.append(leaf)
            records[api].update(_by_symbol(archive, leaf, day, {symbol}, api))
    return parts, records


def daily_requests(archive: Archive, membership: dict) -> list[Chunk]:
    requests, codes = [], set()
    for day, membership_today in membership.items():
        active = member_codes(membership_today)
        codes.update(active)
        requests.extend(_market_day(archive, day, active)[0])
    requests.extend(chunk("namechange", ts_code=symbol) for symbol in sorted(codes))
    return requests


def _read_listings(archive: Archive, outputs: dict, issues: Counter) -> dict:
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
            symbol = code_of(row["ts_code"])
            row = dict(row)
            if row["list_status"] != status or symbol in listings or (
                "exchange" in params and row["exchange"] != params["exchange"]
            ):
                raise EvidenceError("Conflicting instrument status")
            row["list_date"] = vendor_day(row["list_date"])
            row["delist_date"] = optional_day(row["delist_date"])
            listings[symbol] = row
            outputs["instruments_all"].append({key: row[key] for key in
                                               ("ts_code", "symbol", "name", "exchange", "market", "list_status", "list_date", "delist_date")})
    return listings


def _name_history(archive: Archive, symbols: set[str]) -> dict:
    histories = {}
    for symbol in sorted(symbols):
        receipt = archive.get(chunk("namechange", ts_code=symbol))
        if receipt is None or not receipt.usable:
            continue
        intervals = []
        for row in receipt.rows("ts_code", "name", "start_date", "end_date", "ann_date"):
            if row["ts_code"] != symbol or not isinstance(row["name"], str) or not row["name"].strip():
                raise EvidenceError("Invalid name interval")
            start, end, announced = vendor_day(row["start_date"]), optional_day(row["end_date"]), optional_day(row["ann_date"])
            if end is not None and end < start:
                raise EvidenceError("Name interval is inverted")
            intervals.append((start, end, announced, row["name"], row.get("change_reason")))
        histories[symbol] = intervals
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
            "st_reason": reason if is_st else None, "name_asof": name}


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


def build_daily_rows(archive: Archive, membership: dict) -> tuple[dict, Counter, list[dict]]:
    outputs = {name: [] for name in ("instruments_all", "pit_index_members", "raw_daily_bars", "daily_basic",
                                    "daily_stk_limit", "pit_st_status")}
    issues = Counter()
    detail = []
    symbols = set().union(*(member_codes(today) for today in membership.values()))
    listings = _read_listings(archive, outputs, issues)
    name_history = _name_history(archive, symbols)
    for day, today in membership.items():
        scoped = member_codes(today)
        parts, records = _market_day(archive, day, scoped)
        audit = Counter()
        for api in DAILY_APIS:
            part = next(part for part in parts if part.api == api)
            reply = archive.get(part)
            if reply is None or (reply.status == "permission_denied"):
                audit[f"unavailable_{api}"] += 1
        for index, (release, weights) in today.items():
            outputs["pit_index_members"].extend(
                {"index_code": index, "trade_date": day, "con_code": symbol,
                 "weight": weight, "source_asof": release.published_at} for symbol, weight in sorted(weights.items())
            )
        for symbol in sorted(scoped):
            key = {"ts_code": symbol, "trade_date": day}
            listing = listings.get(symbol)
            if (listing is None or listing["list_date"] > day
                    or (listing["list_status"] == "D" and listing["delist_date"] is None)
                    or (listing["delist_date"] is not None and listing["delist_date"] < day)):
                audit["unknown_or_ineligible_listing"] += 1
            daily = records["daily"].get(symbol, {})
            full_stop = _full_suspension(records["suspend_d"].get(symbol, {}))
            if daily and full_stop:
                audit["conflicting_suspension_and_bar"] += 1
            bar = _bar_row(key, daily, records["adj_factor"].get(symbol, {}), full_stop and not daily)
            if bar is None:
                audit["missing_daily_or_adj_factor"] += 1
            else:
                outputs["raw_daily_bars"].append(bar)
            basic = records["daily_basic"].get(symbol)
            if basic is not None:
                outputs["daily_basic"].append({**key, **{name: number(basic.get(name)) for name in BASIC_FIELDS}})
            elif not full_stop:
                audit["missing_daily_basic"] += 1
            bounds = records["stk_limit"].get(symbol, {})
            up, down = number(bounds.get("up_limit")), number(bounds.get("down_limit"))
            bounded = up is not None and down is not None and 0 < down < up
            outputs["daily_stk_limit"].append({**key,
                                               "up_limit": up if bounded else None,
                                               "down_limit": down if bounded else None,
                                               "limit_status": "bounded" if bounded else "missing",
                                               "limit_source": "official" if bounded else None})
            if not bounded and not full_stop:
                audit["missing_board_for_active_member"] += 1
            risk = _st_row(symbol, day, name_history.get(symbol, []))
            if risk is None:
                audit["missing_pit_st_interval"] += 1
            else:
                outputs["pit_st_status"].append(risk)
        if audit:
            detail.append({"date": day.isoformat(), "members": len(scoped), "issues": dict(audit)})
        issues.update(audit)
    return outputs, issues, detail

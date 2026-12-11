"""Reconstruct only a registered STAR Market receipt incident under the exchange rule."""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re

from .step1b_source import EvidenceError, daily_chunk, digest, number


NO_BOARD_PAIR = (100_000, 0.01)
NO_BOARD_PAIRS = frozenset((
    (10_000, 0.01), (99_999.999, 0.01), NO_BOARD_PAIR, (999_999.999, 0.01), (1_000_000, 0.01),
))


def _load_incidents():
    path = Path(__file__).with_name("verified_rule_board_incidents.json")
    entries = {}
    required = {"daily", "stk_limit", "adj_factor", "stock_st", "suspend_d",
                "previous_daily", "previous_stk_limit", "previous_adj_factor"}
    for item in json.loads(path.read_bytes()):
        day = date.fromisoformat(item["trade_date"])
        previous = date.fromisoformat(item["previous_session"])
        if (day in entries or previous >= day or not item["symbols"] or set(item["receipts"]) != required
                or not all(re.fullmatch(r"[a-f0-9]{64}", sha) for sha in item["receipts"].values())
                or not all(re.fullmatch(r"688[0-9]{3}\.SH", symbol) for symbol in item["symbols"])
                or len(set(item["symbols"])) != len(item["symbols"])
                or not item["source_refs"] or not all(source.startswith("https://") for source in item["source_refs"])):
            raise EvidenceError("Invalid verified STAR board incident")
        entries[day] = item
    return entries


INCIDENTS = _load_incidents()


def star_board_prices(previous_close: float) -> tuple[float, float]:
    tick = Decimal("0.01")
    reference = Decimal(str(previous_close))
    return tuple(float((reference * multiplier).quantize(tick, rounding=ROUND_HALF_UP))
                 for multiplier in (Decimal("1.20"), Decimal("0.80")))


def reviewed_rule_boards(archive, day, previous_session, records, ipo_sessions):
    incident = INCIDENTS.get(day)
    if incident is None:
        return {}
    if previous_session is None or previous_session.isoformat() != incident["previous_session"]:
        raise EvidenceError("Registered board incident does not match the exchange calendar")
    codes = set(incident["symbols"])
    raw = {}
    for key, expected in incident["receipts"].items():
        api = key.removeprefix("previous_")
        session = previous_session if key.startswith("previous_") else day
        receipt = archive.get(daily_chunk(api, session))
        if receipt is None or not receipt.usable or receipt.response_sha256 != expected:
            raise EvidenceError(f"Verified STAR board receipt differs from its archived version: {key}")
        rows = [r for r in receipt.rows("ts_code") if r["ts_code"] in codes]
        raw[key] = {r["ts_code"]: r for r in rows}
        if len(raw[key]) != len(rows):
            raise EvidenceError("Duplicate security in a verified STAR board input")
    if raw["stock_st"] or raw["suspend_d"]:
        raise EvidenceError("A registered STAR board incident contains a risk or suspension notice")
    resolved = {}
    for code in sorted(codes):
        if code not in ipo_sessions or day <= ipo_sessions[code][-1]:
            raise EvidenceError("A registered STAR board incident is inside the IPO exemption")
        current, old = raw["daily"].get(code, {}), raw["previous_daily"].get(code, {})
        placeholder, previous_limit = raw["stk_limit"].get(code, {}), raw["previous_stk_limit"].get(code, {})
        ref, prior_ref = number(current.get("pre_close")), number(old.get("pre_close"))
        volume = number(current.get("vol"))
        factor = number(raw["adj_factor"].get(code, {}).get("adj_factor"))
        if (ref is None or ref <= 0 or prior_ref is None or prior_ref <= 0 or volume is None or volume <= 0
                or factor is None or factor <= 0
                or factor != number(raw["previous_adj_factor"].get(code, {}).get("adj_factor"))
                or ref != number(old.get("close")) or current != records["daily"].get(code)
                or placeholder != records["stk_limit"].get(code)
                or (placeholder.get("up_limit"), placeholder.get("down_limit")) != NO_BOARD_PAIR
                or (previous_limit.get("up_limit"), previous_limit.get("down_limit")) != star_board_prices(prior_ref)):
            raise EvidenceError("A registered STAR board input no longer supports the ordinary 20% rule")
        up, down = star_board_prices(ref)
        prices = [number(current.get(field)) for field in ("open", "high", "low", "close")]
        if not 0 < down < up or any(price is None or not down <= price <= up for price in prices):
            raise EvidenceError("Observed STAR prices are outside the reconstructed price bands")
        resolved[code] = {"trade_date": day.isoformat(), "previous_session": previous_session.isoformat(),
                          "ts_code": code, "pre_close": ref,
                          "up_limit": up, "down_limit": down, "source_refs": incident["source_refs"],
                          "daily_sha256": digest(current), "limit_sha256": digest(placeholder),
                          "previous_daily_sha256": digest(old), "previous_limit_sha256": digest(previous_limit)}
    return resolved

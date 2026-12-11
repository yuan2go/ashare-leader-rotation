"""Causality rules shared by data writers and downstream research."""

from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from typing import Iterable, Literal

import numpy as np
import pandas as pd

from .config import SHANGHAI

EXEC_WINDOWS = ("09:30", "09:35", "10:00", "10:30", "14:30", "14:55")
WINDOW_CLOCKS = tuple((name, time.fromisoformat(name)) for name in EXEC_WINDOWS)
PRICE_COLUMNS = ("open", "high", "low", "close", "pre_close")
LimitState = Literal["normal", "limit_up", "limit_down", "unbounded", "missing_limit"]


@dataclass(frozen=True)
class EventTradableClock:
    first_tradable_session: date
    first_tradable_window: str


def compute_asof_adjusted_prices(bars_df: pd.DataFrame, asof_date: date | str) -> pd.DataFrame:
    """Return eligible raw rows plus per-symbol as-of relative prices and close returns.

    Each symbol's last known factor anchors its own prices. Missing suspended prices
    stay missing, and return calculations never forward-fill a missing close.
    """
    cutoff = pd.Timestamp(asof_date)
    if pd.isna(cutoff) or cutoff.tzinfo is not None or cutoff != cutoff.normalize():
        raise ValueError("asof_date must be a local calendar date")
    sessions = pd.to_datetime(bars_df["trade_date"], format="ISO8601", errors="raise")
    if sessions.isna().any() or sessions.dt.tz is not None or (sessions != sessions.dt.normalize()).any():
        raise ValueError("trade_date must contain local calendar dates")

    eligible = sessions.le(cutoff)
    rows = bars_df.loc[eligible].copy()
    rows["trade_date"] = sessions.loc[eligible].to_numpy()
    rows = rows.sort_values(["ts_code", "trade_date"], kind="stable").reset_index(drop=True)
    if rows["ts_code"].isna().any() or rows.duplicated(["ts_code", "trade_date"]).any():
        raise ValueError("Duplicate or missing daily-bar key")

    factors = pd.to_numeric(rows["adj_factor"], errors="raise").astype("float64")
    numeric = {
        col: pd.to_numeric(rows[col], errors="raise").astype("float64")
        for col in PRICE_COLUMNS if col in rows
    }
    if "close" not in numeric:
        raise ValueError("close is required")
    priced = pd.DataFrame(numeric, index=rows.index).notna().any(axis=1)
    if ((factors.notna() & (~np.isfinite(factors) | factors.le(0))) | (priced & factors.isna())).any():
        raise ValueError("Each priced row requires a finite positive adjustment factor")
    anchor = factors.groupby(rows["ts_code"], sort=False).transform("last")
    relative_factor = factors / anchor
    for name, values in numeric.items():
        if (values.notna() & (~np.isfinite(values) | values.le(0))).any():
            raise ValueError(f"Invalid raw {name} price")
        rows[f"adj_{name}"] = values * relative_factor
    rows["adj_return"] = rows.groupby("ts_code", sort=False)["adj_close"].pct_change(fill_method=None)
    return rows


def _local_clock(value: datetime | str) -> datetime:
    parsed = datetime.fromisoformat(value) if isinstance(value, str) else value
    if not isinstance(parsed, datetime) or (isinstance(value, str) and len(value.strip()) <= 10):
        raise ValueError("A timestamp with a time is required")
    return parsed.replace(tzinfo=SHANGHAI) if parsed.tzinfo is None else parsed.astimezone(SHANGHAI)


def map_event_tradable_clock(
    *,
    ann_date: date | str,
    ts_precision: str,
    trading_calendar: Iterable[date | str],
    exchange_published_at: datetime | str | None = None,
    provider_received_at: datetime | str | None = None,
    first_seen_at: datetime | str | None = None,
    admitted_at: datetime | str | None = None,
    provenance_mode: str = "historical_reconstruction",
    intraday_policy: Literal["next_window", "next_session"] = "next_window",
) -> EventTradableClock:
    """Map the latest evidenced clock to an execution window on a verified calendar.

    At an exact window boundary, intraday news waits for the following window.
    A date-only announcement starts with a next-session floor; later clocks can
    delay availability further. Reconstructed rows may omit unobserved clocks.
    """
    def session_date(value: date | str) -> date:
        if isinstance(value, datetime):
            raise ValueError("The trading calendar must contain dates")
        return date.fromisoformat(value) if isinstance(value, str) else value

    dates = tuple(sorted({session_date(value) for value in trading_calendar}))
    day_set = set(dates)
    announced = session_date(ann_date)
    if ts_precision not in {"minute_verified", "date_only_conservative"}:
        raise ValueError("Unknown timestamp precision")
    if provenance_mode not in {"live_captured", "historical_reconstruction"}:
        raise ValueError("Unknown event provenance")
    if intraday_policy not in {"next_window", "next_session"}:
        raise ValueError("Unknown intraday event policy")

    values = (exchange_published_at, provider_received_at, first_seen_at, admitted_at)
    if ts_precision == "minute_verified" and exchange_published_at is None:
        raise ValueError("Minute-verified events require the exchange publication clock")
    if provenance_mode == "live_captured" and any(value is None for value in values[1:]):
        raise ValueError("Live events require receipt, first-seen and admission clocks")

    def at_next_open(day: date) -> EventTradableClock:
        following = next((session for session in dates if session > day), None)
        if following is None:
            raise ValueError("Trading calendar does not include the next eligible session")
        return EventTradableClock(following, EXEC_WINDOWS[0])

    def at_available(stamp: datetime) -> EventTradableClock:
        local_day, clock = stamp.date(), stamp.time()
        if local_day not in day_set or clock >= time(14, 15):
            return at_next_open(local_day)
        if clock < time(9, 15):
            return EventTradableClock(local_day, EXEC_WINDOWS[0])
        if intraday_policy == "next_session":
            return at_next_open(local_day)
        return EventTradableClock(local_day, next(name for name, boundary in WINDOW_CLOCKS[1:] if boundary > clock))

    clocks = [_local_clock(value) for value in values if value is not None]
    if clocks != sorted(clocks):
        raise ValueError("Event clocks are out of causal order")
    if clocks and clocks[0].date() < announced:
        raise ValueError("Event availability precedes the local announcement date")
    if ts_precision == "date_only_conservative":
        floor = at_next_open(announced)
        if not clocks or clocks[-1] < datetime.combine(floor.first_tradable_session, time(9, 15), SHANGHAI):
            return floor
        return at_available(clocks[-1])
    return at_available(clocks[-1])


def _positive_decimal(value: object) -> Decimal | None:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return number if number.is_finite() and number > 0 else None


def classify_slice_limit_state(
    price: object, up_limit: object, down_limit: object, limit_status: str,
) -> LimitState:
    """Classify a real slice price; unknown evidence is a blocking state."""
    if limit_status not in {"bounded", "unbounded", "missing"}:
        raise ValueError("Unknown daily limit status")
    if limit_status == "missing":
        return "missing_limit"
    if limit_status == "unbounded" and (up_limit is not None or down_limit is not None):
        return "missing_limit"
    upper, lower = _positive_decimal(up_limit), _positive_decimal(down_limit)
    if limit_status == "bounded" and (upper is None or lower is None or lower >= upper):
        return "missing_limit"
    current = _positive_decimal(price)
    if current is None:
        raise ValueError("A finite positive slice price is required")
    if limit_status == "unbounded":
        return "unbounded"
    if current >= upper:
        return "limit_up"
    if current <= lower:
        return "limit_down"
    return "normal"

"""Materialize causal execution slices from normalized 5-minute bars."""

from datetime import date, datetime, time, timedelta

import pyarrow as pa

from .config import SHANGHAI
from .pit_rules import WINDOW_CLOCKS, classify_slice_limit_state
from .schemas import SCHEMAS, minute_clocks, validate_table


def _bar_closes(session: date) -> tuple[datetime, ...]:
    return tuple(datetime.combine(session, start, SHANGHAI) + timedelta(minutes=minute)
                 for start in (time(9, 30), time(13))
                 for minute in range(5, 121, 5))


def materialize_exec_slices(
    ts_code: str,
    trade_date: date,
    bars: pa.Table,
    *,
    opening_price: float | None = None,
    limit_status: str = "missing",
    up_limit: float | None = None,
    down_limit: float | None = None,
) -> pa.Table:
    """Return six slices. Cumulative amount and VWAP cover continuous trading.

    Input bars use end timestamps and normalized shares/yuan. A missing bar
    prevents reporting cumulative statistics through that window.
    """
    validate_table("raw_bars_5m", bars)
    rows = bars.drop(["bar_time"]).to_pylist()
    if any(row["ts_code"] != ts_code or row["trade_date"] != trade_date for row in rows):
        raise ValueError("The slice builder accepts one symbol and one session")
    closes = _bar_closes(trade_date)
    by_clock = dict(zip(minute_clocks(bars), rows, strict=True))
    if not set(by_clock).issubset(closes):
        raise ValueError("5-minute input does not follow the continuous-trading interval close grid")

    slice_rows = []
    for window, clock in WINDOW_CLOCKS:
        end = datetime.combine(trade_date, clock, SHANGHAI)
        expected = [stamp for stamp in closes if stamp <= end]
        completed = [by_clock[stamp] for stamp in expected if stamp in by_clock]
        complete = len(completed) == len(expected)
        amount = sum(row["amount"] for row in completed) if complete else None
        volume = sum(row["vol"] for row in completed) if complete else None
        price = opening_price if window == "09:30" else by_clock.get(end, {}).get("close")
        state = "missing_price" if price is None else classify_slice_limit_state(price, up_limit, down_limit, limit_status)
        blocked = state in {"missing_price", "missing_limit"}
        slice_rows.append({
            "ts_code": ts_code, "trade_date": trade_date, "slice_window": window, "slice_price": price,
            "cumulative_amount": amount, "vwap": amount / volume if volume else None,
            "is_limit_up_at_slice": None if blocked else state == "limit_up",
            "is_limit_down_at_slice": None if blocked else state == "limit_down",
            "limit_check_status": state,
        })
    result = pa.Table.from_pylist(slice_rows, schema=SCHEMAS["intraday_exec_slices"])
    validate_table("intraday_exec_slices", result)
    return result

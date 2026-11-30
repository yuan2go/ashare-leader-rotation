"""Causal two-sided Muyuan study and fixed PIT cross-stock comparisons."""

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from math import ceil
from pathlib import Path

import numpy as np

from research.pit import pit_dataset as pit
from research.v2.frictions import Position, affordable, fees

BH = "BH_10000"
TOP_LEFT = "TOP_LEFT_OVERHEAT"
TOP_MA = "TOP_RIGHT_MA10"
TOP_ATR = "TOP_RIGHT_ATR2"
TOP_HYBRID = "TOP_HYBRID"
BOTTOM_CONFIRM = "BOT_RIGHT_RECLAIM"
TOPS = (TOP_LEFT, TOP_MA, TOP_ATR, TOP_HYBRID)
BOTTOMS = ("BOT_OVERSOLD", "BOT_OVERSOLD_STRICT", "BOT_DRYUP_BULL",
           "BOT_RSI_DIVERGENCE", BOTTOM_CONFIRM)
FLOW = "BOT_FLOW_ABSORB"
HORIZONS = (5, 10, 20)
WINDOWS = {
    "W1": ("2016-01-04", "2026-11-20"),
    "IS": ("2016-01-04", "2023-01-20"),
    "OOS": ("2023-01-21", "2026-11-20"),
    "PIG_BULL_2019_2020": ("2019-01-01", "2020-12-31"),
    "BEAR_2021_2025": ("2021-01-01", "2025-12-31"),
}
COHORT_DAY = "2015-12-31"
WAVES = {"AUG_SEP": ("2026-08-01", "2026-09-30"), "OCT_NOV": ("2026-10-01", "2026-11-20")}
INITIAL_SHARES = 10_000
BASE_SHARES = 7_000
RESERVE_SHARES = 3_000


@dataclass(slots=True)
class Tape:
    days: np.ndarray
    opening: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    ref: np.ndarray
    volume: np.ndarray
    factor: np.ndarray
    opened: np.ndarray
    dividends: tuple = ()
    splits: tuple = ()


def load_muyuan(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    days = np.asarray([row["date"] for row in rows])
    pit.require(len(days) == 2887 and (days[0], days[-1]) == ("2015-01-05", "2026-11-20")
                and np.all(days[:-1] < days[1:]), "牧原签发日线日期不符")
    values = [np.asarray([float(row[field]) for row in rows])
              for field in ("open", "high", "low", "close", "ref", "volume", "factor")]
    dividends, splits = (tuple(Decimal(row[field]) for row in rows) for field in ("div", "split"))
    return Tape(days, *values, np.asarray([row["tradable"] == "1" for row in rows]), dividends, splits)


def wilder_rsi(close, period=14):
    result = np.full(len(close), np.nan)
    if len(close) <= period:
        return result
    change = np.diff(close)
    up = np.maximum(change, 0)
    down = np.maximum(-change, 0)
    gain = float(up[:period].mean())
    loss = float(down[:period].mean())
    for i in range(period, len(close)):
        if i > period:
            gain += (up[i - 1] - gain) / period
            loss += (down[i - 1] - loss) / period
        result[i] = 100 * gain / (gain + loss) if gain or loss else 50.
    return result


def rolling_mean(values, window):
    result = np.full(len(values), np.nan)
    if len(values) >= window:
        result[window - 1:] = np.lib.stride_tricks.sliding_window_view(values, window).mean(axis=-1)
    return result


def features(tape, big_ratio=None):
    """Build close-known signals from observed trading sessions, then align to the exchange calendar."""
    rows = np.flatnonzero(tape.opened & np.isfinite(tape.factor) & (tape.factor > 0)
                          & np.isfinite(tape.close) & (tape.close > 0))
    keys = (*TOPS, *BOTTOMS, *((FLOW,) if big_ratio is not None else ()))
    signals = {key: np.zeros(len(tape.days), dtype=bool) for key in keys}
    measures = {key: np.full(len(tape.days), np.nan) for key in ("bias20", "rsi14", "ma10", "atr20")}
    if not len(rows):
        return signals, measures
    factor = tape.factor[rows]
    close = tape.close[rows] * factor
    opening = tape.opening[rows] * factor
    ma10, ma20 = (rolling_mean(close, n) for n in (10, 20))
    bias = 100 * (close / ma20 - 1)
    rsi = wilder_rsi(close)
    prev = tape.ref[rows] * factor
    tr = np.maximum(tape.high[rows] * factor, prev) - np.minimum(tape.low[rows] * factor, prev)
    atr = rolling_mean(tr, 20)
    volume = tape.volume[rows]
    vol20 = rolling_mean(volume, 20)
    masks = {key: np.zeros(len(rows), dtype=bool) for key in keys}
    masks[TOP_LEFT] = (bias >= 8) & (rsi >= 70)
    masks["BOT_OVERSOLD"] = (bias <= -6) & (rsi <= 35)
    masks["BOT_OVERSOLD_STRICT"] = (bias <= -8) & (rsi <= 32)
    masks["BOT_DRYUP_BULL"] = (bias <= -5) & (volume > 0) & (volume < .70 * vol20) & (close > opening)
    for i in range(19, len(rows)):
        masks[TOP_ATR][i] = atr[i] > 0 and close[i - 19:i + 1].max() - close[i] >= 2 * atr[i]
        recent = bias[max(0, i - 10):i]
        masks[TOP_MA][i] = bool((recent >= 6).any() and close[i - 1] >= ma10[i - 1] and close[i] < ma10[i])
        masks[BOTTOM_CONFIRM][i] = bool((recent <= -6).any() and close[i - 1] <= ma10[i - 1] and close[i] > ma10[i]
                                           and vol20[i] > 0 and volume[i] >= 1.1 * vol20[i])
        if i >= 20:
            # Most recent prior trough wins a price tie.
            past = close[i - 20:i]
            trough = i - 1 - np.argmin(past[::-1])
            masks["BOT_RSI_DIVERGENCE"][i] = close[i] < close[trough] and rsi[i] - rsi[trough] >= 3
    masks[TOP_HYBRID] = masks[TOP_LEFT] | masks[TOP_ATR]
    if big_ratio is not None:
        with np.errstate(invalid="ignore", divide="ignore"):
            daily_pct = 100 * (close / prev - 1)
        masks[FLOW] = ((daily_pct <= -1) | (bias <= -5)) & (np.asarray(big_ratio)[rows] >= .03)
    for key in keys:
        signals[key][rows] = masks[key]
    for key, value in zip(measures, (bias, rsi, ma10 / factor, atr / factor), strict=True):
        measures[key][rows] = value
    return signals, measures


def forward(tape, horizon):
    """Enter T+1 open and mark the h-th subsequent market session at its close."""
    opened = np.where(tape.opened, tape.opening * tape.factor, np.nan)
    closed = np.where(tape.opened, tape.close * tape.factor, np.nan)
    result = np.full(len(tape.days), np.nan)
    n = len(tape.days) - horizon
    if n > 0:
        with np.errstate(divide="ignore", invalid="ignore"):
            result[:n] = closed[horizon:] / opened[1:n + 1] - 1
    return result


def moments(values):
    return (len(values), float(values.mean() * 100), float((values > 0).mean() * 100),
            float((values < 0).mean() * 100)) if len(values) else (0, None, None, None)


def event_rows(symbol, tape, signals, *, windows=("IS", "OOS")):
    output = []
    for window in windows:
        start, end = WINDOWS[window]
        selected_day = (tape.days >= start) & (tape.days <= end) & tape.opened
        for horizon in HORIZONS:
            values = forward(tape, horizon)
            destination = np.r_[tape.days[horizon:], np.repeat("9999-99-99", horizon)][:len(tape.days)]
            eligible = selected_day & (destination <= end) & np.isfinite(values)
            bn, bm, bu, bd = moments(values[eligible])
            for key, event in signals.items():
                n, avg, up, down = moments(values[eligible & event])
                output.append(dict(symbol=symbol, window=window, signal=key, horizon=horizon,
                                   signal_days=int((selected_day & event).sum()), n=n,
                                   mean_pct=avg, win_up_pct=up, win_down_pct=down,
                                   baseline_n=bn, baseline_mean_pct=bm, baseline_up_pct=bu, baseline_down_pct=bd,
                                   excess_mean_pp=avg - bm if n and bn else None,
                                   excess_win_pp=(down - bd if key in TOPS else up - bu) if n and bn else None))
    return output


def select_bottom(rows):
    ranked = [r for r in rows if r["window"] == "IS" and r["horizon"] == 10
              and r["signal"] in BOTTOMS and r["n"] >= 12]
    return max(ranked, key=lambda r: (r["excess_mean_pp"], r["signal"]))["signal"] if ranked else BOTTOM_CONFIRM


def round_half_up(value):
    return int(value.to_integral_value(rounding=ROUND_HALF_UP))


def ticks(value):
    return round_half_up(Decimal(str(value)) * 100)


class Book:
    """Single FIFO ledger with split-adjusted strategic and trading targets."""

    def __init__(self, opening, ordinal):
        initial_price = ticks(opening)
        self.cash = RESERVE_SHARES * initial_price
        self.initial = (RESERVE_SHARES + INITIAL_SHARES) * initial_price
        self.position = Position(taxable=True)
        self.position.buy(ordinal, INITIAL_SHARES)
        self.scale = Decimal(1)

    def start(self, ordinal, dividend, split):
        pos = self.position
        for lot in tuple(pos.lots):
            if lot.locked:
                pos.unlock(lot, lot.locked)
        if dividend and pos.shares:
            payment = pos.register(float(dividend), ordinal)
            payment.paid = True
            self.cash += payment.gross_cents
        if split != 1:
            self.scale *= split
            lots = tuple(pos.lots)
            exact = [lot.shares * split for lot in lots]
            shares = [int(value) for value in exact]
            extra = round_half_up(sum(exact, Decimal(0))) - sum(shares)
            order = sorted(range(len(lots)), key=lambda i: exact[i] - shares[i], reverse=True)
            for index in order[:extra]:
                shares[index] += 1
            for lot, count in zip(lots, shares, strict=True):
                pos.resize_lot(lot, count)

    def target(self, shares):
        return round_half_up(self.scale * shares)

    def move(self, day, ordinal, op, ref, target):
        pos = self.position
        opening = ticks(op)
        lower = round_half_up(Decimal(str(ref)) * 90)
        upper = round_half_up(Decimal(str(ref)) * 110)
        if not lower < opening < upper:
            return None
        delta = self.target(target) - pos.shares
        if not delta:
            return None
        sell = delta < 0
        price = opening - 1 if sell else opening + 1
        if not lower < price < upper:
            return None
        if sell:
            maximum = min(-delta, pos.shares - pos.locked)
            quantity = maximum if maximum == pos.shares and target == 0 else maximum // 100 * 100
        else:
            quantity = affordable(price, self.cash, delta, day, etf=False, transfer=False)
        if not quantity:
            return None
        commission, stamp, _ = fees(price * quantity, day, sell=sell, etf=False, transfer=False)
        tax = pos.sell(ordinal, quantity) if sell else 0
        if sell:
            self.cash += price * quantity - commission - stamp - tax
        else:
            self.cash -= price * quantity + commission
            self.position.buy(ordinal, quantity, locked=True)
        assert self.cash >= 0
        return dict(day=day, side="sell" if sell else "buy", shares=quantity, commission_cents=commission,
                    stamp_cents=stamp, dividend_tax_cents=tax, slippage_cents=quantity,
                    holding=pos.shares, locked=pos.locked)


def replay(tape, signals, strategy):
    book = Book(tape.opening[0], date.fromisoformat(str(tape.days[0])).toordinal())
    target = INITIAL_SHARES
    nav, lots, trades = [], [], []
    for i, day in enumerate(map(str, tape.days)):
        ordinal = date.fromisoformat(day).toordinal()
        book.start(ordinal, tape.dividends[i], tape.splits[i])
        reason = None
        if i and strategy != BH:
            idx = i - 1
            if strategy == TOP_HYBRID and signals[TOP_ATR][idx]:
                target, reason = 0, TOP_ATR
            elif (signals[TOP_LEFT][idx] if strategy == TOP_HYBRID else signals[strategy][idx]):
                if target > BASE_SHARES:
                    target, reason = BASE_SHARES, strategy
            elif signals[BOTTOM_CONFIRM][idx]:
                target, reason = INITIAL_SHARES, BOTTOM_CONFIRM
            if tape.opened[i]:
                fill = book.move(day, ordinal, tape.opening[i], tape.ref[i], target)
                if fill:
                    trades.append(fill | dict(target=target, reason=reason or "PENDING_OPEN"))
        nav.append(book.cash + book.position.shares * ticks(tape.close[i]))
        lots.append(book.position.shares)
    return dict(initial=book.initial, nav=np.asarray(nav), holdings=np.asarray(lots), trades=trades)


def max_drawdown(values):
    return float((values / np.maximum.accumulate(values) - 1).min() * 100)


def metrics(tape, book, window):
    start, end = WINDOWS[window]
    i = int(np.searchsorted(tape.days, start))
    stop = int(np.searchsorted(tape.days, end, side="right"))
    values = np.r_[book["nav"][i - 1] if i else book["initial"], book["nav"][i:stop]]
    days = (date.fromisoformat(str(tape.days[stop - 1])) - date.fromisoformat(str(tape.days[i]))).days
    fills = [r for r in book["trades"] if start <= r["day"] <= end]
    return dict(window=window, cagr_pct=float(100 * ((values[-1] / values[0]) ** (365.25 / days) - 1)),
                max_dd_pct=max_drawdown(values), sells=sum(r["side"] == "sell" for r in fills),
                buys=sum(r["side"] == "buy" for r in fills),
                costs_rmb=sum(sum(r[k] for k in ("commission_cents", "stamp_cents", "dividend_tax_cents",
                                                 "slippage_cents")) for r in fills) / 100)


def paired_drawdown(tape, strategy, reference):
    first = int(np.searchsorted(tape.days, WINDOWS["OOS"][0]))
    paths = []
    for book in (strategy, reference):
        nav = book["nav"][first - 1:].astype(float)
        paths.append(nav[1:] / nav[:-1])
    a, b = paths
    observed = max_drawdown(np.r_[1., np.cumprod(a)]) - max_drawdown(np.r_[1., np.cumprod(b)])
    rng = np.random.default_rng(180300)
    blocks = ceil(len(a) / 20)
    samples = []
    for switches in rng.integers(0, 2, size=(200, blocks)):
        mask = switches.repeat(20)[:len(a)].astype(bool)
        fitted = np.cumprod(np.where(mask, a, b))
        baseline = np.cumprod(np.where(mask, b, a))
        samples.append(max_drawdown(np.r_[1., fitted]) - max_drawdown(np.r_[1., baseline]))
    return observed, (1 + sum(value >= observed - 1e-12 for value in samples)) / 201


def panel_days(snapshot):
    return np.asarray([f"{day[:4]}-{day[4:6]}-{day[6:8]}" for day in map(str, snapshot["dates"])])


def select_cohort(snapshot, catalog):
    days = panel_days(snapshot)
    i = int(np.searchsorted(days, COHORT_DAY))
    pit.require(i < len(days) and days[i] == COHORT_DAY, "PIT 选样基准日缺失")
    lookup = {row["ts_code"]: row for row in catalog}
    entries = []
    for j, code in enumerate(map(str, snapshot["codes"])):
        row = lookup[code]
        cap = snapshot["circ_mv"][i, j]
        listing = row["list_date"]
        if (code != "002714.SZ" and len(listing) == 8 and listing.isdecimal() and listing <= "20051231"
                and code.startswith(("00", "60"))
                and snapshot["is_csi300_pit"][i, j] and snapshot["is_open"][i, j]
                and np.isfinite(cap) and cap > 0):
            entries.append((code, j, row["name"], row["industry_clean"], float(cap)))
    entries.sort(key=lambda row: (-row[4], row[0]))
    pit.require(len(entries) >= 10, "PIT 基准日不足十只符合条件的主板股票")
    return [entries[i * len(entries) // 10] for i in range(10)]


def panel_tape(panel, j):
    return Tape(panel_days(panel),
                *(panel[k][:, j] for k in ("open", "high", "low", "close", "pre_close", "vol", "adj_factor", "is_open")))


def generalization(rows, bottom):
    output = {}
    for key in (TOP_LEFT, bottom):
        by_window = {}
        for window in ("IS", "OOS"):
            sample = [r["excess_mean_pp"] for r in rows if r["window"] == window and r["signal"] == key
                      and r["horizon"] == 10 and r["n"] >= 5 and r["excess_mean_pp"] is not None]
            right = sum((x < 0 if key == TOP_LEFT else x > 0) for x in sample)
            by_window[window] = dict(testable=len(sample), expected_direction=right,
                                     median_excess_pp=float(np.median(sample)) if sample else None,
                                     passes=bool(right >= 6 and (np.median(sample) < 0 if key == TOP_LEFT else np.median(sample) > 0)))
        output[key] = by_window
    return output

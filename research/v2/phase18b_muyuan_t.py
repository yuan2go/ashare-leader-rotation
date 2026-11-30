
"""Causal daily-trigger replay of a fixed 70% base position and a 30% trading sleeve."""

import csv
from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP

from research.v2.frictions import CashInterest, Position

BH = "BH_10000"
STRATEGIES = ("T1_ATR_SWING", "T2_ATR_GRID_3", "T3_ATR_TREND_GUARD")
WINDOWS = {
    "W1": ("2016-01-04", "2026-11-20"),
    "IS": ("2016-01-04", "2023-01-20"),
    "OOS": ("2023-01-21", "2026-11-20"),
    "PIG_BULL_2019_2020": ("2019-01-01", "2020-12-31"),
    "BEAR_2021_2025": ("2021-01-01", "2025-12-31"),
}
STANDARD = Decimal(".00025")
LOW = Decimal(".0001")
INITIAL_SHARES = 10_000
FIXED_SHARES = 7_000
ORDER_SHARES = 1_000
RESERVE_SHARES = 3_000
CENT = Decimal(100)


def rounded(value):
    return int(Decimal(value).to_integral_value(rounding=ROUND_HALF_UP))


def ticks(price):
    return rounded(price * CENT)


@dataclass(frozen=True)
class Bar:
    day: str
    opening: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    ref: Decimal
    dividend: Decimal
    split: Decimal
    factor: Decimal
    tradable: bool

    @property
    def ordinal(self):
        return date.fromisoformat(self.day).toordinal()

    def limits(self):
        return ticks(self.ref * Decimal(".90")), ticks(self.ref * Decimal("1.10"))


def read_bars(path):
    columns = ("open", "high", "low", "close", "ref", "div", "split", "factor")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        bars = [Bar(r["date"], *(Decimal(r[k]) for k in columns), r["tradable"] == "1")
                for r in csv.DictReader(stream)]
    if (len(bars) != 2887 or bars[0].day != "2015-01-05" or bars[-1].day != "2026-11-20"
            or any(a.day >= b.day for a, b in zip(bars, bars[1:]))):
        raise ValueError("牧原签发底稿的日期或会话数不符")
    return bars


def stamp_cents(amount, day):
    rate = Decimal(".001") if day < "2023-08-28" else Decimal(".0005")
    return rounded(amount * rate)


def orders(bars, i, strategy):
    """Use completed observations only, with declared ex-date terms in the price scale."""
    if strategy == BH or i < 20:
        return (), ()
    previous = bars[i - 1]
    adjustment = previous.factor
    ex = bars[i]
    if ex.dividend or ex.split != 1:
        adjustment *= previous.close * ex.split / (previous.close - ex.dividend)
    tail = bars[i - 20:i]
    ranges = [
        (max(b.high * b.factor, b.ref * b.factor) - min(b.low * b.factor, b.ref * b.factor))
        if b.tradable else Decimal(0) for b in tail
    ]
    atr = sum(ranges) / (20 * adjustment)
    if atr <= 0:
        return (), ()
    close = previous.close * previous.factor / adjustment
    ma20 = sum(b.close * b.factor for b in tail) / (20 * adjustment)
    if strategy == "T2_ATR_GRID_3":
        center = ma20
        lower = upper = tuple(map(Decimal, (".8", "1.6", "2.4")))
    else:
        center = close
        lower = upper = (Decimal(".9"),)
        if strategy == "T3_ATR_TREND_GUARD" and i >= 60:
            ma60 = sum(b.close * b.factor for b in bars[i - 60:i]) / (60 * adjustment)
            if close > ma20 > ma60:
                upper = (Decimal("1.4"),)
    buys = tuple(int(((center - k * atr) * CENT).to_integral_value(rounding=ROUND_FLOOR)) for k in lower)
    sells = tuple(int(((center + k * atr) * CENT).to_integral_value(rounding=ROUND_CEILING)) for k in upper)
    return tuple(p for p in buys if p > 0), sells


@dataclass
class OpenRound:
    shares: int
    net_proceeds: int


class Book:
    def __init__(self, first, commission, slip, annual_yield):
        self.position = Position(taxable=True)
        self.position.buy(first.ordinal, INITIAL_SHARES)
        self.cash = ticks(first.opening) * RESERVE_SHARES
        self.initial = self.cash + ticks(first.opening) * INITIAL_SHARES
        self.scale = Decimal(1)
        self.interest = CashInterest(annual_yield)
        self.commission, self.slip = commission, slip
        self.rounds = deque()

    @property
    def floor(self):
        return rounded(FIXED_SHARES * self.scale)

    @property
    def target(self):
        return rounded(INITIAL_SHARES * self.scale)

    def mark(self, close):
        return self.cash + self.position.shares * close

    def start(self, bar):
        pos = self.position
        for lot in pos.lots:
            if lot.locked:
                pos.unlock(lot, lot.locked)
        dividend = 0
        if bar.dividend:
            payment = pos.register(float(bar.dividend), bar.ordinal)
            payment.paid = True
            dividend = payment.gross_cents
            self.cash += dividend
            # A completed sell/rebuy cycle also gives up the dividend during its vacancy.
            for cycle in self.rounds:
                cycle.net_proceeds -= ticks(bar.dividend * cycle.shares)
        if bar.split != 1:
            self.scale *= bar.split
            lots = tuple(pos.lots)
            exact = [lot.shares * bar.split for lot in lots]
            shares = [int(n) for n in exact]
            remainder = rounded(sum(exact)) - sum(shares)
            for index in sorted(range(len(lots)), key=lambda j: exact[j] - shares[j], reverse=True)[:remainder]:
                shares[index] += 1
            for lot, size in zip(lots, shares, strict=True):
                pos.resize_lot(lot, size)
            for cycle in self.rounds:
                cycle.shares = rounded(cycle.shares * bar.split)
        assert self.floor <= pos.shares <= self.target
        return dividend

    def cost(self, amount):
        return max(500, rounded(amount * self.commission))

    def fill(self, bar, side, trigger, gap, limits, *, order_shares=ORDER_SHARES):
        pos = self.position
        sell = side == "sell"
        base = ticks(bar.opening) if gap else trigger
        lower, upper = limits
        price = max(lower, base - self.slip) if sell else min(upper, base + self.slip)
        cap = min(pos.shares - self.floor, pos.shares - pos.locked) if sell else self.target - pos.shares
        size = min(cap, rounded(order_shares * self.scale)) // 100 * 100
        if not sell:
            size = min(size, self.cash // (100 * price) * 100)
            while size and size * price + self.cost(size * price) > self.cash:
                size -= 100
        if size <= 0:
            return None
        amount = price * size
        commission = self.cost(amount)
        stamp = stamp_cents(amount, bar.day) if sell else 0
        tax = pos.sell(bar.ordinal, size) if sell else 0
        if sell:
            credit = amount - commission - stamp - tax
            self.cash += credit
            self.rounds.append(OpenRound(size, credit))
            completed = []
        else:
            debit = amount + commission
            self.cash -= debit
            pos.buy(bar.ordinal, size, locked=True)
            completed = self.complete(size, debit)
        assert self.floor <= pos.shares <= self.target and self.cash >= 0
        return dict(date=bar.day, side=side, shares=size, trigger_ticks=trigger,
                    price_ticks=price, open_gap=gap, commission_cents=commission, stamp_cents=stamp,
                    dividend_tax_cents=tax, slippage_cents=abs(price - base) * size,
                    holding=pos.shares, locked=pos.locked, floor=self.floor, target=self.target,
                    cash_cents=self.cash, completed_t=int(bool(completed)),
                    profitable_t=int(bool(completed) and sum(completed) > 0), round_pnl_cents=sum(completed))

    def complete(self, shares, debit):
        completed = []
        remaining, used = shares, 0
        while remaining and self.rounds:
            cycle = self.rounds[0]
            count = min(remaining, cycle.shares)
            credit = rounded(Decimal(cycle.net_proceeds) * count / cycle.shares)
            cash_used = rounded(Decimal(debit) * (used + count) / shares) - rounded(Decimal(debit) * used / shares)
            cycle.net_proceeds -= credit
            cycle.shares -= count
            completed.append(credit - cash_used)
            used += count
            remaining -= count
            if not cycle.shares:
                self.rounds.popleft()
        return completed


def hits(bar, triggers):
    lower, upper = bar.limits()
    low, high = ticks(bar.low), ticks(bar.high)
    if not bar.tradable or low == high and (low <= lower or high >= upper):
        return (), ()
    buys, sells = triggers
    return (tuple(p for p in buys if low <= p <= upper),
            tuple(p for p in sells if lower <= p <= high))


def execute(book, bar, hit, sides):
    opening = ticks(bar.opening)
    fills = []
    for side in sides:
        for trigger in hit[side == "sell"]:
            gap = opening >= trigger if side == "sell" else opening <= trigger
            fill = book.fill(bar, side, trigger, gap, bar.limits())
            if fill is not None:
                fills.append(fill)
    return fills


def session(book, bar, triggers, path):
    hit = hits(bar, triggers)
    buys, sells = hit
    dual = bool(buys and sells)
    opening = ticks(bar.opening)
    gap = "buy" if buys and opening <= buys[0] else "sell" if sells and opening >= sells[0] else None
    if dual:
        sides = (gap,) if gap else ()
    else:
        sides = ("buy",) if buys else ("sell",) if sells else ()
    if dual and path == "optimistic":
        paths = [sides, ("buy", "sell"), ("sell", "buy")] if gap is None else [
            sides, (gap, "sell" if gap == "buy" else "buy")]
        alternatives = []
        for sequence in paths:
            alternative = deepcopy(book)
            fills = execute(alternative, bar, hit, sequence)
            alternatives.append((alternative, fills))
        book, fills = max(alternatives, key=lambda value: value[0].mark(ticks(bar.close)))
    else:
        fills = execute(book, bar, hit, sides)
    return book, fills, dual


def replay(bars, strategy, commission, slip, annual_yield, path, schedule):
    book = Book(bars[0], commission, slip, annual_yield)
    daily, trades = [], []
    old_cash = book.cash
    for i, bar in enumerate(bars):
        dividend = book.start(bar)
        book, fills, dual = session(book, bar, schedule[i], path)
        elapsed = bar.ordinal - bars[i - 1].ordinal if i else 0
        month_end = i + 1 < len(bars) and bar.day[:7] != bars[i + 1].day[:7]
        interest = book.interest.accrue(elapsed, old_cash, book.cash, month_end=month_end)
        book.cash += interest
        daily.append(dict(date=bar.day, equity=book.mark(ticks(bar.close)), dual=dual,
                          dividend=dividend, interest=interest, holding=book.position.shares))
        trades.extend(fills)
        old_cash = book.cash
    return book.initial, daily, trades


def statistics(initial, daily, trades, span):
    selected = [i for i, r in enumerate(daily) if span[0] <= r["date"] <= span[1]]
    first, last = selected[0], selected[-1]
    start = daily[first - 1]["equity"] if first else initial
    peak, max_dd = start, 0.
    for i in selected:
        mark = daily[i]["equity"]
        peak = max(peak, mark)
        max_dd = min(max_dd, 100 * (mark / peak - 1))
    end = daily[last]["equity"]
    first_day, last_day = daily[first]["date"], daily[last]["date"]
    days = (date.fromisoformat(last_day) - date.fromisoformat(first_day)).days
    fills = [r for r in trades if first_day <= r["date"] <= last_day]
    completed = sum(r["completed_t"] for r in fills)
    win_rate = sum(r["profitable_t"] for r in fills) / completed * 100 if completed else None
    costs = {k: sum(r[k + "_cents"] for r in fills) / 100
             for k in ("commission", "stamp", "dividend_tax", "slippage")}
    return dict(first=first_day, last=last_day, sessions=len(selected),
                net_return_pct=100 * (end / start - 1), cagr_pct=100 * ((end / start) ** (365.25 / days) - 1),
                max_dd_pct=max_dd, fills=len(fills), completed_t=completed, win_rate_pct=win_rate,
                same_day_dual_hit_count=sum(daily[i]["dual"] for i in selected),
                fee_and_stamp_rmb=costs["commission"] + costs["stamp"],
                **{k + "_rmb": v for k, v in costs.items()})

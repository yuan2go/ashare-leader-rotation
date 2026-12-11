"""Raw-price opening execution with a separate total-return accounting proxy."""

from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from ..pit_rules import classify_slice_limit_state

D = Decimal
CENT = D("0.01")
ZERO = D(0)
MIN_COMMISSION = D(5)
COMMISSION_RATE = D("0.00025")
CORPORATE_ACTION_ACCOUNTING = "adj_factor_total_return_proxy"


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def price(value) -> Decimal | None:
    if value is None:
        return None
    parsed = D(str(value))
    return parsed if parsed.is_finite() and parsed > 0 else None


def buy_lot(code: str, shares: int) -> int:
    if code.startswith("688"):
        return shares if shares >= 200 else 0
    return max(shares, 0) // 100 * 100


def fees(day: date, gross: Decimal, sell: bool) -> tuple[Decimal, Decimal, Decimal]:
    stamp_rate = D("0.001") if day < date(2023, 8, 28) else D("0.0005")
    return (
        money(max(MIN_COMMISSION, gross * COMMISSION_RATE)),
        money(gross * D("0.00001")),
        money(gross * stamp_rate) if sell else ZERO,
    )


@dataclass(frozen=True)
class CostScenario:
    slip: Decimal
    delay: int


SCENARIOS = {
    "primary": CostScenario(D("0.0007"), 0),
    "stress": CostScenario(D("0.0014"), 1),
}


@dataclass(frozen=True)
class Bar:
    open: float | None
    close: float | None
    adj_factor: float | None
    suspended: bool = False
    limit_status: str = "missing"
    up_limit: float | None = None
    down_limit: float | None = None
    suspended_at_open: bool = False


@dataclass
class Position:
    code: str
    shares: int
    acquired: int
    entry_factor: Decimal
    adjusted_mark: Decimal

    @property
    def value(self) -> Decimal:
        return money(self.shares * self.adjusted_mark / self.entry_factor)

    def mark(self, raw, factor) -> None:
        raw, factor = price(raw), price(factor)
        if raw is not None and factor is not None:
            self.adjusted_mark = raw * factor


@dataclass(frozen=True)
class Fill:
    session: str
    sleeve: str
    code: str
    side: str
    shares: int
    raw_open: Decimal
    effective_price: Decimal
    gross: Decimal
    commission: Decimal
    transfer_fee: Decimal
    stamp_tax: Decimal
    slippage: Decimal
    proxy_settlement: Decimal
    signal_id: str


@dataclass(frozen=True)
class BuyQuote:
    shares: int
    raw: Decimal
    factor: Decimal
    executed: Decimal
    gross: Decimal
    charges: tuple[Decimal, Decimal, Decimal]
    expense: Decimal


class Engine:
    """Each sleeve owns its cash. Positions and open orders use physical shares."""

    def __init__(self, sessions, get_bar, *, capital=450_000, sleeves=("portfolio",),
                 scenario="primary", weight_cap=0.10, unfunded_sleeves=(), delist_dates=None):
        funded = tuple(sleeve for sleeve in sleeves if sleeve not in unfunded_sleeves)
        if not funded or len(set(sleeves)) != len(sleeves) or set(unfunded_sleeves) - set(sleeves):
            raise ValueError("Unique sleeves are required")
        self.sessions = tuple(sessions)
        if self.sessions != tuple(sorted(set(self.sessions))):
            raise ValueError("Sessions must be strictly increasing")
        self.get_bar = get_bar
        self.delist_dates = dict(delist_dates or {})
        self.capital = money(D(str(capital)))
        self.weight_cap = D(str(weight_cap))
        if self.capital <= 0 or not 0 < self.weight_cap <= 1:
            raise ValueError("Positive capital and a weight cap in (0, 1] are required")
        self.cost = SCENARIOS[scenario]
        self.scenario = scenario
        unit = money(self.capital / len(funded))
        self.cash = {sleeve: unit if sleeve in funded else ZERO for sleeve in sleeves}
        self.cash[funded[-1]] = self.capital - unit * (len(funded) - 1)
        self.positions = {sleeve: {} for sleeve in sleeves}
        self.pending_exits = {}
        self.fills = []
        self.orders = []
        self.cash_transfers = []
        self.delist_settlements = []
        self.ledger = []
        self.contribution = defaultdict(Decimal)
        self.offset = -1
        self._closed = True
        self._previous_marks = {}

    def _bar(self, code):
        if code not in self._bars:
            self._bars[code] = self.get_bar(self.sessions[self.offset], code)
        return self._bars[code]

    def _marks(self):
        marks = defaultdict(Decimal)
        for book in self.positions.values():
            for code, position in book.items():
                marks[code] += position.value
        return dict(marks)

    def equity(self, sleeve=None):
        if sleeve is None:
            return sum(self.cash.values(), ZERO) + sum(self._marks().values(), ZERO)
        return self.cash[sleeve] + sum((p.value for p in self.positions[sleeve].values()), ZERO)

    def start(self, offset):
        if not self._closed or offset != self.offset + 1:
            raise ValueError("Process each session open and close exactly once")
        self.offset = offset
        self._closed = False
        self._bars = {}
        self._flows = defaultdict(Decimal)
        self._settle_delistings()
        self._mark("open")
        self._retry_exits()

    def _settle_delistings(self):
        day = self.sessions[self.offset]
        for sleeve, holdings in self.positions.items():
            for code in sorted(holdings.keys() & self.delist_dates.keys()):
                delisted = self.delist_dates[code]
                if day < delisted:
                    continue
                position = holdings.pop(code)
                reference_day, raw, factor = None, None, None
                for previous in reversed(self.sessions[:self.offset]):
                    bar = self.get_bar(previous, code)
                    if bar is None or bar.suspended:
                        continue
                    close, adjusted = price(bar.close), price(bar.adj_factor)
                    if close is not None and adjusted is not None:
                        reference_day, raw, factor = previous, close, adjusted
                        position.mark(raw, factor)
                        break
                proceeds = position.value
                self.cash[sleeve] += proceeds
                self._flows[code] += proceeds
                pending = self.pending_exits.pop((sleeve, code), None)
                self._attempt(sleeve, code, "sell", pending or "", "delist_settlement")
                self.delist_settlements.append({"session": day, "sleeve": sleeve, "code": code, "delist_date": delisted,
                                                "shares": position.shares, "reference_session": reference_day,
                                                "reference_close": raw, "reference_adj_factor": factor,
                                                "basis": "last_valid_close" if reference_day else "last_known_mark",
                                                "cash_credit": proceeds})

    def _mark(self, column):
        for book in self.positions.values():
            for code, position in book.items():
                bar = self._bar(code)
                if bar is not None:
                    position.mark(getattr(bar, column), bar.adj_factor)

    def _reason(self, code, sell):
        if code in self.delist_dates and self.sessions[self.offset] >= self.delist_dates[code]:
            return "delisted"
        bar = self._bar(code)
        if bar is None:
            return "missing_bar"
        if bar.suspended or bar.suspended_at_open:
            return "suspended"
        if price(bar.open) is None or price(bar.adj_factor) is None:
            return "missing_open_or_factor"
        state = classify_slice_limit_state(bar.open, bar.up_limit, bar.down_limit, bar.limit_status)
        blocked = {"missing_limit", "limit_down" if sell else "limit_up"}
        return state if state in blocked else None

    def _attempt(self, sleeve, code, side, signal_id, status):
        self.orders.append({
            "session": self.sessions[self.offset], "sleeve": sleeve, "code": code,
            "side": side, "signal_id": signal_id, "status": status,
        })
        return status

    def _trade_terms(self, raw, shares, sell):
        direction = -1 if sell else 1
        # The exchange gate uses raw open. This is an effective cost, not an exchange quote.
        executed = raw * (1 + direction * self.cost.slip)
        gross = money(executed * shares)
        return executed, gross, fees(self.sessions[self.offset], gross, sell)

    def transfer_cash(self, source, destination, amount):
        self._check_open()
        if source == destination or not ZERO < amount <= self.cash[source]:
            raise ValueError("Cash transfers require distinct sleeves and available funds")
        self.cash[destination] += amount
        self.cash[source] -= amount
        self.cash_transfers.append({"session": self.sessions[self.offset], "source": source,
                                    "destination": destination, "amount": amount})

    def quote_buy(self, sleeve, code, budget, *, sleeve_cap=None, min_gross=ZERO):
        """Size an order against a proposed budget, before transferring any cash."""
        self._check_open()
        reason = self._reason(code, sell=False)
        if code in self.positions[sleeve]:
            reason = "already_held"
        if reason is None:
            bar = self._bar(code)
            raw, factor = price(bar.open), price(bar.adj_factor)
            unit, _, _ = self._trade_terms(raw, 0, False)
            budget = D(str(budget))
            marks = self._marks()
            equity = sum(self.cash.values(), ZERO) + sum(marks.values(), ZERO)
            existing = marks.get(code, ZERO)
            room = equity * self.weight_cap - existing
            sleeve_value = self.equity(sleeve) - self.cash[sleeve] if sleeve_cap is not None else ZERO
            sleeve_room = equity * sleeve_cap - sleeve_value if sleeve_cap is not None else room
            shares = buy_lot(code, int(min((budget - MIN_COMMISSION) / unit, room / raw, sleeve_room / raw)))
            while shares:
                executed, gross, charges = self._trade_terms(raw, shares, False)
                if gross < min_gross:
                    return "minimum_notional", None
                expense = gross + sum(charges, ZERO)
                marked = money(raw * shares)
                equity_after = equity + marked - expense
                if (expense <= budget and existing + marked <= equity_after * self.weight_cap
                        and (sleeve_cap is None or sleeve_value + marked <= equity_after * sleeve_cap)):
                    return "filled", BuyQuote(shares, raw, factor, executed, gross, charges, expense)
                shares = buy_lot(code, shares - (1 if code.startswith("688") else 100))
            reason = "weight_cap" if room < raw * (200 if code.startswith("688") else 100) else "cash_or_lot"
        return reason, None

    def buy(self, sleeve, code, budget, signal_id="", *, sleeve_cap=None, min_gross=ZERO):
        status, quote = self.quote_buy(sleeve, code, min(self.cash[sleeve], D(str(budget))),
                                      sleeve_cap=sleeve_cap, min_gross=min_gross)
        if quote is not None:
            self.cash[sleeve] -= quote.expense
            self.positions[sleeve][code] = Position(code, quote.shares, self.offset, quote.factor, quote.raw * quote.factor)
            self._record(sleeve, code, False, quote.shares, quote.raw, quote.executed, quote.gross, quote.charges, ZERO, signal_id)
        return self._attempt(sleeve, code, "buy", signal_id, status)

    def _record(self, sleeve, code, sell, shares, raw, executed, gross, charges, proxy, signal_id):
        side = "sell" if sell else "buy"
        slippage = abs(gross - money(raw * shares))
        self.fills.append(Fill(self.sessions[self.offset], sleeve, code, side, shares, raw, executed,
                               gross, *charges, slippage, proxy, signal_id))
        self._flows[code] += gross + proxy - sum(charges, ZERO) if sell else -gross - sum(charges, ZERO)

    def exit(self, sleeve, code, signal_id="", *, retry=True):
        self._check_open()
        key = sleeve, code
        if key in self.pending_exits:
            return "exit_pending"
        position = self.positions[sleeve].get(code)
        if position is None:
            return "not_held"
        self.pending_exits[key] = signal_id
        status = self._sell(sleeve, code, signal_id)
        if status != "filled" and not retry:
            del self.pending_exits[key]
        return status

    def _retry_exits(self):
        for (sleeve, code), signal_id in sorted(self.pending_exits.items()):
            self._sell(sleeve, code, signal_id)

    def _sell(self, sleeve, code, signal_id):
        position = self.positions[sleeve][code]
        reason = "t_plus_one" if self.offset <= position.acquired else self._reason(code, sell=True)
        if reason is not None:
            return self._attempt(sleeve, code, "sell", signal_id, reason)
        bar = self._bar(code)
        raw = price(bar.open)
        executed, gross, charges = self._trade_terms(raw, position.shares, True)
        # The factor changes the value of the economic holding, never the physical order.
        proxy = position.value - money(raw * position.shares)
        self.cash[sleeve] += gross + proxy - sum(charges, ZERO)
        self._record(sleeve, code, True, position.shares, raw, executed, gross, charges, proxy, signal_id)
        del self.positions[sleeve][code]
        del self.pending_exits[sleeve, code]
        return self._attempt(sleeve, code, "sell", signal_id, "filled")

    def _check_open(self):
        if self._closed:
            raise ValueError("Orders require an open execution phase")

    def close(self):
        self._check_open()
        self._mark("close")
        marks = self._marks()
        for code in sorted(marks.keys() | self._previous_marks.keys() | self._flows.keys()):
            self.contribution[code] += marks.get(code, ZERO) - self._previous_marks.get(code, ZERO) + self._flows[code]
        self._previous_marks = marks
        equity = sum(self.cash.values(), ZERO) + sum(marks.values(), ZERO)
        high = max(self.capital, equity, self.ledger[-1]["high_water"] if self.ledger else self.capital)
        self.ledger.append({
            "session": self.sessions[self.offset], "cash": sum(self.cash.values(), ZERO), "equity": equity,
            "high_water": high, "drawdown": equity / high - 1,
            "positions": [
                {"sleeve": sleeve, "code": code, "shares": p.shares, "value": p.value,
                 "exit_pending": (sleeve, code) in self.pending_exits}
                for sleeve, book in self.positions.items() for code, p in sorted(book.items())
            ],
        })
        self._closed = True

    def audit(self):
        return {
            "corporate_action_accounting": CORPORATE_ACTION_ACCOUNTING,
            "individual_dividend_tax_deducted": False,
            "scenario": self.scenario, "slippage_bps_per_side": self.cost.slip * 10_000,
            "extra_execution_sessions": self.cost.delay, "initial_capital": self.capital,
            "daily": self.ledger, "fills": [asdict(fill) for fill in self.fills], "orders": self.orders,
            **({"cash_transfers": self.cash_transfers} if self.cash_transfers else {}),
            **({"delist_settlements": self.delist_settlements} if self.delist_settlements else {}),
            "net_contribution": dict(self.contribution),
        }

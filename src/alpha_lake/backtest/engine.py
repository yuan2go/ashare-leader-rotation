"""Raw-price opening execution with a separate total-return accounting proxy."""

from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from ..pit_rules import classify_slice_limit_state

D = Decimal
CENT = D("0.01")
ZERO = D(0)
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
        money(max(D(5), gross * D("0.00025"))),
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


class Engine:
    """Each sleeve owns its cash. Positions and open orders use physical shares."""

    def __init__(self, sessions, get_bar, *, capital=450_000, sleeves=("portfolio",),
                 scenario="primary", weight_cap=0.10):
        if not sleeves or len(set(sleeves)) != len(sleeves):
            raise ValueError("Unique sleeves are required")
        self.sessions = tuple(sessions)
        if self.sessions != tuple(sorted(set(self.sessions))):
            raise ValueError("Sessions must be strictly increasing")
        self.get_bar = get_bar
        self.capital = money(D(str(capital)))
        self.weight_cap = D(str(weight_cap))
        if self.capital <= 0 or not 0 < self.weight_cap <= 1:
            raise ValueError("Positive capital and a weight cap in (0, 1] are required")
        self.cost = SCENARIOS[scenario]
        self.scenario = scenario
        unit = money(self.capital / len(sleeves))
        self.cash = dict.fromkeys(sleeves, unit)
        self.cash[sleeves[-1]] = self.capital - unit * (len(sleeves) - 1)
        self.positions = {sleeve: {} for sleeve in sleeves}
        self.pending_exits = {}
        self.fills = []
        self.orders = []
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
        self._mark("open")
        self._retry_exits()

    def _mark(self, column):
        for book in self.positions.values():
            for code, position in book.items():
                bar = self._bar(code)
                if bar is not None:
                    position.mark(getattr(bar, column), bar.adj_factor)

    def _reason(self, code, sell):
        bar = self._bar(code)
        if bar is None:
            return "missing_bar"
        if bar.suspended:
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

    def buy(self, sleeve, code, budget, signal_id=""):
        self._check_open()
        reason = self._reason(code, sell=False)
        if code in self.positions[sleeve]:
            reason = "already_held"
        if reason is None:
            bar = self._bar(code)
            raw, factor = price(bar.open), price(bar.adj_factor)
            unit, _, _ = self._trade_terms(raw, 0, False)
            budget = min(self.cash[sleeve], D(str(budget)))
            equity = self.equity()
            existing = self._marks().get(code, ZERO)
            room = equity * self.weight_cap - existing
            shares = buy_lot(code, int(min((budget - D(5)) / unit, room / raw)))
            while shares:
                executed, gross, charges = self._trade_terms(raw, shares, False)
                expense = gross + sum(charges, ZERO)
                marked = money(raw * shares)
                if expense <= budget and existing + marked <= (equity + marked - expense) * self.weight_cap:
                    self.cash[sleeve] -= expense
                    self.positions[sleeve][code] = Position(code, shares, self.offset, factor, raw * factor)
                    self._record(sleeve, code, False, shares, raw, executed, gross, charges, ZERO, signal_id)
                    return self._attempt(sleeve, code, "buy", signal_id, "filled")
                shares = buy_lot(code, shares - (1 if code.startswith("688") else 100))
            reason = "weight_cap" if room < raw * (200 if code.startswith("688") else 100) else "cash_or_lot"
        return self._attempt(sleeve, code, "buy", signal_id, reason)

    def _record(self, sleeve, code, sell, shares, raw, executed, gross, charges, proxy, signal_id):
        side = "sell" if sell else "buy"
        slippage = abs(gross - money(raw * shares))
        self.fills.append(Fill(self.sessions[self.offset], sleeve, code, side, shares, raw, executed,
                               gross, *charges, slippage, proxy, signal_id))
        self._flows[code] += gross + proxy - sum(charges, ZERO) if sell else -gross - sum(charges, ZERO)

    def exit(self, sleeve, code, signal_id=""):
        self._check_open()
        key = sleeve, code
        if key in self.pending_exits:
            return "exit_pending"
        position = self.positions[sleeve].get(code)
        if position is None:
            return "not_held"
        self.pending_exits[key] = signal_id
        return self._sell(sleeve, code, signal_id)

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
            "net_contribution": dict(self.contribution),
        }

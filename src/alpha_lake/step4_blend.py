"""B2 rotations and the sealed C2 tape in a single Engine account."""

from collections import defaultdict
from dataclasses import asdict

from .backtest.engine import Engine
from .step3b import require
from .step3c import buffer_rank
from .step4 import CAPITAL
from .strategies import track_b_staggered as b
from .strategies import track_c_pead_orj as c
from .strategies.track_bc_blend import EVENT_CAP, EVENT_SLEEVE, EVENT_SLOTS, MIN_NOTIONAL, POSITION_CAP

COHORTS = tuple(f"Cohort {i}" for i in range(10))
SLOTS = 2


def rotation(engine, ranked):
    i = engine.offset
    sleeve = COHORTS[i % len(COHORTS)]
    held = engine.positions[sleeve]
    occupied = set().union(*engine.positions.values())
    targets = [code for code in ranked[:buffer_rank(len(ranked))]
               if code in held and (sleeve, code) not in engine.pending_exits]
    for code in ranked:
        if len(targets) == SLOTS:
            break
        if code not in occupied:
            targets.append(code)
    return b.Rotation(i, sleeve, tuple(targets))


def enter_event(engine, signal, due, reduced):
    """Adapt the signed funding waterfall to ten lenders without changing its globals."""
    code, ident = signal.code, f"C2:{signal.event_id}"
    limits = {"sleeve_cap": EVENT_CAP, "min_gross": MIN_NOTIONAL}
    _, desired = engine.quote_buy(EVENT_SLEEVE, code, engine.equity() * POSITION_CAP, **limits)
    if desired and due and sum(engine.cash.values()) < desired.expense:
        # Retained names keep their relative rank order on the primary tape.
        for candidate in reversed(due.targets):
            if candidate not in engine.positions[due.sleeve]:
                continue
            if engine.exit(due.sleeve, candidate, f"BC:fund:{ident}", retry=False) == "filled":
                reduced.add(candidate)
                if sum(engine.cash.values()) >= desired.expense:
                    break
    budget = min(engine.equity() * POSITION_CAP, sum(engine.cash.values()))
    _, quote = engine.quote_buy(EVENT_SLEEVE, code, budget, **limits)
    if quote:
        for source in sorted(COHORTS, key=engine.cash.__getitem__, reverse=True):
            amount = min(quote.expense - engine.cash[EVENT_SLEEVE], engine.cash[source])
            if amount > 0:
                engine.transfer_cash(source, EVENT_SLEEVE, amount)
            if engine.cash[EVENT_SLEEVE] >= quote.expense:
                break
    return engine.buy(EVENT_SLEEVE, code, budget, ident, **limits)


def event_orders(engine, pending, filled, due, reduced):
    held = engine.positions[EVENT_SLEEVE]
    carry = []
    for start, signal in pending:
        if signal.event_id in filled or signal.code in held:
            continue
        if len(held) >= EVENT_SLOTS or any(signal.code in engine.positions[s] for s in COHORTS):
            if engine.offset == start:
                carry.append((start, signal))
            continue
        status = enter_event(engine, signal, due, reduced)
        if status == "filled":
            filled.add(signal.event_id)
        elif engine.offset == start and (c.retryable_entry(status, "C2")
                                         or status in {"cash_or_lot", "minimum_notional"}):
            carry.append((start, signal))
    return carry


def replay(market, ranks, *, capital=CAPITAL, events=None, excluded=(), primary_tape=None):
    primary = primary_tape is None
    tape = [] if primary else primary_tape
    reserve = () if events is None else (EVENT_SLEEVE,)
    engine = Engine(market.sessions, market.get_bar, capital=capital, weight_cap=POSITION_CAP,
                    scenario="primary" if primary else "stress", sleeves=COHORTS + reserve,
                    unfunded_sleeves=reserve, delist_dates=market.delist_dates)
    arrivals = defaultdict(list)
    for start, signal in c.planned_entries(events or (), "C2", 0, engine.cost.delay, excluded):
        arrivals[start].append((start, signal))
    filled, pending = set(), []
    require(len(ranks) == len(engine.sessions) and (primary or len(tape) == len(ranks)), "Incomplete tape")
    for i in range(len(engine.sessions)):
        engine.start(i)
        if reserve:
            c.expire_positions(engine, EVENT_SLEEVE, 15, "BC")
        j = i - 1 - engine.cost.delay
        due = tape[j] if j >= 0 else None
        if due:
            require(due.signal_at == j and due.sleeve == COHORTS[j % len(COHORTS)], "Rotation clock mismatch")
            b.rotation_exits(engine, due)
            if reserve and engine.cash[EVENT_SLEEVE] > 0:
                engine.transfer_cash(EVENT_SLEEVE, due.sleeve, engine.cash[EVENT_SLEEVE])
        reduced = set()
        if reserve:
            pending.extend(sorted(arrivals[i], key=lambda a: (a[1].reaction, a[1].code, a[1].event_id)))
            pending = event_orders(engine, pending, filled, due, reduced)
        if due:
            sleeve = due.sleeve
            budget = engine.equity(sleeve) / SLOTS
            for code in due.targets:
                if len(engine.positions[sleeve]) == SLOTS:
                    break
                if code not in reduced and not any(code in book for book in engine.positions.values()):
                    engine.buy(sleeve, code, budget, b.rotation_id(engine, due))
        engine.close()
        if primary:
            ranked = tuple(code for code in ranks[i] if code not in excluded) if excluded else ranks[i]
            tape.append(rotation(engine, ranked))
    return engine, tape


def signal_rows(sessions, tape, ranks):
    return [{**asdict(item), "signal_session": day, "ranked": len(names), "cutoff": buffer_rank(len(names))}
            for day, item, names in zip(sessions, tape, ranks, strict=True)]

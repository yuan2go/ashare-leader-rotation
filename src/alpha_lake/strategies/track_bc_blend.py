"""Track B and event signals share one execution account and a cash budget."""

from collections import defaultdict

from ..backtest.engine import COMMISSION_RATE, MIN_COMMISSION, D, Engine
from . import track_b_staggered as track_b
from . import track_c_pead_orj as track_c

EVENT_SLEEVE = "Events"
EVENT_CAP = D("0.30")
POSITION_CAP = D("0.10")
EVENT_SLOTS = 3
MIN_NOTIONAL = MIN_COMMISSION / COMMISSION_RATE
EVENT_MODES = {"c1": ("C1",), "c2": ("C2",), "c1_c2": ("C1", "C2")}


def event_summary(engine):
    event_books = [[position for position in row["positions"] if position["sleeve"] == EVENT_SLEEVE]
                   for row in engine.ledger]
    return {"buy_fills": sum(fill.sleeve == EVENT_SLEEVE and fill.side == "buy" for fill in engine.fills),
            "sell_fills": sum(fill.sleeve == EVENT_SLEEVE and fill.side == "sell" for fill in engine.fills),
            "max_slots": max(map(len, event_books), default=0),
            "max_close_weight": max((float(sum(p["value"] for p in book) / row["equity"])
                                     for row, book in zip(engine.ledger, event_books) if row["equity"]), default=0.0)}


def _event_entry(engine, signal, track, rotation, reduced):
    code = signal.code
    signal_id = f"{track}:{signal.event_id}"
    limits = {"sleeve_cap": EVENT_CAP, "min_gross": MIN_NOTIONAL}
    budget = engine.equity() * POSITION_CAP
    _, desired = engine.quote_buy(EVENT_SLEEVE, code, budget, **limits)
    # Use idle cash and normal rotation proceeds before trimming the due cohort.
    if desired is not None and rotation is not None and sum(engine.cash.values()) < desired.expense:
        held = engine.positions[rotation.sleeve]
        for candidate in reversed(rotation.targets):
            if candidate in held and engine.exit(rotation.sleeve, candidate, f"BC:fund:{signal_id}", retry=False) == "filled":
                reduced.add(candidate)
                if sum(engine.cash.values()) >= desired.expense:
                    break
    available = sum(engine.cash.values())
    budget = min(engine.equity() * POSITION_CAP, available)
    _, quote = engine.quote_buy(EVENT_SLEEVE, code, budget, **limits)
    if quote is not None:
        lenders = sorted(track_b.SLEEVES, key=engine.cash.__getitem__, reverse=True)
        for sleeve in lenders:
            amount = min(quote.expense - engine.cash[EVENT_SLEEVE], engine.cash[sleeve])
            if amount > 0:
                engine.transfer_cash(sleeve, EVENT_SLEEVE, amount)
            if engine.cash[EVENT_SLEEVE] >= quote.expense:
                break
    return engine.buy(EVENT_SLEEVE, code, budget, signal_id, **limits)


def run(market, ranked, tapes, *, start=0, capital=450_000, scenario="primary", rotations=None,
        event_mode="c2", hold_sessions=15, excluded=()):
    if (scenario == "primary") != (rotations is None):
        raise ValueError("Stress requires the original primary signal tape")
    if hold_sessions not in {15, 20} or event_mode not in EVENT_MODES:
        raise ValueError("Specify c1, c2 or c1_c2 and a 15- or 20-session hold")
    engine = Engine(market.sessions[start:], market.get_bar, capital=capital, scenario=scenario,
                    sleeves=(*track_b.SLEEVES, EVENT_SLEEVE), unfunded_sleeves=(EVENT_SLEEVE,),
                    weight_cap=POSITION_CAP, delist_dates=market.delist_dates)
    original = rotations is None
    tape = [] if original else list(rotations)
    queue = {intent.signal_at + 1 + engine.cost.delay: intent for intent in tape}
    arrivals = defaultdict(list)
    for track in EVENT_MODES[event_mode]:
        for due, signal in track_c.planned_entries(tapes[track], track, start, engine.cost.delay, excluded):
            arrivals[due].append((due, track, signal))

    held_events = engine.positions[EVENT_SLEEVE]
    filled_events, pending = set(), []
    for offset, table in enumerate(ranked[start:]):
        engine.start(offset)
        track_c.expire_positions(engine, EVENT_SLEEVE, hold_sessions, "BC")
        rotation = queue.pop(offset, None)
        if rotation is not None:
            track_b.rotation_exits(engine, rotation)
            if engine.cash[EVENT_SLEEVE] > 0:
                engine.transfer_cash(EVENT_SLEEVE, rotation.sleeve, engine.cash[EVENT_SLEEVE])

        pending.extend(sorted(arrivals.get(offset, ()), key=lambda row: (row[2].reaction, row[2].code, row[1], row[2].event_id)))
        carry, reduced = [], set()
        for due, track, signal in pending:
            if signal.event_id in filled_events or signal.code in held_events:
                continue
            if len(held_events) >= EVENT_SLOTS or any(signal.code in engine.positions[s] for s in track_b.SLEEVES):
                if offset == due:
                    carry.append((due, track, signal))
                continue
            status = _event_entry(engine, signal, track, rotation, reduced)
            if status == "filled":
                filled_events.add(signal.event_id)
            elif offset == due and (track_c.retryable_entry(status, track) or status in {"cash_or_lot", "minimum_notional"}):
                carry.append((due, track, signal))
        pending = carry

        if rotation is not None:
            other_codes = set().union(*(book for sleeve, book in engine.positions.items() if sleeve != rotation.sleeve))
            track_b.rotation_entries(engine, rotation, blocked=other_codes | reduced)
        engine.close()
        if original:
            intent = track_b.select_rotation(engine, table, offset, excluded)
            tape.append(intent)
            queue[offset + 1] = intent
    return engine, tape

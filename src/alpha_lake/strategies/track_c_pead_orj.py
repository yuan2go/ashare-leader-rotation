"""Track C: first-publication events with separate pre-open and reaction-close clocks."""

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import date
from math import isfinite

from ..backtest.engine import Engine
from ..pit_rules import classify_slice_limit_state

SLOTS = 10
RETRYABLE_ENTRY = frozenset({"suspended", "missing_bar", "missing_limit", "missing_open_or_factor"})


@dataclass(frozen=True)
class EventSignal:
    code: str
    event_id: str
    fiscal_period: date
    reaction: int
    entry: int
    evidence: float
    evidence_source: str | None = None


def signal_audit(tape, sessions, start=0):
    # Keep the planned offset even when a prefix ends on the reaction day.
    return [
        {**asdict(signal), "reaction_session": sessions[signal.reaction],
         "entry_delay_sessions": signal.entry - signal.reaction}
        for signal in tape if signal.reaction >= start
    ]


def _publication(event):
    if event["stage"] == "financial":
        return event.get("actual_disclosure_date")
    return event["ann_date"]


def _surprise(event, audit):
    if event["stage"] == "forecast":
        low, high = event.get("p_change_min"), event.get("p_change_max")
        if (event.get("forecast_type") in {"预增", "扭亏"} and low is not None and high is not None
                and isfinite(low) and isfinite(high) and low <= high):
            midpoint = (low + high) / 2
            if midpoint >= 50:
                return midpoint, "forecast_midpoint"
    if event["stage"] == "express":
        yoy_pct = event.get("net_profit_yoy_pct")
        if yoy_pct is not None and isfinite(yoy_pct):
            audit["express_with_yoy"] += 1
            if yoy_pct >= 30.0:
                return yoy_pct, "express_reported_yoy"
            return None

        audit["express_without_yoy"] += 1
        # The v2 event schema stores Tushare's n_income as net_profit in yuan.
        current, previous = event.get("net_profit"), event.get("yoy_net_profit")
        if (current is not None and isfinite(current) and previous is not None
                and isfinite(previous) and previous > 0):
            derived = (current - previous) / previous * 100
            if isfinite(derived):
                audit["express_derived_yoy"] += 1
                if derived >= 30.0:
                    return derived, "express_derived_yoy"
    return None


def signals(market, universe, *, volume_multiple=1.0):
    if not isfinite(volume_multiple) or volume_multiple < 1:
        raise ValueError("C2 volume multiple must be at least 1")
    offsets = {day: i for i, day in enumerate(market.sessions)}
    pool = {day: set(codes) for day, codes in market.pool(universe).items()}
    announced = defaultdict(list)
    audit = Counter()
    for event in market.events:
        published = _publication(event)
        if published is None:
            audit["schedule_only"] += 1
            continue
        announced[event["first_tradable_session"]].append((published, event))
    close_previous = market.adjusted("close").shift()
    orj = market.adjusted("open") / close_previous - 1
    amount = market.panel("amount")
    prior_amount = amount.mask(market.panel("is_suspended").eq(True), 0).shift().rolling(20).mean()
    market_rows = market.rows
    first_seen = {}
    result = {track: [] for track in ("C1", "C2")}
    for day in sorted(announced):
        families = defaultdict(list)
        for published, event in announced[day]:
            families[event["ts_code"], event["fiscal_period"]].append((published, event))
        for (code, period), entries in sorted(families.items()):
            family = code, period
            earliest = min(published for published, _ in entries)
            if family in first_seen:
                audit["later_disclosure_rows"] += len(entries)
                if earliest < first_seen[family]:
                    audit["late_evidence_of_earlier_publication"] += 1
                continue
            first_seen[family] = earliest
            first = [event for published, event in entries if published == earliest]
            audit["later_disclosure_rows"] += len(entries) - len(first)
            if len(first) != 1:
                # A date-only tie does not establish which release was first.
                audit["ambiguous_first_publication"] += 1
                continue
            event = first[0]
            if (event["ts_precision"] != "date_only_conservative" or event["first_tradable_window"] != "09:30"
                    or not earliest < day or not event["ann_date"] < day):
                audit["not_admitted_before_open"] += 1
                continue
            if day not in offsets or code not in pool.get(day, ()):
                audit["outside_covered_pool"] += 1
                continue
            audit["first_publications_in_pool"] += 1
            j = offsets[day]
            ident = f"{event['event_id']}:{event['revision_seq']}"
            surprise = _surprise(event, audit)
            if surprise is not None:
                evidence, source = surprise
                result["C1"].append(EventSignal(code, ident, period, j, j, evidence, source))

            stamp = market.index[j]
            if code not in orj.columns or (stamp, code) not in market_rows.index:
                audit["c2_missing_reaction_bar"] += 1
                continue
            row = market_rows.loc[(stamp, code), :]
            jump, adv = orj.at[stamp, code], prior_amount.at[stamp, code]
            if not isfinite(jump) or not isfinite(adv) or adv <= 0:
                audit["c2_missing_reaction_history"] += 1
                continue
            if (row["is_suspended"] or row["limit_status"] == "missing" or not jump > 0.02
                    or not row["close"] >= row["open"] or not row["amount"] > adv * volume_multiple):
                audit["c2_reaction_filter"] += 1
                continue
            one_price = row["low"] == row["high"] == row["open"]
            if one_price and classify_slice_limit_state(
                    row["open"], row["up_limit"], row["down_limit"], row["limit_status"]) == "limit_up":
                audit["c2_one_price_limit_up"] += 1
                continue
            result["C2"].append(EventSignal(code, ident, period, j, j + 1, float(jump), "orj_open_gap"))
    return result, dict(audit)


def planned_entries(tape, track, start, delay, excluded):
    for signal in tape:
        if signal.entry != signal.reaction + (track == "C2"):
            raise ValueError("Entry date conflicts with the event information clock")
        if signal.reaction >= start and signal.code not in excluded:
            yield signal.entry + delay - start, signal


def expire_positions(engine, sleeve, hold_sessions, label):
    for code, position in sorted(engine.positions[sleeve].items()):
        if engine.offset - position.acquired >= hold_sessions and (sleeve, code) not in engine.pending_exits:
            engine.exit(sleeve, code, f"{label}:expiry:{position.acquired}:{code}")


def retryable_entry(status, track):
    return status in RETRYABLE_ENTRY or (track == "C2" and status == "limit_up")


def run(market, tape, track, *, start=0, capital=450_000, scenario="primary",
        hold_sessions=15, excluded=()):
    if hold_sessions not in {15, 20} or track not in {"C1", "C2"}:
        raise ValueError("Specify C1 or C2 and a 15- or 20-session hold")
    engine = Engine(market.sessions[start:], market.get_bar, capital=capital, scenario=scenario, weight_cap=0.10,
                    delist_dates=market.delist_dates)
    sleeve = "portfolio"
    held = engine.positions[sleeve]
    arrivals = defaultdict(list)
    for order_day, signal in planned_entries(tape, track, start, engine.cost.delay, excluded):
        arrivals[order_day].append(signal)
    pending = []
    for i in range(len(engine.sessions)):
        engine.start(i)
        expire_positions(engine, sleeve, hold_sessions, track)
        pending.extend(sorted(arrivals.get(i, ()), key=lambda x: (x.reaction, x.code, x.event_id)))
        carry = []
        for signal in pending:
            if signal.code in held:
                continue
            deadline = signal.entry + engine.cost.delay - start + 1
            if len(held) == SLOTS:
                if i < deadline:
                    carry.append(signal)
                continue
            ident = f"{track}:{signal.event_id}"
            status = engine.buy(sleeve, signal.code, engine.equity() / SLOTS, ident)
            # C1 abandons a limit-up entry. Other temporary blocks consume one session.
            if i < deadline and retryable_entry(status, track):
                carry.append(signal)
        pending = carry
        engine.close()
    return engine

"""Exposure-matched statistical controls for the archived C2 positions."""

from collections import defaultdict
from decimal import Decimal as D
import math

import numpy as np
import pandas as pd

from .backtest.engine import money, price
from .pit_rules import classify_slice_limit_state
from .step3b import CASES, CHARGES, flow, require, session_activity
from .step3c import write_json

PEERS = 5
CALIPER = .10
STYLES = ("vol20", "momentum20")


def style_panels(market):
    close = market.adjusted("close").mask(market.panel("is_suspended").eq(True))
    close = close.where(np.isfinite(close) & close.gt(0))
    vol = close.pct_change(fill_method=None).rolling(20, min_periods=20).std()
    momentum = close.pct_change(20, fill_method=None).where(close.rolling(21).count() == 21)
    return vol.shift(1), momentum.shift(1)


def style_ranks(panels, members, i):
    ranks = {}
    for name, panel in zip(STYLES, panels):
        vals = panel.iloc[i].reindex(members)
        n = int(vals.notna().sum())
        ranks[name] = (vals.rank(method="min") - 1) / (n-1) if n > 1 else vals * np.nan
    return pd.DataFrame(ranks)


def available(bar, sell=False):
    if (bar is None or bar.suspended or bar.suspended_at_open or price(bar.open) is None
            or price(bar.adj_factor) is None):
        return False
    state = classify_slice_limit_state(bar.open, bar.up_limit, bar.down_limit, bar.limit_status)
    return state not in ("missing_limit", "limit_down" if sell else "limit_up")


def recent_exclusions(by_day, sessions, reaction, entry):
    return set().union(*(by_day.get(day, ()) for day in sessions[max(0, reaction - 14):entry + 1]))


def nearest(ranks, code, excluded, can_buy):
    require(code in ranks.index, "C2 event outside original universe")
    own = ranks.loc[code]
    if own.isna().any():
        return "missing_" + "_".join(own[own.isna()].index), []
    delta = ranks - own
    candidates = delta.loc[delta.abs().le(CALIPER + 1e-14).all(axis=1)]
    distance = (candidates ** 2).sum(axis=1)
    peers = []
    for dist, symbol in sorted((d, c) for c, d in distance.items()):
        if symbol == code or symbol in excluded or not can_buy(symbol):
            continue
        peers.append({"code": symbol, "distance": math.sqrt(dist), **ranks.loc[symbol].to_dict()})
        if len(peers) == PEERS:
            return "matched", peers
    return "insufficient_peers", []


def adjusted(bar, field):
    if not bar or bar.suspended:
        return None
    raw, factor = price(getattr(bar, field)), price(bar.adj_factor)
    return float(raw * factor) if raw and factor else None


class Basket:
    """Normalize once at entry. Subsequent intervals follow drifting peer weights."""

    def __init__(self, market, day, peers):
        self.market = market
        self.initial = {peer["code"]: adjusted(market.get_bar(day, peer["code"]), "open") for peer in peers}
        self.last = dict.fromkeys(self.initial, 1.)
        self.carried_marks = 0
        self.blocked_exits = 0

    def advance(self, day, exit_at_open):
        before = sum(self.last.values())
        for code, base in self.initial.items():
            delisted = code in self.market.delist_dates and self.market.delist_dates[code] <= day
            bar = None if delisted else self.market.get_bar(day, code)
            if exit_at_open and not available(bar, sell=True):
                self.blocked_exits += 1
            mark = adjusted(bar, "open" if exit_at_open else "close")
            if mark is None:
                self.carried_marks += 1
            else:
                self.last[code] = mark / base
        return sum(self.last.values()) / before - 1


class Matcher:
    def __init__(self, market, pool, tape):
        self.market, self.members = market, market.pool(pool)
        self.panels = style_panels(market)
        self.events = defaultdict(set)
        self.tape = {f"C2:{s['event_id']}": s for s in tape}
        self.sources = {}
        self.ranks = {}
        for event in market.events:
            if event["stage"] == "financial" and event["actual_disclosure_date"] is None:
                continue
            day = event["first_tradable_session"]
            self.events[day].add(event["ts_code"])
            key = f"C2:{event['event_id']}:{event['revision_seq']}"
            if key in self.tape:
                require(self.tape[key]["code"] == event["ts_code"] and self.tape[key]["reaction_session"] == day.isoformat(),
                        "Event evidence differs from Step 3A")
                self.sources[key] = event["stage"]
        require(self.tape.keys() == self.sources.keys(), "Missing archived C2 sources")

    def match(self, fill, offset, delay):
        key = fill["signal_id"]
        s = self.tape[key]
        i, code = s["reaction"], fill["code"]
        require(s["entry"] == i + 1 and offset - i - 1 - delay in (0, 1) and code == s["code"],
                "Unexpected C2 entry clock")
        sessions = self.market.sessions
        day = sessions[offset]
        if i not in self.ranks:
            self.ranks[i] = style_ranks(self.panels, self.members[sessions[i]], i)
        ranks = self.ranks[i]
        excluded = recent_exclusions(self.events, sessions, i, offset)

        def can_buy(symbol):
            end = self.market.delist_dates.get(symbol)
            return (not end or end > day) and available(self.market.get_bar(day, symbol))

        status, peers = nearest(ranks, code, excluded, can_buy)
        record = {"event_id": s["event_id"], "stage": self.sources[key], "code": code,
                  "reaction": s["reaction_session"], "entry": fill["session"], "status": status, "peers": peers,
                  "exit": None, "net": D(0), "costs": D(0), "exposure": D(0), "control": 0.,
                  "carried_marks": 0, "blocked_exits": 0}
        for style in STYLES:
            value = ranks.at[code, style]
            record[style] = float(value) if np.isfinite(value) else None
        return record, Basket(self.market, day, peers) if peers else None


def paired_book(matcher, ledger, days):
    """Attribute each interval once, including an exit and a new entry in the same security."""
    fills, settlements = session_activity(ledger)
    require(not settlements, "A C2 delisting requires a separate interval audit")
    active, events, daily = {}, [], []
    previous = D(ledger["initial_capital"])
    seen = set()
    for i, (day, row) in enumerate(zip(days, ledger["daily"], strict=True)):
        stamp = day.isoformat()
        require(row["session"] == stamp, "Misaligned C2 calendar")
        close = {pos["code"]: pos for pos in row["positions"]}
        intervals = []
        for f in fills[stamp]:
            code = f["code"]
            cost = sum(D(f[k]) for k in CHARGES)
            if f["side"] == "sell":
                lot, basket, mark, shares, entry_cost = active.pop(code)
                require(f["shares"] == shares and not entry_cost, "C2 sell quantity or holding period mismatch")
                lot["exit"] = stamp
                intervals.append((lot, basket, mark, flow(f) - mark, cost, True))
            else:
                require(code not in active and f["signal_id"] not in seen, "Duplicate C2 buy")
                seen.add(f["signal_id"])
                lot, basket = matcher.match(f, i, ledger["extra_execution_sessions"])
                events.append(lot)
                marked = money(D(f["raw_open"]) * f["shares"])
                require(marked + cost == -flow(f), "Unreconciled C2 entry")
                active[code] = (lot, basket, marked, f["shares"], cost)
        require(active.keys() == close.keys(), "Unreconciled C2 holdings")
        for code, (lot, basket, mark, shares, cost) in active.items():
            end = D(close[code]["value"])
            require(shares == close[code]["shares"], "C2 share mismatch")
            intervals.append((lot, basket, mark, end - mark - cost, cost, False))
            active[code] = (lot, basket, end, shares, D(0))
        matched = unmatched = fees = exposure = D(0)
        control = 0.
        for lot, basket, amount, net, charge, sold in intervals:
            lot["exposure"] += amount
            lot["net"] += net
            lot["costs"] += charge
            if basket is None:
                unmatched += net
                continue
            peer_pnl = float(amount) * basket.advance(day, sold)
            lot["control"] += peer_pnl
            lot["carried_marks"] = basket.carried_marks
            lot["blocked_exits"] = basket.blocked_exits
            matched += net
            fees += charge
            exposure += amount
            control += peer_pnl
        require(previous + matched + unmatched == D(row["equity"]), f"C2 daily attribution fails on {stamp}")
        daily.append({"session": stamp, "previous_equity": previous, "matched_net": matched, "unmatched_net": unmatched,
                      "matched_exposure": exposure, "control": control, "costs": fees,
                      "difference": (float(matched)-control) / float(previous),
                      "gross_difference": (float(matched+fees)-control) / float(previous)})
        previous = D(row["equity"])
    require(not active, "Step 3A C2 unexpectedly has open terminal positions")
    return {"events": events, "daily": daily}


def match_events(market, pool, out, read, signed):
    matcher = Matcher(market, pool, read("track_c2_signals"))
    result = {}
    for case in CASES:
        ledger = read(f"track_c2_{case}_ledger")
        observations = paired_book(matcher, ledger, market.sessions)
        require(len(observations["events"]) * 2 == signed["strategies"]["track_c2"][case]["fills"],
                "C2 lot count differs from Step 3A")
        result[case] = {"sha256": write_json(out / f"c2_{case}_pairs.json", observations)}
    return result

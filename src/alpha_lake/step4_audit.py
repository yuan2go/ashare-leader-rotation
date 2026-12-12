"""Independent cent-level reconstruction from bars, fills, settlements and transfers."""

from collections import defaultdict

from .backtest.engine import D, ZERO, COMMISSION_RATE, fees, money, price
from .step3b import require
from .step4_blend import COHORTS, EVENT_CAP, EVENT_SLEEVE, EVENT_SLOTS, MIN_NOTIONAL, POSITION_CAP, SLOTS


def audit(engine):
    fills, transfers, credits = defaultdict(list), defaultdict(list), defaultdict(list)
    for f in engine.fills:
        fills[f.session].append(f)
    for item in engine.cash_transfers:
        transfers[item["session"]].append(item)
    for item in engine.delist_settlements:
        credits[item["session"]].append(item)
    cash = dict.fromkeys(COHORTS, engine.capital / len(COHORTS))
    if EVENT_SLEEVE in engine.cash:
        cash[EVENT_SLEEVE] = ZERO
    book, contribution = {}, defaultdict(D)
    peak_buy = peak_events = peak_close = floor_drag = ZERO
    sessions_over_10 = sessions_over_30 = buys = 0

    def mark(column):
        for code, lot in book.items():
            bar = engine.get_bar(day, code)
            if bar and price(getattr(bar, column)) and price(bar.adj_factor):
                adjusted = price(getattr(bar, column)) * price(bar.adj_factor)
                lot["value"] = money(lot["shares"] * adjusted / lot["entry_factor"])

    for i, (day, row) in enumerate(zip(engine.sessions, engine.ledger, strict=True)):
        require(day == row["session"], "Ledger date mismatch")
        for code, lot in book.items():
            contribution[code] -= lot["value"]
        for item in credits[day]:
            code = item["code"]
            lot = book.pop(code)
            require(lot["sleeve"] == item["sleeve"] and lot["shares"] == item["shares"], "Delist stock")
            credit = lot["value"]
            if item["reference_session"]:
                bar = engine.get_bar(item["reference_session"], code)
                credit = money(lot["shares"] * (price(bar.close) * price(bar.adj_factor)) / lot["entry_factor"])
            require(credit == item["cash_credit"], "Delist proceeds")
            cash[lot["sleeve"]] += credit
            contribution[code] += credit
        mark("open")
        for f in fills[day]:
            code, sleeve = f.code, f.sleeve
            bar = engine.get_bar(day, code)
            raw = price(bar.open)
            sell = f.side == "sell"
            gross = money(raw * (1 + (-1 if sell else 1) * engine.cost.slip) * f.shares)
            charges = fees(day, gross, sell)
            require(raw == f.raw_open and gross == f.gross and abs(gross - money(raw * f.shares)) == f.slippage
                    and charges == (f.commission, f.transfer_fee, f.stamp_tax), "Fill pricing or charges")
            floor_drag += f.commission - money(gross * COMMISSION_RATE)
            if sell:
                lot = book.pop(code)
                require(lot["sleeve"] == sleeve and lot["shares"] == f.shares and lot["acquired"] < i
                        and lot["value"] == money(raw * f.shares) + f.proxy_settlement, "Exit or T+1")
                delta = gross + f.proxy_settlement - sum(charges)
            else:
                require(code not in book and f.proxy_settlement == 0, "Duplicate or invalid buy")
                book[code] = {"shares": f.shares, "sleeve": sleeve, "entry_factor": price(bar.adj_factor),
                              "acquired": i, "value": money(raw * f.shares)}
                delta = -gross - sum(charges)
            contribution[code] += delta
            cash[sleeve] += delta
            if not sell:
                # Transfers are internal, so the aggregate equity is exact at each fill.
                buys += 1
                equity = sum(cash.values()) + sum(lot["value"] for lot in book.values())
                own = [lot["value"] for lot in book.values() if lot["sleeve"] == sleeve]
                peak_buy = max(peak_buy, book[code]["value"] / equity)
                require(peak_buy <= POSITION_CAP, "Single-stock buy cap")
                if sleeve == EVENT_SLEEVE:
                    peak_events = max(peak_events, sum(own) / equity)
                    require(peak_events <= EVENT_CAP and len(own) <= EVENT_SLOTS
                            and gross >= MIN_NOTIONAL, "C2 buy limits")
                else:
                    require(len(own) <= SLOTS, "Cohort overflow")
        for t in transfers[day]:
            cash[t["source"]] -= t["amount"]
            cash[t["destination"]] += t["amount"]
        mark("close")
        expected = sorted((k, v["sleeve"], v["shares"], v["value"]) for k, v in book.items())
        actual = sorted((v["code"], v["sleeve"], v["shares"], v["value"]) for v in row["positions"])
        require(expected == actual and min(cash.values()) >= 0 and sum(cash.values()) == row["cash"]
                and row["cash"] + sum(v["value"] for v in book.values()) == row["equity"],
                f"Cash, quantity or mark mismatch on {day}")
        for code, lot in book.items():
            contribution[code] += lot["value"]
        largest = max((lot["value"] for lot in book.values()), default=ZERO) / row["equity"]
        peak_close = max(peak_close, largest)
        sessions_over_10 += int(largest > POSITION_CAP)
        events = sum(v["value"] for v in book.values() if v["sleeve"] == EVENT_SLEEVE)
        sessions_over_30 += int(events > EVENT_CAP * row["equity"])
    require(cash == engine.cash and contribution == engine.contribution, "Cash or attribution mismatch")
    return {"sessions": len(engine.ledger), "buys": buys, "max_weight_at_buy": peak_buy,
            "max_event_weight_at_event_buy": peak_events, "max_close_weight": peak_close,
            "single_close_over_10pct_days": sessions_over_10, "event_close_over_30pct_days": sessions_over_30,
            "minimum_commission_extra_yuan": floor_drag, "cash_by_sleeve_at_end": cash}

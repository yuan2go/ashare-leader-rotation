"""Reconstruct a single cash book and cohort membership independently from fills."""

from collections import Counter, defaultdict

from .backtest.engine import COMMISSION_RATE, D, ZERO, fees, money, price
from .step3b import require
from .step6 import ACCOUNT, SLOTS_PER_COHORT, TOTAL_SLOTS


def audit(engine, tape):
    require(not engine.cash_transfers and list(engine.cash) == [ACCOUNT], "Split cash")
    fills, credits, attempts = defaultdict(list), defaultdict(list), defaultdict(list)
    for fill in engine.fills:
        fills[fill.session].append(fill)
    for item in engine.delist_settlements:
        credits[item["session"]].append(item)
    for order in engine.orders:
        if order["side"] == "buy":
            attempts[order["session"]].append(order)
    cash = engine.capital
    lots, marks, flows = {}, {}, defaultdict(D)
    extra = peak_weight = ZERO
    failures = Counter()
    cash_fraction = []
    for i, (day, row) in enumerate(zip(engine.sessions, engine.ledger, strict=True)):
        require(day == row["session"], "Wrong session")
        j = i - 1 - engine.cost.delay
        due = tape[j] if j >= 0 else None
        bars = {code: engine.get_bar(day, code) for code in lots}

        def mark(column):
            for code, (shares, factor, _, _) in lots.items():
                bar = bars[code]
                if bar and price(getattr(bar, column)) and price(bar.adj_factor):
                    adjusted = price(getattr(bar, column)) * price(bar.adj_factor)
                    marks[code] = money(shares * adjusted / factor)

        for item in credits[day]:
            code = item["code"]
            shares, factor, _, _ = lots.pop(code)
            credit = marks.pop(code)
            if item["reference_session"]:
                ref = engine.get_bar(item["reference_session"], code)
                credit = money(shares * (price(ref.close) * price(ref.adj_factor)) / factor)
            require(item["cash_credit"] == credit and item["shares"] == shares
                    and engine.delist_dates[code] <= day, "Delisting mismatch")
            cash += credit
            flows[code] += credit
        mark("open")
        trades = iter(fills[day])
        buys = []
        for f in trades:
            if f.side == "buy":
                buys = [f, *trades]
                break
            shares, _, acquired, group = lots.pop(f.code)
            mark_at_open = marks.pop(f.code)
            require(f.shares == shares and acquired < i and f.sleeve == ACCOUNT
                    and int(f.signal_id.split(":")[-1]) == group, "Exit lot or T+1 mismatch")
            require(mark_at_open == money(f.raw_open * shares) + f.proxy_settlement, "Proxy settlement")
            amount = f.gross + f.proxy_settlement - f.commission - f.transfer_fee - f.stamp_tax
            cash += amount
            flows[f.code] += amount
        budget = (cash + sum(marks.values())) / TOTAL_SLOTS
        filled = iter(buys)
        for order in attempts[day]:
            code = order["code"]
            require(due and code in due.targets and order["signal_id"] == due.signal_id and code not in lots
                    and order["slot_budget"] == budget and order["cash_available"] == cash
                    and sum(v[3] == due.cohort for v in lots.values()) < SLOTS_PER_COHORT, "Buy intent")
            bar = bars[code] = engine.get_bar(day, code)
            if order["status"] == "cash_or_lot":
                unit = price(bar.open) * (1 + engine.cost.slip)
                gross = money(unit * (200 if code.startswith("688") else 100))
                minimum = gross + sum(fees(day, gross, False))
                require(min(cash, budget) < minimum, "Unexplained cash_or_lot")
                failures["slot" if minimum > budget else "cash"] += 1
            if order["status"] != "filled":
                continue
            f = next(filled)
            require(f.side == "buy" and f.code == code and f.signal_id == due.signal_id and f.sleeve == ACCOUNT
                    and f.proxy_settlement == 0, "Unexpected buy")
            expense = f.gross + f.commission + f.transfer_fee + f.stamp_tax
            require(expense <= min(budget, cash), "Overspent")
            cash -= expense
            flows[code] -= expense
            lots[code] = f.shares, price(bar.adj_factor), i, due.cohort
            marks[code] = money(f.shares * f.raw_open)
            peak_weight = max(peak_weight, marks[code] / (cash + sum(marks.values())))
            require(peak_weight <= D(".10"), "Weight cap")
        require(next(filled, None) is None, "Unmatched fill")
        for f in fills[day]:
            raw = price(bars[f.code].open)
            sell = f.side == "sell"
            gross = money(raw * (1 + (-1 if sell else 1) * engine.cost.slip) * f.shares)
            require(raw == f.raw_open and gross == f.gross and abs(gross - money(raw * f.shares)) == f.slippage
                    and fees(day, gross, sell) == (f.commission, f.transfer_fee, f.stamp_tax), "Repricing")
            extra += f.commission - money(gross * COMMISSION_RATE)
        mark("close")
        actual = [(pos["code"], pos["shares"], pos["cohort"], pos["value"]) for pos in row["positions"]]
        expected = sorted((k, v[0], v[3], marks[k]) for k, v in lots.items())
        require(actual == expected and cash == row["cash"] and cash >= ZERO
                and cash + sum(marks.values()) == row["equity"], f"Ledger mismatch on {day}")
        cash_fraction.append(float(cash / row["equity"]))
    for code, value in marks.items():
        flows[code] += value
    require(cash == engine.cash[ACCOUNT] and flows == engine.contribution, "Closing balance or contribution")
    return {"sessions": len(cash_fraction), "fills": len(engine.fills), "max_weight_at_buy": peak_weight,
            "minimum_commission_extra_yuan": extra, "mean_cash_fraction": sum(cash_fraction) / len(cash_fraction),
            "lot_above_slot": failures["slot"], "insufficient_cash_only": failures["cash"]}

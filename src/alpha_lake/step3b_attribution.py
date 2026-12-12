"""Ex-post attribution of fixed Step 3A fills. No trading decisions or model fitting."""

from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal as D
import math

import numpy as np

from .backtest import protocol as p
from .step3b import CASES, CHARGES, SNAPSHOT_ID, b, baseline, flow, require, session_activity

STAGES = ("forecast", "express", "financial")
EXPOSURES = ("size", "adv20", "vol20", "momentum20")
BRIDGE = ("universe", "q5", "top4", "selected", "observed_slots", "funded_slots",
          "funded_weighted", "sleeve_gross")
# SHA-256 of the sorted 12-file input hash map for each pool at commit 7255a84.
BASELINE_FILES = {
    "index_proxy": "04fce95cc1b0da6e9dc17f72cf952112dc23ed700c78b04b65001cebc7861e9c",
    "rule_pool": "ff312b2b806ef9d46be8072e796f9e877ae11ee8543c89484607cfa499276493",
}


def windows_summary(rows):
    matched = [r for r in rows if r["top4"] is not None and r["selected"] is not None]
    require(matched, "No matched mature observations")
    scale = p.SESSIONS_PER_YEAR / b.LABEL_SESSIONS
    levels = {key: float(np.mean([r[key] for r in matched])) * scale for key in BRIDGE}
    ranks = [rank for r in matched for rank in r["target_ranks"]]
    return {"windows": len(rows), "matched": len(matched), "levels": levels,
            "held_components": {k: np.mean([r[k] for r in matched]) * scale
                                for k in ("labeled", "unlabeled", "legacy")},
            "step_changes": {k: levels[k] - levels[prev] for prev, k in zip(BRIDGE, BRIDGE[1:])},
            "mean_rank": float(np.mean(ranks)), "top4_share": sum(i <= b.SLOTS for i in ranks) / len(ranks),
            "mean_sleeve_cash": float(np.mean([r["cash_weight"] for r in matched])),
            **{k: sum(r[k] for r in rows) for k in ("missing_top4", "missing_labels", "unfunded", "legacy_positions")}}


def cost_chain(ledger, days, signed):
    """All steps keep fills fixed, changing only the recorded day-end expense added back."""
    require([r["session"] for r in ledger["daily"]] == days and signed["fills"] == len(ledger["fills"]),
            "Ledger coverage or fill count differs from Step 3A")
    capital = D(ledger["initial_capital"])
    fills, settlements = session_activity(ledger)
    previous, cash = capital, capital
    years = (date.fromisoformat(days[-1]) - date.fromisoformat(days[0])).days / 365.25
    daily, expenses, total = [], Counter(), D(0)
    for row in ledger["daily"]:
        day = row["session"]
        costs = {name: sum((D(f[name]) for f in fills[day]), D(0)) for name in CHARGES}
        expenses.update(costs)
        total += sum(D(f["gross"]) for f in fills[day])
        cash += sum(flow(f) for f in fills[day]) + sum(D(d["cash_credit"]) for d in settlements[day])
        equity = D(row["equity"])
        require(cash == D(row["cash"]) and cash + sum(D(h["value"]) for h in row["positions"]) == equity,
                f"Unbalanced ledger on {day}")
        daily.append([float((equity + sum(costs[name] for name in CHARGES[i:])) / previous)
                      for i in range(len(CHARGES) + 1)])
        previous = equity
    series = np.array(daily)
    cagr = np.prod(series, axis=0) ** (1 / years) - 1
    equity = [float(d["equity"]) for d in ledger["daily"]]
    turnover = float(total) * p.SESSIONS_PER_YEAR / (2 * sum(equity))
    require(np.allclose([cagr[0], cagr[-1], turnover],
                        [signed["gross_cagr"], signed["cagr"], signed["annualized_oneway_turnover"]],
                        rtol=0, atol=1e-10), "Step 3A CAGR or turnover mismatch")
    annual = {}
    for y in sorted({day[:4] for day in days}):
        idx = [i for i, d in enumerate(days) if d[:4] == y]
        growth = np.prod(series[idx], axis=0) - 1
        annual[y] = {"gross": growth[0], "net": growth[-1]}
    gross_daily = series[:, 0] - 1
    return {"annual": annual, "gross_cagr": cagr[0], "net_cagr": cagr[-1], "annual_turnover": turnover,
            "gross_arithmetic": gross_daily.mean() * p.SESSIONS_PER_YEAR,
            "gross_volatility": gross_daily.std(ddof=1) * math.sqrt(p.SESSIONS_PER_YEAR),
            "cost_yuan": dict(expenses), "cagr_drag": dict(zip(CHARGES, -np.diff(cagr))),
            "trade_count": len(ledger["fills"]), "notional_yuan": total,
            "buy_attempts": dict(Counter(o["status"] for o in ledger["orders"] if o["side"] == "buy")),
            "min_commission_count": sum(D(f["commission"]) == 5 for f in ledger["fills"])}


def event_lots(ledger, signals):
    """Split marked P&L by the original opening event, even on same-day exit and re-entry."""
    activity, settlements = session_activity(ledger)
    ids, active, lots, daily = set(), {}, [], []
    previous = D(ledger["initial_capital"])
    for i, row in enumerate(ledger["daily"]):
        day = row["session"]
        pnl = Counter()
        for lot in active.values():
            pnl[lot["stage"]] -= lot["mark"]
        for item in settlements[day]:
            lot = active.pop(item["code"])
            credit = D(item["cash_credit"])
            pnl[lot["stage"]] += credit
            lot["net"] += credit
            lot["exit"] = day
        for f in activity[day]:
            code = f["code"]
            if f["side"] == "buy":
                ident = f["signal_id"].removeprefix("C2:")
                s = signals[ident]
                delay = i - s["entry"] - ledger["extra_execution_sessions"]
                require(f["signal_id"].startswith("C2:") and code not in active and ident not in ids and
                        code == s["code"] and s["stage"] in STAGES and delay in (0, 1),
                        "Duplicate, unmatched or mistimed C2 entry")
                ids.add(ident)
                active[code] = lot = {**s, "event_id": ident, "buy": day, "net": D(0), "costs": D(0),
                                      "shares": f["shares"], "mark": D(0), "exit": None}
                lots.append(lot)
            else:
                lot = active.pop(code)
                require(lot["shares"] == f["shares"], "C2 sale quantity mismatch")
                lot["exit"] = day
            lot["net"] += flow(f)
            lot["costs"] += sum(D(f[k]) for k in CHARGES)
            pnl[lot["stage"]] += flow(f)
        require(len(active) == len(row["positions"]), "C2 position count differs")
        for pos in row["positions"]:
            lot = active[pos["code"]]
            require(lot["shares"] == pos["shares"], "C2 holding quantity mismatch")
            lot["mark"] = D(pos["value"])
            pnl[lot["stage"]] += lot["mark"]
        require(sum(pnl.values()) == D(row["equity"]) - previous, f"Unassigned C2 P&L on {day}")
        daily.append(pnl)
        previous = D(row["equity"])
    for lot in active.values():
        lot["net"] += lot["mark"]
    for stage in STAGES:
        require(sum(lot["net"] for lot in lots if lot["stage"] == stage) == sum(v[stage] for v in daily),
                f"Unbalanced {stage} attribution")
    return lots, daily


def risk(returns, market, invested):
    """All series aligned by date. Exposure is the previous close's risky weight."""
    vol = returns.std(ddof=1)
    beta = np.cov(returns, market)[0, 1] / market.var(ddof=1)
    corr = np.corrcoef(returns, market)[0, 1]
    invested_return = market * invested
    annual = lambda x: float(np.mean(x) * p.SESSIONS_PER_YEAR)
    return {"beta": beta, "correlation": corr, "annual_volatility": vol * np.sqrt(p.SESSIONS_PER_YEAR),
            "invested": invested.mean(), "cash_only_days": int((invested == 0).sum()),
            "arithmetic_excess": annual(returns - market), "cash_effect": annual(invested_return - market),
            "residual": annual(returns - invested_return), "tracking_error": (returns - market).std(ddof=1)
            * np.sqrt(p.SESSIONS_PER_YEAR), "worst_day": returns.min(),
            "mean_worst_5pct": np.sort(returns)[:math.ceil(len(returns)*.05)].mean()}


def c2_attribution(ledger, signals, reference, signed):
    lots, daily = event_lots(ledger, signals)
    rows = ledger["daily"]
    days = [d["session"] for d in reference]
    cost = cost_chain(ledger, days, signed)
    capital = float(ledger["initial_capital"])
    equity = np.array([float(r["equity"]) for r in rows])
    returns = equity / np.r_[capital, equity[:-1]] - 1
    market = np.array([d["return"] for d in reference])
    invested = 1 - np.r_[1., np.array([float(r["cash"]) for r in rows[:-1]]) / equity[:-1]]
    annual = {}
    for a in signed["annual"]:
        year = str(a["year"])
        idx = [i for i, d in enumerate(days) if d.startswith(year)]
        sources = {k: sum((daily[i][k] for i in idx), D(0)) for k in STAGES}
        initial = equity[idx[0]-1] if idx[0] else capital
        require(math.isclose(float(sum(sources.values()))/initial, a["return"], abs_tol=1e-10),
                f"Incorrect annual C2 P&L in {year}")
        annual[year] = {**a, "net_by_stage_yuan": sources, "pnl_yuan": sum(sources.values()),
                        "benchmark_return": np.prod(1 + market[idx])-1,
                        "risk": risk(returns[idx], market[idx], invested[idx])}
    best = sorted(annual, key=lambda y: annual[y]["return"], reverse=True)[:2]
    positive_log = sum(max(0, math.log1p(a["return"])) for a in annual.values())
    top_log = sum(max(0, math.log1p(annual[y]["return"])) for y in best)
    remaining = [a["return"] for y, a in annual.items() if y not in best]
    by_source = {}
    for stage in STAGES:
        trades = [lot for lot in lots if lot["stage"] == stage]
        closed = [lot for lot in trades if lot["exit"]]
        net = sum((lot["net"] for lot in trades), D(0))
        charges = sum((lot["costs"] for lot in trades), D(0))
        by_source[stage] = {"signals": sum(s["stage"] == stage for s in signals.values()),
                            "buys": len(trades), "closed": len(closed),
                            "win_rate": sum(t["net"] > 0 for t in closed) / len(closed) if closed else None,
                            "gross_yuan": net + charges, "cost_yuan": charges, "net_yuan": net}
    exposure = {}
    for field in EXPOSURES:
        values = [t[field] for t in lots if t[field] is not None]
        lower = [t for t in lots if t[field] is not None and t[field] < .5]
        upper = [t for t in lots if t[field] is not None and t[field] >= .5]
        exposure[field] = {"n": len(values), "mean_percentile": np.mean(values) if values else None,
                           "lower_n": len(lower), "lower_net": sum(t["net"] for t in lower),
                           "upper_n": len(upper), "upper_net": sum(t["net"] for t in upper),
                           "unknown_net": sum(t["net"] for t in lots if t[field] is None)}
    return {"annual": annual, "best_two": best, "share_positive_log_returns": top_log / positive_log if positive_log else None,
            "other_years_geometric_mean": math.prod(1 + x for x in remaining) ** (1/len(remaining)) - 1,
            "sources": by_source, "exposure": exposure, "risk": risk(returns, market, invested),
            "cost": cost, "net_pnl_yuan": sum(t["net"] for t in lots),
            "top3_positive_share": signed["top3_share_of_positive_contribution"]}


def summarize(pool, data, manifest):
    read, signed, hashes = baseline(pool, manifest)
    require(data["pool"] == pool and data["snapshot"] == SNAPSHOT_ID and data["mode"] == "is-only" and
            data["market_http_requests"] == 0, "Wrong observation source")
    for key in data["input_sha256"]:
        if key not in hashes:
            read(key)
    require(hashes == data["input_sha256"], "Step 3A sources changed since extraction")
    ref = read("benchmark_and_breadth")
    days = data["days"]
    require([r["session"] for r in ref] == days == sorted(set(days)) and len(days) == 1703 and
            days[0] == signed["first_session"] and days[-1] == signed["last_session"], "Wrong session series")
    windows = data["windows"]
    factors = signed["factor_court"]["summary"]
    b_report = {"factors": factors, "bridge": windows_summary(windows)}
    c2_report = {}
    for case in CASES:
        for name, results in (("track_b", signed["strategies"]["track_b"]), ("track_b_capacity", signed["track_b_capacity"])):
            b_report.setdefault(name, {})[case] = cost_chain(read(f"{name}_{case}_ledger"), days, results[case])
        c2_report[case] = c2_attribution(read(f"track_c2_{case}_ledger"), data["signals"], ref,
                                         signed["strategies"]["track_c2"][case])
    for year, annual in b_report["track_b"]["primary"]["annual"].items():
        annual["bridge"] = windows_summary([r for r in windows if r["session"].startswith(year)])
    require(p.digest(hashes) == BASELINE_FILES[pool], "Different Step 3A artifact set")
    return {"baseline_sha256": hashes, "observations_sha256": p.digest(data),
            "track_b": b_report, "track_c2": c2_report}

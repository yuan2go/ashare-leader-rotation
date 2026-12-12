"""Fixed research windows, one-use OOS access and the common statistics court."""

import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

import numpy as np

IS_START = date(2016, 1, 1)
IS_END = date(2022, 12, 31)
OOS_START = date(2023, 1, 1)
SESSIONS_PER_YEAR = 242
ALPHA = 0.05
BLOCK_SESSIONS = 20


def _json_value(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, np.integer):
        return int(value)
    raise TypeError(f"Unsupported report value {type(value)}")


def json_bytes(value):
    return (json.dumps(value, default=_json_value, allow_nan=False, ensure_ascii=False,
                       sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(json_bytes(value)).hexdigest()


def input_identity(manifest):
    # An extension may keep the original IS partitions under the same names and hashes.
    return digest(manifest["files"])


def research_identity():
    package = Path(__file__).resolve().parents[1]
    files = sorted([*package.joinpath("backtest").glob("*.py"), *package.joinpath("strategies").glob("*.py"),
                    package / "catalog.py", package / "pit_rules.py", package / "schemas.py",
                    package.parents[1] / "scripts" / "run_step2_research.py",
                    package.parents[1] / "uv.lock"])
    # Normalize line endings so a checkout's Git configuration has no impact.
    return digest({path.relative_to(package.parents[1]).as_posix():
                   hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()
                   for path in files})


def full_is_coverage(sessions, exchange_calendar):
    admitted = {day for day in sessions if IS_START <= day <= IS_END}
    expected = {day for day in exchange_calendar if IS_START <= day <= IS_END}
    months = {(day.year, day.month) for day in admitted}
    return (admitted == expected and months == {(year, month) for year in range(2016, 2023) for month in range(1, 13)}
            and min(admitted).day <= 7 and max(admitted).day >= 25)


def lock_payload(settings, input_id, certificate):
    return {
        "protocol": "step2_is_v1", "is_start": IS_START.isoformat(), "is_end": IS_END.isoformat(),
        "oos_start": OOS_START.isoformat(), "settings": settings, "is_input_identity": input_id,
        "research_identity": research_identity(), "is_report_sha256": certificate,
    }


def publish_lock(path, settings, input_id, report_sha):
    payload = lock_payload(settings, input_id, report_sha)
    with path.open("xb") as file:
        file.write(json_bytes({**payload, "seal": digest(payload)}))


def start_oos(path, settings, input_id, state_dir=None):
    payload = json.loads(path.read_text(encoding="utf-8"))
    seal = payload.pop("seal", None)
    certificate = payload.get("is_report_sha256")
    if not certificate or seal != digest(payload) or payload != lock_payload(settings, input_id, certificate):
        raise ValueError("The IS lock does not seal this protocol, research code, input and settings")
    report_path = path.parent / "report.json"
    if hashlib.sha256(report_path.read_bytes()).hexdigest() != certificate:
        raise ValueError("The sealed IS report is missing or mismatched")
    marker = path.with_name(".oos_started")
    if marker.exists():
        raise ValueError("OOS was already started for this IS lock")
    receipt = json_bytes({"is_lock_sha256": seal, "oos_start": OOS_START})
    try:
        if state_dir is not None:
            identity = digest({key: value for key, value in payload.items() if key != "is_report_sha256"})
            claim = state_dir / identity
            claim.mkdir(parents=True, exist_ok=True)
            with (claim / ".oos_started").open("xb") as file:
                file.write(receipt)
        with marker.open("xb") as file:
            file.write(receipt)
    except FileExistsError as exc:
        raise ValueError("OOS was already started for this IS lock") from exc


def validate_resolution(m, n_perm, alpha=ALPHA):
    if not isinstance(m, int) or not isinstance(n_perm, int) or m <= 0 or n_perm < 1:
        raise ValueError("Positive integer family size and permutation count are required")
    if not 0 < alpha < 1 or m / (n_perm + 1) >= alpha:
        raise ValueError("Insufficient permutation resolution: m / (n_perm + 1) must be < alpha")


def block_permutation(differences, session_offsets, *, n_perm, seed=173):
    """One-sided paired randomization by exchanging labels in 20-session blocks."""
    values, offsets = np.asarray(differences, dtype=float), np.asarray(session_offsets, dtype=int)
    if values.shape != offsets.shape or values.ndim != 1 or not np.isfinite(values).all():
        raise ValueError("Finite paired observations and corresponding session offsets are required")
    if len(values) == 0:
        return None
    _, blocks = np.unique(offsets // BLOCK_SESSIONS, return_inverse=True)
    totals = np.bincount(blocks, weights=values)
    totals = totals[totals != 0]
    if not len(totals):
        return 1.0
    observed = totals.sum()
    # Small samples can be enumerated exactly; repeated random draws cannot
    # improve the attainable resolution of a short window.
    if len(totals) < 63 and (1 << len(totals)) <= n_perm + 1:
        assignments = np.arange(1 << len(totals), dtype=np.uint64)[:, None]
        signs = 2 * ((assignments >> np.arange(len(totals), dtype=np.uint64)) & 1).astype(float) - 1
        return float(np.mean(signs @ totals >= observed - 1e-14))
    rng = np.random.default_rng(seed)
    exceed = 0
    for start in range(0, n_perm, 256):
        draws = min(256, n_perm - start)
        signs = rng.integers(0, 2, size=(draws, len(totals))) * 2 - 1
        exceed += int(np.count_nonzero(signs @ totals >= observed - 1e-14))
    return (exceed + 1) / (n_perm + 1)


def holm(p_values, family_size):
    known = sorted((p, name) for name, p in p_values.items() if p is not None)
    if len(p_values) > family_size:
        raise ValueError("Family size cannot omit predeclared comparisons")
    adjusted, previous = dict.fromkeys(p_values), 0.0
    for rank, (p, name) in enumerate(known):
        previous = max(previous, min(1.0, p * (family_size - rank)))
        adjusted[name] = previous
    return adjusted


def top_three(engine):
    positive = sorted(((amount, code) for code, amount in engine.contribution.items() if amount > 0),
                      key=lambda item: (-item[0], item[1]))
    codes = tuple(code for _, code in positive[:3])
    denominator = sum(amount for amount, _ in positive)
    return codes, (float(sum(amount for amount, _ in positive[:3]) / denominator) if denominator else None)


def annual_breakdown(sessions, equity, initial):
    rows = []
    first = 0
    for last in range(1, len(sessions) + 1):
        if last < len(sessions) and sessions[last].year == sessions[first].year:
            continue
        base = initial if first == 0 else equity[first - 1]
        period = np.r_[base, equity[first:last]]
        rows.append({"year": sessions[first].year, "sessions": last - first, "return": float(period[-1] / base - 1),
                     "max_drawdown": float((period / np.maximum.accumulate(period) - 1).min())})
        first = last
    return rows


def _equity_metrics(sessions, equity, initial, drawdown):
    returns = equity / np.r_[initial, equity[:-1]] - 1
    years = (sessions[-1] - sessions[0]).days / 365.25
    cagr = (equity[-1] / initial) ** (1 / years) - 1 if years else None
    vol = float(returns.std(ddof=1)) if len(returns) > 1 else 0
    return {"sessions": len(returns), "first_session": sessions[0], "last_session": sessions[-1], "cagr": cagr,
            "annualized_volatility": vol * np.sqrt(SESSIONS_PER_YEAR),
            "sharpe": float(returns.mean() / vol * np.sqrt(SESSIONS_PER_YEAR)) if vol else None,
            "max_drawdown": drawdown, "calmar": cagr / abs(drawdown) if drawdown and cagr is not None else None,
            "end_equity": equity[-1], "annual": annual_breakdown(sessions, equity, initial)}, returns


def benchmark_performance(sessions, reference, traded_fraction, capital):
    initial = float(capital)
    equity = initial * np.cumprod(1 + np.asarray(reference, dtype=float))
    values = np.r_[initial, equity]
    drawdown = float((values / np.maximum.accumulate(values) - 1).min())
    summary, _ = _equity_metrics(sessions, equity, initial, drawdown)
    # The final close values the portfolio. Its next-session rebalance is outside the window.
    traded = float(equity[:-1] @ np.asarray(traded_fraction, dtype=float)[:-1])
    summary.update({"excess_cagr": 0.0 if summary["cagr"] is not None else None,
                    "annualized_oneway_turnover": traded / (2 * equity.mean()) * SESSIONS_PER_YEAR / len(equity),
                    "fees_to_traded_notional": 0.0 if traded else None, "costs_to_average_equity": 0.0})
    return summary


def reconcile(engine):
    """Check cash flows, share counts, marks and every deferred sale on each session."""
    cash, holdings, pending = engine.capital, {}, {}
    blocked = Counter()
    optional = retries = 0
    activity = defaultdict(list)
    for fill in engine.fills:
        activity[fill.session].append(fill)
    credits = defaultdict(list)
    for settlement in engine.delist_settlements:
        credits[settlement["session"]].append(settlement)
    orders = defaultdict(list)
    for order in engine.orders:
        orders[order["session"]].append(order)
    if tuple(r["session"] for r in engine.ledger) != engine.sessions:
        raise ValueError("Ledger sessions differ from the replay calendar")
    for row in engine.ledger:
        day = row["session"]
        for item in credits[day]:
            if holdings.pop((item["sleeve"], item["code"]), None) != item["shares"]:
                raise ValueError(f"Invalid delisting quantity on {day}")
            cash += item["cash_credit"]
        for fill in activity[day]:
            key = fill.sleeve, fill.code
            if fill.side == "buy" and key not in holdings:
                holdings[key] = fill.shares
                cash -= fill.gross
            elif fill.side == "sell" and holdings.pop(key, None) == fill.shares:
                cash += fill.gross + fill.proxy_settlement
            else:
                raise ValueError(f"Invalid share flow on {day}")
            cash -= fill.commission + fill.transfer_fee + fill.stamp_tax
        positions = {(p["sleeve"], p["code"]): p["shares"] for p in row["positions"]}
        if (holdings != positions or len(positions) != len(row["positions"]) or cash < 0 or cash != row["cash"]
                or cash + sum(p["value"] for p in row["positions"]) != row["equity"]):
            raise ValueError(f"Cash, holdings or equity mismatch on {day}")
        due = pending.copy()
        for order in orders[day]:
            if order["side"] != "sell":
                continue
            key = order["sleeve"], order["code"]
            signal = order["signal_id"]
            if key in due:
                if due.pop(key) != signal:
                    raise ValueError(f"Replaced a pending exit on {day}")
                retries += 1
            if order["status"] in ("filled", "delist_settlement"):
                pending.pop(key, None)
            else:
                blocked[order["status"]] += 1
                # A discretionary trim to fund an event expires with that funding attempt.
                if signal.startswith("BC:fund:"):
                    optional += 1
                else:
                    pending[key] = signal
        if due or pending.keys() != {(p["sleeve"], p["code"]) for p in row["positions"] if p["exit_pending"]}:
            raise ValueError(f"Missing restricted exit or next-session retry on {day}")
    if (sum(engine.contribution.values()) != row["equity"] - engine.capital
            or retries + optional + len(pending) != sum(blocked.values())):
        raise ValueError("Unreconciled attribution or restricted sells")
    return {"verified_sessions": len(engine.ledger), "restricted_sells": dict(blocked),
            "next_session_retries": retries, "expired_funding_trims": optional,
            "pending_at_end": len(pending), "delist_settlements": len(engine.delist_settlements)}


def performance(engine, reference):
    equity = np.array([float(row["equity"]) for row in engine.ledger])
    initial = float(engine.capital)
    drawdown = float(min(row["drawdown"] for row in engine.ledger))
    summary, returns = _equity_metrics(engine.sessions, equity, initial, drawdown)
    reference = np.asarray(reference, dtype=float)
    if reference.shape != returns.shape or not np.isfinite(reference).all():
        raise ValueError("The benchmark must align to every ledger session")
    years = (engine.sessions[-1] - engine.sessions[0]).days / 365.25
    benchmark_cagr = np.prod(1 + reference) ** (1 / years) - 1 if years else None
    active = returns - reference
    tracking = float(active.std(ddof=1)) if len(active) > 1 else 0
    gross = float(sum(fill.gross for fill in engine.fills))
    costs = {name: float(sum(getattr(fill, name) for fill in engine.fills))
             for name in ("commission", "transfer_fee", "stamp_tax")}
    charges = sum(costs.values())
    slippage = float(sum(fill.slippage for fill in engine.fills))
    # Geometrically link before-cost returns on the same actual positions and
    # previous net equity. No hypothetical extra purchases with rebated fees.
    by_day = defaultdict(Decimal)
    for fill in engine.fills:
        by_day[fill.session] += fill.commission + fill.transfer_fee + fill.stamp_tax + fill.slippage
    rebates = np.array([float(by_day[day]) for day in engine.sessions])
    gross_growth = np.prod((equity + rebates) / np.r_[initial, equity[:-1]])
    codes, concentration = top_three(engine)
    return {**summary,
        "gross_cagr": gross_growth ** (1 / years) - 1 if years else None,
        "fees_by_type_yuan": costs, "ledger_audit": reconcile(engine),
        "annualized_oneway_turnover": gross / (2 * equity.mean()) * SESSIONS_PER_YEAR / len(returns),
        "gross_traded_yuan": gross, "fees_yuan": charges, "slippage_yuan": slippage,
        "fees_to_traded_notional": charges / gross if gross else None,
        "slippage_to_traded_notional": slippage / gross if gross else None,
        "costs_to_average_equity": (charges + slippage) / equity.mean(),
        "benchmark_cagr": benchmark_cagr, "excess_cagr": summary["cagr"] - benchmark_cagr if years else None,
        "information_ratio": float(active.mean() / tracking * np.sqrt(SESSIONS_PER_YEAR)) if tracking else None,
        "top3_positive_contributors": codes, "top3_share_of_positive_contribution": concentration,
        "fills": len(engine.fills),
        "max_open_slots": max(len(row["positions"]) for row in engine.ledger),
    }, active

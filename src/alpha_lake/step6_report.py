"""Two primary tests. Stress, capacity and contributor omissions stay descriptive."""

from decimal import Decimal
from functools import lru_cache

import numpy as np

from . import step6 as s
from .backtest import protocol as p
from .step3b import CASES, POOLS, require
from .step3b_attribution import cost_chain
from .step3c import checked_json
from .step4_output import write_json
from .step5_report import references
from .step6_audit import audit
from .step6_court import evaluate


def metrics(engine, tape, ref, path):
    result, active = p.performance(engine, ref)
    result["tracking_error"] = float(active.std(ddof=1) * np.sqrt(p.SESSIONS_PER_YEAR))
    result["independent_audit"] = audit(engine, tape)
    result["ledger_sha256"] = write_json(path, engine.audit())
    ledger = checked_json(path, result["ledger_sha256"])
    days = [day.isoformat() for day in engine.sessions]
    result["cost"] = cost_chain(ledger, days, result)
    result["cagr_drag"] = result["gross_cagr"] - result["cagr"]
    detail = result["independent_audit"]
    require(result["cost"]["buy_attempts"].get("cash_or_lot", 0)
            == detail["lot_above_slot"] + detail["insufficient_cash_only"], "Unaccounted rejection")
    return result, active


def experiment(market, ranks, ref, folder, capital):
    prefix = "s6_core" if capital == s.CAPITAL else "s6_core_capacity"
    result = {"capital": capital}
    engine, tape = s.replay(market, ranks, capital=capital)
    result["signals_sha256"] = write_json(folder / f"{prefix}_signals.json", s.signal_rows(market.sessions, tape))
    for case in CASES:
        if case == "stress":
            engine, _ = s.replay(market, ranks, capital=capital, primary_tape=tape)
        print(f"{folder.name} | {capital} {case} | independent reconciliation", flush=True)
        result[case], active = metrics(engine, tape, ref, folder / f"{prefix}_{case}_ledger.json")
        if capital == s.CAPITAL and case == "primary":
            result["mean_active"] = float(active.mean())
            result["raw_p"] = p.block_permutation(active, np.arange(len(active)), n_perm=s.N_PERM, seed=s.SEED)
    if capital == s.CAPITAL:
        excluded = result["primary"]["top3_positive_contributors"]
        require(len(excluded) == 3, "Insufficient positive contributors")
        counter, new_tape = s.replay(market, ranks, excluded=excluded)
        require(set(excluded).isdisjoint(counter.contribution), "Omitted security traded")
        result["without_top3_signals_sha256"] = write_json(
            folder / f"{prefix}_without_top3_signals.json", s.signal_rows(market.sessions, new_tape))
        result["without_top3"], _ = metrics(counter, new_tape, ref, folder / f"{prefix}_without_top3_ledger.json")
    return result


def execution(row, te):
    attempts = row["cost"]["buy_attempts"]
    return {"net_cagr": row["cagr"], "tracking_error": te, "ir": row["information_ratio"],
            "max_drawdown": row["max_drawdown"], "turnover": row["annualized_oneway_turnover"],
            "total_drag": row["gross_cagr"] - row["cagr"],
            "extra_commission": Decimal(row["independent_audit"]["minimum_commission_extra_yuan"]),
            "weight_cap": attempts.get("weight_cap", 0), "cash_or_lot": attempts.get("cash_or_lot", 0)}


def compare(pool, old, ref, current, days):
    output = {}
    for case in CASES:
        now = execution(current[case], current[case]["tracking_error"])
        rows = {s.CORE: now}
        for name in (s.prev.COMBINED, s.prev.FUND_ONLY):
            signed = old["variants"][name][case]
            path = s.prev.OUTPUT / pool / f"{name.lower()}_{case}_ledger.json"
            ledger = checked_json(path, signed["ledger_sha256"])
            require([d["session"] for d in ledger["daily"]] == days, "Step 5B calendar drift")
            nav = np.asarray([float(d["equity"]) for d in ledger["daily"]])
            active = nav / np.r_[float(ledger["initial_capital"]), nav[:-1]] - 1 - ref
            te = float(active.std(ddof=1) * np.sqrt(p.SESSIONS_PER_YEAR))
            require(abs(active.mean() * p.SESSIONS_PER_YEAR / te - signed["information_ratio"]) < 1e-10,
                    "Step 5B active return mismatch")
            before = execution(signed, te)
            rows[name] = {**before, "s6_minus_previous": {k: now[k] - before[k] for k in now}}
        output[case] = rows
    return output


def adjudicate(pools):
    adjusted = p.holm({k: pools[k]["main"]["raw_p"] for k in POOLS}, s.FAMILY)
    for pool in POOLS:
        row = pools[pool]["main"]
        row["holm_p"] = adjusted[pool]
        row["test_pass"] = bool(row["mean_active"] > 0 and row["holm_p"] < p.ALPHA)
        annual, bench = row["primary"]["annual"], pools[pool]["benchmark"]["annual"]
        require([a["year"] for a in annual] == [a["year"] for a in bench] == list(range(2016, 2023)),
                "Year mismatch")
        row["winning_years"] = [a["year"] for a, b in zip(annual, bench, strict=True) if a["return"] > b["return"]]
        checks = {"primary_positive": row["primary"]["cagr"] > 0, "stress_positive": row["stress"]["cagr"] > 0,
                  "primary_test": row["test_pass"], "four_wins": len(row["winning_years"]) >= 4,
                  "top3_robust": row["without_top3"]["excess_cagr"] > 0}
        row["failed"] = [k for k, ok in checks.items() if not ok]
    return all(not pools[k]["main"]["failed"] for k in POOLS)


def decision(row):
    return {"net_cagr": row["primary"]["cagr"], "stress_cagr": row["stress"]["cagr"],
            "without_top3_excess": row["without_top3"]["excess_cagr"],
            **{k: row[k] for k in ("mean_active", "raw_p", "holm_p", "test_pass", "winning_years", "failed")}}


def run():
    previous = s.verify_protocol()
    s.verify_inputs()
    code = s.code_hashes()
    print("Step 6 | verified registration, evidence and IS identities. Loading signed inputs.", flush=True)
    market, finance = s.prev.load_is()
    # The shared IS bars are immutable. Reuse them across ledgers and independent audits.
    market.get_bar = lru_cache(maxsize=160_000)(market.get_bar)
    days = [d.isoformat() for d in market.sessions]
    refs = {pool: references(market, pool, previous["pools"][pool]) for pool in POOLS}
    require(np.array_equal(*refs.values()), "Common benchmark mismatch")
    root = s.OUTPUT
    require(root.resolve() == root, "Redirected output")
    root.mkdir(exist_ok=True)
    print(f"IS | {len(days)} sessions, {len(market.rows)} bars, {finance.num_rows} versions", flush=True)
    events = s.prev.disclosures(finance)
    features = s.prev.panels(market)
    pools, courts = {}, {}
    for pool in POOLS:
        folder = root / pool
        require(folder.resolve() == folder, "Redirected pool output")
        folder.mkdir(exist_ok=True)
        print(f"{pool} | four parallel filters, PIT ranking and 20-session court", flush=True)
        ranks, court = evaluate(market, pool, features, events)
        courts[pool] = court
        prior, ref = previous["pools"][pool], refs[pool]
        main = experiment(market, ranks, ref, folder, s.CAPITAL)
        pools[pool] = {"benchmark": prior["benchmark"], "main": main,
                       "capacity": experiment(market, ranks, ref, folder, s.CAPACITY),
                       "comparison": compare(pool, prior, ref, main, days),
                       "court": {k: v for k, v in court.items() if k not in ("daily", "screen")}}
    promoted = adjudicate(pools)
    court_sha = write_json(root / "factor_court_20d.json", courts)
    s.verify_protocol()
    s.verify_inputs()
    require(code == s.code_hashes(), "Step 6 sources changed during replay")
    identity = {"base": s.START, "preregistration": s.REGISTRATION, "protocol_sha256": s.PROTOCOL_SHA,
                "research_identity": s.RESEARCH_ID, "code_sha256": code, "step5_code_sha256": s.STEP5_CODE_SHA,
                "benchmark_sha256": s.BENCHMARK_SHA, "step3_archive_sha256": s.STEP3_SHA,
                "step4_archive_sha256": s.STEP4_SHA, "step5_archive_sha256": s.STEP5_SHA,
                "step5_report_sha256": s.STEP5_REPORT_SHA, "market_snapshot_id": s.MARKET_ID,
                "financial_snapshot_id": s.FINANCIAL_ID, "mode": "is-only", "market_http_requests": 0}
    verdict = "pending_manual_approval" if promoted else "closed_without_candidate"
    report = {**identity, "strategy": s.CORE, "sessions": len(days), "bars": len(market.rows),
              "first_session": days[0], "last_session": days[-1], "financial_versions": finance.num_rows,
              "court_sha256": court_sha, "pools": pools, "promoted": promoted, "oos_authorized": False,
              "status": verdict, "is_iteration_closed": True, "family": s.FAMILY, "block": p.BLOCK_SESSIONS,
              "permutations": s.N_PERM, "seed": s.SEED, "alpha": p.ALPHA, "capacity_diagnostic_only": True}
    digest = write_json(root / "report.json", report)
    candidate = root / "step6_candidate_lock.json"
    if promoted:
        lock = {**identity, "report_sha256": digest, "candidate": s.CORE, "status": verdict,
                "tests": {k: decision(v["main"]) for k, v in pools.items()}, "oos_authorized": False}
        write_json(candidate, {**lock, "seal": p.digest(lock)})
    else:
        require(not candidate.exists(), "Unexpected candidate lock")
    from .step6_markdown import render
    render(root, checked_json(root / "report.json", digest))
    print(f"IS final | {verdict} | OOS locked | {digest}", flush=True)

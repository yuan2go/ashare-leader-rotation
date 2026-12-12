"""Run the six registered IS comparisons, then descriptive capacity diagnostics."""

import json

import numpy as np

from .backtest import protocol as p
from .step3b import CASES, CHARGES, POOLS, require
from .step3b_attribution import cost_chain
from .step4 import (BASE, BLEND, CAPACITY, CAPITAL, FAMILY, FUND, N_PERM, OUTPUT,
                    PROTOCOL_SHA, QUANT, REGISTRATION, RESEARCH_ID, SEED, SIGNED,
                    SNAPSHOT_ID, STEP3_SHA, VARIANTS, inputs, load_is, panels, signed,
                    verify_archive, verify_protocol)
from .step4_audit import audit
from .step4_blend import replay, signal_rows
from .step4_court import evaluate
from .step4_output import write_json
from .strategies.track_bc_blend import event_summary


def metrics(engine, ref, path):
    summary, active = p.performance(engine, ref)
    summary["independent_audit"] = audit(engine)
    summary["events"] = event_summary(engine)
    ledger = engine.audit()
    summary["ledger_sha256"] = write_json(path, ledger)
    days = [d.isoformat() for d in engine.sessions]
    summary["cost"] = cost_chain(json.loads(p.json_bytes(ledger)), days, summary)
    return summary, active


def comparison(new, old):
    before, after = old["annualized_oneway_turnover"], new["annualized_oneway_turnover"]
    return {"net_cagr_delta": new["cagr"] - old["cagr"],
            "max_drawdown_delta": new["max_drawdown"] - old["max_drawdown"],
            "turnover_reduction": before - after, "turnover_reduction_fraction": 1 - after / before,
            "cost_relief": {k: old["cost"]["cagr_drag"][k] - new["cost"]["cagr_drag"][k] for k in CHARGES}}


def experiment(market, ranks, events, ref, prefix, *, capital=CAPITAL):
    engine, tape = replay(market, ranks, events=events, capital=capital)
    result = {"capital": capital, "signals_sha256": write_json(
        prefix.with_name(prefix.name + "_signals.json"), signal_rows(market.sessions, tape, ranks))}
    for case in CASES:
        if case == "stress":
            engine, _ = replay(market, ranks, events=events, capital=capital, primary_tape=tape)
        summary, active = metrics(engine, ref, prefix.with_name(f"{prefix.name}_{case}_ledger.json"))
        result[case] = summary
        if capital == CAPITAL and case == "primary":
            result["mean_active"] = float(active.mean())
            result["raw_p"] = p.block_permutation(active, np.arange(len(active)), n_perm=N_PERM, seed=SEED)
    if capital == CAPITAL:
        excluded = result["primary"]["top3_positive_contributors"]
        counter, _ = replay(market, ranks, events=events, excluded=excluded)
        result["without_top3"], _ = metrics(counter, ref, prefix.with_name(prefix.name + "_without_top3_ledger.json"))
        require(set(excluded).isdisjoint(counter.contribution), "Excluded stock traded")
    return result


def adjudicate(results):
    family = {(pool, name): results[pool]["variants"][name] for pool in POOLS for name in VARIANTS}
    adjusted = p.holm({k: v["raw_p"] for k, v in family.items()}, FAMILY)
    for (pool, name), row in family.items():
        row["holm_p"] = adjusted[pool, name]
        row["test_pass"] = bool(row["mean_active"] > 0 and row["holm_p"] < .05)
        annual, bench = row["primary"]["annual"], results[pool]["benchmark"]["annual"]
        require([a["year"] for a in annual] == [a["year"] for a in bench] == list(range(2016, 2023)),
                "Annual sample mismatch")
        row["winning_years"] = [a["year"] for a, b in zip(annual, bench) if a["return"] > b["return"]]
        checks = {"primary_positive": row["primary"]["cagr"] > 0, "stress_positive": row["stress"]["cagr"] > 0,
                  "holm": row["test_pass"], "four_wins": len(row["winning_years"]) >= 4,
                  "top3_robust": row["without_top3"]["excess_cagr"] > 0}
        row["failed"] = [k for k, ok in checks.items() if not ok]
    return [name for name in VARIANTS if all(not family[pool, name]["failed"] for pool in POOLS)]


def capacity_names(results, promoted):
    if promoted:
        return promoted
    return [max(VARIANTS, key=lambda name: min(results[pool]["variants"][name]["primary"]["excess_cagr"]
                                                for pool in POOLS))]


def run():
    verify_protocol()
    verify_archive()
    print("Step 4 | verified 5fa7306 and Step 3 archive, loading IS only", flush=True)
    market = load_is()
    evidence = {pool: inputs(pool, market) for pool in POOLS}
    days = [d.isoformat() for d in market.sessions]
    root = OUTPUT
    require(root.resolve() == root, "Unexpected output target")
    root.mkdir(exist_ok=True)
    print(f"IS | {len(days)} sessions, {len(market.rows)} bars, computing close features", flush=True)
    features = panels(market)
    results, ranked = {}, {}
    for pool, (report, ref, events) in evidence.items():
        out = root / pool
        require(out.resolve() == out, "Unexpected pool directory")
        out.mkdir(exist_ok=True)
        print(f"{pool} | rankings and 10D factor court", flush=True)
        ranks, court = evaluate(market, pool, features)
        ranked[pool] = ranks
        summary = {"benchmark": report["benchmark_performance"], "baseline": {}, "variants": {},
                   "court_sha256": write_json(out / "factor_court_10d.json", court),
                   "court": {k: v for k, v in court.items() if k not in ("daily", "screen")},
                   "coverage": {"c2_signals": len(events), "member_rows": sum(map(len, market.pool(pool).values())),
                                **{k: sum(d[k] for d in court["screen"]) for k in court["screen"][0] if k != "session"}}}
        del court
        for case in CASES:
            old = report["strategies"]["track_b"][case]
            chain = cost_chain(signed(pool, f"track_b_{case}_ledger"), days, old)
            summary["baseline"][case] = {**old, "cost": chain}
        results[pool] = summary
        for name in VARIANTS:
            print(f"{pool} | {name} primary, stress and leave-three-out", flush=True)
            row = experiment(market, ranks[FUND if name == FUND else QUANT],
                             events if name == BLEND else None, ref, out / name.lower())
            base = summary["baseline"] if name == QUANT else summary["variants"][QUANT]
            row["increment_vs"] = "Step 3A B" if name == QUANT else QUANT
            row["increment"] = {case: comparison(row[case], base[case]) for case in CASES}
            row["vs_step3a"] = {case: comparison(row[case], summary["baseline"][case]) for case in CASES}
            summary["variants"][name] = row
    del features
    promoted = adjudicate(results)
    diagnostic = capacity_names(results, promoted)
    for pool, (_, ref, events) in evidence.items():
        print(f"{pool} | capacity diagnostic", flush=True)
        results[pool]["capacity"] = {
            name: experiment(market, ranked[pool][FUND if name == FUND else QUANT],
                             events if name == BLEND else None, ref, root / pool / (name.lower() + "_capacity"),
                             capital=CAPACITY) for name in diagnostic}
    verify_protocol()
    verify_archive()
    identity = {"base": BASE, "preregistration": REGISTRATION, "protocol_sha256": PROTOCOL_SHA,
                "research_identity": RESEARCH_ID, "step3_archive_sha256": STEP3_SHA, "inputs_sha256": SIGNED,
                "snapshot_id": SNAPSHOT_ID, "mode": "is-only", "market_http_requests": 0,
                "first_session": days[0], "last_session": days[-1], "sessions": len(days),
                "bars": len(market.rows), "verified_partitions": len(market.manifest["files"])}
    report = {**identity, "pools": results, "promoted": promoted, "oos_authorized": False,
              "capacity_diagnostic_only": True, "family": FAMILY, "block": p.BLOCK_SESSIONS,
              "permutations": N_PERM, "seed": SEED, "alpha": p.ALPHA}
    digest = write_json(root / "report.json", report)
    if not promoted:
        require(not (root / "step4_candidate_lock.json").exists(), "Unexpected candidate lock")
    if promoted:
        lock = {**identity, "report_sha256": digest, "candidates": promoted,
                "status": "pending_manual_approval", "oos_authorized": False}
        write_json(root / "step4_candidate_lock.json", {**lock, "seal": p.digest(lock)})
    from .step4_markdown import render
    render(root, report)
    print(f"IS complete | promoted={promoted} | OOS remains locked | {digest}", flush=True)

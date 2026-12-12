"""Factor diagnostics, fixed trading tests and the six-way Step 5B decision."""

import numpy as np

from . import step5 as s
from .backtest import protocol as p
from .step3b import CASES, POOLS, require
from .step4 import CAPACITY, FUND, QUANT, ordered
from .step4_court import HORIZON, observations, summarize
from .step4_output import write_json
from .step4_report import comparison, experiment

NAMES = (*s.FACTORS, *s.VARIANTS)


def monotonicity(groups):
    if groups is None:
        return None
    changes = np.diff(groups)
    return {"up_steps": int((changes > 0).sum()), "strict": bool((changes > 0).all()),
            "q5_minus_q1": groups[-1] - groups[0], "q5_minus_q4": groups[-1] - groups[-2]}


def screen_counts(table):
    flags = ["hot", "volatile", "bad_pe", "missing_risk", "healthy"]
    healthy = table.loc[table.healthy]
    return {"base": len(table), **{k: int(table[k].sum()) for k in flags},
            "hot_and_volatile": int((table.hot & table.volatile).sum()),
            "excluded": len(table) - len(healthy),
            "no_report": int(healthy.age.isna().sum()), "stale": int((healthy.age > s.MAX_AGE).sum()),
            **{k: int(healthy[k].notna().sum()) for k in NAMES}}


def evaluate(market, pool, features, events):
    """Close ranks depend only on sections. Labels enter a separate diagnostic branch."""
    opens = market.adjusted("open").mask(market.panel("is_suspended").eq(True))
    opens = opens.where(np.isfinite(opens) & opens.gt(0))
    ranks = {k: [] for k in s.VARIANTS}
    screen, daily, correlations = [], [], []
    for i, table in enumerate(s.sections(market, pool, features, events)):
        day = market.sessions[i]
        for name in ranks:
            ranks[name].append(ordered(table, name))
        screen.append({"session": day, **screen_counts(table)})
        end = i + 1 + HORIZON
        if end >= len(market.sessions):
            continue
        eligible = table.loc[table.healthy, list(NAMES)]
        forward = (opens.iloc[end] / opens.iloc[i + 1] - 1).replace([np.inf, -np.inf], np.nan)
        correlations.append(eligible.corr(method="spearman", min_periods=5).to_numpy())
        daily.append({"session": day, "label_start": market.sessions[i + 1], "label_end": market.sessions[end],
                      "scores": {k: observations(eligible[k], forward) for k in NAMES}})
    counts = np.isfinite(correlations).sum(axis=0)
    total = np.nansum(correlations, axis=0)
    matrix = [[float(total[i, j] / v) if v else None for j, v in enumerate(row)] for i, row in enumerate(counts)]
    summary = {k: summarize(daily, k) for k in NAMES}
    for f in summary.values():
        f["monotonicity"] = monotonicity(f["annualized_quintile_excess"])
    return ranks, {"pool": pool, "label_sessions": HORIZON, "hac_lags": HORIZON - 1,
                   "summary": summary, "correlation_factors": NAMES, "rank_correlation_sessions": counts.tolist(),
                   "mean_rank_correlation": matrix, "screen": screen, "daily": daily}


def adjudicate(results):
    family = {(pool, name): results[pool]["variants"][name] for pool in POOLS for name in s.VARIANTS}
    adjusted = p.holm({k: row["raw_p"] for k, row in family.items()}, 6)
    for (pool, name), row in family.items():
        row["holm_p"] = adjusted[pool, name]
        row["test_pass"] = bool(row["mean_active"] > 0 and row["holm_p"] < .05)
        annual, ref = row["primary"]["annual"], results[pool]["benchmark"]["annual"]
        require([a["year"] for a in annual] == [a["year"] for a in ref] == list(range(2016, 2023)),
                "Annual coverage")
        row["winning_years"] = [a["year"] for a, b in zip(annual, ref, strict=True) if a["return"] > b["return"]]
        checks = {"primary_positive": row["primary"]["cagr"] > 0, "stress_positive": row["stress"]["cagr"] > 0,
                  "holm": row["test_pass"], "four_wins": len(row["winning_years"]) >= 4,
                  "top3_robust": row["without_top3"]["excess_cagr"] > 0}
        row["failed"] = [k for k, ok in checks.items() if not ok]
    return [name for name in s.VARIANTS if all(not family[pool, name]["failed"] for pool in POOLS)]


def capacity_names(results, promoted):
    if promoted:
        return promoted
    return [max(s.VARIANTS, key=lambda k: min(results[pool]["variants"][k]["primary"]["excess_cagr"]
                                              for pool in POOLS))]


def references(market, pool, previous):
    rows = s.base.signed(pool, "benchmark_and_breadth")
    require([x["session"] for x in rows] == [d.isoformat() for d in market.sessions], "Benchmark alignment")
    report = s.base.signed(pool, "report")
    lock = s.base.signed(pool, "is_lock")
    seal = lock.pop("seal")
    require(p.digest(lock) == seal and lock == p.lock_payload(
        report["settings"], p.input_identity(market.manifest), s.base.SIGNED[pool]["report"]),
        "Sealed benchmark identity")
    require(report["benchmark_performance"] == previous["benchmark"], "Step 4 benchmark drift")
    return np.asarray([x["return"] for x in rows])


def run():
    s.verify_protocol()
    previous = s.verify_evidence()
    print("Step 5B | verified preregistration and Step 3-4 evidence. Loading IS only.", flush=True)
    market, finance = s.load_is()
    root = s.OUTPUT
    require(root.resolve() == root, "Redirected Step 5B output")
    root.mkdir(exist_ok=True)
    events = s.disclosures(finance)
    refs = {pool: references(market, pool, previous["pools"][pool]) for pool in POOLS}
    print(f"IS | {len(market.sessions)} sessions, {len(market.rows)} bars, {finance.num_rows} versions", flush=True)
    features = s.panels(market)
    results, tapes, courts = {}, {}, {}
    for pool in POOLS:
        folder = root / pool
        require(folder.resolve() == folder, "Redirected pool output")
        folder.mkdir(exist_ok=True)
        print(f"{pool} | causal scores and 10-session diagnostics", flush=True)
        ranks, court = evaluate(market, pool, features, events)
        tapes[pool], courts[pool] = ranks, court
        old = previous["pools"][pool]
        counts = {k: sum(d[k] for d in court["screen"]) for k in court["screen"][0] if k != "session"}
        data = {"benchmark": old["benchmark"], "coverage": counts, "variants": {},
                "court": {k: v for k, v in court.items() if k not in ("daily", "screen")}}
        results[pool] = data
        for name in s.VARIANTS:
            print(f"{pool} | {name} primary, stress, leave-three-out", flush=True)
            row = experiment(market, ranks[name], None, refs[pool], folder / name.lower())
            controls = {k: old["variants"][k] for k in (QUANT, FUND)}
            if name != s.PV_ONLY:
                controls[s.PV_ONLY] = data["variants"][s.PV_ONLY]
            row["versus"] = {k: {case: comparison(row[case], control[case]) for case in CASES}
                             for k, control in controls.items()}
            data["variants"][name] = row
    del features
    court_sha = write_json(root / "factor_court_10d.json", courts)
    promoted = adjudicate(results)
    capacity = capacity_names(results, promoted)
    for pool in POOLS:
        print(f"{pool} | capacity diagnostic", flush=True)
        results[pool]["capacity"] = {
            name: experiment(market, tapes[pool][name], None, refs[pool],
                             root / pool / (name.lower() + "_capacity"), capital=CAPACITY) for name in capacity}
    s.verify_protocol()
    s.verify_evidence()
    identity = {"base": s.START, "preregistration": s.REGISTRATION, "protocol_sha256": s.PROTOCOL_SHA,
                "research_identity": s.RESEARCH_ID, "dependencies_sha256": s.DEPENDENCIES_SHA,
                "step3_archive_sha256": s.base.STEP3_SHA, "step4_archive_sha256": s.STEP4_SHA,
                "benchmark_sha256": s.base.BENCHMARK_SHA, "market_snapshot_id": s.MARKET_ID,
                "financial_snapshot_id": s.FINANCIAL_ID, "mode": "is-only", "market_http_requests": 0}
    report = {**identity, "sessions": len(market.sessions), "bars": len(market.rows),
              "first_session": market.sessions[0], "last_session": market.sessions[-1],
              "financial_versions": finance.num_rows, "financial_announcements": len(events),
              "court_sha256": court_sha, "pools": results, "promoted": promoted, "oos_authorized": False,
              "family": 6, "block": 20, "permutations": 999, "seed": 173, "alpha": .05,
              "capacity_diagnostic_only": True}
    digest = write_json(root / "report.json", report)
    candidate = root / "step5_candidate_lock.json"
    if promoted:
        lock = {**identity, "report_sha256": digest, "candidates": promoted,
                "status": "pending_manual_approval", "oos_authorized": False}
        write_json(candidate, {**lock, "seal": p.digest(lock)})
    else:
        require(not candidate.exists(), "Unexpected candidate lock")
    from .step5_markdown import render
    render(root, report)
    print(f"IS complete | promoted={promoted} | OOS remains locked | {digest}", flush=True)

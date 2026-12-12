"""Combine the preregistered four primary comparisons, including adverse outcomes."""

from collections import Counter, defaultdict
from decimal import Decimal as D
import json
import math

import duckdb
import numpy as np

from .backtest import protocol as p
from .catalog import open_snapshot_views
from .step3b import CASES, POOLS, SNAPSHOT, SNAPSHOT_ID, require
from .step3b_attribution import STAGES, cost_chain
from .step3c import (FAMILY_SIZE, PERMUTATIONS, PROTOCOL_SHA, REGISTRATION, checked_json, inputs,
                     sample_identity, write_json)
from .step3c_events import CALIPER, PEERS, STYLES


def disclosure_clock():
    """Independently check the persisted matches against IS publication dates."""
    clock = defaultdict(set)
    config = {"threads": 2, "memory_limit": "1GB", "autoinstall_known_extensions": False,
              "autoload_known_extensions": False}
    with duckdb.connect(":memory:", config=config) as db:
        _, manifest = open_snapshot_views(SNAPSHOT, db, through=p.IS_END)
        require(manifest["snapshot_id"] == SNAPSHOT_ID, "Unexpected disclosure clock")
        rows = db.execute("""
            SELECT first_tradable_session, ts_code FROM events_forecast
            UNION ALL SELECT first_tradable_session, ts_code FROM events_express
            UNION ALL SELECT first_tradable_session, ts_code FROM events_disclosure
                WHERE actual_disclosure_date IS NOT NULL
        """).fetchall()
        for day, code in rows:
            if day and p.IS_START <= day <= p.IS_END:
                clock[day.isoformat()].add(code)
    return manifest, clock


def audit_controls(events, days, clock):
    """Later announcements are descriptive only. Never use them to change a match."""
    offsets = {d: i for i, d in enumerate(days)}
    legs = later = 0
    for lot in events:
        peers = {s["code"] for s in lot["peers"]}
        count = PEERS if lot["status"] == "matched" else 0
        require(len(peers) == len(lot["peers"]) == count and lot["code"] not in peers,
                "Invalid control set")
        if not peers:
            continue
        i, j, k = (offsets[lot[x]] for x in ("reaction", "entry", "exit"))
        require(i < j < k and all(peers.isdisjoint(clock.get(d, ())) for d in days[max(0, i-14):j+1]),
                "Ineligible control at entry")
        require(all(abs(lot[s] - peer[s]) <= CALIPER + 1e-14 for peer in lot["peers"] for s in STYLES),
                "Style caliper exceeded")
        legs += len(peers)
        later += sum(any(code in clock.get(d, ()) for d in days[j+1:k+1]) for code in peers)
    return {"control_legs": legs, "with_later_disclosures": later}


def annualized(values):
    return float(np.mean(values) * p.SESSIONS_PER_YEAR)


def daily_returns(ledger):
    equity = np.array([float(r["equity"]) for r in ledger["daily"]])
    return equity / np.r_[float(ledger["initial_capital"]), equity[:-1]] - 1


def b_comparison(previous, variant, base, result, days):
    old, new = [cost_chain(book, days, summary) for book, summary in ((previous, base), (variant, result))]
    differences = daily_returns(variant) - daily_returns(previous)
    net_delta = float(new["net_cagr"] - old["net_cagr"])
    gross_delta = float(new["gross_cagr"] - old["gross_cagr"])
    return {"base": base, "variant": result, "net_delta": net_delta, "gross_delta": gross_delta,
            "cost_relief": net_delta - gross_delta, "annualized_difference": annualized(differences),
            "turnover_delta": new["annual_turnover"] - old["annual_turnover"],
            "yearly_delta": {y: float(a["net"] - old["annual"][y]["net"])
                             for y, a in new["annual"].items()}}, differences


def balance(events):
    paired = [e for e in events if e["status"] == "matched"]
    require(events and all(len(e["peers"]) == PEERS for e in paired), "Malformed C2 match set")
    total = sum(D(e["exposure"]) for e in events)
    coverage = float(sum(D(e["exposure"]) for e in paired) / total)
    dimensions = {}
    for k in STYLES:
        gaps = [e[k] - peer[k] for e in paired for peer in e["peers"]]
        dimensions[k] = {"bias": float(np.mean(gaps)) if gaps else None,
                         "mae": float(np.mean(np.abs(gaps))) if gaps else None,
                         "max_gap": max(map(abs, gaps), default=None)}
    valid = (len(paired) >= .9 * len(events) and coverage >= .9 and
             all(abs(d["bias"]) <= .02 for d in dimensions.values()))
    return {"coverage_pass": valid, "buys": len(events), "matched": len(paired),
            "count_fraction": len(paired) / len(events), "amount_fraction": coverage,
            "statuses": dict(Counter(e["status"] for e in events)), "styles": dimensions,
            "carried_marks": sum(e["carried_marks"] for e in paired),
            "blocked_exits": sum(e["blocked_exits"] for e in paired),
            "unique_controls": len({peer["code"] for e in paired for peer in e["peers"]})}


def c2_comparison(observations, ledger, days):
    events, daily = observations["events"], observations["daily"]
    require([r["session"] for r in daily] == days, "C2 session mismatch")
    prev = D(ledger["initial_capital"])
    for r, mark in zip(daily, ledger["daily"], strict=True):
        require(D(r["previous_equity"]) == prev and
                prev + D(r["matched_net"]) + D(r["unmatched_net"]) == D(mark["equity"]) and
                math.isclose(r["difference"], (float(r["matched_net"]) - r["control"]) / float(prev), abs_tol=1e-14),
                "C2 P&L discrepancy")
        prev = D(mark["equity"])
    summary = balance(events)
    sources = {}
    for source in STAGES:
        lots = [e for e in events if e["stage"] == source and e["status"] == "matched"]
        actual = sum((D(e["net"]) for e in lots), D(0))
        control = sum(e["control"] for e in lots)
        sources[source] = {"n": len(lots), "actual_net_yuan": actual, "control_yuan": control,
                           "difference_yuan": float(actual) - control}
    actual = sum(D(d["matched_net"]) for d in daily)
    control = sum(d["control"] for d in daily)
    missing = sum(D(d["unmatched_net"]) for d in daily)
    require(actual == sum(s["actual_net_yuan"] for s in sources.values()) and
            math.isclose(control, sum(s["control_yuan"] for s in sources.values()), abs_tol=1e-6) and
            missing == sum(D(e["net"]) for e in events if e["status"] != "matched"),
            "Matched event totals differ from daily attribution")
    diff = np.array([r["difference"] for r in daily])
    annual = {y: annualized([r["difference"] for r in daily if r["session"].startswith(y)])
              for y in sorted({s[:4] for s in days})}
    summary.update(sources=sources, actual_net_yuan=actual, control_yuan=control, unmatched_net_yuan=missing,
                   gross_annualized_difference=annualized([r["gross_difference"] for r in daily]),
                   annualized_difference=annualized(diff), annualized_by_year=annual,
                   other_years=annualized([r["difference"] for r in daily if r["session"][:4] not in ("2020", "2021")]))
    return summary, diff


def evaluate(pools, series):
    require(set(series) == {f"{pool}_{test}" for pool in POOLS for test in ("b", "c2")}, "Incomplete family")
    raw = {k: p.block_permutation(d, np.arange(len(d)), n_perm=PERMUTATIONS, seed=173)
           for k, d in series.items()}
    corrected = p.holm(raw, FAMILY_SIZE)
    for pool, tracks in pools.items():
        for name, data in tracks.items():
            key = f"{pool}_{name}"
            main = data["primary"]
            checks = {"positive_mean": main["annualized_difference"] > 0,
                      "holm_below_005": corrected[key] < .05}
            if name == "b":
                checks.update(lower_turnover=main["turnover_delta"] < 0, better_cagr=main["net_delta"] > 0)
            else:
                checks["matched_and_balanced"] = main["coverage_pass"]
            data["test"] = {"raw_p": raw[key], "holm_p": corrected[key], "checks": checks,
                            "pass": all(checks.values()), "stress_positive": data["stress"]["annualized_difference"] > 0}
    return {k: all(pools[pool][k]["test"]["pass"] for pool in POOLS) for k in ("b", "c2")}


def stage_result(out, pool, name):
    record = json.loads((out / f"{name}_verification.json").read_bytes())
    require(all(record[k] == v for k, v in sample_identity(pool).items()), "Stale stage output")
    return record


def publish(root):
    manifest, clock = disclosure_clock()
    series, pools = {}, {}
    for pool in POOLS:
        read, signed = inputs(pool, manifest)
        days = [r["session"] for r in read("benchmark_and_breadth")]
        require(len(days) == 1703 and sorted(set(days)) == days and
                (days[0], days[-1]) == ("2016-01-04", "2022-12-30"), "Wrong IS calendar")
        out = root / pool
        b, c = stage_result(out, pool, "b"), stage_result(out, pool, "c2")
        tape = checked_json(out / "b_signals.json", b["signals_sha256"])
        require([x["session"] for x in tape] == days and b["verified_original_signals"] == len(days),
                "Incomplete B signal verification")
        tracks = pools[pool] = {"b": {}, "c2": {}}
        for case in CASES:
            ledger = checked_json(out / f"b_{case}_ledger.json", b[case]["sha256"])
            tracks["b"][case], delta_b = b_comparison(read(f"track_b_{case}_ledger"), ledger,
                signed["strategies"]["track_b"][case], b[case]["summary"], days)
            pairs = checked_json(out / f"c2_{case}_pairs.json", c[case]["sha256"])
            tracks["c2"][case], delta_c = c2_comparison(pairs, read(f"track_c2_{case}_ledger"), days)
            tracks["c2"][case]["control_audit"] = audit_controls(pairs["events"], days, clock)
            if case == "primary":
                series[f"{pool}_b"], series[f"{pool}_c2"] = delta_b, delta_c
    outcome = evaluate(pools, series)
    report = {"preregistration": REGISTRATION, "protocol_sha256": PROTOCOL_SHA, "mode": "is-only",
              "market_http_requests": 0, "sessions": len(days), "first": days[0], "last": days[-1],
              "complete_is_coverage": True, "snapshot_id": SNAPSHOT_ID, "pools": pools,
              "permutation": {"n_perm": PERMUTATIONS, "seed": 173, "block": p.BLOCK_SESSIONS,
                              "family_size": FAMILY_SIZE, "method": "Holm", "alpha": .05},
              "both_pools_pass": outcome}
    from .step3c_markdown import render
    markdown = render(report)
    write_json(root / "report.json", report)
    with (root / "report.md").open("x", encoding="utf-8", newline="\n") as f:
        f.write(markdown)
    print(f"Step 3C IS comparisons complete. Both-pool support {outcome}. Market HTTP 0.")

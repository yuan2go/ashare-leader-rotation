"""Run Step 2 research against a verified local Parquet snapshot."""

import argparse
import hashlib
import math
from dataclasses import asdict
from collections import Counter
from datetime import datetime, UTC
from pathlib import Path

import numpy as np

from alpha_lake.backtest import protocol as p
from alpha_lake.backtest.market import benchmark, read_market
from alpha_lake.backtest.verdict import render_markdown
from alpha_lake.catalog import verify_snapshot_manifest
from alpha_lake.strategies import regime_breadth as regime
from alpha_lake.strategies import track_b_staggered as track_b
from alpha_lake.strategies import track_bc_blend as track_bc
from alpha_lake.strategies import track_c_pead_orj as track_c


def parse_args(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--snapshot-dir", type=Path, required=True)
    cli.add_argument("--output-dir", type=Path)
    cli.add_argument("--strategy", choices=("track_b", "track_c", "track_bc_blend", "regime_p03", "all"), default="all")
    cli.add_argument("--mode", choices=("is-only", "smoke"), default="is-only")
    cli.add_argument("--universe", choices=("index_proxy", "rule_pool"), default="index_proxy")
    cli.add_argument("--capital", type=int, default=450_000)
    cli.add_argument("--capacity-capital", type=int, help="Descriptive Track B replay at a second capital level")
    cli.add_argument("--expected-snapshot-id", help="Require this verified snapshot before running an IS baseline")
    cli.add_argument("--min-amount", type=float, default=30_000_000, help="Track B minimum 20-session ADV in yuan")
    cli.add_argument("--hold-sessions", type=int, choices=(15, 20), default=15)
    cli.add_argument("--c2-volume-multiple", type=float, default=1.0)
    cli.add_argument("--blend-events", choices=tuple(track_bc.EVENT_MODES), default="c2")
    cli.add_argument("--n-perm", type=int, default=999)
    cli.add_argument("--family-size", type=int, default=5)
    cli.add_argument("--is-lock", type=Path)
    cli.add_argument("--run-oos", action="store_true")
    args = cli.parse_args(argv)
    if args.expected_snapshot_id and (args.run_oos or args.mode != "is-only"):
        cli.error("--expected-snapshot-id pins an IS-only run")
    if args.capacity_capital is not None and (args.capacity_capital < 1 or args.strategy not in {"track_b", "all"}):
        cli.error("Capacity replay requires Track B and a positive amount")
    if args.run_oos != bool(args.is_lock) or (args.run_oos and args.mode == "smoke"):
        cli.error("OOS requires both --is-lock and --run-oos, and is unavailable in smoke mode")
    if args.capital < 1 or not math.isfinite(args.min_amount) or args.min_amount < 0:
        cli.error("Require positive capital and finite nonnegative --min-amount")
    if not math.isfinite(args.c2_volume_multiple) or args.c2_volume_multiple < 1:
        cli.error("--c2-volume-multiple must be finite and at least 1")
    tests = {"all": 5, "track_c": 2, "track_b": 1, "track_bc_blend": 1, "regime_p03": 1}[args.strategy]
    if args.family_size < tests:
        cli.error("--family-size must include every selected comparison")
    try:
        p.validate_resolution(args.family_size, args.n_perm)
    except ValueError as exc:
        cli.error(str(exc))
    return args


def write(root, name, value):
    content = p.json_bytes(value)
    with (root / name).open("xb") as file:
        file.write(content)
    return hashlib.sha256(content).hexdigest()


def _track_report(output, name, make_engines, reference, n_perm):
    primary, stress = make_engines(())
    summary, active = p.performance(primary, reference)
    stressed, _ = p.performance(stress, reference)
    top3, _ = p.top_three(primary)
    sensitivity = None
    if top3:
        held_out, held_out_stress = make_engines(top3)
        sensitivity = {
            "excluded": top3, "primary": p.performance(held_out, reference)[0],
            "stress": p.performance(held_out_stress, reference)[0],
        }
    write(output, f"{name}_primary_ledger.json", primary.audit())
    write(output, f"{name}_stress_ledger.json", stress.audit())
    raw_p = (p.block_permutation(active, np.arange(len(active)), n_perm=n_perm)
             if n_perm and primary.fills else None)
    return {"primary": summary, "stress": stressed, "leave_top3_out": sensitivity}, raw_p


def require_writable_research_path(path, snapshot):
    if path.is_relative_to(snapshot) or "data" in {part.casefold() for part in path.parts}:
        raise ValueError("Research outputs and markers must be outside snapshot and data directories")


def main(argv=None):
    args = parse_args(argv)
    settings = {name: getattr(args, name) for name in (
        "strategy", "universe", "capital", "min_amount", "hold_sessions",
        "c2_volume_multiple", "blend_events", "n_perm", "family_size",
    )}
    if args.capacity_capital is not None:
        settings["capacity_capital"] = args.capacity_capital
    output = (args.output_dir or Path("step2-output") / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")).resolve()
    snapshot = args.snapshot_dir.resolve(strict=True)
    require_writable_research_path(output, snapshot)
    if output.exists():
        raise FileExistsError(f"Use a new output directory: {output}")
    through = p.IS_END
    if args.run_oos:
        lock = args.is_lock.resolve(strict=True)
        state_dir = (Path(__file__).resolve().parents[1] / "step2-output" / "oos-state").resolve()
        require_writable_research_path(lock.parent.resolve(), snapshot)
        require_writable_research_path(state_dir, snapshot)
        verified = verify_snapshot_manifest(snapshot, through=p.IS_END)
        p.start_oos(lock, settings, p.input_identity(verified), state_dir)
        through = None
    needs_events = args.strategy in {"all", "track_c", "track_bc_blend"}
    market = read_market(snapshot, through=through, universe=args.universe, include_events=needs_events)
    if args.expected_snapshot_id and market.manifest["snapshot_id"] != args.expected_snapshot_id:
        raise ValueError("Unexpected IS snapshot identity")
    start = next((i for i, day in enumerate(market.sessions)
                  if day >= (p.OOS_START if args.run_oos else p.IS_START)), len(market.sessions))
    if len(market.sessions) == start:
        raise ValueError("No sessions in the requested research period")
    output.mkdir(parents=True, exist_ok=False)
    base = benchmark(market)
    reference = base["return"].to_numpy()[start:]
    write(output, "benchmark_and_breadth.json", [
        {"session": day, **{key: (value if np.isfinite(value) else None) for key, value in row.items()}}
        for day, row in zip(base.index[start:], base.iloc[start:].to_dict("records"))
    ])
    is_complete = p.full_is_coverage(market.sessions, market.calendar)
    n_perm = args.n_perm if args.mode != "smoke" and is_complete else None
    report = {
        "settings": settings, "mode": "oos" if args.run_oos else args.mode,
        "snapshot_id": market.manifest["snapshot_id"],
        "verified_partition_files": len(market.manifest["files"]),
        "first_session": market.sessions[start], "last_session": market.sessions[-1],
        "sessions": len(reference), "complete_is_coverage": is_complete,
        "market_http_requests": 0, "benchmark": "csi500_1000_monthly_lagged_proxy_equal_weight",
        "benchmark_performance": p.benchmark_performance(
            market.sessions[start:], reference, base["rebalance_traded_fraction"].to_numpy()[start:], args.capital),
        "significance_evaluated": n_perm is not None,
        "last_session_valuation": "mark_to_market_without_forced_liquidation",
        "corporate_action_accounting": "adj_factor_total_return_proxy",
        "individual_dividend_tax_deducted": False, "coverage": {},
        "strategies": {}, "permutation": {"block_sessions": p.BLOCK_SESSIONS, "alpha": p.ALPHA,
                                         "n_perm": n_perm, "raw_p": {}, "holm_p": {}},
    }
    strategies, raw = report["strategies"], report["permutation"]["raw_p"]
    pool = market.pool(args.universe)
    report["coverage"].update({
        "snapshot_active_sessions": len(market.sessions),
        "index_pool_rows": sum(map(len, market.index_pool.values())),
        "selected_pool_rows": sum(map(len, pool.values())), "loaded_bar_rows": len(market.rows),
    })
    if args.strategy in {"all", "track_b", "track_bc_blend"}:
        ranked = list(track_b.rankings(market, args.universe, args.min_amount))
        court = track_b.factor_court(market, ranked, start)
        write(output, "factor_court.json", court.pop("daily"))
        report["factor_court"] = court
        report["coverage"]["track_b_ranked_sessions"] = sum(int(table["rank"].notna().any()) for table in ranked[start:])

    if args.strategy in {"all", "track_b"}:
        def b_runs(excluded, capital=args.capital, name="track_b"):
            primary, tape = track_b.run(market, ranked, start=start, capital=capital, excluded=excluded)
            stress, _ = track_b.run(market, ranked, start=start, capital=capital, scenario="stress", rotations=tape)
            if not excluded:
                write(output, f"{name}_signals.json", [
                    {**asdict(intent), "signal_session": primary.sessions[intent.signal_at]}
                    for intent in tape
                ])
            return primary, stress

        strategies["track_b"], raw["track_b"] = _track_report(output, "track_b", b_runs, reference, n_perm)
        if args.capacity_capital is not None:
            capacity = report["track_b_capacity"] = {"capital": args.capacity_capital}
            for engine in b_runs((), args.capacity_capital, "track_b_capacity"):
                capacity[engine.scenario] = p.performance(engine, reference)[0]
                write(output, f"track_b_capacity_{engine.scenario}_ledger.json", engine.audit())
    if needs_events:
        tapes, event_audit = track_c.signals(market, args.universe, volume_multiple=args.c2_volume_multiple)
        report["coverage"]["track_c"] = {"loaded_events": len(market.events), **event_audit}
        derived = Counter(market.sessions[s.reaction].year for s in tapes["C1"]
                          if s.reaction >= start and s.evidence_source == "express_derived_yoy")
        report["coverage"]["track_c"]["express_by_year"] = [
            {**row, "derived_c1_signals": derived[row["year"]]} for row in market.express_coverage
            if row["year"] >= market.sessions[start].year
        ]
        for track, tape in tapes.items():
            name = f"track_{track.lower()}"
            write(output, f"{name}_signals.json", track_c.signal_audit(tape, market.sessions, start))
            report["coverage"]["track_c"][f"{track}_signals"] = sum(signal.reaction >= start for signal in tape)
            if args.strategy == "track_bc_blend":
                continue

            def c_runs(excluded):
                return tuple(track_c.run(
                    market, tape, track, start=start, capital=args.capital, scenario=scenario,
                    hold_sessions=args.hold_sessions, excluded=excluded,
                ) for scenario in ("primary", "stress"))

            strategies[name], raw[name] = _track_report(output, name, c_runs, reference, n_perm)
    if args.strategy in {"all", "track_bc_blend"}:
        def bc_runs(excluded):
            common = {"start": start, "capital": args.capital, "hold_sessions": args.hold_sessions,
                      "event_mode": args.blend_events, "excluded": excluded}
            primary, tape = track_bc.run(market, ranked, tapes, **common)
            stress, _ = track_bc.run(market, ranked, tapes, scenario="stress", rotations=tape, **common)
            if not excluded:
                write(output, "track_bc_blend_signals.json", [
                    {**asdict(intent), "signal_session": primary.sessions[intent.signal_at]} for intent in tape
                ])
                report["coverage"]["track_bc_blend"] = {engine.scenario: track_bc.event_summary(engine)
                                                         for engine in (primary, stress)}
            return primary, stress

        name = "track_bc_blend"
        strategies[name], raw[name] = _track_report(output, name, bc_runs, reference, n_perm)
    if args.strategy in {"all", "regime_p03"}:
        result = regime.evaluate(base, oos=args.run_oos)
        strategies["regime_p03"] = {key: value for key, value in result.items() if key != "predictions"}
        predictions = result["predictions"]
        write(output, "regime_predictions.json", predictions)
        raw["regime_p03"] = (p.block_permutation(
            [row["loss_p0"] - row["loss_p1"] for row in predictions],
            [row["offset"] for row in predictions], n_perm=n_perm,
        ) if n_perm and predictions else None)
    report["permutation"]["holm_p"] = p.holm(raw, args.family_size)
    report_sha = write(output, "report.json", report)
    with (output / "report.md").open("x", encoding="utf-8", newline="\n") as file:
        file.write(render_markdown(report))
    if args.mode == "is-only" and not args.run_oos and is_complete:
        p.publish_lock(output / "is_lock.json", settings, p.input_identity(market.manifest), report_sha)
    print(p.json_bytes({"report": str(output / "report.json"), **report}).decode("utf-8"), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Preregistered Step 3C comparisons, isolated from the sealed strategy code."""

from dataclasses import asdict
from hashlib import sha256
import json

import numpy as np

from .backtest import protocol as p
from .backtest.engine import Engine
from .step3b import CASES, POOLS, ROOT, SNAPSHOT_ID, baseline, require
from .step3b_attribution import BASELINE_FILES
from .strategies import track_b_staggered as b

REGISTRATION = "1427543f130de9fa449675fbbccc256c1e478bcb"
PROTOCOL_SHA = "7d5ac505f5e93e1d11e1f22b6f288e4e7c329ca607c80fe5a5414800f2d9ce58"
FAMILY_SIZE = 4
PERMUTATIONS = 999


def verify_protocol():
    spec = ROOT / "docs/step3c_preregistration.md"
    require(sha256(spec.read_bytes()).hexdigest() == PROTOCOL_SHA, "Preregistration changed")
    p.validate_resolution(FAMILY_SIZE, PERMUTATIONS)
    require(p.BLOCK_SESSIONS == 20 and b.BUFFER_RANK == 40, "Unexpected baseline rules")


def write_json(path, obj):
    raw = p.json_bytes(obj)
    with path.open("xb") as out:
        out.write(raw)
    return sha256(raw).hexdigest()


def checked_json(path, digest):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, f"Artifact mismatch: {path.name}")
    return json.loads(raw)


def inputs(pool, manifest):
    read, report, hashes = baseline(pool, manifest)
    for key in ("factor_court", "track_b_signals", "track_c2_signals", "benchmark_and_breadth"):
        read(key)
    for name in ("track_b", "track_b_capacity", "track_c2"):
        for case in CASES:
            read(f"{name}_{case}_ledger")
    require(p.digest(hashes) == BASELINE_FILES[pool], "Step 3A artifact mismatch")
    require(report["sessions"] == 1703 and report["settings"]["capital"] == 450000, "Invalid IS baseline")
    return read, report


def buffer_rank(n):
    return max(b.BUFFER_RANK, (n + 4) // 5)


def select_targets(ordered, held, others, pending, cutoff):
    # List order is the original score order, including its tie-break.
    kept = [c for c in ordered[:cutoff] if c in held and c not in pending]
    for code in ordered:
        if len(kept) == b.SLOTS:
            break
        if code not in others and code not in held:
            kept.append(code)
    return tuple(kept)


def validate_signal(row, original, ordered, day, offset, sleeve):
    held = {pos["code"] for pos in row["positions"] if pos["sleeve"] == sleeve}
    others = {pos["code"] for pos in row["positions"] if pos["sleeve"] != sleeve}
    pending = {pos["code"] for pos in row["positions"] if pos["exit_pending"] and pos["sleeve"] == sleeve}
    expected = select_targets(ordered, held, others, pending, b.BUFFER_RANK)
    require(original["signal_at"] == offset and original["signal_session"] == day.isoformat() == row["session"]
            and original["sleeve"] == sleeve and expected == tuple(original["targets"]),
            f"Original Track B signal does not reproduce on {day}")


def buffered_engines(market, tables, original, daily, capital):
    engines = [Engine(market.sessions, market.get_bar, capital=capital, sleeves=b.SLEEVES, scenario=case,
                      weight_cap=.1, delist_dates=market.delist_dates) for case in CASES]
    primary = engines[0]
    tape, signals = [], []
    for i, (day, table, before, row) in enumerate(zip(market.sessions, tables, original, daily, strict=True)):
        for engine in engines:
            engine.start(i)
            signal_at = i - 1 - engine.cost.delay
            if signal_at >= 0:
                intent = tape[signal_at]
                b.rotation_exits(engine, intent)
                b.rotation_entries(engine, intent)
            engine.close()
        sleeve = b.SLEEVES[i % len(b.SLEEVES)]
        ordered = table["rank"].dropna().index.tolist()
        validate_signal(row, before, ordered, day, i, sleeve)
        cutoff = buffer_rank(len(ordered))
        held = primary.positions[sleeve].keys()
        others = {c for name, book in primary.positions.items() if name != sleeve for c in book}
        pending = {c for s, c in primary.pending_exits if s == sleeve}
        intent = b.Rotation(i, sleeve, select_targets(ordered, held, others, pending, cutoff))
        tape.append(intent)
        signals.append({**asdict(intent), "session": day, "ranked": len(ordered), "cutoff": cutoff,
                        "retained": len(held & set(intent.targets))})
    return engines, signals


def replay_b(market, pool, out, read, signed):
    cfg = signed["settings"]
    base = read("track_b_primary_ledger")
    engines, tape = buffered_engines(market, b.rankings(market, pool, cfg["min_amount"]),
                                     read("track_b_signals"), base["daily"], cfg["capital"])
    ref = np.array([r["return"] for r in read("benchmark_and_breadth")])
    result = {"verified_original_signals": len(tape), "signals_sha256": write_json(out / "b_signals.json", tape)}
    for engine in engines:
        case = engine.scenario
        summary, _ = p.performance(engine, ref)
        digest = write_json(out / f"b_{case}_ledger.json", engine.audit())
        result[case] = {"sha256": digest, "summary": summary}
    return result


def sample_identity(pool):
    return {"pool": pool, "snapshot_id": SNAPSHOT_ID, "preregistration": REGISTRATION,
            "baseline_files": BASELINE_FILES[pool], "mode": "is-only", "market_http_requests": 0}


def extract(stage, market, root):
    for pool in POOLS:
        print(f"{stage} {pool}: validating signed Step 3A files", flush=True)
        read, signed = inputs(pool, market.manifest)
        out = root / pool
        out.mkdir(exist_ok=True, parents=True)
        if stage == "b":
            result = replay_b(market, pool, out, read, signed)
        else:
            from .step3c_events import match_events
            result = match_events(market, pool, out, read, signed)
        write_json(out / f"{stage}_verification.json", {**sample_identity(pool), **result})
        print(f"{stage} {pool}: finished 1,703 sessions, 0 market HTTP requests", flush=True)

"""Final IS specification, close-only selection and single-account execution."""

from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
import json

import numpy as np
import pandas as pd

from . import step5 as prev
from .backtest import protocol as p
from .backtest.engine import Engine
from .step3b import POOLS, ROOT, require
from .step3c import buffer_rank
from .strategies.track_b_staggered import _zscore

START = "dab83c69f2eeb0afe2e583272d451ff790a9555d"
REGISTRATION = "040c80f92c833706d2c2cd659662c9ca1caf2983"
PROTOCOL_SHA = "00c6fe36245c9e485ebe34b685a70d9e34fcbab8ad85b45adf943071aa80e444"
RESEARCH_ID = "2e08f0b5fb963e6deb9df3a1cc978901f2d8752796084fd580f9053fda758083"
BENCHMARK_SHA = "795bf71b8e01e5f12818d20f00b79ceb9c3b15630d9ce1af6ef5fefd4b19511b"
STEP3_SHA = "693925382a58dfa3ea43d484ec51f6ac85eddd32bc295174ff933d427418808d"
STEP4_SHA = "6845a25284f6dcf824203e6d4f3a11cb8ccfa683a749b4295f6859a42e5a6bd4"
STEP5_SHA = "72ce8bcbae059a9691bce50caebdb6b1b80ae70ad98824a11b214d6ce0cda3c1"
STEP5_REPORT_SHA = "2aa764ab9399e72b743601f5203d59dff2bd67b37b6f019b87c4ffd16fa96138"
STEP5_CODE_SHA = "7d52dd0c0eee09a247611a2782150a71ca8a687ba3b3edaa2f385f847cd6a04d"
MARKET_ID = "c9f3b0450a302500d2fa3b5507ebc5e72525df89d0b7b9925cbc79761f3d589c"
FINANCIAL_ID = "43b5c5dd6673da470d915f900be30227aa48a3024ae2080a560388881e1a7f16"
MARKET_ROOT = ROOT / "data/lake/step1b_catalogs/2016-01-01-2022-12-31-0c4932fcbede084b"
FINANCIAL_ROOT = ROOT / "data/lake/step5_fundamentals_is"
OUTPUT = ROOT / "reports/step6_is_final"
PV, DELTA, CORE = FACTORS = ("PV_CORR_20D", "DELTA_ROE_Q", "S6_CORE")
FILTERS = ("hot", "volatile", "bad_pe", "expensive")
ACCOUNT = "portfolio"
N_COHORTS, SLOTS_PER_COHORT = 20, 2
TOTAL_SLOTS = N_COHORTS * SLOTS_PER_COHORT
CAPITAL, CAPACITY = 450_000, 2_000_000
FAMILY, N_PERM, SEED = 2, 999, 173


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def files_digest(files):
    return {f.relative_to(ROOT).as_posix(): file_hash(f) for f in files}


def code_hashes():
    return files_digest([*(ROOT / "src/alpha_lake").glob("step6*.py"), ROOT / "scripts/run_step6.py"])


def verify_protocol(path=ROOT / "docs/step6_preregistration.md"):
    require(file_hash(path) == PROTOCOL_SHA, "Step 6 preregistration mismatch")
    require(p.research_identity() == RESEARCH_ID, "Frozen research identity changed")
    require((prev.base.STEP3_SHA, prev.STEP4_SHA) == (STEP3_SHA, STEP4_SHA), "Archive constants changed")
    files = (ROOT / "src/alpha_lake").glob("step5*.py")
    require(p.digest({f.name: file_hash(f) for f in files}) == STEP5_CODE_SHA, "Changed Step 5 dependency")
    prev.verify_protocol()
    prev.verify_evidence()  # recompute both the 74-file Step 3 and 35-file Step 4 digests
    for pool in POOLS:
        ref = ROOT / f"reports/step3a_is_baseline_{pool}/benchmark_and_breadth.json"
        require(file_hash(ref) == BENCHMARK_SHA, "Benchmark mismatch")
    report = prev.OUTPUT / "report.json"
    require(file_hash(report) == STEP5_REPORT_SHA, "Step 5B report mismatch")
    archive = [ROOT / "reports/step5a_fundamentals_acceptance.md"]
    archive.extend(f for f in prev.OUTPUT.rglob("*") if f.is_file())
    require(p.digest(files_digest(archive)) == STEP5_SHA, "Step 5 archive mismatch")
    require(len(POOLS) == FAMILY == 2 and p.ALPHA == .05 and p.BLOCK_SESSIONS == 20
            and p.SESSIONS_PER_YEAR == 242, "Inference settings")
    p.validate_resolution(FAMILY, N_PERM)
    return json.loads(report.read_bytes())


def verify_inputs():
    require((prev.MARKET_ROOT, prev.FINANCIAL_ROOT, prev.MARKET_ID, prev.FINANCIAL_ID)
            == (MARKET_ROOT, FINANCIAL_ROOT, MARKET_ID, FINANCIAL_ID), "Changed IS targets")
    for root, expected in ((MARKET_ROOT, MARKET_ID), (FINANCIAL_ROOT, FINANCIAL_ID)):
        path = root / "snapshot_manifest.json"
        require(path.resolve() == path and json.loads(path.read_bytes())["snapshot_id"] == expected,
                "Wrong IS snapshot")


def score(frame):
    """Evaluate tails on the unmodified base. Missing risk values fail their own test."""
    t = frame.sort_index().replace([np.inf, -np.inf], np.nan)
    t["hot"] = prev.worst_fifth(t.ret_5d) | t.ret_5d.isna()
    t["volatile"] = prev.worst_fifth(t.ivol_20d) | t.ivol_20d.isna()
    t["bad_pe"] = ~t.pe_ttm.gt(0).fillna(False)
    t["expensive"] = prev.worst_fifth(t.pe_ttm.mask(t.bad_pe))
    t["healthy"] = ~t[list(FILTERS)].any(axis=1)
    for k in (PV, DELTA):
        values = t.loc[t.healthy, k].dropna()
        t["z_" + k] = _zscore(values) if len(values) else np.nan
    t[CORE] = (t["z_" + PV] + t["z_" + DELTA]) / 2
    return t


def sections(market, pool, features, events):
    members, book = market.pool(pool), prev.FinancialBook(events)
    for i, day in enumerate(market.sessions):
        book.advance(day)
        eligible = features["eligible"].iloc[i].reindex(members[day])
        codes = eligible.index[eligible.eq(True).fillna(False)]
        t = pd.DataFrame({k: v.iloc[i].reindex(codes) for k, v in features.items() if k != "eligible"})
        t[DELTA] = np.array([book.lookup(code)[2] for code in codes], dtype=float)
        yield score(t)


@dataclass(frozen=True)
class Rotation:
    signal_at: int
    cohort: int
    ranked: int
    targets: tuple[str, ...]

    @property
    def signal_id(self):
        return f"{CORE}:{self.signal_at}:{self.cohort}"


def rotation(engine, cohort_of, ranked):
    i = engine.offset
    cohort = i % N_COHORTS
    n = len(ranked)
    if n < TOTAL_SLOTS:
        return Rotation(i, cohort, n, ())
    targets = [c for c in ranked[:buffer_rank(n)]
               if cohort_of.get(c) == cohort and (ACCOUNT, c) not in engine.pending_exits]
    for code in ranked:
        if len(targets) >= SLOTS_PER_COHORT:
            break
        if code not in cohort_of:
            targets.append(code)
    return Rotation(i, cohort, n, tuple(targets))


def check_book(engine, cohort_of):
    groups = Counter(cohort_of.values())
    require(cohort_of.keys() == engine.positions[ACCOUNT].keys()
            and all(0 <= k < N_COHORTS and v <= SLOTS_PER_COHORT for k, v in groups.items())
            and all(k == ACCOUNT and c in cohort_of for k, c in engine.pending_exits), "Cohort drift")


def execute(engine, cohort_of, due):
    if due.ranked < TOTAL_SLOTS:
        require(not due.targets, "Small cross-section must not trade")
        return
    for code in sorted(c for c, group in cohort_of.items() if group == due.cohort and c not in due.targets):
        if engine.exit(ACCOUNT, code, due.signal_id) == "filled":
            del cohort_of[code]
    budget = engine.equity() / TOTAL_SLOTS
    for code in due.targets:
        if sum(g == due.cohort for g in cohort_of.values()) >= SLOTS_PER_COHORT:
            break
        if code in cohort_of:
            continue
        available = engine.cash[ACCOUNT]
        status = engine.buy(ACCOUNT, code, budget, due.signal_id)
        engine.orders[-1].update(slot_budget=budget, cash_available=available)
        if status == "filled":
            cohort_of[code] = due.cohort


def replay(market, ranks, *, capital=CAPITAL, primary_tape=None, excluded=()):
    primary = primary_tape is None
    tape = [] if primary else primary_tape
    scenario = "primary" if primary else "stress"
    engine = Engine(market.sessions, market.get_bar, capital=capital, sleeves=(ACCOUNT,), scenario=scenario,
                    weight_cap=0.10, delist_dates=market.delist_dates)
    require(len(ranks) == len(engine.sessions) and (primary or len(tape) == len(ranks)), "Incomplete tape")
    cohort_of = {}
    for i, ranked in enumerate(ranks):
        engine.start(i)
        for code in cohort_of.keys() - engine.positions[ACCOUNT].keys():
            del cohort_of[code]
        check_book(engine, cohort_of)
        j = i - 1 - engine.cost.delay
        if j >= 0:
            due = tape[j]
            require(due.signal_at == j and due.cohort == j % N_COHORTS, "Signal clock mismatch")
            execute(engine, cohort_of, due)
        check_book(engine, cohort_of)
        engine.close()
        for holding in engine.ledger[-1]["positions"]:
            holding["cohort"] = cohort_of[holding["code"]]
        if primary:
            choices = tuple(c for c in ranked if c not in excluded) if excluded else ranked
            tape.append(rotation(engine, cohort_of, choices))
    return engine, tape


def signal_rows(sessions, tape):
    return [{**asdict(r), "signal_session": day, "signal_id": r.signal_id,
             "cutoff": buffer_rank(r.ranked) if r.ranked >= TOTAL_SLOTS else None,
             "active": r.ranked >= TOTAL_SLOTS} for day, r in zip(sessions, tape, strict=True)]

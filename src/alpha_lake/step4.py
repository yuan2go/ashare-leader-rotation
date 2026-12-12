"""Step 4. Frozen IS inputs and causal B2 close signals."""

from datetime import date
from hashlib import sha256
import json

import duckdb
import numpy as np
import pandas as pd

from .backtest import protocol as p
from .backtest.market import read_market
from .catalog import MANIFEST_NAME, open_snapshot_views
from .step3b import CASES, POOLS, ROOT, require
from .step3c import checked_json
from .strategies.track_b_staggered import _zscore
from .strategies.track_c_pead_orj import EventSignal, signal_audit

BASE = "5fa7306577fd23198f08880ef0c6945c6580de53"
REGISTRATION = "8670c095a0bb4873012d74d45f5c7f3aaeb57038"
PROTOCOL_SHA = "fc5b89a58c9bae6546ec8c1f0578bdcde8271f13584692e503d34693d85e6cd6"
RESEARCH_ID = "2e08f0b5fb963e6deb9df3a1cc978901f2d8752796084fd580f9053fda758083"
STEP3_SHA = "693925382a58dfa3ea43d484ec51f6ac85eddd32bc295174ff933d427418808d"
SNAPSHOT = ROOT / "data/lake/step1b_catalogs/2016-01-01-2022-12-31-0c4932fcbede084b"
SNAPSHOT_ID = "c9f3b0450a302500d2fa3b5507ebc5e72525df89d0b7b9925cbc79761f3d589c"
OUTPUT = ROOT / "reports/step4_is_architecture"
BENCHMARK_SHA = "795bf71b8e01e5f12818d20f00b79ceb9c3b15630d9ce1af6ef5fefd4b19511b"
SIGNED = {
    "index_proxy": {
        "is_lock": "4b3a3dade127a629a2918fd27c4e211a08bb984eab8ef5ec390a1d63ad7d36f0",
        "report": "f82860f067c7ac5d380133181009ec9cba08c755cd3321104b7d1f80327181dd",
        "benchmark_and_breadth": BENCHMARK_SHA,
        "track_c2_signals": "e07c6b719be6334adbfaa05e8c6bf73605efc1c92a23b5ba8f4d54de7c73e851",
        "track_b_primary_ledger": "ad27e579b9b7a75598b185d5294832827f08493fcbe32c6929294cfe9b029870",
        "track_b_stress_ledger": "b58ca0a480c2d4c7375050087b9bd486548000690cfc86f2b08358c7a4648cfa",
    },
    "rule_pool": {
        "is_lock": "64f228da14f4b176ab2d8a98eed8a36eb72128680d4c3733ccb270060eb1fe69",
        "report": "8d1ff18fca37aff7929d4adf0de3ba03dea037f43f2325950f8a76cf251089c8",
        "benchmark_and_breadth": BENCHMARK_SHA,
        "track_c2_signals": "6b2410359dda7fbd2c83e02093314fe95d34623251088fb03d677feeb046440d",
        "track_b_primary_ledger": "50d18f5fed797c0c757669ab52ec66ecbe9610ec5eb7bded5f3533dc81ab4abc",
        "track_b_stress_ledger": "7359857e6872d7696db0249f66b1c30b04b88e98dadeb2f1aaa061b566d37d6d",
    },
}
QUANT, FUND, BLEND = VARIANTS = ("B2_QUANT", "B2_FUND", "B2_C2_BLEND")
FACTORS = ("PV_CORR_20D", "LOW_IVOL_20D", "OVERNIGHT_MINUS_INTRADAY_10D", "EP_TTM")
FAMILY, N_PERM, SEED = 6, 999, 173
CAPITAL, CAPACITY = 450_000, 2_000_000


def verify_protocol(path=ROOT / "docs/step4_preregistration.md"):
    require(sha256(path.read_bytes()).hexdigest() == PROTOCOL_SHA, "Preregistration mismatch")
    require(p.research_identity() == RESEARCH_ID, "Research identity changed since 5fa7306")
    require(p.BLOCK_SESSIONS == 20 and len(VARIANTS) * len(POOLS) == FAMILY, "Family mismatch")
    p.validate_resolution(FAMILY, N_PERM)


def verify_archive():
    paths = [ROOT / "reports/step3a_is_baseline.md"]
    for folder in ("step3a_is_baseline_index_proxy", "step3a_is_baseline_rule_pool",
                   "step3b_is_diagnostics", "step3c_is_validation", "step3d_is_robustness"):
        paths.extend(f for f in (ROOT / "reports" / folder).rglob("*") if f.is_file())
    hashes = {f.relative_to(ROOT).as_posix(): sha256(f.read_bytes()).hexdigest() for f in paths}
    require(len(hashes) == 74 and p.digest(hashes) == STEP3_SHA, "Changed Step 3 archive")


def signed(pool, name):
    return checked_json(ROOT / f"reports/step3a_is_baseline_{pool}/{name}.json", SIGNED[pool][name])


def inputs(pool, market):
    report, lock = signed(pool, "report"), signed(pool, "is_lock")
    seal = lock.pop("seal")
    require(seal == p.digest(lock) and lock == p.lock_payload(
        report["settings"], p.input_identity(market.manifest), SIGNED[pool]["report"]),
        "Step 3A input or code mismatch")
    require(report["snapshot_id"] == SNAPSHOT_ID and report["settings"]["universe"] == pool
            and report["sessions"] == 1703 and report["mode"] == "is-only", "Wrong baseline")
    ref = signed(pool, "benchmark_and_breadth")
    require([x["session"] for x in ref] == [d.isoformat() for d in market.sessions], "Benchmark dates")
    rows = signed(pool, "track_c2_signals")
    events = [EventSignal(x["code"], x["event_id"], date.fromisoformat(x["fiscal_period"]),
                          x["reaction"], x["entry"], x["evidence"], x["evidence_source"]) for x in rows]
    require(p.json_bytes(signal_audit(events, market.sessions)) == p.json_bytes(rows), "C2 clock mismatch")
    return report, np.array([x["return"] for x in ref]), events


def load_is():
    require(SNAPSHOT.resolve() == SNAPSHOT and (SNAPSHOT / MANIFEST_NAME).resolve() == SNAPSHOT / MANIFEST_NAME,
            "Redirected IS path")
    require(json.loads((SNAPSHOT / MANIFEST_NAME).read_bytes())["snapshot_id"] == SNAPSHOT_ID, "IS manifest")
    market = read_market(SNAPSHOT, through=p.IS_END, universe="rule_pool", include_events=False)
    require(market.manifest["snapshot_id"] == SNAPSHOT_ID and len(market.sessions) == 1703
            and p.full_is_coverage(market.sessions, market.calendar)
            and (market.sessions[0], market.sessions[-1]) == (date(2016, 1, 4), date(2022, 12, 30)), "IS scope")
    # Keep only same-session observations. No carry, forward join or backfill.
    config = {"autoinstall_known_extensions": False, "autoload_known_extensions": False,
              "threads": 2, "memory_limit": "1GB"}
    with duckdb.connect(":memory:", config=config) as db:
        _, manifest = open_snapshot_views(SNAPSHOT, db, through=p.IS_END)
        require(manifest == market.manifest, "PE snapshot mismatch")
        pe = db.sql("""
            SELECT trade_date, ts_code, pe_ttm FROM daily_basic
            JOIN trading_sessions USING (trade_date) WHERE in_snapshot_window
        """).to_arrow_table().to_pandas(date_as_object=False)
    market.rows["pe_ttm"] = pe.set_index(["trade_date", "ts_code"], verify_integrity=True)["pe_ttm"]
    return market


def earnings_yield(pe):
    ratio = pe.where(np.isfinite(pe))
    return (1 / ratio.where(ratio > 0)).mask(ratio <= 0, 0.0)


def panels(market):
    field = market.panel
    halted = field("is_suspended").eq(True)
    adv = field("amount").mask(halted, 0).rolling(20).mean()
    eligible = (adv.ge(30_000_000) & field("is_st").eq(False)
                & ~halted & field("listed_120").eq(True))
    adj = market.adjusted("close")
    raw_open = field("open")
    return {
        "eligible": eligible,
        "ret_5d": adj.pct_change(5, fill_method=None),
        FACTORS[0]: -adj.rolling(20).corr(field("turnover_rate_f")),
        FACTORS[1]: -adj.pct_change(fill_method=None).rolling(20).std(ddof=0),
        FACTORS[2]: (raw_open / field("pre_close") - field("close") / raw_open).rolling(10).mean(),
        FACTORS[3]: earnings_yield(field("pe_ttm")),
    }


def score(cross):
    """Keep the excluded rows for diagnostics and byte-level prefix checks."""
    cross = cross.sort_index().replace([np.inf, -np.inf], np.nan)
    valid = cross["ret_5d"].dropna().sort_values(ascending=False, kind="stable")
    hot = valid.index[:(len(valid) + 4) // 5]
    cross["hot"] = cross.index.isin(hot)
    cross["screened_in"] = ~cross["hot"] & cross["ret_5d"].notna()
    for name, factors in ((QUANT, FACTORS[:3]), (FUND, FACTORS)):
        complete = cross.loc[cross["screened_in"], list(factors)].dropna()
        cross[name] = complete.apply(_zscore).mean(axis=1) if len(complete) else np.nan
    return cross


def sections(market, pool, features):
    membership = market.pool(pool)
    for i, day in enumerate(market.sessions):
        eligible = features["eligible"].iloc[i].reindex(membership[day]).eq(True)
        codes = eligible.index[eligible.fillna(False)]
        yield score(pd.DataFrame({k: v.iloc[i].reindex(codes) for k, v in features.items() if k != "eligible"}))


def ordered(cross, name):
    return tuple(cross[name].dropna().sort_values(ascending=False, kind="stable").index)

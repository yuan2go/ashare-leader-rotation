"""Offline tests for the final IS protocol. Inputs are entirely synthetic."""

from collections import Counter
from dataclasses import asdict
from datetime import date
from decimal import Decimal as D
import runpy

import numpy as np
import pandas as pd
import pytest

from alpha_lake import step6 as s
from alpha_lake import step6_court as court
from alpha_lake import step6_report as report
from alpha_lake.backtest import protocol as p
from alpha_lake.backtest.engine import Bar
from alpha_lake.backtest.market import Market
from alpha_lake.step6_audit import audit
from test_step4 import CODES, constant, synthetic
from test_step5 import disclosure, finance


def fixture(n):
    sample = synthetic(n)
    base = sample.rows.reset_index()
    # Enough independent names for a live 40-slot test after four exclusions.
    mirror = base.copy()
    mirror["ts_code"] = mirror.ts_code.map(dict(zip(CODES[:70], CODES[70:140], strict=True)))
    members = {day: CODES[:140] for day in sample.sessions}
    market = Market(sample.sessions, pd.concat([base, mirror]), members, members)
    rows = []
    for j, code in enumerate(market.codes):
        rows.extend([disclosure(code, date(2018, 9, 30), date(2018, 10, 30), date(2018, 10, 31), j, j % 7),
                     disclosure(code, date(2019, 9, 30), date(2019, 10, 30), date(2019, 10, 31), -j, j % 13),
                     disclosure(code, date(2019, 9, 30), market.sessions[30], market.sessions[31], j, j % 31, "1")])
        if n > 60:
            rows.extend([disclosure(code, date(2018, 9, 30), market.sessions[59], market.sessions[60],
                                    1e6, j * 1e7, "1"),
                         disclosure(code, date(2019, 12, 31), market.sessions[63], market.sessions[64],
                                    1e6, -j * 1e7)])
    return market, s.prev.disclosures(finance(rows))


def prefix(n):
    market, events = fixture(n)
    features = s.prev.panels(market)
    sections = list(s.sections(market, "index_proxy", features, events))
    result = [(tuple(t.index), tuple(t.columns), t.to_numpy(dtype=np.float64).tobytes()) for t in sections[:60]]
    assert all(t.healthy.any() for t in sections[21:60])
    ranks, data = court.evaluate(market, "index_proxy", features, events)
    assert any(len(r) >= 40 for r in ranks[:60])
    assert len(data["daily"]) == n - 21 and data["daily"][-1]["label_end"] == market.sessions[-1]
    market_close = market.sessions[59]
    primary, tape = s.replay(market, ranks)
    stress, frozen = s.replay(market, ranks, primary_tape=tape)
    assert frozen is tape
    result.append(p.json_bytes([ranks[:60], s.signal_rows(market.sessions, tape)[:60], data["screen"][:60]]))
    for account in (primary, stress):
        assert audit(account, tape)["sessions"] == n
        assert p.reconcile(account)["verified_sessions"] == n
        fills = [asdict(f) for f in account.fills if f.session <= market_close]
        assert len(fills) >= 40
        result.append(p.json_bytes([fills, account.ledger[:60]]))
    return result


def test_binary_prefix_includes_financial_revisions_splits_spike_screens_scores_and_trades():
    assert prefix(60) == prefix(80)


def test_parallel_four_tails_ceil_ties_nonfinite_pe_and_factor_specific_zscore():
    # Six positive PEs, including the hottest and most volatile name. The tie at
    # the second PE boundary resolves to b, even though a fails two other filters.
    frame = pd.DataFrame({"ret_5d": [9, 2, 1, 0, 0, 1, 8, 7, 5, 4, np.nan],
                          "ivol_20d": [9, 2, 1, 0, 0, 1, 5, 8, 7, np.inf, 4],
                          "pe_ttm": [100, 90, 90, 3, 5, 1, 0, -1, np.nan, np.inf, -np.inf],
                          s.PV: np.arange(11.), s.DELTA: np.arange(11.) ** 2}, index=list("abcdefghijk"))
    frame.loc["d", s.PV] = np.nan
    t = s.score(frame.iloc[::-1])
    assert list(t.index[t.hot]) == list("agk")
    assert list(t.index[t.volatile]) == list("ahj")
    assert list(t.index[t.bad_pe]) == list("ghijk")
    assert list(t.index[t.expensive]) == list("ab")
    assert list(t.index[t.healthy]) == list("cdef")
    c = court.counts(t)
    assert c["positive_pe"] == 6 and c["hot&volatile&expensive"] == c["only_hot&volatile&expensive"] == 1
    assert c["bad_pe&expensive"] == 0 and sum(c["only_" + k] for _, k in court.SUBSETS) == c["excluded"]
    assert t.loc["d", "z_" + s.DELTA] == pytest.approx(s._zscore(frame.loc[list("cdef"), s.DELTA])["d"])
    assert np.isnan(t.loc["d", s.CORE])
    z = s._zscore(frame.loc[list("cef"), s.PV]) + s._zscore(frame.loc[list("cdef"), s.DELTA])
    pd.testing.assert_series_equal(t.loc[list("cef"), s.CORE], z.dropna() / 2, check_names=False)


def test_guard_at_39_leaves_holdings_untouched_and_40_resumes():
    market = constant(23)
    ranks = [CODES[:40]] * 20 + [CODES[60:99], CODES[60:100], ()]
    account, tape = s.replay(market, ranks)
    assert [r.cohort for r in tape[:20]] == list(range(20))
    assert len(account.ledger[20]["positions"]) == 40
    assert tape[20].targets == () and account.ledger[20]["positions"] == account.ledger[21]["positions"]
    assert tape[21].targets == CODES[60:62]
    assert account.cash.keys() == {"portfolio"} and not account.cash_transfers
    assert [o["slot_budget"] for o in account.orders[:2]] == [D(11250)] * 2
    assert audit(account, tape)["max_weight_at_buy"] <= D(".1")
    for row in account.ledger:
        held = row["positions"]
        assert len({x["code"] for x in held}) == len(held) <= 40
        assert max(Counter(x["cohort"] for x in held).values(), default=0) <= 2
    account.ledger[-1]["positions"][0]["cohort"] = 99
    with pytest.raises(ValueError, match="Ledger mismatch"):
        audit(account, tape)


def test_exit_retry_delist_and_no_slot_replacement_or_cross_group_duplicates():
    market = constant(26)
    market.delist_dates = {CODES[2]: market.sessions[22]}

    def bar(day, code):
        if day == market.sessions[21] and code == CODES[0]:
            return Bar(9, 9, 1, False, "bounded", 11, 9)
        return Bar(10, 10, 1, limit_status="unbounded")

    market.get_bar = bar
    ranks = [CODES] * 20 + [CODES[60:] + CODES[:60]] * 6
    engine, tape = s.replay(market, ranks)
    stress, frozen = s.replay(market, ranks, primary_tape=tape)
    assert frozen is tape and stress.fills[0].session == market.sessions[2]
    held = {x["code"]: x for x in engine.ledger[21]["positions"]}
    assert held[CODES[0]]["exit_pending"] and held[CODES[0]]["cohort"] == 0
    assert held[CODES[60]]["cohort"] == 0 and CODES[61] not in held and CODES[1] not in held
    assert tape[21].targets == CODES[61:63]
    assert set(CODES[:3]).isdisjoint(x["code"] for x in engine.ledger[22]["positions"])
    assert engine.delist_settlements[0]["code"] == CODES[2]
    assert p.reconcile(engine)["next_session_retries"] == 1
    for e in (engine, stress):
        assert audit(e, tape)["sessions"] == 26


def test_retention_pending_and_lot_limits():
    market = constant(2)
    engine = s.Engine(market.sessions, market.get_bar)
    engine.start(0)
    for c in CODES[50:52]:
        engine.buy(s.ACCOUNT, c, engine.equity() / 40)
    owners = dict.fromkeys(CODES[50:52], 0)
    assert s.rotation(engine, owners, CODES).targets == (CODES[50], CODES[0])
    engine.exit(s.ACCOUNT, CODES[50], "pending")
    assert s.rotation(engine, owners, CODES).targets == CODES[:2]
    market.get_bar = lambda *_: Bar(120, 120, 1, limit_status="unbounded")
    small, tape = s.replay(market, [CODES] * 2)
    big, large = s.replay(market, [CODES] * 2, capital=2_000_000)
    assert audit(small, tape)["lot_above_slot"] == 2 and len(small.orders) == 2
    assert audit(big, large)["lot_above_slot"] == 0 and len(big.fills) == 2
    assert big.orders[0]["slot_budget"] == 50000


def test_twenty_day_hac_gaps_and_quintile_annualization():
    x = np.cos(np.arange(47) / 3) + .05
    x[5] = np.nan
    q = np.arange(-2, 3) / 100
    rows = [{"session": day, "scores": {"f": {"rank_ic": v, "quintile_excess": q}}}
            for day, v in zip(constant(47).sessions, x)]
    result = court.summarize(rows, "f")
    z = np.nan_to_num(x - np.nanmean(x))
    kernel = np.maximum(1 - np.abs(np.subtract.outer(np.arange(47), np.arange(47))) / 20, 0)
    assert result["hac_t"] == pytest.approx(np.nansum(x) / np.sqrt(z @ kernel @ z))
    assert result["annualized_quintile_excess"] == pytest.approx(q * 242 / 20)
    assert result["monotonicity"]["strict"]


def test_protocol_evidence_frozen_cli_and_tamper(tmp_path):
    assert p.research_identity() == "2e08f0b5fb963e6deb9df3a1cc978901f2d8752796084fd580f9053fda758083"
    s.verify_protocol()
    altered = tmp_path / "altered.md"
    altered.write_bytes((s.ROOT / "docs/step6_preregistration.md").read_bytes() + b" ")
    with pytest.raises(ValueError, match="preregistration"):
        s.verify_protocol(altered)
    main = runpy.run_path(str(s.ROOT / "scripts/run_step6.py"))["main"]
    for args in (["--mode", "full"], ["--slots", "20"], ["--snapshot-dir", "other"]):
        with pytest.raises(SystemExit) as error:
            main(args)
        assert error.value.code == 2


def test_only_two_primary_tests_holm_and_strict_joint_gates():
    def years(net):
        return [{"year": y, "return": net} for y in range(2016, 2023)]

    pools = {k: {"benchmark": {"annual": years(0)}, "main": {"primary": {"annual": years(.01), "cagr": .01},
             "stress": {"cagr": .001}, "raw_p": .001, "mean_active": .001, "without_top3": {"excess_cagr": .01}}}
             for k in s.POOLS}
    assert report.adjudicate(pools)
    a, b = [d["main"] for d in pools.values()]
    assert a["holm_p"] == b["holm_p"] == .002
    a["raw_p"] = .05
    b["stress"]["cagr"] = b["without_top3"]["excess_cagr"] = 0
    assert not report.adjudicate(pools)
    assert a["failed"] == ["primary_test"] and b["failed"] == ["stress_positive", "top3_robust"]

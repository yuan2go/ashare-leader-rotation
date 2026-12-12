"""Offline contract and causality tests. All bars and events here are synthetic."""

from dataclasses import asdict
from datetime import date, timedelta
from decimal import Decimal as D
import runpy
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from alpha_lake import step4 as s
from alpha_lake import step4_blend as blend
from alpha_lake import step4_court as court
from alpha_lake import step4_report as report
from alpha_lake.backtest import protocol as p
from alpha_lake.backtest.engine import Bar, Engine
from alpha_lake.backtest.market import Market
from alpha_lake.step4_audit import audit

CODES = tuple(f"{i:06d}.SZ" for i in range(1, 252))


def synthetic(n):
    days = tuple(pd.bdate_range("2020-01-02", periods=n).date)
    members = {day: CODES[:70] for day in days}
    rows = []
    for i, day in enumerate(days):
        for j, code in enumerate(members[day]):
            factor = (2 if i >= 34 and j % 2 else 1) * (10 if i >= 60 else 1)
            base = 10 + j / 15 + np.sin(i / 5 + j) + .005 * i
            op = (base if i < 60 else base * (i - 58) ** 3) / factor
            close = op * (1 + .01 * np.sin(i + j * 5))
            rows.append(dict(trade_date=day, ts_code=code, open=op, close=close, pre_close=op * .99,
                             adj_factor=factor, amount=33e6, is_st=False, is_suspended=False, listed_120=True,
                             turnover_rate_f=1.1 + np.cos(i * .2 + j), limit_status="unbounded",
                             up_limit=None, down_limit=None, pe_ttm=(j - 3 if i < 60 else 1000 - j)))
    return Market(days, pd.DataFrame(rows), members, members)


def prefix(market):
    tables = list(s.sections(market, "index_proxy", s.panels(market)))
    # Binary IEEE-754 bytes for every factor and both scores, including NaN bits.
    snapshots = [(tuple(t.index), t.to_numpy(dtype=np.float64).tobytes()) for t in tables[:60]]
    for name in (s.QUANT, s.FUND):
        ranks = [s.ordered(t, name) for t in tables]
        engine, tape = blend.replay(market, ranks)
        assert engine.fills and len(ranks[20]) > 20
        assert audit(engine)["sessions"] == len(tables)
        snapshots.append(p.json_bytes([ranks[:60], [asdict(r) for r in tape[:60]],
                                       [asdict(f) for f in engine.fills if f.session <= market.sessions[59]],
                                       engine.ledger[:60]]))
    return snapshots


def test_prefix_bytes_include_pe_split_screen_scores_fills_and_nav():
    assert prefix(synthetic(60)) == prefix(synthetic(80))


def test_ep_and_cross_section_do_not_impute_or_buy_reversal():
    pe = pd.Series([2., 5., 10., 20., -1., 0., np.nan, np.inf, -np.inf])
    ep = s.earnings_yield(pe)
    assert ep[:6].tolist() == [.5, .2, .1, .05, 0, 0] and ep[6:].isna().all()
    known = ep.dropna()
    assert (known - known.median()).abs().median() > 0
    assert s._zscore(known).std(ddof=0) == pytest.approx(1)
    table = pd.DataFrame(1., index=list("gfedcba"), columns=list(s.FACTORS))
    table["ret_5d"] = [np.nan, .05, .05, -.2, .02, 0., .05]
    table.loc["c", "EP_TTM"] = np.nan
    cross = s.score(table)
    assert list(cross.index[cross.hot]) == ["a", "e"]
    assert s.ordered(cross, s.QUANT) == ("b", "c", "d", "f")
    assert s.ordered(cross, s.FUND) == ("b", "d", "f")


def constant(n, bar=None):
    days = tuple(date(2021, 1, 1) + timedelta(days=i) for i in range(n))
    return SimpleNamespace(sessions=days, delist_dates={},
                           get_bar=bar or (lambda *_: Bar(10, 10, 1, limit_status="unbounded")))


def test_rotation_buffer_pending_dedup_and_delayed_replay():
    def bar(day, code):
        if day.day == 12 and code == CODES[0]:
            return Bar(9, 9, 1, False, "bounded", 11, 9)
        return Bar(10, 10, 1, limit_status="unbounded")

    market = constant(25, bar)
    ranks = [CODES if i < 10 else CODES[60:] + CODES[:60] for i in range(25)]
    engine, tape = blend.replay(market, ranks)
    stress, again = blend.replay(market, ranks, primary_tape=tape)
    assert again is tape and stress.fills[0].session == market.sessions[2]
    assert [t.sleeve for t in tape] == list(blend.COHORTS) * 2 + list(blend.COHORTS[:5])
    assert [blend.buffer_rank(n) for n in (0, 200, 201, 251)] == [40, 40, 41, 51]
    assert engine.ledger[11]["positions"][0]["exit_pending"]
    assert p.reconcile(engine)["next_session_retries"] == 1
    for account in (engine, stress):
        assert audit(account)["max_weight_at_buy"] <= D(".10")
        for row in account.ledger:
            assert len({x["code"] for x in row["positions"]}) == len(row["positions"]) <= 20
        for f in account.fills:
            if f.side == "buy":
                j = market.sessions.index(f.session) - 1 - account.cost.delay
                assert f.code in tape[j].targets
    held = Engine(market.sessions, market.get_bar, sleeves=blend.COHORTS)
    held.start(0)
    for code in CODES[50:52]:
        held.buy("Cohort 0", code, 22000)
    assert blend.rotation(held, CODES).targets == (CODES[50], CODES[0])
    assert held.exit("Cohort 0", CODES[50]) == "t_plus_one"
    assert blend.rotation(held, CODES).targets == CODES[:2]


def test_event_budget_slots_expiry_hard_caps_and_independent_reconstruction():
    market = constant(38)
    events = [s.EventSignal(code, code, market.sessions[0], 0, 1, 1.) for code in CODES[:5]]
    engine, tape = blend.replay(market, [CODES] * 38, events=events)
    check = audit(engine)
    assert D(".27") < check["max_event_weight_at_event_buy"] <= D(".30")
    assert check["max_weight_at_buy"] <= D(".10")
    buys = [f for f in engine.fills if f.sleeve == "Events" and f.side == "buy"]
    assert len(buys) == 3 and all(f.gross >= 20000 for f in buys)
    assert all(f.session == market.sessions[16] for f in engine.fills if f.sleeve == "Events" and f.side == "sell")
    assert any(t["source"] == "Events" and t["destination"] == "Cohort 5" for t in engine.cash_transfers)
    for row in engine.ledger:
        assert row["cash"] + sum(x["value"] for x in row["positions"]) == row["equity"]
        assert len({x["code"] for x in row["positions"]}) == len(row["positions"])
    assert p.reconcile(engine)["verified_sessions"] == 38
    engine.ledger[-1]["cash"] += D(".01")
    with pytest.raises(ValueError, match="mismatch"):
        audit(engine)


def test_event_funding_reduces_only_the_due_tail_and_never_rebuys():
    market = constant(18)
    event = s.EventSignal("999999.SZ", "test", market.sessions[0], 10, 11, 1.)
    engine, tape = blend.replay(market, [CODES] * 18, events=[event])
    trims = [f for f in engine.fills if f.signal_id.startswith("BC:fund:")]
    assert trims and trims[0].code == tape[10].targets[-1]
    assert all(f.sleeve == "Cohort 0" and f.session == market.sessions[11] for f in trims)
    assert not any(x["sleeve"] == "Cohort 0" for x in engine.ledger[11]["positions"])
    assert audit(engine)["max_weight_at_buy"] <= D(".1")


def test_court_clocks_hac_and_cost_bridge(tmp_path):
    market = synthetic(60)
    ranks, result = court.evaluate(market, "rule_pool", s.panels(market))
    assert result["hac_lags"] == 9 and len(result["daily"]) == 49
    row = result["daily"][20]
    assert row["label_start"] == market.sessions[21] and row["label_end"] == market.sessions[31]
    for name in court.NAMES:
        assert result["summary"][name]["ic_sessions"] > 0
        assert len(result["summary"][name]["annualized_quintile_excess"]) == 5
    p.json_bytes(result)
    run = report.experiment(market, ranks[s.FUND], None, np.zeros(60), tmp_path / "fund")
    for case in (*s.CASES, "without_top3"):
        r = run[case]
        assert sum(r["cost"]["cagr_drag"].values()) == pytest.approx(r["gross_cagr"] - r["cagr"])


def test_identity_tamper_and_cli_fail_closed(tmp_path):
    assert p.research_identity() == "2e08f0b5fb963e6deb9df3a1cc978901f2d8752796084fd580f9053fda758083"
    s.verify_protocol()
    altered = tmp_path / "changed.md"
    altered.write_bytes((s.ROOT / "docs/step4_preregistration.md").read_bytes() + b" ")
    with pytest.raises(ValueError, match="Preregistration"):
        s.verify_protocol(altered)
    main = runpy.run_path(str(s.ROOT / "scripts/run_step4.py"))["main"]
    for args in (["--mode", "oos"], ["--snapshot-dir", "other"], ["--slots", "4"]):
        with pytest.raises(SystemExit) as exc:
            main(args)
        assert exc.value.code == 2


def test_six_holm_joint_gates_and_no_capacity_promotion():
    def annual(rate):
        return [{"year": y, "return": rate} for y in range(2016, 2023)]

    results = {pool: {"benchmark": {"annual": annual(0)}, "variants": {
        name: {"primary": {"annual": annual(.02), "cagr": .02, "excess_cagr": .02},
               "stress": {"cagr": .01}, "mean_active": .001, "raw_p": .001,
               "without_top3": {"excess_cagr": .01}} for name in s.VARIANTS}} for pool in s.POOLS}
    assert report.adjudicate(results) == list(s.VARIANTS)
    rows = results["rule_pool"]["variants"]
    assert rows[s.QUANT]["holm_p"] == .006
    rows[s.QUANT]["stress"]["cagr"] = 0
    rows[s.FUND]["without_top3"]["excess_cagr"] = 0
    rows[s.BLEND]["primary"]["annual"] = annual(0)
    assert report.adjudicate(results) == []
    assert report.capacity_names(results, []) == [s.QUANT]


# Load this module as a pytest plugin (-p test_step4 with tests on PYTHONPATH)
# for a full run under the Step 4 no-network/no-.env constraint. Only the
# temporary placeholder gets a different basename. dotenv still parses its
# contents and the original probe assertions run unmodified.
class OfflineTempPath(type(s.ROOT)):
    def __truediv__(self, child):
        return super().__truediv__("synthetic-placeholder.txt" if child == ".env" else child)


@pytest.fixture
def tmp_path(tmp_path):
    return OfflineTempPath(tmp_path)


def pytest_sessionstart(session):
    import os
    import sys

    def guard(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            raise PermissionError("Network disabled during offline tests")
        if event == "open" and isinstance(args[0], (str, bytes)):
            if os.path.basename(os.fsdecode(args[0])).casefold() == ".env":
                raise PermissionError("Environment file access disabled during offline tests")
    sys.addaudithook(guard)


def test_offline_temp_path_alias_survives_resolve(tmp_path):
    assert (tmp_path / ".env").name == "synthetic-placeholder.txt"
    assert (tmp_path.resolve() / ".env").name == "synthetic-placeholder.txt"
    assert (tmp_path / "test.parquet").name == "test.parquet"


def test_independent_factor_signs_adjustment_liquidity_and_ten_day_labels():
    market = synthetic(48)
    # The 20-session window contains the split. One suspended observation
    # at a nominal 31m makes the true ADV only 29.45m.
    key = CODES[1]
    market.rows.loc[(slice(None), CODES[0]), "amount"] = 31e6
    market.rows.loc[(market.index[31], CODES[0]), "is_suspended"] = True
    features = s.panels(market)
    stamp = market.index[35]
    assert not features["eligible"].loc[stamp, CODES[0]]
    history = market.rows.xs(key, level="ts_code").loc[:stamp]
    adj = history.close * history.adj_factor / history.adj_factor.iloc[-1]
    expected = (-(np.corrcoef(adj.iloc[-20:], history.turnover_rate_f.iloc[-20:])[0, 1]),
                -np.std(np.diff(adj.iloc[-21:]) / adj.iloc[-21:-1]),
                np.mean((history.open / history.pre_close - history.close / history.open).iloc[-10:]))
    for name, target in zip(s.FACTORS[:3], expected, strict=True):
        assert features[name].loc[stamp, key] == pytest.approx(target, abs=1e-10)
    assert features["ret_5d"].loc[stamp, key] == pytest.approx(adj.iloc[-1] / adj.iloc[-6] - 1)
    ranked, result = court.evaluate(market, "index_proxy", features)
    by_code = sorted(ranked[s.QUANT][35])
    opens = market.panel("open") * market.panel("adj_factor")
    gain = opens.loc[market.index[46], by_code] / opens.loc[market.index[36], by_code] - 1
    expected_ic = np.corrcoef(pd.Series(range(len(by_code))), gain.loc[list(ranked[s.QUANT][35])].rank())[0, 1]
    assert result["daily"][35]["scores"][s.QUANT]["rank_ic"] == pytest.approx(-expected_ic)


def test_hac_preserves_missing_dates_and_uses_nine_lags():
    sequence = np.sin(np.arange(25) * .6) + .06
    sequence[3] = np.nan
    rows = [{"session": d, "scores": {"test": {"rank_ic": value, "quintile_excess": None}}}
            for d, value in zip(constant(25).sessions, sequence)]
    r = court.summarize(rows, "test")
    z = np.nan_to_num(sequence - np.nanmean(sequence))
    kernel = np.maximum(1 - np.abs(np.subtract.outer(np.arange(25), np.arange(25))) / 10, 0)
    assert r["hac_t"] == pytest.approx(np.nansum(sequence) / np.sqrt(z @ kernel @ z))
    assert r["icir"] == pytest.approx(np.nanmean(sequence) / np.nanstd(sequence, ddof=1))


def test_reproduction_preserves_evidence(tmp_path):
    path = tmp_path / "report.json"
    raw = {"status": "sealed"}
    original = report.write_json(path, raw)
    assert report.write_json(path, raw) == original == p.digest(raw)
    with pytest.raises(ValueError, match="Reproduction differs"):
        report.write_json(path, {"status": "different"})
    assert path.read_bytes() == p.json_bytes(raw)

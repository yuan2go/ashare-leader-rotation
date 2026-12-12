"""Offline execution arithmetic, clocks, invariance and research protocol tests."""

from dataclasses import asdict
from datetime import date
import hashlib
import json
from pathlib import Path
import runpy

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pyarrow as pa
import pytest

from alpha_lake.backtest import protocol
from alpha_lake.backtest.engine import Bar, D, Engine, buy_lot, fees
from alpha_lake.backtest.market import Market, benchmark
from alpha_lake.catalog import (
    SnapshotError, combine_snapshots, create_snapshot_manifest, open_snapshot_views,
    register_parquet_views, verify_snapshot_manifest, write_partition,
)
from alpha_lake.schemas import EXPRESS_SCHEMA_V1, SCHEMAS
from alpha_lake.step1b_events import EventWindow, build_event_rows
from alpha_lake.step1b_source import Archive, digest
from alpha_lake.strategies import regime_breadth as regime
from alpha_lake.strategies import track_b_staggered as track_b
from alpha_lake.strategies import track_bc_blend as track_bc
from alpha_lake.strategies import track_c_pead_orj as track_c


def test_gold_market_fees_t1_and_locked_tail():
    days = tuple(date(2023, 8, n) for n in (24, 25, 28, 29))
    code = "000001.SZ"
    bars = {
        (days[0], code): Bar(10, 10, 1, False, "bounded", 11, 9),
        (days[1], code): Bar(9, 9, 1, False, "bounded", 11, 9),
        (days[2], code): Bar(8.1, 8.1, 1, False, "bounded", 9.9, 8.1),
        (days[3], code): Bar(8.5, 8.7, 1, False, "bounded", 8.91, 7.29),
        (days[0], "up"): Bar(10, 10, 1, False, "bounded", 10, 8),
        (days[0], "missing"): Bar(10, 10, 1, False, "missing"),
        (days[0], "suspended"): Bar(10, 10, 1, True, "bounded", 11, 9),
        (days[0], "halted_open"): Bar(10, 10, 1, limit_status="unbounded", suspended_at_open=True),
    }
    engine = Engine(days, lambda day, code: bars.get((day, code)), capital=12_000, weight_cap=1)
    engine.start(0)
    assert engine.buy("portfolio", "up", 1006) == "limit_up"
    assert engine.buy("portfolio", "missing", 1006) == "missing_limit"
    assert engine.buy("portfolio", "suspended", 1006) == "suspended"
    assert engine.buy("portfolio", "halted_open", 1006) == "suspended"
    assert engine.buy("portfolio", code, 1006) == "filled"
    assert engine.exit("portfolio", code, "sell-original") == "t_plus_one"
    engine.close()
    for i in (1, 2, 3):
        engine.start(i)
        engine.close()
    buy, sell = engine.fills
    assert (buy.shares, buy.gross, buy.commission, buy.transfer_fee, buy.stamp_tax) == (
        100, D("1000.70"), D("5.00"), D(".01"), D(0),
    )
    assert sell.session == days[3] and sell.signal_id == "sell-original"
    assert (sell.shares, sell.gross, sell.commission, sell.transfer_fee, sell.stamp_tax) == (
        100, D("849.41"), D("5.00"), D(".01"), D(".42"),
    )
    assert [order["status"] for order in engine.orders if order["side"] == "sell"] == [
        "t_plus_one", "limit_down", "limit_down", "filled",
    ]
    assert [day["equity"] for day in engine.ledger] == list(map(D, ("11994.29", "11894.29", "11804.29", "11838.27")))
    assert engine.ledger[2]["positions"][0]["exit_pending"]
    assert engine.ledger[2]["drawdown"] == D("11804.29") / D(12_000) - 1
    assert fees(days[1], D(100_000), True) == (D(25), D(1), D(100))
    assert fees(days[2], D(100_000), True) == (D(25), D(1), D(50))
    assert sum(engine.contribution.values()) == engine.ledger[-1]["equity"] - engine.capital
    audit = protocol.reconcile(engine)
    assert audit["restricted_sells"] == {"t_plus_one": 1, "limit_down": 2}
    assert audit["next_session_retries"] == 3 and audit["pending_at_end"] == 0
    del engine.orders[-2]
    with pytest.raises(ValueError, match="next-session retry"):
        protocol.reconcile(engine)


def test_cost_attribution_reconciles_flat_price_and_identifies_cash_break():
    days = (date(2021, 1, 4), date(2022, 1, 4))
    engine = Engine(days, lambda *_: Bar(10, 10, 1, limit_status="unbounded"), capital=20_000)
    engine.start(0)
    assert engine.buy("portfolio", "000001.SZ", 1_500) == "filled"
    engine.close()
    engine.start(1)
    assert engine.exit("portfolio", "000001.SZ") == "filled"
    engine.close()
    metrics, _ = protocol.performance(engine, [0.0, 0.0])
    assert metrics["gross_cagr"] == pytest.approx(0)
    assert metrics["cagr"] < 0 and metrics["slippage_yuan"] == 1.4
    assert metrics["fees_by_type_yuan"] == {"commission": 10, "transfer_fee": .02, "stamp_tax": 1}
    engine.ledger[0]["cash"] += D(".01")
    with pytest.raises(ValueError, match="mismatch"):
        protocol.reconcile(engine)


def test_gold_lots_proxy_settlement_and_physical_sell():
    assert [buy_lot("000001.SZ", n) for n in (99, 100, 199, 299)] == [0, 100, 100, 200]
    assert [buy_lot("688001.SH", n) for n in (100, 199, 200, 201)] == [0, 0, 200, 201]
    days = tuple(date(2023, 8, n) for n in (23, 24, 25, 28))
    bars = (Bar(10, 10, 1, limit_status="unbounded"),
            Bar(None, None, None, True, "missing"),
            Bar(5, 5.5, 2, limit_status="unbounded"),
            Bar(5.5, 6, 2, limit_status="unbounded"))
    board = "688001.SH"
    engine = Engine(days, lambda day, _: bars[days.index(day)], capital=100_000, weight_cap=1)
    engine.start(0)
    assert engine.buy("portfolio", board, 2006) == "cash_or_lot"
    assert engine.buy("portfolio", board, 2017) == "filled"
    engine.close()
    for i in (1, 2):
        engine.start(i)
        engine.close()
    assert [row["positions"][0]["value"] for row in engine.ledger] == [D(2010), D(2010), D(2211)]
    engine.start(3)
    assert engine.exit("portfolio", board) == "filled"
    engine.close()
    buy, sell = engine.fills
    assert buy.shares == sell.shares == 201
    assert sell.proxy_settlement == D("1105.50")
    assert sell.gross == D("1104.73")
    assert sell.stamp_tax == D(".55")
    assert sum(engine.contribution.values()) == engine.ledger[-1]["equity"] - engine.capital
    assert engine.audit()["corporate_action_accounting"] == "adj_factor_total_return_proxy"


def test_delisting_settlement_uses_last_valid_close_and_clears_pending_exit():
    days = tuple(date(2017, 1, day) for day in (16, 17, 18, 19))
    code = "000748.SZ"
    bars = (Bar(10, 11, 1, limit_status="unbounded"), Bar(14, None, 2, limit_status="bounded", up_limit=16, down_limit=14),
            Bar(999, 999, 2, limit_status="unbounded"), None)
    engine = Engine(days, lambda day, _: bars[days.index(day)], capital=20_000, weight_cap=1,
                    delist_dates={code: days[2]})
    engine.start(0)
    assert engine.buy("portfolio", code, 2_000) == "filled"
    engine.close()
    engine.start(1)
    assert engine.exit("portfolio", code, "pending-at-delist") == "limit_down"
    engine.close()
    engine.start(2)
    assert not engine.pending_exits and not engine.positions["portfolio"]
    assert engine.buy("portfolio", code, 2_000) == "delisted"
    engine.close()
    engine.start(3)
    engine.close()
    buy, = engine.fills
    settle, = engine.audit()["delist_settlements"]
    assert settle == {"session": days[2], "sleeve": "portfolio", "code": code, "delist_date": days[2],
                      "shares": buy.shares, "reference_session": days[0], "reference_close": D(11),
                      "reference_adj_factor": D(1), "basis": "last_valid_close", "cash_credit": buy.shares * D(11)}
    expected = engine.capital - buy.gross - buy.commission - buy.transfer_fee + settle["cash_credit"]
    assert engine.ledger[-1]["cash"] == engine.ledger[-1]["equity"] == expected
    assert engine.contribution[code] == expected - engine.capital
    assert [order["status"] for order in engine.orders] == ["filled", "limit_down", "delist_settlement", "delisted"]
    assert protocol.reconcile(engine)["delist_settlements"] == 1


def test_hard_entry_cap_includes_all_cohorts_and_fees():
    days = [date(2022, 1, 3)]
    engine = Engine(days, lambda *_: Bar(10, 10, 1, limit_status="unbounded"),
                    capital=20_001, weight_cap=.10, sleeves=("a", "b"))
    engine.start(0)
    assert engine.buy("a", "000001.SZ", 1006) == "filled"
    assert engine.buy("b", "000001.SZ", 1006) != "filled"
    assert engine.positions["a"]["000001.SZ"].value / engine.equity() <= D(".10")
    engine.close()


def trading_days(n):
    return tuple(pd.bdate_range("2022-01-03", periods=n).date)


def make_event(sessions, j, code, *, stage="forecast", period=date(2021, 12, 31), rev=1, **fields):
    return {
        "stage": stage, "ann_date": sessions[j - 1], "first_tradable_session": sessions[j],
        "first_tradable_window": "09:30", "ts_precision": "date_only_conservative",
        "fiscal_period": period, "ts_code": code, "event_id": f"{stage}:{code}:{period}", "revision_seq": rev,
        "p_change_min": 60, "p_change_max": 80, "forecast_type": "预增", **fields,
    }


def make_market(n, overrides=None, extra_events=()):
    sessions = trading_days(n)
    codes = [f"{i:06d}.SZ" for i in range(1, 29)]
    rows = []
    for k, code in enumerate(codes):
        previous = 10 + k / 20
        for i, day in enumerate(sessions):
            opened = previous * (1 + .003 * np.sin(i + k))
            closed = opened * (1 + .008 * np.cos(i * .7 + k * .4))
            amount = 50_000_000 + i * 37_000
            if k == 0 and i in (25, 59, 67):
                opened, closed = previous * 1.045, previous * 1.05
                amount *= 2.5
            upper, lower = previous * 1.1, previous * .9
            factor = 1.0
            if i >= 60 and k % 3 == 0:
                factor = 2.0
            if i >= 60 and k % 3 == 1:
                factor = .75
                if i == 60:
                    opened *= 5
                    closed *= 5
                    upper *= 6
            rows.append({
                "trade_date": day, "ts_code": code, "open": opened / factor, "close": closed / factor,
                "high": max(opened, closed) * 1.001 / factor, "low": min(opened, closed) * .999 / factor,
                "pre_close": previous / factor, "adj_factor": factor, "amount": amount,
                "is_suspended": False, "limit_status": "bounded", "turnover_rate_f": 3.0 + np.sin(i * .3 + k),
                "up_limit": upper / factor, "down_limit": lower / factor, "is_st": False, "listed_120": True,
                **(overrides or {}).get((i, code), {}),
            })
            previous = closed
    events = [make_event(sessions, 25, codes[0]), make_event(sessions, 36, codes[0], stage="express",
                                                          net_profit_yoy_pct=100)]
    if n >= 60:
        events.append(make_event(sessions, 59, codes[0], period=date(2022, 3, 31)))
    if n > 67:
        events.append(make_event(sessions, 67, codes[1], period=date(2022, 6, 30)))
        # The extended frame also introduces a new code and changes wide-frame shape.
        new_rows = [{**row, "ts_code": "000029.SZ"} for row in rows if row["ts_code"] == codes[-1]
                    and row["trade_date"] >= sessions[60]]
        rows.extend(new_rows)
    events.extend(extra_events)
    pool = {day: tuple(codes + (["000029.SZ"] if n > 67 and i >= 60 else [])) for i, day in enumerate(sessions)}
    return Market(sessions, pd.DataFrame(rows), pool, events=events)


def _execution_prefix(engine, through):
    return protocol.json_bytes({
        "daily": [row for row in engine.ledger if row["session"] <= through],
        "orders": [row for row in engine.orders if row["session"] <= through],
        "fills": [asdict(row) for row in engine.fills if row.session <= through],
    })


def test_factor_signal_fill_and_nav_prefix_is_byte_identical_after_split_and_price_spike():
    short, extended = make_market(60), make_market(80)
    through = short.sessions[-1]
    b_results, c_results = [], []
    for market in (short, extended):
        ranks = list(track_b.rankings(market, "index_proxy"))
        book, tape = track_b.run(market, ranks)
        stress, _ = track_b.run(market, ranks, scenario="stress", rotations=tape)
        b_results.append((ranks, book, tape, stress))
        c_tapes, _ = track_c.signals(market, "index_proxy")
        c_results.append((c_tapes, {track: [track_c.run(market, signals, track, scenario=scenario)
                                           for scenario in ("primary", "stress")]
                                    for track, signals in c_tapes.items()}))
    (rank1, b1, tape1, stress1), (rank2, b2, tape2, stress2) = b_results
    assert b1.fills and max(len(row["positions"]) for row in b1.ledger) == 20
    assert all(len({p["code"] for p in row["positions"]}) == len(row["positions"]) for row in b1.ledger)
    assert all(intent.sleeve == track_b.SLEEVES[i % 5] for i, intent in enumerate(tape1))
    assert b1.fills[0].session == short.sessions[21]
    assert stress1.fills[0].session == short.sessions[22]
    assert b1.fills[0].signal_id == stress1.fills[0].signal_id
    capacity, _ = track_b.run(short, rank1, capital=2_000_000)
    assert max(len(row["positions"]) for row in capacity.ledger) == 20
    assert all(row["cash"] >= 0 for row in capacity.ledger)
    assert protocol.json_bytes([asdict(x) for x in tape1]) == protocol.json_bytes([asdict(x) for x in tape2[:60]])
    for lhs, rhs in zip(rank1, rank2):
        assert lhs.index.equals(rhs.index)
        assert lhs.to_numpy(dtype="<f8").tobytes() == rhs.to_numpy(dtype="<f8").tobytes()
    for lhs, rhs in ((b1, b2), (stress1, stress2)):
        assert _execution_prefix(lhs, through) == _execution_prefix(rhs, through)

    (t1, c1), (t2, c2) = c_results
    for track in ("C1", "C2"):
        assert t1[track] and c1[track][0].fills and c1[track][1].fills
        assert protocol.json_bytes(track_c.signal_audit(t1[track], short.sessions)) == protocol.json_bytes(
            track_c.signal_audit([signal for signal in t2[track] if signal.reaction < 60], extended.sessions),
        )
        for lhs, rhs in zip(c1[track], c2[track]):
            assert _execution_prefix(lhs, through) == _execution_prefix(rhs, through)


def test_c_orj_observed_at_close_and_no_second_disclosure_reentry():
    market = make_market(55)
    tapes, diagnostics = track_c.signals(market, "index_proxy")
    assert diagnostics["later_disclosure_rows"] == 1
    assert len(tapes["C1"]) == len(tapes["C2"]) == 1
    preopen, confirmed = [track_c.run(market, tapes[track], track) for track in ("C1", "C2")]
    assert [f.session for f in preopen.fills] == [market.sessions[i] for i in (25, 40)]
    assert [f.session for f in confirmed.fills] == [market.sessions[i] for i in (26, 41)]
    assert tapes["C2"][0].evidence == pytest.approx(.045)
    illegal = track_c.EventSignal("000001.SZ", "lookahead", date(2021, 12, 31), 25, 25, .045)
    with pytest.raises(ValueError, match="information clock"):
        track_c.run(market, [illegal], "C2")


def test_factor_court_uses_only_mature_five_session_labels_and_preserves_prefix():
    short, extended = make_market(60), make_market(80)
    results = [track_b.factor_court(market, list(track_b.rankings(market, "index_proxy")))
               for market in (short, extended)]
    before, after = results
    mature = [row for row in after["daily"] if row["label_end"] <= short.sessions[-1]]
    assert protocol.json_bytes(before["daily"]) == protocol.json_bytes(mature)
    assert before["daily"][-1]["session"] == short.sessions[-7]
    assert before["daily"][-1]["label_start"] == short.sessions[-6]
    assert before["daily"][-1]["label_end"] == short.sessions[-1]
    assert before["hac_lags"] == 4 and before["label_sessions"] == 5
    assert set(before["summary"]) == {*track_b.FACTORS, track_b.COMPOSITE}
    for stats in before["summary"].values():
        assert stats["ic_sessions"] > 0 and np.isfinite(stats["hac_t"])
        assert len(stats["annualized_quintile_excess"]) == 5
    matrix = np.asarray(before["mean_rank_correlation"], dtype=float)
    assert matrix.shape == (4, 4)
    np.testing.assert_allclose(matrix, matrix.T)


@pytest.mark.parametrize("scenario", ["primary", "stress"])
def test_blend_caps_cash_funding_and_return_to_rotating_cohort(scenario):
    market = make_market(46)
    market.get_bar = lambda *_: Bar(10, 10, 1, limit_status="unbounded")
    ranked = [pd.DataFrame({"rank": range(1, len(market.codes) + 1)}, index=market.codes) for _ in market.sessions]
    codes = list(market.codes)
    signals = [track_c.EventSignal(code, f"event:{code}", date(2021, 12, 31), day - 1, day, .05)
               for code, day in zip([codes[0], *codes[20:24]], [9, 9, 10, 11, 12])]
    tapes = {"C2": signals}
    primary, tape = track_bc.run(market, ranked, tapes)
    engine = primary if scenario == "primary" else track_bc.run(market, ranked, tapes, scenario="stress", rotations=tape)[0]
    cash = engine.capital
    for row in engine.ledger:
        for fill in (f for f in engine.fills if f.session == row["session"]):
            charges = fill.commission + fill.stamp_tax + fill.transfer_fee
            cash += fill.gross + fill.proxy_settlement - charges if fill.side == "sell" else -fill.gross - charges
        event = [p for p in row["positions"] if p["sleeve"] == track_bc.EVENT_SLEEVE]
        assert len(event) <= 3 and sum(p["value"] for p in event) <= row["equity"] * D(".30")
        assert all(p["value"] <= row["equity"] * D(".10") for p in event)
        assert len({p["code"] for p in row["positions"]}) == len(row["positions"])
        assert row["cash"] == cash >= 0
        assert row["equity"] == cash + sum(p["value"] for p in row["positions"])
    event_buys = [f for f in engine.fills if f.sleeve == track_bc.EVENT_SLEEVE and f.side == "buy"]
    assert len(event_buys) == 3 and all(f.gross >= track_bc.MIN_NOTIONAL for f in event_buys)
    assert event_buys[0].session == market.sessions[9 + engine.cost.delay]
    assert any(f.signal_id.startswith("BC:fund:") for f in engine.fills)
    returned = [flow for flow in engine.cash_transfers if flow["source"] == track_bc.EVENT_SLEEVE]
    released = [f for f in engine.fills if f.sleeve == track_bc.EVENT_SLEEVE and f.side == "sell"]
    assert [flow["session"] for flow in returned] == [f.session for f in released]
    for flow in returned:
        signal_at = market.sessions.index(flow["session"]) - 1 - engine.cost.delay
        assert flow["destination"] == tape[signal_at].sleeve
        assert flow["amount"] > 0
    b, _ = track_b.run(market, ranked)
    empty, _ = track_bc.run(market, ranked, {"C2": ()})
    assert _execution_prefix(b, market.sessions[-1]) == _execution_prefix(empty, market.sessions[-1])


def test_smoke_cli_generates_markdown_verdict(tmp_path, monkeypatch):
    runner = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "run_step2_research.py"))["main"]
    market = make_market(47)
    market.manifest = {"snapshot_id": "verified-test-fixture", "files": []}
    monkeypatch.setitem(runner.__globals__, "read_market", lambda *args, **kwargs: market)
    snapshot = tmp_path / "snapshot"
    snapshot.mkdir()
    out = tmp_path / "output"
    args = ["--snapshot-dir", str(snapshot), "--output-dir", str(out), "--mode", "smoke", "--blend-events", "c1_c2",
            "--capacity-capital", "2000000"]
    assert runner(args) == 0
    markdown = (out / "report.md").read_text(encoding="utf-8")
    report = json.loads((out / "report.json").read_bytes())
    for section in ("# Step 2 策略裁决报告", "## 核心策略对比", "## 分自然年收益与最大回撤", "## Track B 单因子法庭",
                    "### 截面平均秩相关", "## P0-3 广度四状态滚动验证", "留出 Top-3", "Track B+C 协同", "池等权基准"):
        assert section in markdown
    for scenario in ("primary", "stress"):
        assert f"| Track B+C 协同 | {scenario} |" in markdown
        assert f"| 2,000,000 | {scenario} |" in markdown
        assert report["track_b_capacity"][scenario]["ledger_audit"]["verified_sessions"] == 47
        assert (out / f"track_b_capacity_{scenario}_ledger.json").is_file()
        assert f"| 池等权基准 | {scenario} |" in markdown
        assert (out / f"track_bc_blend_{scenario}_ledger.json").is_file()
    assert report["settings"]["blend_events"] == "c1_c2"
    assert report["market_http_requests"] == 0
    assert report["strategies"]["track_bc_blend"]["primary"]["annual"][0]["year"] == 2022


def test_pinned_is_identity_rejects_a_different_verified_snapshot(tmp_path, monkeypatch):
    runner = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "run_step2_research.py"))["main"]
    market = make_market(47)
    market.manifest = {"snapshot_id": "other"}
    monkeypatch.setitem(runner.__globals__, "read_market", lambda *args, **kwargs: market)
    out = tmp_path / "wrong-snapshot"
    snapshot = tmp_path / "snapshot"
    snapshot.mkdir()
    with pytest.raises(ValueError, match="snapshot identity"):
        runner(["--mode", "is-only", "--snapshot-dir", str(snapshot), "--expected-snapshot-id", "pinned",
                "--output-dir", str(out)])
    assert not out.exists()


def test_c1_abandons_limit_up_and_c2_spends_both_queue_sessions():
    code = "000001.SZ"
    market = make_market(50, {
        (25, code): {"limit_status": "bounded", "up_limit": 10.0, "down_limit": 9.0, "open": 10.0},
        (26, code): {"is_suspended": True},
    })
    sig = track_c.EventSignal(code, "manual", date(2021, 12, 31), 25, 25, 55)
    engine = track_c.run(market, [sig], "C1")
    assert not engine.fills and [order["status"] for order in engine.orders] == ["limit_up"]
    confirmed = track_c.EventSignal(code, "manual", date(2021, 12, 31), 25, 26, .04)
    engine = track_c.run(market, [confirmed], "C2")
    assert engine.orders[0]["status"] == "suspended"
    assert engine.fills[0].session == market.sessions[27]
    expired = make_market(50, {(26, code): {"is_suspended": True}, (27, code): {"is_suspended": True}})
    engine = track_c.run(expired, [confirmed], "C2")
    assert not engine.fills and [order["status"] for order in engine.orders] == ["suspended", "suspended"]


def test_c_financial_disclosure_veto_and_date_only_ambiguity():
    days = trading_days(55)
    code = "000007.SZ"
    first = make_event(days, 22, code, stage="financial", actual_disclosure_date=days[21])
    later = make_event(days, 24, code)
    ambiguous = "000008.SZ"
    same_date = [make_event(days, 25, ambiguous), make_event(days, 25, ambiguous, stage="express",
                                                          net_profit_yoy_pct=99)]
    market = make_market(55, extra_events=[first, later, *same_date])
    tape, diagnostics = track_c.signals(market, "index_proxy")
    assert {event.code for event in tape["C1"]} == {"000001.SZ"}
    assert diagnostics["later_disclosure_rows"] == 2 and diagnostics["ambiguous_first_publication"] == 1


def test_regime_purges_all_overlapping_labels_and_keeps_fixed_predictions():
    days = pd.bdate_range("2016-01-01", "2023-12-29").date
    offsets = np.arange(len(days))
    reference = pd.DataFrame(
        {"return": .009 * np.sin(offsets * .06) + .002 * np.cos(offsets * 1.51),
         "breadth": .5 + .3 * np.cos(offsets * .06)}, index=days,
    )
    data = regime.design(reference)
    for name, train, valid in regime.expanding_splits(data):
        boundary = pd.Timestamp(int(name), 1, 1)
        assert not train.empty and not valid.empty
        assert train["label_session"].max() < boundary <= valid["session"].min()
        assert (valid["label_offset"] - valid["offset"] == 20).all()
        assert valid["label_session"].max() < pd.Timestamp(int(name) + 1, 1, 1)
        # At least one pre-boundary weekly observation is explicitly purged.
        assert ((data["session"] < boundary) & (data["label_session"] >= boundary)).any()
    full = regime.evaluate(reference)
    only_is = regime.evaluate(reference.loc[:date(2022, 12, 31)])
    assert only_is == full
    assert full["G_LL"] == pytest.approx(1 - full["log_loss_p1"] / full["log_loss_p0"])
    for fold in full["folds"]:
        assert fold["effective_n"] == sum(fold["state_counts"].values()) == fold["validation"]
        assert fold["G_LL"] == pytest.approx(1 - fold["log_loss_p1"] / fold["log_loss_p0"])
    oos, = regime.expanding_splits(data, oos=True)
    assert oos[1]["label_session"].max() < pd.Timestamp(2023, 1, 1) <= oos[2]["session"].min()


def test_breadth_preserves_stale_and_missing_price_denominators():
    day = trading_days(40)[29]
    market = make_market(40, {
        (29, "000001.SZ"): {"close": None, "limit_status": "missing"},
        **{(i, "000002.SZ"): {"close": None} for i in range(30)},
    })
    stats = benchmark(market).loc[day]
    assert stats["breadth_denom"] == 28
    assert stats["breadth_stale_marks"] == 1
    assert stats["breadth_missing_limits"] == 1
    assert stats["breadth_valid"] == 27


def test_resolution_blocks_holm_and_single_use_oos_lock(tmp_path):
    with pytest.raises(ValueError, match="permutation resolution"):
        protocol.validate_resolution(4, 79)
    protocol.validate_resolution(4, 80)
    assert protocol.block_permutation([1, 1], [0, 20], n_perm=999) == .25
    assert protocol.holm({"x": .01, "y": .02, "z": None}, 4) == {"x": .04, "y": .06, "z": None}
    path = tmp_path / "is_lock.json"
    (tmp_path / "report.json").write_bytes(protocol.json_bytes({"IS": "sealed"}))
    sha = hashlib.sha256((tmp_path / "report.json").read_bytes()).hexdigest()
    protocol.publish_lock(path, {"capital": 450_000}, "some-id", sha)
    with pytest.raises(ValueError, match="does not seal"):
        protocol.start_oos(path, {"capital": 2_000_000}, "some-id")
    assert not path.with_name(".oos_started").exists()
    state = tmp_path / "claims"
    protocol.start_oos(path, {"capital": 450_000}, "some-id", state)
    with pytest.raises(ValueError, match="already started"):
        protocol.start_oos(path, {"capital": 450_000}, "some-id", state)
    copy = tmp_path / "other"
    copy.mkdir()
    (copy / "report.json").write_bytes((tmp_path / "report.json").read_bytes())
    (copy / "is_lock.json").write_bytes(path.read_bytes())
    with pytest.raises(ValueError, match="already started"):
        protocol.start_oos(copy / "is_lock.json", {"capital": 450_000}, "some-id", state)


def test_is_snapshot_scope_does_not_open_any_oos_parquet_bytes(tmp_path):
    for year, month, day in ((2022, 12, 30), (2023, 1, 3)):
        table = pa.Table.from_pylist([{
            "trade_date": date(year, month, day), "in_snapshot_window": True,
        }], schema=SCHEMAS["trading_sessions"])
        path = write_partition(tmp_path, "trading_sessions", {"year": str(year), "month": f"{month:02}"}, table)
    create_snapshot_manifest(tmp_path)
    path.write_bytes(b"unreadable OOS bytes")
    db, manifest = open_snapshot_views(tmp_path, through=protocol.IS_END)
    with db:
        assert db.sql("SELECT trade_date FROM trading_sessions").fetchall() == [(date(2022, 12, 30),)]
        assert len(manifest["files"]) == 1
    with pytest.raises(SnapshotError, match="SHA-256"):
        open_snapshot_views(tmp_path)
    path.unlink()
    db, _ = open_snapshot_views(tmp_path, through=protocol.IS_END)
    db.close()


def test_archived_express_amount_and_growth_units_reach_c1_through_parquet(tmp_path):
    market = make_market(55)
    j = 23
    day, announced = market.sessions[j], market.sessions[j - 1]
    period = date(2021, 12, 31)
    leaf = EventWindow("express", announced, announced, exact_announcement_date=True)
    part = leaf.request
    archive = Archive(tmp_path / "archive")
    codes = [f"{i:06d}.SZ" for i in range(2, 11)]
    base = {"ann_date": announced.strftime("%Y%m%d"), "end_date": period.strftime("%Y%m%d")}
    amounts_and_growth = (
        (100_000_000, 75_000_000, 30.0),
        (100_000_000, 75_000_000, 29.99),
        (100_000_000, 75_000_000, 0.30),
        (100_000_000, 75_000_000, None),
        (90_000_000, 75_000_000, "NaN"),
        (100_000_000, 0, None),
        (100_000_000, -75_000_000, None),
        (None, 75_000_000, None),
    )
    inputs = [dict(base, ts_code=code, n_income=current, yoy_net_profit=prior, yoy_dedu_np=growth)
              for code, (current, prior, growth) in zip(codes[:-1], amounts_and_growth, strict=True)]
    fields = part.fields.split(",")
    assert fields[-2:] == ["yoy_net_profit", "yoy_dedu_np"]
    archive.save(part, status="ok", fields=fields, items=([row.get(key) for key in fields] for row in inputs))
    membership = {day: {"000905.SH": (None, dict.fromkeys(codes, 1.0))}}
    tables, issues, _ = build_event_rows(archive, [leaf], membership, market.sessions)
    assert not issues
    rows = tables["events_express"]
    assert [row["net_profit_yoy_pct"] for row in rows] == [30.0, 29.99, 0.30] + [None] * 5
    assert [row["yoy_net_profit"] for row in rows] == [prior for _, prior, _ in amounts_and_growth]
    assert rows[0]["raw_sha256"] == digest({field: inputs[0].get(field) for field in fields})

    legacy_row = {**rows[3], "ts_code": codes[-1], "event_id": f"express:{codes[-1]}:{period}"}
    legacy_root = tmp_path / "legacy"
    partition = {"year": str(announced.year), "month": f"{announced.month:02}"}
    legacy_file = legacy_root / "events_express" / f"year={partition['year']}" / f"month={partition['month']}" / "part-000.parquet"
    legacy_file.parent.mkdir(parents=True)
    pq.write_table(pa.Table.from_pylist([legacy_row], schema=EXPRESS_SCHEMA_V1), legacy_file)
    legacy = create_snapshot_manifest(legacy_root)
    with register_parquet_views(legacy_root) as db:
        assert db.sql("SELECT yoy_net_profit, net_profit_yoy_pct FROM events_express").fetchone() == (None, None)

    modern_root = tmp_path / "modern"
    new_table = pa.Table.from_pylist(rows, schema=SCHEMAS["events_express"])
    assert new_table.schema.metadata[b"alpha_lake.schema_version"] == b"2"
    write_partition(modern_root, "events_express", partition, new_table)
    create_snapshot_manifest(modern_root)
    combined = tmp_path / "combined"
    combine_snapshots(combined, [legacy_root, modern_root])
    with register_parquet_views(combined) as db:
        relation = db.sql("SELECT * FROM events_express ORDER BY ts_code")
        market.events = tuple(dict(zip(relation.columns, row)) for row in relation.fetchall())
    assert verify_snapshot_manifest(legacy_root) == legacy
    assert len(market.events) == len(codes) and market.events[-1]["net_profit_yoy_pct"] is None

    tape, audit = track_c.signals(market, "index_proxy")
    assert (audit["express_with_yoy"], audit["express_without_yoy"], audit["express_derived_yoy"]) == (3, 6, 2)
    reported, derived = track_c.signal_audit(tape["C1"], market.sessions)
    assert (reported["code"], reported["entry"], reported["evidence"]) == (codes[0], j, 30.0)
    assert reported["evidence_source"] == "express_reported_yoy"
    assert (derived["code"], derived["entry"], derived["reaction_session"]) == (codes[3], j, day)
    assert derived["evidence"] == pytest.approx(100 / 3)
    assert derived["evidence_source"] == "express_derived_yoy"
    fills = track_c.run(market, tape["C1"], "C1").fills
    assert [(fill.code, fill.session) for fill in fills if fill.side == "buy"] == [(codes[0], day), (codes[3], day)]

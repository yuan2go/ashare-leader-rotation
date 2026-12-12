"""Synthetic, offline contract tests for the registered Step 3C experiment."""

from datetime import date, timedelta
from decimal import Decimal as D
import json
from pathlib import Path
import runpy
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from alpha_lake import step3c as study
from alpha_lake import step3c_events as events
from alpha_lake import step3c_report as report
from alpha_lake.backtest import protocol as p
from alpha_lake.backtest.engine import Bar, Engine
from alpha_lake.strategies import track_b_staggered as b


def test_only_registered_is_execution_is_available(tmp_path):
    runner = runpy.run_path(str(Path(__file__).parents[1] / "scripts/run_step3c.py"))["main"]
    for args in ([], ["--mode", "smoke"], ["--mode", "is-only", "--buffer", "80"],
                 ["--mode", "is-only", "--output-dir", str(tmp_path / "data")]):
        with pytest.raises(SystemExit) as error:
            runner(args)
        assert error.value.code == 2
    study.verify_protocol()
    assert study.FAMILY_SIZE / (study.PERMUTATIONS + 1) == .004
    assert study.POOLS == ("index_proxy", "rule_pool")


def test_retention_uses_current_ranked_count_and_excludes_pending_sales():
    assert [study.buffer_rank(n) for n in (0, 199, 200, 201, 1000)] == [40, 40, 40, 41, 200]
    names = [f"{i:06d}.SZ" for i in range(1, 1001)]
    held = {names[39], names[41], names[199], names[200]}
    others, pending = {names[0]}, {names[41]}
    assert study.select_targets(names, held, others, pending, 200) == (names[39], names[199], names[1], names[2])
    assert study.select_targets(names, held, others, pending, 40) == (names[39], names[1], names[2], names[3])


def test_original_tape_is_reproduced_and_stress_reuses_delayed_variant():
    sessions = [date(2022, 1, 3) + timedelta(days=i) for i in range(16)]
    market = SimpleNamespace(sessions=sessions, delist_dates={}, get_bar=lambda *_: Bar(10, 10, 1, limit_status="unbounded"))
    codes = [f"{i:06d}.SZ" for i in range(1, 301)]
    tables = [pd.DataFrame({"rank": np.arange(1, 301)}, index=codes if i < 5 else codes[50:] + codes[:50])
              for i in range(len(sessions))]
    original, tape = b.run(market, tables)
    baseline = [{"signal_at": i, "signal_session": sessions[i].isoformat(), "sleeve": t.sleeve, "targets": list(t.targets)}
                for i, t in enumerate(tape)]
    daily = json.loads(p.json_bytes(original.ledger))
    engines, signals = study.buffered_engines(market, tables, baseline, daily, 450000)
    assert engines[0].fills[0].session == sessions[1] and engines[1].fills[0].session == sessions[2]
    for engine in engines:
        for f in engine.fills:
            if f.side == "buy":
                i = sessions.index(f.session) - 1 - engine.cost.delay
                assert f.code in signals[i]["targets"] and f.sleeve == signals[i]["sleeve"]
    baseline[0]["targets"] = []
    with pytest.raises(ValueError, match="does not reproduce"):
        study.buffered_engines(market, tables, baseline, daily, 450000)


def test_style_scores_ignore_reaction_and_future_prices_and_need_full_history():
    closes = pd.DataFrame({"A": np.arange(1., 26.), "B": np.arange(30., 55.)})
    halted = pd.DataFrame(False, index=closes.index, columns=closes.columns)
    market = SimpleNamespace(adjusted=lambda _: closes, panel=lambda _: halted)
    a = events.style_panels(market)
    assert all(np.isnan(panel.at[20, "A"]) for panel in a)
    assert a[1].at[21, "A"] == pytest.approx(20)
    closes.loc[21:, "A"] *= 100
    halted.at[5, "B"] = True
    for old, new in zip(a, events.style_panels(market)):
        assert old.at[21, "A"] == new.at[21, "A"]
        assert np.isnan(new.at[21, "B"])
    values = pd.DataFrame([[1., 2., 2., 4.]], columns=list("ABCD"))
    ranks = events.style_ranks((values, values), list("ABCD"), 0)
    assert ranks.at["C", "vol20"] == pytest.approx(1 / 3)


def test_matching_no_future_event_filter_caliper_and_tie_order():
    days = tuple(range(25))
    announced = {0: {"old"}, 1: {"recent"}, 16: {"today"}, 17: {"tomorrow"}}
    excluded = events.recent_exclusions(announced, days, 15, 16)
    assert excluded == {"recent", "today"}
    codes = ["target", "recent", "today", "blocked", "tomorrow", "d", "c", "b", "a", "outside"]
    ranks = pd.DataFrame(.5, index=codes, columns=events.STYLES)
    ranks.loc["outside", "momentum20"] = .601
    ranks.loc["tomorrow", "momentum20"] = .6
    status, matched = events.nearest(ranks, "target", excluded, lambda c: c != "blocked")
    assert status == "matched" and [x["code"] for x in matched] == ["a", "b", "c", "d", "tomorrow"]
    assert events.nearest(ranks, "target", excluded | {"blocked", "d"}, lambda _: True) == ("insufficient_peers", [])
    ranks.loc["target", "vol20"] = np.nan
    assert events.nearest(ranks, "target", set(), lambda _: True)[0] == "missing_vol20"
    assert not events.available(Bar(10, 10, 1, False, "bounded", 10, 8))
    assert not events.available(Bar(10, 10, 1, False, "bounded", 12, 8, True))


def test_post_match_audit_counts_later_disclosures_once_without_rematching():
    lot = {"reaction": 16, "entry": 17, "exit": 20, "code": "X", "status": "matched",
           "vol20": .6, "momentum20": .4,
           "peers": [{"code": c, "vol20": .6, "momentum20": .4} for c in "ABCDE"]}
    clock = {1: {"A"}, 18: {"B"}, 20: {"B", "C"}, 21: {"D"}}
    assert report.audit_controls([lot], range(22), clock) == {"control_legs": 5, "with_later_disclosures": 2}
    for offset in (2, 17):
        with pytest.raises(ValueError, match="Ineligible"):
            report.audit_controls([lot], range(22), {offset: {"A"}})
    assert [s["code"] for s in lot["peers"]] == list("ABCDE")


def test_control_basket_drifts_and_counts_restricted_exits():
    bars = {
        (0, "A"): Bar(10, 20, 1, limit_status="unbounded"), (0, "B"): Bar(20, 20, 1, limit_status="unbounded"),
        (1, "A"): Bar(15, 50, 2, limit_status="unbounded"), (1, "B"): None,
    }
    market = SimpleNamespace(get_bar=lambda d, c: bars[d, c], delist_dates={})
    basket = events.Basket(market, 0, [{"code": "A"}, {"code": "B"}])
    assert basket.advance(0, False) == pytest.approx(.5)
    assert basket.advance(1, True) == pytest.approx(1 / 3)
    assert (basket.carried_marks, basket.blocked_exits) == (1, 1)


def test_paired_cash_path_costs_and_unmatched_trade_do_not_leak():
    days = (date(2020, 1, 2), date(2020, 1, 3), date(2020, 1, 6))
    engine = Engine(days, lambda d, _: Bar(10, 11, 1, limit_status="unbounded"), capital=450000)
    engine.start(0)
    for code in ("A", "B"):
        engine.buy("portfolio", code, 1010, code)
    engine.close()
    engine.start(1)
    for code in ("A", "B"):
        engine.exit("portfolio", code)
    engine.close()
    engine.start(2)
    engine.close()
    ledger = json.loads(p.json_bytes(engine.audit()))

    def match(fill, *_):
        lot = {"exit": None, "exposure": D(0), "net": D(0), "costs": D(0), "control": 0.}
        basket = SimpleNamespace(advance=lambda *_: .01, carried_marks=0, blocked_exits=0)
        return lot, basket if fill["code"] == "A" else None

    first, sale, idle = events.paired_book(SimpleNamespace(match=match), ledger, days)["daily"]
    assert first["matched_exposure"] == 1000 and sale["matched_exposure"] == 1100
    assert first["matched_net"] == first["unmatched_net"]
    assert first["gross_difference"] == pytest.approx((100-10) / 450000)
    assert sale["difference"] == pytest.approx((float(sale["matched_net"])-11) / float(ledger["daily"][0]["equity"]))
    assert idle["difference"] == 0
    ledger["daily"][0]["equity"] = "1.00"
    with pytest.raises(ValueError, match="daily attribution"):
        events.paired_book(SimpleNamespace(match=match), ledger, days)


def test_report_persists_cagr_gate_from_reconstructed_cost_chain(tmp_path):
    days = ["2016-01-04", "2016-01-05"]
    flat = {"initial_capital": "450000", "fills": [], "orders": [],
            "daily": [{"session": d, "equity": "450000", "cash": "450000", "positions": []} for d in days]}
    signed = {"fills": 0, "cagr": 0., "gross_cagr": 0., "annualized_oneway_turnover": 0.}
    main, diff = report.b_comparison(flat, flat, signed, signed, days)
    pools = {pool: {key: {"primary": {**main, "coverage_pass": True}, "stress": main}
                    for key in ("b", "c2")} for pool in study.POOLS}
    series = {f"{pool}_{key}": diff for pool in study.POOLS for key in ("b", "c2")}
    assert report.evaluate(pools, series) == {"b": False, "c2": False}
    path = tmp_path / "report.json"
    digest = study.write_json(path, pools)
    assert study.checked_json(path, digest)["rule_pool"]["b"]["test"]["checks"]["better_cagr"] is False


def test_joint_family_requires_both_direction_and_coverage():
    paired = {"status": "matched", "exposure": "10", "vol20": .5, "momentum20": .5,
              "peers": [{"code": str(i), "vol20": .51, "momentum20": .49} for i in range(5)],
              "blocked_exits": 0, "carried_marks": 0}
    missing = {**paired, "status": "missing_vol20", "peers": []}
    assert report.balance([paired] * 9 + [missing])["coverage_pass"]
    assert not report.balance([paired] * 9 + [{**missing, "exposure": "1000"}])["coverage_pass"]
    assert not report.balance([{**paired, "vol20": .56}])["coverage_pass"]
    pools = {pool: {test: {"primary": {"turnover_delta": -1, "net_delta": .1, "coverage_pass": True,
                                        "annualized_difference": .1}, "stress": {"annualized_difference": -.1}}
                    for test in ("b", "c2")} for pool in study.POOLS}
    series = {pool+"_"+test: np.ones(1703) for pool in study.POOLS for test in ("b", "c2")}
    pools["rule_pool"]["c2"]["primary"]["coverage_pass"] = False
    assert report.evaluate(pools, series) == {"b": True, "c2": False}
    assert pools["rule_pool"]["c2"]["test"]["holm_p"] == pytest.approx(.004)
    assert not pools["index_proxy"]["b"]["test"]["stress_positive"]
    series.pop("index_proxy_b")
    with pytest.raises(ValueError, match="Incomplete family"):
        report.evaluate(pools, series)

"""Synthetic checks for fixed-sample Step 3B attribution. No production data dependencies."""

from collections import defaultdict
from datetime import date
from decimal import Decimal as D
import json
from pathlib import Path
import runpy

import numpy as np
import pytest

from alpha_lake.backtest import protocol
from alpha_lake.backtest.engine import Bar, Engine
from alpha_lake.step3b import holding_contributions, rotation_window
from alpha_lake.step3b_attribution import cost_chain, event_lots, risk, windows_summary


def test_is_mode_is_mandatory_and_data_outputs_are_refused(tmp_path):
    main = runpy.run_path(str(Path(__file__).parents[1] / "scripts/run_step3b_diagnostics.py"))["main"]
    for args in ([], ["--mode", "smoke"], ["--mode", "is-only", "--output-dir", str(tmp_path / "data")]):
        with pytest.raises(SystemExit) as info:
            main(args)
        assert info.value.code == 2
    assert not (tmp_path / "data").exists()


def test_five_day_sleeve_bridge_accounts_for_interim_retry_and_unobserved_exit():
    sleeve = "Cohort 0"
    # At the start the sleeve holds one target with both prices, a second target
    # with no end label, and a stale holding blocking a third target's slot.
    books = []
    for i in range(7):
        pre = {sleeve: D(1000) if i != 6 else D(1007)}
        post = {sleeve: D(1000)}
        marks = {sleeve: {"A": D(250), "B": D(250), "old": D(200)}}
        charges = defaultdict(D)
        opening = {sleeve: {"A": D(275), "B": D(255)}}
        if i <= 3:
            opening[sleeve]["old"] = D(180)
        if i == 3:
            charges[sleeve] = D(3)
        books.append((pre, post, marks, charges, opening))
    intent = {"sleeve": sleeve, "targets": ["A", "B", "C", "D"]}
    ranks = {"A": 1, "B": 2, "C": 9, "D": 20}
    r = rotation_window(books, 0, intent, {"A": .1, "B": np.nan, "C": -.1, "D": 0}, ranks)
    assert r["selected"] == r["observed_slots"] == 0
    assert r["funded_slots"] == r["funded_weighted"] == .025
    assert (r["legacy"], r["unlabeled"]) == (-.02, .005)
    assert r["sleeve_gross"] == pytest.approx(.01)
    assert (r["missing_labels"], r["unfunded"], r["legacy_positions"]) == (1, 2, 1)
    sample = dict(r, universe=.02, q5=.1, top4=.01, missing_top4=0)
    result = windows_summary([sample, {**sample, "top4": None}])
    assert (result["windows"], result["matched"], result["top4_share"]) == (2, 1, .5)
    assert sum(result["held_components"].values()) == pytest.approx(.01 * 242 / 5)
    books[6][0][sleeve] += D(".01")
    with pytest.raises(ValueError, match="Gross holding"):
        holding_contributions(books, 1, 6, sleeve, intent["targets"], {"A"})


def sample_ledger():
    days = (date(2020, 12, 31), date(2021, 1, 4), date(2021, 1, 5))
    bars = {d: Bar(10 + i, 11 + i, 1, limit_status="unbounded") for i, d in enumerate(days)}
    engine = Engine(days, lambda day, _: bars[day], capital=20_000)
    code = "000001.SZ"
    engine.start(0)
    engine.buy("portfolio", code, 1500, "C2:a")
    engine.close()
    engine.start(1)
    engine.exit("portfolio", code, "expiry")
    engine.buy("portfolio", code, 1500, "C2:b")
    engine.close()
    engine.start(2)
    engine.exit("portfolio", code, "expiry")
    engine.close()
    signed, _ = protocol.performance(engine, [0, 0, 0])
    signals = {"a": {"stage": "forecast", "entry": 0, "code": code},
               "b": {"stage": "express", "entry": 1, "code": code}}
    return json.loads(protocol.json_bytes(engine.audit())), signals, signed


def test_c2_annual_marks_and_same_security_reentry_keep_separate_event_sources():
    ledger, signals, _ = sample_ledger()
    lots, daily = event_lots(ledger, signals)
    assert [lot["event_id"] for lot in lots] == ["a", "b"]
    assert daily[0]["forecast"] == D(ledger["daily"][0]["equity"]) - D(20000)
    assert daily[1]["forecast"] < 0 < daily[1]["express"]
    assert daily[0]["forecast"] + daily[1]["forecast"] == lots[0]["net"]
    assert daily[1]["express"] + daily[2]["express"] == lots[1]["net"]
    signals["b"]["entry"] = 2
    with pytest.raises(ValueError, match="mistimed"):
        event_lots(ledger, signals)


def test_cost_link_and_lagged_cash_effect_are_additive():
    ledger, _, signed = sample_ledger()
    days = [r["session"] for r in ledger["daily"]]
    c = cost_chain(ledger, days, signed)
    assert sum(c["cagr_drag"].values()) == pytest.approx(c["gross_cagr"] - c["net_cagr"])
    assert c["cost_yuan"]["commission"] == 20
    ledger["daily"][0]["cash"] = "1.00"
    with pytest.raises(ValueError, match="Unbalanced"):
        cost_chain(ledger, days, signed)
    market = np.array([.01, -.02, .03, .01])
    weights = np.array([0., .5, 1., .4])
    r = risk(market * weights, market, weights)
    assert r["cash_only_days"] == 1
    assert r["residual"] == pytest.approx(0)
    assert r["arithmetic_excess"] == pytest.approx(r["cash_effect"])

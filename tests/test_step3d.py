"""Offline tests for the precommitted 3D attribution and controls."""

from datetime import date
from decimal import Decimal as D
import json
from pathlib import Path
import runpy
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from alpha_lake import step3d as d
from alpha_lake import step3d_analysis as a
from alpha_lake.backtest.engine import Bar, Engine
from alpha_lake.backtest import protocol as p


def test_protocol_is_fixed_and_is_only(tmp_path):
    runner = runpy.run_path(str(Path(__file__).parents[1] / "scripts/run_step3d.py"))["main"]
    for args in ([], ["--mode", "full"], ["--mode", "is-only", "--weight", ".1"],
                 ["--mode", "is-only", "--output-dir", str(tmp_path / "data")],
                 ["--mode", "is-only", "--output-dir", str(tmp_path)]):
        with pytest.raises(SystemExit) as exc:
            runner(args)
        assert exc.value.code == 2
    d.verify_protocol()
    assert d.identity()["pit_industry_available"] is False


def test_four_features_are_pre_reaction_only():
    frame = pd.DataFrame({"A": np.arange(1., 25.), "B": np.arange(34., 10., -1)})
    cap = frame.copy()
    amounts = frame.copy()
    halted = frame < 0
    market = SimpleNamespace(panel=lambda k: halted if k == "is_suspended" else amounts,
                             adjusted=lambda _: frame, index=frame.index, codes=frame.columns)
    features, _ = d.panels(market, cap)
    assert features[2].at[21, "A"] == 21 and features[3].at[21, "A"] == 11.5
    original = d.ranks_at(features, ["A", "B"], 21)
    for panel in (cap, frame, amounts):
        panel.loc[21:, "A"] *= 100
    changed, _ = d.panels(market, cap)
    pd.testing.assert_frame_equal(original, d.ranks_at(changed, ["A", "B"], 21))
    halted.at[19, "A"] = True
    amounts.at[19, "A"] = np.nan
    amounts.at[19, "B"] = np.nan
    changed, _ = d.panels(market, cap)
    assert changed[3].at[21, "A"] == 10.5 and np.isnan(changed[3].at[21, "B"])
    assert pd.isna(changed[0].at[21, "A"])


def test_correlation_uses_contemporaneous_members_and_prior_sixty_only():
    values = np.arange(65, dtype=float)
    ret = pd.DataFrame({"A": values, "B": -values, "C": 1000.})
    r = d.residual_panel(ret, [["A", "B"]] * 65)
    assert r[4, 0] == 4
    r[61:] = 12
    r[:21, 0] = np.nan
    assert d.comovement(r, 61, 0, 1) == (-1., 40)
    assert d.comovement(r, 61, 0, 2) == (None, 40)
    r[21, 0] = np.nan
    assert d.comovement(r, 61, 0, 1) == (None, 39)


def test_distance_and_restrictions_are_joint_and_deterministic():
    ranks = pd.DataFrame(.5, columns=d.FEATURES, index=list("XfedcbaYJVZQ"))
    ranks.loc["a", "size"] = .8
    ranks.loc["b", "adv20"] = .9
    ranks.loc["V", "momentum20"] = .601
    ranks.loc["Z", "vol20"] = .601
    ranks.loc["c", "vol20"] = .6

    def choose(excluded):
        return d.select(ranks, "X", excluded, lambda s: s != "Y",
                        lambda s: (None if s == "Q" else (0. if s == "f" else 1.), 60))

    assert choose({"J"}) == ("matched", ["d", "e", "c", "f", "a"])
    assert choose({"J", "a", "b"}) == ("insufficient_peers", [])
    ranks.loc["X", "size"] = np.nan
    assert choose(set()) == ("missing_style", [])


def test_first_disclosure_including_exit_splits_both_legs_without_reweighting():
    dates = ["2020-01-02", "2020-01-03", "2020-01-06"]
    bars = {(0, "a"): Bar(10, 20, 1, limit_status="unbounded"),
            (0, "b"): Bar(10, 10, 1, limit_status="unbounded"),
            (1, "a"): Bar(20, 10, 1), (1, "b"): Bar(10, 20, 1),
            (2, "a"): None, (2, "b"): Bar(24, 12, 1, limit_status="unbounded")}
    market = SimpleNamespace(sessions=range(3), delist_dates={}, get_bar=lambda i, c: bars[i, c])
    risk = SimpleNamespace(days=dates, market=market, clock={dates[1]: {"a"}, dates[2]: {"b"}})
    model = {"peers": [{"code": "a"}, {"code": "b"}]}
    d.trace(risk, model, [(i, 300, 6) for i in range(3)])
    assert model["intervals"][0] == [1., 150., 0.]
    assert model["intervals"][1] == pytest.approx([1/3, 100., -100.])
    assert model["intervals"][2] == pytest.approx([0., 0., 40.])
    assert [x["clean_amount"] for x in model["peers"]] == pytest.approx([150, 250])
    assert [x["first_later"] for x in model["peers"]] == dates[1:]
    assert model["blocked_exits"] == model["carried_marks"] == 1


def test_intervals_reconcile_fees_and_cash_to_the_cent():
    days = (date(2019, 10, 8), date(2019, 10, 9))
    engine = Engine(days, lambda *_: Bar(10, 11, 1, limit_status="unbounded"), capital=450000)
    engine.start(0)
    engine.buy("portfolio", "A", 1010, "C2:ID")
    engine.close()
    engine.start(1)
    engine.exit("portfolio", "A")
    engine.close()
    ledger = json.loads(p.json_bytes(engine.audit()))
    stamps = [x.isoformat() for x in days]
    net = D(ledger["daily"][-1]["equity"]) - 450000
    e = {"entry": stamps[0], "exit": stamps[1], "code": "A", "event_id": "ID", "exposure": "2100", "net": net}
    path, = d.intervals(ledger, [e], stamps)
    assert sum(x[2] for x in path) == net < 0
    ledger["daily"][0]["equity"] = "450000"
    with pytest.raises(ValueError, match="P&L"):
        d.intervals(ledger, [e], stamps)


def test_concentration_and_two_sided_day_of_disclosure():
    days = [y + "-01-05" for y in a.YEARS]
    levels = ["450000"] * 5 + ["450100"] * 2
    styles = dict.fromkeys(d.FEATURES, .45)
    peer = {**styles, "rho": .4, "amount": 100, "clean_amount": 40, "first_later": days[4]}
    model = {"status": "matched", "peers": [peer], "intervals": [[1., 0., 0.], [.25, 5., 10.]]}
    lot = {"entry": days[3], "exit": days[4], "reaction": days[2], "code": "A", "event_id": "X",
           "actual": [["20", "0"], ["80", "100"]], "stage": "forecast", "styles": styles, "expanded": model}
    data = {"lots": [lot], "previous_equity": levels, "ending_equity": "450100"}
    summary, _, series, _ = a.analyze_model(data, "expanded", days, np.array(levels, dtype=float))
    assert series["clean"][4] == pytest.approx(20 / 450000)
    assert series["post"][4] == pytest.approx(65 / 450000)
    assert summary["clean"]["special_share"] == 1 and summary["clean"]["other"] == 0
    assert a.concentration(-series["clean"], days)["special_share"] is None
    assert not a.quality(summary)["retained"]


def test_quality_is_capital_weighted_and_all_cutoffs_are_inclusive():
    styles = {s: {"mean": -.02, "mae": .10} for s in d.FEATURES}
    result = {"coverage": .90, "amount_coverage": .90, "clean_fraction": .50, "clean_styles": styles}
    assert all(a.quality(result).values())
    styles["size"] = a.weighted([(.12, 9), (-.12, 1)])
    result["amount_coverage"] = .899
    assert {k for k, passed in a.quality(result).items() if not passed} == {"amount", "size_bias", "size_mae"}


def test_pool_gap_distinguishes_unmatched_from_no_trade():
    gap = a.bridge({"both": (5, 3), "only_left": (2, 1), "unsupported": None},
                   {"both": (5, 1), "unsupported": (1, 3), "only_right": (4, 0)})
    assert gap["changes"] == {"common": 2, "other_unmatched": -2, "exclusive": 3}
    assert gap["total"] == 3
    assert gap["right"]["common"]["n"] == 1


def test_holm_keeps_original_block_clock_and_quality_gate(monkeypatch):
    days = [f"{2016 + i//244}-X" for i in range(1703)]
    indices = np.array([i for i, day in enumerate(days) if day[:4] not in ("2020", "2021")])
    values = iter([.006, .012, .01, .012])

    def permutation(x, offsets, *, n_perm, seed):
        assert seed == 173 and n_perm == 999
        if len(x) < len(days):
            assert np.array_equal(offsets, indices)
        return next(values)

    monkeypatch.setattr(p, "block_permutation", permutation)
    pools = {k: {"primary": {"quality_checks": {"count": k == "rule_pool"},
                             "expanded": {"clean": {"full": 1., "other": 1.}}}} for k in a.POOLS}
    assert not a.evaluate(pools, {k: np.ones(1703) for k in a.POOLS}, days)
    assert pools["rule_pool"]["pass"] and not pools["index_proxy"]["pass"]
    assert pools["index_proxy"]["tests"]["full"]["holm_p"] == pytest.approx(.024)
    assert pools["rule_pool"]["tests"]["other"]["holm_p"] == pytest.approx(.03)

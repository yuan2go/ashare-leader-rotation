"""Step 5B. Synthetic PIT clocks, ranking, execution and decision tests."""

from dataclasses import asdict
from datetime import date, timedelta
import runpy

import numpy as np
import pandas as pd
import pyarrow as pa
import pytest

from alpha_lake import step5 as s
from alpha_lake import step5_report as report
from alpha_lake.backtest import protocol as p
from alpha_lake.step4 import ordered
from alpha_lake.step4_audit import audit
from alpha_lake.step4_blend import replay
from alpha_lake.strategies.track_b_staggered import _zscore
from test_step4 import synthetic


def disclosure(code, end, ann, session, growth, roe, flag="0"):
    return dict(raw_ts_code=code, ts_code=code, end_date=end, ann_date=ann, first_tradable_session=session,
                first_tradable_at=s.financial.opens_at(session), ts_precision="date_only_conservative",
                q_profit_yoy=growth, q_roe=roe, row_index=0, request_key="test", row_sha256="test",
                update_flag=flag)


def finance(rows):
    return pa.Table.from_pylist(rows, schema=s.financial.schema())


def prefix(n):
    market = synthetic(n)
    rows = []
    for j, code in enumerate(market.codes):
        rows.extend([disclosure(code, date(2018, 9, 30), date(2018, 10, 30), date(2018, 10, 31), j, j % 7),
                     disclosure(code, date(2019, 9, 30), date(2019, 10, 30), date(2019, 10, 31), j % 23, j % 17)])
        if n > 60:
            rows.extend([disclosure(code, date(2018, 9, 30), market.sessions[59], market.sessions[60],
                                    1e8, -1e6 * j, "1"),
                         disclosure(code, date(2019, 12, 31), market.sessions[61], market.sessions[62],
                                    1e6 * j, j, "1")])
    tape = s.disclosures(finance(rows))
    sections = list(s.sections(market, "index_proxy", s.panels(market), tape))
    # Include the binary floating point representation, all mask bits, codes and ranking order.
    result = [(tuple(t.index), tuple(t.columns), t.to_numpy(dtype=np.float64).tobytes()) for t in sections[:60]]
    for name in s.VARIANTS:
        ranks = [ordered(t, name) for t in sections]
        assert len(ranks[20]) > 20
        primary, signals = replay(market, ranks)
        stress, _ = replay(market, ranks, primary_tape=signals)
        result.append(p.json_bytes([ranks[:60], [asdict(x) for x in signals[:60]]]))
        for engine in (primary, stress):
            assert engine.fills and audit(engine)["sessions"] == n
            result.append(p.json_bytes([engine.ledger[:60], [asdict(f) for f in engine.fills
                                                            if f.session <= market.sessions[59]]]))
    return result


def test_prefix_bytes_60_then_20_future_reports_revision_split_and_spike():
    assert prefix(60) == prefix(80)


def test_same_period_revision_exact_quarter_latest_missing_and_age():
    code = "000001.SZ"
    old, end = date(2018, 9, 30), date(2019, 9, 30)
    start = date(2019, 11, 1)
    rows = [disclosure(code, old, date(2018, 10, 30), date(2018, 10, 31), 3, 4),
            disclosure(code, date(2018, 12, 31), date(2019, 3, 1), date(2019, 3, 4), 2, 100),
            disclosure(code, end, date(2019, 10, 31), start, 30, 11),
            disclosure(code, old, start, date(2019, 11, 4), 9, 6, "1")]
    book = s.FinancialBook(s.disclosures(finance(rows)))
    book.advance(start)
    assert book.lookup(code) == (32, 30, 7)
    book.advance(date(2019, 11, 4))
    assert book.lookup(code)[1:] == (30, 5)
    book.advance(end + timedelta(days=200))
    assert book.lookup(code) == (200, 30, 5)
    book.advance(end + timedelta(days=201))
    assert np.isnan(book.lookup(code)[1:]).all()
    # Same-day disagreement masks only the ambiguous field, never falls back.
    rows += [disclosure(code, date(2019, 12, 31), date(2020, 3, 2), date(2020, 3, 3), 99, 6),
             disclosure(code, date(2019, 12, 31), date(2020, 3, 2), date(2020, 3, 3), 66, 6, "1")]
    book = s.FinancialBook(s.disclosures(finance(rows)))
    book.advance(date(2020, 3, 3))
    assert np.isnan(book.lookup(code)[1]) and book.lookup(code)[2] == -94
    with pytest.raises(ValueError):
        book.advance(start)


def test_rename_preserves_prior_year_and_missing_comparator_is_not_imputed():
    old, new = "000022.SZ", "001872.SZ"
    rows = [disclosure(old, date(2017, 9, 30), date(2017, 10, 26), date(2017, 10, 27), 0, 5),
            disclosure(new, date(2018, 9, 30), date(2018, 10, 25), date(2018, 10, 26), 15, 8)]
    book = s.FinancialBook(s.disclosures(finance(rows)))
    book.advance(date(2017, 10, 27))
    assert np.isnan(book.lookup(old)[2])
    book.advance(date(2018, 12, 25))
    assert book.lookup(old)[2] == 3 and np.isnan(book.lookup(new)[2])
    book.advance(date(2018, 12, 26))
    assert book.lookup(new)[2] == 3 and np.isnan(book.lookup(old)[2])


def test_parallel_fifths_missing_pe_stable_ties_and_score_weights():
    # Eleven valid rows => three rejected in each tail including the shared maximum.
    df = pd.DataFrame({"ret_5d": [9, 8, 7, 7, 5, 4, 3, 2, 1, 0, -1],
                       "ivol_20d": [11, 4, 2, 3, 10, 9, 8, 7, 6, 5, 1],
                       "pe_ttm": [10, 10, 10, 10, 10, 10, 10, 0, -1, np.nan, 1],
                       s.PV: np.arange(11.), s.PROFIT: np.arange(11.) ** 2, s.DELTA: -np.arange(11.)},
                      index=list("abcdefghijk"))
    t = s.score(df.iloc[::-1])
    assert list(t.index[t.hot]) == list("abc") and list(t.index[t.volatile]) == list("aef")
    assert list(t.index[t.healthy]) == list("dgk")
    healthy = df.loc[list("dgk")]
    expected = .5 * _zscore(healthy[s.PV]) + .25 * (_zscore(healthy[s.PROFIT]) + _zscore(healthy[s.DELTA]))
    np.testing.assert_allclose(t.loc[t.healthy, s.COMBINED], expected)
    df.loc["g", s.PROFIT] = np.nan
    df.loc["k", s.PV] = np.nan
    t = s.score(df)
    assert set(ordered(t, s.PV_ONLY)) == {"d", "g"}
    assert set(ordered(t, s.FUND_ONLY)) == {"d", "k"}
    assert ordered(t, s.COMBINED) == ("d",)
    df.loc["g", "ivol_20d"] = np.nan
    df.loc["k", "ret_5d"] = np.nan
    assert not s.score(df).loc[["g", "k"], "healthy"].any()


def test_court_maturity_and_strict_monotonicity():
    market = synthetic(42)
    events = s.disclosures(finance([
        disclosure(c, date(y, 9, 30), date(y, 10, 28), date(y, 10, 29), j, j * (y - 2017))
        for j, c in enumerate(market.codes) for y in (2018, 2019)]))
    _, court = report.evaluate(market, "rule_pool", s.panels(market), events)
    assert len(court["daily"]) == 31 and court["daily"][-1]["label_end"] == market.sessions[-1]
    assert court["hac_lags"] == 9
    assert all(r["ic_sessions"] > 0 for r in court["summary"].values())
    assert report.monotonicity([-2, -1, 0, 1, 2])["strict"]
    assert not report.monotonicity([-2, -1, 0, 1, 1])["strict"]
    p.json_bytes(court)


def test_frozen_identity_protocol_and_restricted_cli(tmp_path):
    assert p.research_identity() == "2e08f0b5fb963e6deb9df3a1cc978901f2d8752796084fd580f9053fda758083"
    s.verify_protocol()
    altered = tmp_path / "altered.md"
    altered.write_bytes((s.ROOT / "docs/step5_preregistration.md").read_bytes() + b" ")
    with pytest.raises(ValueError, match="preregistration"):
        s.verify_protocol(altered)
    main = runpy.run_path(str(s.ROOT / "scripts/run_step5.py"))["main"]
    for args in (["--mode", "full"], ["--slots", "3"], ["--snapshot-dir", "other"]):
        with pytest.raises(SystemExit) as exc:
            main(args)
        assert exc.value.code == 2


def test_joint_holm_and_gate_failure_in_either_pool():
    def annual(r):
        return [{"year": year, "return": r} for year in range(2016, 2023)]
    results = {pool: {"benchmark": {"annual": annual(0)}, "variants": {
        name: {"primary": {"annual": annual(.01), "cagr": .02, "excess_cagr": .02},
               "stress": {"cagr": .001}, "mean_active": .001, "raw_p": .001,
               "without_top3": {"excess_cagr": .01}} for name in s.VARIANTS}} for pool in s.POOLS}
    assert report.adjudicate(results) == list(s.VARIANTS)
    rows = results["index_proxy"]["variants"]
    assert rows[s.COMBINED]["holm_p"] == .006
    rows[s.PV_ONLY]["stress"]["cagr"] = 0
    rows[s.FUND_ONLY]["without_top3"]["excess_cagr"] = 0
    rows[s.COMBINED]["raw_p"] = .05
    assert not report.adjudicate(results)
    assert report.capacity_names(results, []) == [s.PV_ONLY]

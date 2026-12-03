"""Offline tests for Phase 25 announcement timestamps, TTM and L3 audit paths."""

from datetime import date, timedelta
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import pyarrow as pa

from backend.app.services.phase19_offline import forbid_http
from core.integrity import verify_frozen_locks
from research.lake.catalog import connect
from research.lake.cn_pit_financials import SCHEMAS, admission, register_pit_financials, save_rows, saved_path
from research.lake.phase21_storage import atomic_parquet
from research.v2.phase25_quality_and_buyback import (
    BASELINES, CAPITALS, CASES, DATA_FIELDS, SPANS, adjudicate, lock_model, paired_comparison, phase25_ranks,
    weighted_rank_ic,
)
from research.v2.unified_book import targets
from scripts import run_phase25_quality_study as study
from scripts.sync_cn_pit_financials import RequestCounter, probe

ROOT = Path(__file__).resolve().parents[1]
A, B = "000001.SZ", "000002.SZ"
DAY = date.fromisoformat


def financial(name, code, period, announced, value, flag="0"):
    fields = {
        "income": {"revenue": 10*value, "n_income_attr_p": value},
        "cashflow": {"n_cashflow_act": value, "c_pay_acq_const_fiolta": value/5,
                     "c_pay_dist_dpcp_int_exp": None},
        "balancesheet": {"total_assets": 1000, "total_hldr_eqy_exc_min_int": value,
                         "money_cap": None, "st_borr": None, "lt_borr": None},
    }
    d = DAY(announced)
    return dict(ts_code=code, ann_date=d, f_ann_date=d, end_date=DAY(period),
                report_type="1", update_flag=flag, **fields[name])


def buyback(announced, amount, status="实施", expiration="2024-12-01"):
    d = DAY(announced)
    return dict(ts_code=A, ann_date=d, end_date=d, exp_date=DAY(expiration) if expiration else None,
                proc=status, amount=amount, vol=None, high_limit=None, low_limit=None)


def fixture_book(days, gains):
    values = .0012 + np.sin(np.arange(len(days)) * .9) * .016 + gains
    initial = 45_000_000
    nav = np.round(initial*np.cumprod(1+values)).astype(np.int64)
    cash = np.round(.1*nav).astype(np.int64)
    return dict(nav=nav, cash=cash, daily_gross=np.zeros(len(days), dtype=int), gross=0, idle=None, pnl={},
                initial=initial, first=0, end=len(days), industry_exposure=np.empty((len(days),0)))


class OfflineTests(unittest.TestCase):
    def setUp(self):
        context = forbid_http()
        self.audit = context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)
        self.addCleanup(self.assertEqual, self.audit["market_http_requests"], 0)


class QualityViews(OfflineTests):
    def setUp(self):
        super().setUp()
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.conn = connect()
        self.addCleanup(self.conn.close)
        self.conn.execute("CREATE TABLE v_cn_equity_pit300_bars(trade_date DATE, ts_code VARCHAR, close DOUBLE, dv_ttm DOUBLE)")

    def write(self, name, rows):
        atomic_parquet(saved_path(self.root, name), pa.Table.from_pylist(rows, schema=SCHEMAS[name]))

    def prices(self, code, dates, *, div=5.):
        self.conn.executemany("INSERT INTO v_cn_equity_pit300_bars VALUES (?, ?, 10, ?)",
                              [(DAY(d), code, div) for d in dates])

    def test_first_release_ttm_quarters_and_missing_prior(self):
        periods = (
            ("2022-03-31","2022-04-25",10), ("2022-06-30","2022-08-20",25),
            ("2022-09-30","2022-10-25",40), ("2022-12-31","2023-03-20",70),
            ("2023-03-31","2023-04-25",17), ("2023-06-30","2023-08-20",42),
            ("2023-09-30","2023-10-25",65), ("2023-12-31","2024-03-20",100),
        )
        for name in ("income","cashflow","balancesheet"):
            values = [financial(name,A,p,d,v) for p,d,v in periods]
            values.extend(financial(name,B,p,d,v) for p,d,v in (periods[3],periods[4]))
            self.write(name, values)
        self.prices(A, ("2023-04-24","2023-04-25","2023-04-26","2023-08-21","2023-10-26","2024-03-21"))
        self.prices(B, ("2023-04-26",))
        dates = ("2023-04-24","2023-04-25","2023-04-26","2023-08-21","2023-10-26","2024-03-21")
        self.write("valuations", [dict(ts_code=A, trade_date=DAY(d), total_mv=1000.+100*i, dv_ttm=5.)
                                  for i,d in enumerate(dates)])
        register_pit_financials(self.conn,self.root)
        rows = self.conn.execute("""
            SELECT ocf_ttm,capex_ttm,ni_ttm,fcf_ttm,roe_ttm,accrual_quality,div_cash_coverage,valuation_as_of
            FROM v_cn_pit_quality_panel WHERE ts_code=? ORDER BY trade_date
        """, [A]).fetchall()
        self.assertEqual([r[0] for r in rows], [70,70,77,87,95,100])
        for actual, expected in zip(rows, [14,14,15.4,17.4,19,20], strict=True):
            self.assertAlmostEqual(actual[1], expected)
        self.assertEqual([r[2] for r in rows], [70,70,77,87,95,100])
        self.assertAlmostEqual(rows[2][3], 61.6)
        self.assertAlmostEqual(rows[2][4], 77/13.5)
        self.assertEqual(rows[2][5], 0)
        self.assertAlmostEqual(rows[2][6], 77/55)
        self.assertEqual(rows[2][7], DAY("2023-04-25"))
        self.assertEqual(self.conn.execute(
            "SELECT ocf_ttm,capex_ttm,ni_ttm,div_cash_coverage FROM v_cn_pit_quality_panel WHERE ts_code=?", [B]
        ).fetchone(), (None,None,None,None))
        accel = self.conn.execute("""
            SELECT ni_yoy_accel FROM v_cn_pit_quality_panel WHERE ts_code=? AND trade_date='2023-08-21'
        """, [A]).fetchone()[0]
        self.assertAlmostEqual(accel, (25-15)/15-(17-10)/10)

    def test_future_restatement_and_same_day_release_leave_prefix_bytes_unchanged(self):
        original = financial("income", A, "2022-12-31", "2023-03-18", 37)
        self.write("income", [original])
        self.prices(A, ("2023-04-28", "2023-05-04"))
        register_pit_financials(self.conn, self.root)

        def cutoff_bytes():
            rows = self.conn.execute("""
                SELECT * FROM v_cn_pit_quality_panel WHERE trade_date='2023-04-28'
            """).fetch_arrow_table()
            # Normalize padding and the unspecified contents of null value slots.
            return pa.RecordBatch.from_pylist(rows.to_pylist(), schema=rows.schema).serialize().to_pybytes()

        prior = cutoff_bytes()
        restated = financial("income", A, "2022-12-31", "2023-07-25", 990, "1")
        first = financial("income", A, "2023-03-31", "2023-04-28", 21)
        earlier = financial("income", A, "2022-03-31", "2022-04-25", 10, "")
        later = financial("income", A, "2022-03-31", "2022-05-05", 40, "")
        self.write("income", [first,original,restated,later,earlier])
        self.assertEqual(cutoff_bytes(), prior)
        self.assertEqual(self.conn.execute("""
            SELECT ni_ttm,f_ann_date FROM v_cn_pit_quality_panel WHERE trade_date='2023-05-04'
        """).fetchone(), (48., DAY("2023-04-28")))
        kept = list(admission([original,restated,first | {"report_type": "2"}],"income",{A},
                              DAY("2022-01-01"),DAY("2024-01-01")))
        self.assertEqual(kept,[original])
        self.write("income", [original])
        self.assertEqual(save_rows(self.root,"income",[earlier,later]),2)

    def test_buyback_progress_and_missing_program_id_do_not_duplicate(self):
        rows = [buyback("2023-11-01", 100, expiration=None), buyback("2023-11-02", 100),
                buyback("2023-11-02", 98), buyback("2023-12-01", 100),
                buyback("2024-01-02", 160, "完成"), buyback("2024-01-02", 250, "预案"),
                buyback("2024-01-02", 45, expiration="2025-01-01")]
        self.write("repurchase", rows)
        self.prices(A, ("2023-11-01","2023-11-02","2023-12-02","2024-01-02","2024-01-03","2024-11-01","2024-11-02"))
        self.write("valuations", [dict(ts_code=A,trade_date=DAY("2023-10-30"),total_mv=1000.,dv_ttm=5.)])
        register_pit_financials(self.conn,self.root)
        values = self.conn.execute("""
            SELECT buyback_amt_12m,buyback_yield_12m,net_shareholder_yield
            FROM v_cn_pit_quality_panel ORDER BY trade_date
        """).fetchall()
        self.assertEqual([r[0] for r in values], [0,100,100,100,205,105,105])
        self.assertAlmostEqual(values[4][1], .205)
        self.assertAlmostEqual(values[4][2], .255)


class StudyProtocol(OfflineTests):
    def test_pre_registered_rankings_and_open_cash_trap_gate(self):
        names = np.arange(8)
        fields = {key: np.arange(1,9,dtype=float) for key in DATA_FIELDS}
        fields["ocf_ttm"][2] = 0
        fields["ocf_ttm"][3] = np.nan
        fields["fcf_yield"][[1,7]] = [8,2]
        fields["net_shareholder_yield"][[1,2]] = [3,2]
        fields["ni_yoy_accel"][7] = np.nan
        pe = [8,9,10,11,12,13,14,15]
        ranks, veto = phase25_ranks(names, pe, np.full(8,5.), fields)
        self.assertEqual(tuple(ranks), CASES)
        self.assertEqual(ranks[CASES[0]], tuple(names))
        self.assertEqual(veto, {0,1,2})
        self.assertNotEqual(ranks[CASES[1]], ranks[CASES[0]])
        self.assertNotEqual(ranks[CASES[2]], ranks[CASES[0]])
        self.assertEqual(ranks[CASES[3]], tuple(range(6,-1,-1)))
        opening = np.full((1,8), 1000)
        account = SimpleNamespace(positions=({},{}))
        market = SimpleNamespace(open_ticks=(opening,opening))
        order = ({2},set())
        targets(account, market, 0, order, ((2,),()), (1_000_000,0), (3,1), None, stock_veto=veto)
        self.assertEqual(order,(set(),set()))

    def test_is_lock_paired_200_draws_and_no_drawdown_case(self):
        start = DAY(SPANS["W1"][0])
        end = DAY(SPANS["W1"][1])
        days = [(start+timedelta(days=i)).isoformat() for i in range((end-start).days+1) if i%7 < 5]
        market = SimpleNamespace(days=days)
        books = {(case,c): fixture_book(days, .0001*j) for j,case in enumerate(CASES) for c in CAPITALS}
        control = {(name,c): fixture_book(days, 0) for name in BASELINES for c in CAPITALS}
        spans = [d for d in days if d <= SPANS["IS"][1]]
        locked_inputs = {(case,c): fixture_book(spans, .0001*j) for j,case in enumerate(CASES) for c in CAPITALS}
        lock = lock_model(market,locked_inputs)
        self.assertEqual(lock["winner"],CASES[-1])
        self.assertEqual((lock["permutation_repetitions"],lock["block_sessions"]),(200,20))
        same = paired_comparison(books[CASES[0],CAPITALS[0]],control["E4M",CAPITALS[0]],days,19)
        self.assertEqual(same["p_upper"],1)
        result = adjudicate(market,books,control,lock)
        p = result["cases"][CASES[-1]][str(CAPITALS[0])]["comparisons"]["E4M"]["p_upper"]
        self.assertAlmostEqual(p*201, round(p*201))
        self.assertIn(result["verdict"], {"ARCHIVE_ONLY","PASS_PIT_QUALITY_OBSERVER_CANDIDATE"})
        self.assertEqual(lock_model(market,locked_inputs),lock)
        no_drawdown = dict(control["E4M",CAPITALS[0]], nav=np.arange(len(days)) + 45_000_000)
        self.assertIsNone(paired_comparison(no_drawdown,no_drawdown,days,19)["p_upper"])
        self.assertAlmostEqual(weighted_rank_ic(np.arange(5), np.arange(5), np.arange(1,6)), 1)

    def test_study_persists_is_lock_before_single_oos_read(self):
        with TemporaryDirectory() as directory:
            repo = Path(directory)
            out = repo / study.REPORT
            lock_path = out / "phase25_is_lock.json"
            calls = []

            def read(_conn, _market, begin, end):
                calls.append((begin, end))
                self.assertEqual(lock_path.is_file(), (begin, end) == SPANS["OOS"])
                return {len(calls): {"fcf_yield": np.array([.05])}}

            def models(_market, _industries, frames, span):
                self.assertEqual(len(frames), 1 if span == SPANS["IS"] else 2)
                return ({}, {}, {}, {})

            for name in SCHEMAS:
                path = saved_path(repo, name)
                atomic_parquet(path, pa.table({"fixture": [1]}))
            case = CASES[0]
            with (
                patch.object(study, "verify_frozen_locks", return_value={}),
                patch.object(study, "open_market", return_value=(SimpleNamespace(days=[],coverage={}), ())),
                patch.object(study, "register_phase20"),
                patch.object(study, "register_pit_financials"),
                patch.object(study, "read_frames", side_effect=read),
                patch.object(study, "run_models", side_effect=models),
                patch.object(study, "lock_model", return_value={"winner": case}),
                patch.object(study, "rebuild_signed_baselines", return_value=([],{})),
                patch.object(study, "adjudicate", return_value={"verdict": "ARCHIVE_ONLY", "cases": {}}),
                patch.object(study, "factor_court", return_value=([{"fixture": 1}],[{"fixture": 1}])),
                patch.object(study, "trap_audit", return_value=[{"name": "fixture", "case": case,
                                                                "capital": 450_000, "pnl_change_rmb": 0}]),
            ):
                result = study.run(repo,repo)
                self.assertEqual(calls, [SPANS["IS"],SPANS["OOS"]])
                self.assertEqual(result["market_http_requests"],0)
                self.assertTrue(all((out/name).is_file() for name in study.ARTIFACTS))
                with self.assertRaisesRegex(ValueError, "verdict already recorded"):
                    study.run(repo,repo)

    def test_approved_protected_files_match_main_and_lock(self):
        self.assertEqual(len(verify_frozen_locks(ROOT, exact_lock_bytes=True)),5)
        paths = ["engine.py","offline/engine.js","engine_integrity.json","backend/openapi.json",
                 *[f"backend/openapi_phase{n}.json" for n in range(13,24)],"deploy/requirements-cloud.txt",
                 "backend/requirements-api.txt","docker-compose.yml","reports"]
        # CI can have a shallow clone. Byte locks always run, with the branch
        # comparison available when the main ref is present.
        main = subprocess.run(["git","rev-parse","--verify","origin/main"],cwd=ROOT,capture_output=True)
        if main.returncode == 0:
            changed = subprocess.check_output(
                ["git","diff","--name-only","origin/main...HEAD","--",*paths],cwd=ROOT
            )
            self.assertEqual(changed,b"")

    def test_probe_examines_four_interfaces_in_twelve_requests(self):
        calls = []

        def frame(api, params, fields, label, *, retry):
            calls.append((api,retry))
            d = params.get("period",params.get("start_date"))
            return {"rows": [dict.fromkeys(fields, None) | {"ts_code": A,"report_type": "1","end_date": d,"ann_date": d}]}

        entrance = probe(SimpleNamespace(_frame=frame))
        self.assertEqual(set(entrance),{"income_vip","cashflow_vip","balancesheet_vip","repurchase"})
        self.assertEqual(len(calls),12)
        self.assertTrue(all(not retry for _,retry in calls))
        counter = RequestCounter(lambda r: r, cap=1)
        self.assertEqual(counter("fixture"),"fixture")
        with self.assertRaises(OSError):
            counter("blocked")


if __name__ == "__main__":
    unittest.main()


"""Offline Phase 18B checks for causal features, market mechanics and release evidence."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, redirect_stderr
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from research.pit import pit_csi800_dataset as ds
from research.pit.phase18b_collection_progress import Progress, estimate
from research.v2 import phase18b_muyuan_t as muyuan
from research.v2 import phase18b_muyuan_flow_divergence as divergence
from research.v2.phase18b_csi800_factors import FACTORS, Features18B, composition, quarter_scores
from research.v2.phase18b_csi800_study import apply_published_references, equal_weight, market_for, paired, replay
from scripts.fetch_phase18b_csi800 import (
    BudgetReached, Provider, ProviderFailure, RateLimited, collect_official_notices, collect_terminal, official_document,
)
from scripts import fetch_phase18b_csi800 as collector
from scripts import run_phase18b_muyuan_flow_study as flow_runner
from scripts.run_phase5a_multi_shadow import forbid_http

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "reports/phase18b_csi800_and_muyuan_t/phase18b_manifest.json"
PHASE18A = ROOT / "reports/phase18a_automation_and_vwap/phase18a_manifest.json"


class Offline(TestCase):
    def setUp(self):
        super().setUp()
        self.guard = self.enterContext(forbid_http())
        self.addCleanup(lambda: self.assertEqual(self.guard["attempts"], 0))


def bar(day="2023-08-28", opening="10.00", high="11.00", low="9.00", close="10.00",
        ref="10", dividend="0", split="1", factor="1", tradable=True):
    return muyuan.Bar(day, *map(Decimal, (opening, high, low, close, ref, dividend, split, factor)), tradable)


class MuyuanTests(Offline):
    def test_orders_ignore_today_and_tomorrow_ohlc(self):
        source = [bar((date(2023, 1, 1) + timedelta(days=i)).isoformat()) for i in range(80)]
        altered = source.copy()
        altered[67] = replace(altered[67], high=Decimal(100))
        altered[68] = replace(altered[68], low=Decimal(1), close=Decimal(75))
        for strategy in muyuan.STRATEGIES:
            original = muyuan.orders(source, 67, strategy)
            self.assertTrue(original[0] and original[1])
            self.assertEqual(original, muyuan.orders(altered, 67, strategy))

    def test_economic_floor_and_day_lock(self):
        today = bar()
        book = muyuan.Book(today, muyuan.STANDARD, 1, 0.)
        for _ in range(3):
            self.assertIsNotNone(book.fill(today, "sell", 1080, False, today.limits()))
        self.assertEqual(book.position.shares, book.floor)
        self.assertIsNone(book.fill(today, "sell", 1080, False, today.limits()))
        for _ in range(3):
            self.assertIsNotNone(book.fill(today, "buy", 920, False, today.limits()))
        self.assertEqual(book.position.locked, 3_000)
        with self.assertRaises(AssertionError):
            book.position.sell(today.ordinal, 7_001)
        self.assertEqual(book.position.shares, 10_000)
        self.assertIsNotNone(book.fill(today, "sell", 1080, False, today.limits()))
        self.assertEqual(book.position.locked, 3_000)
        book.start(replace(today, day="2023-08-29"))
        self.assertEqual(book.position.locked, 0)
        self.assertGreaterEqual(book.position.shares, book.floor)

    def test_dual_hit_with_no_gap_or_open_gap_and_exchange_blocks(self):
        today = bar()
        trigger = (950,), (1050,)
        book = muyuan.Book(today, muyuan.STANDARD, 1, 0.)
        _, fills, dual = muyuan.session(book, today, trigger, "conservative")
        self.assertTrue(dual)
        self.assertEqual(fills, [])
        _, opt, dual = muyuan.session(book, today, trigger, "optimistic")
        self.assertTrue(dual)
        self.assertEqual([r["side"] for r in opt], ["sell", "buy"])
        gapped = replace(today, opening=Decimal("10.60"))
        _, fills, dual = muyuan.session(book, gapped, trigger, "conservative")
        self.assertTrue(dual)
        self.assertEqual([(f["side"], f["price_ticks"]) for f in fills], [("sell", 1059)])
        self.assertEqual(muyuan.hits(replace(today, tradable=False), trigger), ((), ()))
        self.assertEqual(muyuan.hits(bar(opening="11", high="11", low="11", close="11"), trigger), ((), ()))

    def test_effective_stamp_and_fifo_distribution_split_to_cent(self):
        first = bar("2023-08-01")
        book = muyuan.Book(first, muyuan.STANDARD, 1, 0.)
        before = bar("2023-08-25", dividend=".333333", split="1.4")
        dividend = book.start(before)
        self.assertEqual(dividend, 333_333)
        self.assertEqual((book.floor, book.target, book.position.shares), (9800, 14000, 14000))
        fill = book.fill(before, "sell", 1001, False, before.limits())
        self.assertEqual((fill["shares"], fill["price_ticks"], fill["commission_cents"],
                          fill["stamp_cents"], fill["dividend_tax_cents"]), (1400, 1000, 500, 1400, 6667))
        after = bar("2023-08-28")
        fill = book.fill(after, "sell", 1001, False, after.limits())
        self.assertEqual(fill["stamp_cents"], 700)
        self.assertEqual(fill["dividend_tax_cents"], 6667)
        self.assertEqual(book.position.shares, 11_200)


class FactorTests(Offline):
    def test_future_financials_and_moneyflow_do_not_change_any_signal(self):
        n, k = 75, 3
        days = tuple((date(2023, 1, 1) + timedelta(days=i)).strftime("%Y%m%d") for i in range(n))
        codes = ("000001.SZ", "000002.SZ", "600000.SH")
        i = 66
        prices = 20 + np.arange(n)[:, None] * .02 + .1 * np.sin(np.arange(n)[:, None] / 3) * np.arange(1, k + 1)
        opened = np.ones((n, k), dtype=bool)
        panel = dict(dates=np.array(days), close=prices, pre_close=np.roll(prices, 1, axis=0), adj_factor=np.ones((n, k)),
                     pe_ttm=prices, dv_ttm=np.full((n, k), 5.), turnover_rate_f=prices / 10, amount=prices * 1000)
        tape = SimpleNamespace(panel=panel, codes=codes, opened=opened,
                               index_close=300 + np.arange(n) / 2 + np.cos(np.arange(n) / 4))
        periods = ds.PERIODS[22:34]
        financial = dict(ts_code=np.repeat(codes, len(periods)), end_date=np.tile(periods, k),
                         visible_after=np.tile((*([days[20]] * (len(periods) - 2)), days[i], days[i+1]), k),
                         q_roe=np.arange(k * len(periods), dtype=float),
                         q_dtprofit=np.arange(k * len(periods), dtype=float) ** 3,
                         q_eps=np.arange(k * len(periods), dtype=float))
        flow = {field: np.full((n, k), j + 1.) for j, field in enumerate(ds.FLOW[2:])}
        original = Features18B(tape, financial, flow, (i, i + 1))
        future = financial["visible_after"] >= days[i]
        for name in ("q_roe", "q_dtprofit", "q_eps"):
            financial[name][future] = 20_000
        flow["buy_elg_amount"][i + 1] = 10_000
        changed = Features18B(tape, financial, flow, (i, i + 1))
        ids = np.arange(k)
        for key in FACTORS:
            np.testing.assert_array_equal(original.at(i, ids)[key], changed.at(i, ids)[key])
        self.assertFalse(np.array_equal(original.at(i + 1, ids)["ROE_PIT_TTM"],
                                        changed.at(i + 1, ids)["ROE_PIT_TTM"]))
        self.assertFalse(np.array_equal(original.at(i + 1, ids)["MF_BIG_NET_20D"],
                                        changed.at(i + 1, ids)["MF_BIG_NET_20D"]))

    def test_insufficient_consecutive_sue_returns_nan_and_uses_eps_fallback(self):
        series = {q: (float(q), float(q ** 3), float(q ** 3)) for q in range(9)}
        roe, sue = quarter_scores(series)
        self.assertEqual(roe, 26.)
        self.assertTrue(np.isfinite(sue))
        self.assertTrue(np.isnan(quarter_scores({q: row for q, row in series.items() if q != 2})[1]))
        series[8] = (8., np.nan, 512.)
        self.assertAlmostEqual(quarter_scores(series)[1], sue)

    def test_original_financial_row_and_conservative_disclosure(self):
        base = {field: "1" for field in ds.FINANCE}
        base.update(ts_code="000001.SZ", end_date="20251231", ann_date="20260301", update_flag="0")
        revised = dict(base, ann_date="20260401", update_flag="1", q_roe="99")
        rows = list(ds.quarter_rows((revised, base), {base["ts_code"]},
                                   {(base["ts_code"], base["end_date"]): "20260305"}))
        self.assertEqual(rows[0][0]["q_roe"], "1")
        self.assertEqual(rows[0][0]["visible_after"], "20260305")
        self.assertEqual(rows[-1][1]["revision_rows"], 1)
        self.assertIsNone(list(ds.quarter_rows((revised,), {base["ts_code"]}, {}))[0][0])

    def test_moneyflow_veto_changes_only_new_candidates(self):
        ids = np.arange(20)
        raw = {f: np.arange(len(ids), dtype=float) for f in FACTORS}
        c = composition(ids, raw)
        self.assertEqual(c["QF_MF_VETO_15"][0], c["QF_BASE"][0])
        self.assertEqual(c["QF_MF_VETO_15"][1], {0, 1, 2})
        self.assertEqual(c["QF_MF_COMPOSITE"][0][0], 19)

    def test_l3_replay_uses_prior_signal_and_limits_pending_buys(self):
        n, k = 8, 2
        days = [(date(2023, 8, 24) + timedelta(days=i)).isoformat() for i in range(n)]
        opening = np.full((n, k), 1000, dtype=int)
        allowed = np.ones((n, k), dtype=bool)
        buyable = allowed.copy()
        buyable[2, 0] = False
        stock = SimpleNamespace(days=days, ordinals=[date.fromisoformat(d).toordinal() for d in days],
                                openmark=opening, marks=opening, buyable=buyable, sellable=allowed,
                                upper=opening + 100, lower=opening - 100, events={}, terminal={},
                                transfer_records={}, transfer_credit={})
        caps = np.full((n, k), 110_000, dtype=int)
        market = market_for(stock, allowed, caps, set())
        base = "QF_BASE"
        schedule = {1: {base: ((0,), set())}, 5: {base: ((1,), set())}}
        book = replay(market, (days[1], days[-1]), 450_000, 1, schedule, base)
        self.assertEqual(book["entries"], [(3, 0)])
        self.assertEqual(book["daily_gross"][1], 0)
        self.assertEqual(book["daily_gross"][2], 100_100)
        self.assertGreater(book["costs"]["liquidity_cap_hits"], 0)
        self.assertGreater(book["costs"]["commission_cents"], 0)
        self.assertGreaterEqual(book["cash"].min(), 0)

    def test_reorganization_reference_marks_preserve_the_resume_trade_quote(self):
        mock = SimpleNamespace(n=5, session=lambda day: 3,
                               events={1: {0: [{"published_reference": 9.07, "resume_date": "20241213"}]}},
                               opened=np.array([[True], [False], [False], [True], [True]]),
                               marks=np.array([[1010], [676], [676], [924], [925]]),
                               refmark=np.array([[1010], [676], [676], [676], [924]]),
                               openmark=np.array([[1010], [676], [676], [899], [920]]))
        apply_published_references(mock)
        np.testing.assert_array_equal(mock.marks[:, 0], [1010, 907, 907, 924, 925])
        np.testing.assert_array_equal(mock.openmark[:, 0], [1010, 907, 907, 899, 920])
        np.testing.assert_array_equal(mock.refmark[:, 0], [1010, 907, 907, 907, 924])

    def test_equal_weight_keeps_record_date_entitlement_until_confirmed_credit(self):
        tape = SimpleNamespace(days=["2015-12-31", "2016-01-04", "2016-01-05", "2016-01-06"], n=4,
                               codes=["A", "B"], marks=np.full((4, 2), 100), events={}, terminal={},
                               transfer_records={1: [(0, "notice")]},
                               transfer_credit={3: [(0, dict(notice_id="notice", per_ten_shares="0.5"))]})
        mask = np.array([[True, False], [False, True], [False, True], [False, True]])
        bench = equal_weight(tape, mask, 450_000)
        np.testing.assert_array_equal(bench["nav"], [45_000_000, 45_000_000, 47_250_000])

    def test_paired_test_dispatches_200_draws(self):
        n = 80
        days = [(date(2023, 1, 1) + timedelta(days=i)).isoformat() for i in range(n)]
        ret = .0015 + .012 * np.sin(np.arange(n))
        a = dict(first=0, end=n, initial=10_000, nav=10_000 * np.cumprod(1 + ret))
        b = dict(a, nav=10_000 * np.cumprod(1 + ret - .0005))
        stats, draws = paired(a, b, days, "cagr_pp")
        self.assertGreater(stats["delta"], 0.)
        self.assertEqual(stats["draws"], stats["valid_draws"])
        self.assertEqual(len(draws), 200)


class DivergenceTests(Offline):
    def test_future_price_and_flow_do_not_change_today_signal(self):
        bar = muyuan.Bar("2015-01-05", *map(Decimal, ("10", "10.2", "9.8", "10.2", "10", "0", "1", "1")), True)
        tomorrow = replace(bar, day="2015-01-06")
        flow = dict.fromkeys(divergence.AMOUNT_FIELDS, "5") | {"sell_elg_amount": "20"}
        tape = {"20150105": flow, "20150106": flow}
        first = divergence.signals([bar, tomorrow], tape)
        later = divergence.signals([bar, replace(tomorrow, close=Decimal("9"))],
                                   dict(tape, **{"20150106": flow | {"buy_elg_amount": "90"}}))
        np.testing.assert_array_equal([x[0] for x in first], [x[0] for x in later])
        self.assertEqual(first[1][0], -15)
        self.assertAlmostEqual(first[2][0], -15 / 27.5)
        self.assertNotEqual(first[1][1], later[1][1])

    def test_placebo_disjoint_and_uses_same_return_strata(self):
        moves = np.array([.008, .012, .018, .025, .04, .045])
        amount = np.array([-2, 1, -1, 1, -1, 1])
        returns = np.array([-.02, .02, -.01, .01, -.03, .03])
        a, b = divergence.cohorts(moves, amount, amount / 10, .005, "AMOUNT_SIGN")
        self.assertFalse((a & b).any())
        strata = divergence.match(moves, returns, a, b)
        result = divergence.inference(returns, strata, np.ones((8, len(returns))), 1)
        self.assertEqual([k for k, _, _ in strata], [0, 1, 2])
        self.assertEqual((result["matched_a_n"], result["matched_b_n"]), (3, 3))
        self.assertAlmostEqual(result["matched_diff_pp"], -4)
        self.assertEqual(result["matched_a_prob_down_pct"], 100)

    def test_default_entry_point_forbids_http_with_missing_local_data(self):
        root = self.enterContext(TemporaryDirectory())
        with patch.object(flow_runner, "fetch", side_effect=AssertionError("network entry selected")), redirect_stderr(StringIO()):
            self.assertEqual(flow_runner.main(["--data", root, "--output", root]), 2)


class CollectorTests(Offline):
    def setUp(self):
        super().setUp()
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.endpoint = "https://example.invalid/tushare"
        self.token = "phase18b-synthetic-value"
        self.enterContext(patch.dict("os.environ", TUSHARE_HTTP_URL=self.endpoint, TUSHARE_TOKEN=self.token))
        self.archive = ds.Archive(self.root)
        self.clock = 0.
        self.dispatch = []

    def pause(self, duration):
        self.clock += duration

    @contextmanager
    def transport(self, request, **kwargs):
        payload = json.loads(request.data)
        self.assertEqual(payload["token"], self.token)
        lo, hi = map(payload["params"].__getitem__, ("start_date", "end_date"))
        self.dispatch.append(self.clock)
        fields = payload["fields"].split(",")
        items = [["000001.SZ", lo], ["000001.SZ", hi]] if lo != hi else [["000001.SZ", lo]]
        yield BytesIO(json.dumps(dict(code=0, data=dict(fields=fields, items=items))).encode())

    def provider(self, budget, transport=None):
        return Provider(self.archive, self.root, budget, 1.15, transport=transport or self.transport,
                        clock=lambda: self.clock, pause=self.pause)

    def test_reorganization_reference_can_change_without_holder_shares(self):
        code = "002219.SZ"
        sessions = ["20220620", "20220621", "20220622", "20220623"]
        row = dict.fromkeys(ds.pit.APIS["dividend"], "") | dict(ts_code=code, div_proc="实施",
                                                               record_date="20220622")
        frames = {
            "dividend": [row],
            "daily": [dict(trade_date="20220621", close="3.40"),
                      dict(trade_date="20220623", open="2.61", pre_close="2.49")],
            "stk_limit": [dict(trade_date="20220623", pre_close="2.49")],
            "adj_factor": [dict(trade_date="20220621", adj_factor="16.2335"),
                           dict(trade_date="20220623", adj_factor="22.1662")],
        }
        evidence = dict(ts_code=code, documents=[], holder_announcement="20220620", record_date="20220622",
                        event_date="20220623", reference_announcement="20220622", resume_date="20220623",
                        last_open="20220621", last_close="3.40", reference_price="2.49", share_date=None,
                        eligible_old_shares=1865236430, holder_bonus_shares=0,
                        vendor_row_sha256=[ds.pit.digest(ds.pit.csv_bytes(ds.pit.APIS["dividend"], [row]))],
                        official_formula=dict(total_shares_before=1865236430, capital_terms_rmb=["1793827700.21"],
                                              conversion_shares=[1398927323]))
        with patch.object(ds.reorg, "verified_documents", return_value={}):
            event, _ = ds.reorg.normalize(frames, evidence, sessions, self.root)
        self.assertEqual(float(event["reference_price"]), 2.49)
        self.assertEqual(event["bonus_per_share"], 0)
        self.assertEqual(frames["daily"][-1]["open"], "2.61")
        self.assertEqual(frames["dividend"], [])

    def test_performance_compensation_cannot_be_omitted_during_membership(self):
        sessions = ["20180424", "20180719", "20181017", "20181018"]
        row = dict.fromkeys(ds.pit.APIS["dividend"], "") | dict(
            ts_code="002192.SZ", div_proc="实施", record_date="20180424", imp_ann_date="20180719",
            pay_date="20181017", cash_div_tax="0.20737")
        identity = ds.pit.digest(ds.pit.csv_bytes(ds.pit.APIS["dividend"], [row]))
        payment = dict(record_date="20180424", implementation_date="20180719", pay_date="20181017",
                       cash_per_share="0.20737", vendor_row_sha256=[identity])
        terms = dict(ts_code=row["ts_code"], documents=[], payments=[payment])
        frames = {"dividend": [row]}
        with patch.object(ds.reorg, "verified_documents", return_value={}):
            with self.assertRaises(ds.pit.Invalid):
                ds.reorg.isolate_pre_membership_compensation(frames, terms, sessions, "20181017", self.root)
            self.assertEqual(frames["dividend"], [row])
            ds.reorg.isolate_pre_membership_compensation(frames, terms, sessions, "20181018", self.root)
        self.assertEqual(frames["dividend"], [])

    def test_documented_initial_suspension_preserves_no_limit_resumption_prices(self):
        code = "002506.SZ"
        sessions = ["20150810", "20150811", "20150812", "20150813"]
        resume = dict(ts_code=code, trade_date="20150812", pre_close="1.22", up_limit="1.34", down_limit="1.10")
        identity = ds.pit.digest(ds.pit.csv_bytes(ds.pit.APIS["stk_limit"], [resume]))
        terms = dict(ts_code=code, documents=[], suspended_from="20140528", resume_announcement="20150805",
                     resume_date="20150812", resume_reference="1.22", unlimited_vendor_row_sha256=identity)
        daily = dict(trade_date="20150812", open="10.98", pre_close="1.22")
        frames = {"daily": [daily], "stk_limit": [resume], "suspend_d": []}
        with patch.object(ds.reorg, "verified_documents", return_value={}):
            added, _ = ds.reorg.restore_initial_suspension(dict(ts_code=code, list_date="20101118"),
                frames, terms, sessions, "20150813", self.root)
        self.assertEqual(added, sessions[:2])
        self.assertEqual(frames["daily"], [daily])
        self.assertEqual(frames["stk_limit"], [dict(resume, up_limit="", down_limit="")])
        self.assertEqual(resume["up_limit"], "1.34")

    def test_dated_split_throttle_budget_and_receipt_resume(self):
        fields = ("ts_code", "trade_date")
        args = dict(start_date="20230101", end_date="20230102", ts_code="000001.SZ")
        with patch.dict(ds.CAPS, moneyflow=2):
            first = self.provider(2)
            with self.assertRaises(BudgetReached):
                ds.dated(first.get, "moneyflow", args, fields)
            self.assertEqual(first.requests, 2)
            second = self.provider(1)
            rows = ds.dated(second.get, "moneyflow", args, fields)
            self.assertEqual([r["trade_date"] for r in rows], ["20230101", "20230102"])
            self.assertEqual(second.requests, 1)
            cached = self.provider(0)
            self.assertEqual(ds.dated(cached.get, "moneyflow", args, fields), rows)
            self.assertEqual(cached.requests, 0)
        self.assertGreaterEqual(self.dispatch[1] - self.dispatch[0], 1.15)
        self.assertEqual(len(list(self.archive.root.rglob("*.receipt.json"))), 3)
        for path in self.archive.root.rglob("*.*"):
            payload = gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()
            self.assertNotIn(self.token.encode(), payload)
            self.assertNotIn(self.endpoint.encode(), payload)

    def test_stock_workers_share_dispatch_interval_and_hard_budget(self):
        def query(i):
            try:
                return provider.get("moneyflow", dict(start_date="20230101", end_date="20230101",
                                                      ts_code=f"{i:06d}.SZ"), ("ts_code", "trade_date"))
            except BudgetReached:
                return None

        provider = self.provider(5)
        with ThreadPoolExecutor(4) as workers:
            outcomes = list(workers.map(query, range(10)))
        self.assertEqual(sum(result is not None for result in outcomes), 5)
        self.assertEqual(provider.requests, 5)
        self.assertEqual(len(self.dispatch), 5)
        self.assertGreaterEqual(provider.minimum, 1.15)

    def test_gateway_429_stops_fresh_dispatch_and_exposes_retry_after(self):
        @contextmanager
        def throttle(request, **kwargs):
            response = BytesIO(b'{"code":429,"msg":"provider text not used"}')
            response.headers = {"Retry-After": "120"}
            yield response

        provider = self.provider(10, throttle)
        for code in ("000001.SZ", "000002.SZ"):
            with self.assertRaises(RateLimited) as error:
                provider.get("moneyflow", {"ts_code": code}, ("ts_code",))
            self.assertEqual(error.exception.retry_after, 120)
        self.assertEqual(provider.requests, 1)
        self.assertFalse(self.archive.root.exists())

    def test_official_notices_use_shared_budget_without_market_credentials(self):
        @contextmanager
        def official(request, **kwargs):
            wire = request.data or b""
            self.assertNotIn(self.token.encode(), wire)
            if request.full_url.endswith("/szse_stock.json"):
                reply = {"stockList": [{"code": "000155", "orgId": "sample"}]}
            elif request.full_url.endswith("/query"):
                reply = dict(totalAnnouncement=1, totalpages=1, announcements=[
                    dict(secCode="000155", adjunctUrl="finalpage/2016-12-10/12.PDF", announcementTitle="转增公告")])
            else:
                yield BytesIO(b"%PDF-1.4 fixture")
                return
            yield BytesIO(json.dumps(reply).encode())

        provider = self.provider(3, official)
        queue = [dict(code="000155", start="2016-12-01", end="2016-12-31", term="转增", titles=["转增"])]
        self.assertEqual(collect_official_notices(provider, self.root, queue), 1)
        self.assertEqual(collect_official_notices(provider, self.root, queue), 1)
        self.assertEqual(provider.requests, 3)
        self.assertGreaterEqual(provider.minimum, 1.15)
        with self.assertRaises(ds.pit.Invalid):
            official_document(provider, self.root, "https://example.invalid/file")
        self.assertEqual(provider.requests, 3)

    def test_financial_full_page_fetches_the_next_offset(self):
        period = "20251231"
        first = [dict.fromkeys(ds.FINANCE, "") | {"end_date": period, "ts_code": f"{symbol:06d}.SZ"}
                 for symbol in range(3)]
        calls = []

        def fixture(api, params, fields):
            calls.append(params.get("offset", 0))
            return (first[2:] if params.get("offset") == 2 else first[:2]), False

        self.assertEqual(ds.CAPS["fina_indicator_vip"], 12000)
        with patch.dict(ds.CAPS, fina_indicator_vip=2):
            self.assertEqual(ds.finance_period(fixture, period), first)
        self.assertEqual(calls, [0, 2])

    def test_unpublished_terminal_month_is_audited_without_pool_backfill(self):
        dates = ["20261030", "20261102", "20261120"]
        prior = [dict(index_code=ds.CSI500, trade_date="20261030", con_code=f"{symbol:06d}.SZ", weight=".2")
                 for symbol in range(500)]
        prior[-1]["con_code"] = "688001.SH"

        def fixture(api, params, fields):
            return (prior if params["start_date"] == "20261001" else []), False

        with self.assertRaises(ds.pit.Invalid):
            ds.membership_rows(fixture, dates)
        rows, audit = ds.membership_rows(fixture, dates, allow_unpublished_terminal=True)
        self.assertEqual(len(rows), 499)
        self.assertEqual(audit["202610"]["excluded_star"], 1)
        self.assertEqual(audit["202611"]["status"], "unpublished")
        self.assertEqual({r["effective_from_date"] for r in rows}, {"20261102"})

    def test_terminal_fetch_is_opt_in_and_empty_is_warning(self):
        days = ["20261030", "20261102", "20261120"]
        calls = []

        def get(api, params, fields, *, refresh_empty):
            calls.append((api, params, refresh_empty))
            return [], False

        warnings = []
        provider = SimpleNamespace(get=get)
        collect_terminal(provider, days, warnings)
        self.assertEqual((calls, warnings), ([], []))
        collect_terminal(provider, days, warnings, include=True)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][1]["start_date"], "20261101")
        self.assertFalse(warnings[0]["terminal_month_snapshot_available"])

    def test_progress_cold_start_rolling_rate_budget_stop_and_completion(self):
        progress = Progress(self.root, previous=1200, budget=10, interval=1.25)
        progress.phase(dict(incremental_prices={"000001.SZ": 0, "000002.SZ": 4, "000003.SZ": 8}), stocks=True)
        with redirect_stderr(StringIO()) as stream:
            progress.write()
            cold = json.loads(progress.path.read_bytes())
            for i in range(1, 11):
                progress.dispatch(i, i * 2.)
            progress.mark("incremental_prices", "000002.SZ", True)
            progress.write("request_budget_reached")
            stopped = json.loads(progress.path.read_bytes())
            progress.mark("incremental_prices", "000003.SZ", True)
            progress.write("collection_complete")
        complete = json.loads(progress.path.read_bytes())
        self.assertEqual((cold["batch_seconds"], cold["remaining_seconds"]), (12.5, 15))
        self.assertEqual(stopped["total_dispatched"], 1210)
        self.assertGreater(stopped["average_seconds_per_request"], 1.25)
        self.assertEqual(stopped["batch_seconds"], 0)
        self.assertEqual(stopped["stages"]["incremental_prices"]["remaining"], 1)
        self.assertEqual(complete["remaining_seconds"], 0)
        self.assertIn("[####################]", stream.getvalue())
        self.assertEqual(estimate(0, 0, 0, 1.25)["batch_seconds"], 0)
        self.assertEqual(estimate(3, 0, 0, 1.25)["batch_seconds"], 3.75)
        unlimited = self.provider(0)
        unlimited.get("daily", dict(start_date="20261120", end_date="20261120"), ("ts_code", "trade_date"))
        self.assertEqual(unlimited.requests, 1)

    def test_freeze_panel_verifies_with_empty_november_archive(self):
        days = ["20261030", "20261102", "20261120"]
        csi300, csi500 = "000001.SZ", "000002.SZ"
        codes = [csi300, csi500]
        signed = self.root / "signed"
        signed.mkdir()
        (signed / "pit_manifest.json").write_text("{}", encoding="utf-8")
        source = self.root / ds.EARNINGS
        source.parent.mkdir(parents=True)
        source.write_text("fixture", encoding="utf-8")
        rows = [dict(index_code=ds.pit.INDEX, trade_date=days[0], con_code=csi300, weight="100",
                     effective_from_date=days[1])]
        ds.pit.atomic(signed / "pit_membership_monthly.csv", ds.pit.csv_bytes(ds.pit.MEMBERSHIP, rows))
        catalog = {code: dict.fromkeys(ds.pit.CATALOG, "") | {
            "ts_code": code, "symbol": code[:6], "list_date": "20150101", "market": "主板"} for code in codes}
        ds.pit.atomic(signed / "pit_universe_catalog.csv", ds.pit.csv_bytes(ds.pit.CATALOG, catalog.values()))
        checked = {code: dict(open_days=3, interface_rows={}) for code in codes}
        panel = dict(dates=np.array(days), codes=codes, manifest=dict(stock_checks=checked, calendar_sha256="fixture"),
                     corporate_actions=dict.fromkeys(codes, {}))
        panel.update({f: np.ones((3, 2)) for fields in ds.pit.PANEL_FIELDS.values() for f in fields})
        panel.update({flag: np.ones((3, 2), dtype=bool) for flag in ds.pit.PANEL_FLAGS})

        def save(api, params, fields, rows):
            self.archive.write(api, params, fields, dict(fields=list(fields), items=rows), "fixture", ())

        prior = [[ds.CSI500, days[0], csi500, ".2"]]
        prior += [[ds.CSI500, days[0], f"{688000+i}.SH", ".2"] for i in range(1, 500)]
        month, terminal = tuple(ds.month_requests(days))
        save("index_weight", month[-1], ds.pit.WEIGHT, prior)
        period = "20260930"
        save("fina_indicator_vip", {"period": period}, ds.FINANCE,
             [[c, "20261028", period, *([1] * 7), "0"] for c in codes])
        for code in codes:
            save("moneyflow", ds.pit.stock_request("moneyflow", catalog[code], days), ds.FLOW,
                 [[code, d, *([1] * 9)] for d in days])
        references = {(c, period): "20261028" for c in codes}
        with (patch.object(ds.pit, "market_days", return_value=days),
              patch.object(ds.pit, "load_pit_snapshot", return_value=panel),
              patch.object(ds, "PERIODS", (period,)),
              patch.object(ds, "phase13_dates", return_value=references)):
            coverage = ds.compile_dataset(self.root, self.root, signed)
            self.assertEqual(coverage["memberships"]["csi500_months"]["202611"]["status"], "not_collected")
            save("index_weight", terminal[-1], ds.pit.WEIGHT, [])
            coverage = ds.compile_dataset(self.root, self.root, signed)
        self.assertEqual(coverage["memberships"]["effective_complete"], 1)
        self.assertFalse(coverage["memberships"]["terminal_snapshot_available"])
        self.assertEqual(ds.verify(self.root / "compiled", verify_receipts=True)["status"], "verified")
        with np.load(self.root / "compiled" / ds.PANEL, allow_pickle=False) as compiled:
            np.testing.assert_array_equal(compiled["is_csi500_pit"][-1], [False, True])
            np.testing.assert_array_equal(compiled["is_csi800_pit"][-1], [True, True])
        self.archive.paths("index_weight", month[-1], ds.pit.WEIGHT)[1].unlink()
        with patch.object(ds.pit, "market_days", return_value=days), redirect_stderr(StringIO()):
            self.assertEqual(collector.main(["--compile", "--output", str(self.root), "--signed", str(signed)]), 2)

    def test_signed_disclosure_pages_extend_only_audited_dates(self):
        from scripts.fetch_phase13_earnings_dates import FIELDS, LIMIT

        folder = self.root / "raw" / "phase13_disclosure_date"
        folder.mkdir(parents=True)
        compiled = self.root / ds.EARNINGS
        compiled.parent.mkdir(parents=True)
        symbol, end, actual = "000002.SZ", "20260930", "20261028"
        body = gzip.compress(json.dumps(dict(code=0, data=dict(fields=list(FIELDS),
            items=[[symbol, actual, end, actual, actual, None]]))).encode(), mtime=0)
        payload = folder / "page.json.gz"
        payload.write_bytes(body)
        marker = folder / "page.receipt.json"
        ds.pit.write_json(marker, dict(api="disclosure_date", http_status=200,
            params=dict(end_date=end, offset=0, limit=LIMIT), response=payload.name, compressed_sha256=sha256(body).hexdigest()))
        ds.pit.write_json(compiled.with_name("pit_earnings_audit.json"), dict(completed_periods=[end], raw_rows=1,
            receipt_sha256={marker.name: sha256(marker.read_bytes()).hexdigest()}))
        observed, evidence = ds.signed_disclosures(self.root, self.root, {symbol}, {})
        self.assertEqual(observed, {(symbol, end): actual})
        self.assertEqual(len(evidence), 2)
        payload.write_bytes(body + b"x")
        with self.assertRaisesRegex(ds.pit.Invalid, "摘要不符"):
            ds.signed_disclosures(self.root, self.root, {symbol}, {})

    def test_early_disclosure_uses_report_period_and_preserves_next_day_availability(self):
        period, symbol = "20140331", "000155.SZ"
        first = dict.fromkeys(ds.DISCLOSURE_FIELDS, "") | dict(ts_code=symbol, end_date=period,
                                                               actual_date="20140430")
        query = []

        def get(api, params, fields):
            query.append((api, params, fields))
            return [first], False

        rows = ds.early_disclosure_period(get, period)
        published = ds.early_disclosure_dates(rows, {symbol})
        initial = dict.fromkeys(ds.FINANCE, "") | dict(ts_code=symbol, end_date=period, ann_date="20140429",
                                                       update_flag="0")
        self.assertEqual(published, {(symbol, period): "20140430"})
        self.assertEqual(ds.statement_targets([initial], {symbol}, published), [])
        canonical, _ = next(ds.quarter_rows([initial], {symbol}, published))
        self.assertEqual(canonical["visible_after"], "20140430")
        self.assertEqual(query, [("disclosure_date", dict(end_date=period, limit=3000, offset=0), ds.DISCLOSURE_FIELDS)])

    def test_verified_symbol_alias_only_restores_dates_before_the_change(self):
        item = dict(ts_code="001914.SZ", list_date="19940928")
        days = ["20191212", "20191213", "20191216", "20191217"]
        spec = dict(ts_code=item["ts_code"], previous_ts_code="000043.SZ",
                    effective_date="20191216", announcement_date="20191216", documents=[])
        old = dict(ts_code=spec["previous_ts_code"], trade_date="20191213", pre_close="10",
                   up_limit="11", down_limit="9")
        current = dict(old, ts_code=item["ts_code"], trade_date="20191216")
        seen = []

        def get(api, params, fields):
            seen.append(params)
            return [old], False

        frames = {"stk_limit": [current], "daily": [dict(trade_date="20191213", pre_close="10")]}
        audit = []
        with patch.object(ds.reorg, "verified_documents", return_value={"fixture": "sha"}):
            ds.supplement_alias_limits(get, item, days, spec, self.root, frames, audit)
            with self.assertRaises(ds.pit.Invalid):
                ds.alias_limit_request(item, days, dict(spec, announcement_date="20191217"), self.root)
        self.assertEqual(seen, [dict(ts_code="000043.SZ", start_date="20191212", end_date="20191213")])
        self.assertEqual(frames["stk_limit"], [current, dict(old, ts_code=item["ts_code"])])
        self.assertEqual(audit[0]["rule"], "VERIFIED_PHASE18B_SYMBOL_ALIAS")

    def test_echoed_credentials_and_disallowed_api_fail_before_persistence(self):
        @contextmanager
        def echo(request, **kwargs):
            yield BytesIO(json.dumps(dict(code=0, data=dict(fields=["ts_code"], items=[[self.token]]))).encode())
        provider = self.provider(2, echo)
        with self.assertRaises(ProviderFailure) as result:
            provider.get("moneyflow", {}, ("ts_code",))
        self.assertNotIn(self.token, str(result.exception))
        self.assertNotIn(self.endpoint, str(result.exception))
        self.assertFalse(self.archive.root.exists())
        with self.assertRaises(ds.pit.Invalid):
            provider.get("stk_mins", {}, ("ts_code",))
        self.assertEqual(provider.requests, 1)
        self.assertEqual(self.guard["attempts"], 0)


class FinalConflictsTests(Offline):
    def fixture(self, code, day, following, close, factor):
        bar = dict(ts_code=code, open=close, high=close, low=close, close=close, pre_close=close)
        return {
            "daily": [dict(bar, trade_date=d) for d in (day, following)],
            "stk_limit": [dict(ts_code=code, trade_date=following, pre_close=close)],
            "adj_factor": [dict(ts_code=code, trade_date=d, adj_factor=factor) for d in (day, following)],
        }

    def test_sse_close_replaces_exact_valuation_row_and_rejects_tampering(self):
        from urllib.parse import urlencode

        code, day, following = "601801.SH", "20201023", "20201026"
        frames = self.fixture(code, day, following, "5.32", "2.3451")
        wrong = dict.fromkeys(ds.pit.APIS["daily_basic"], "") | dict(ts_code=code, trade_date=day, close="5.33")
        frames["daily_basic"] = [wrong]
        fields = ds.final_conflicts.QUOTE_FIELDS
        query = urlencode(dict(begin=day, end=following, select=",".join(fields)))
        url = f"https://yunhq.sse.com.cn:32042/v1/sh1/dayk/601801?{query}"
        with TemporaryDirectory() as directory:
            raw = Path(directory)
            quote = raw / "official_quotes" / "601801-20201023.json"
            data = json.dumps(dict(code="601801", kline=[[int(d), *([5.32] * 4), 100, 532]
                                                               for d in (day, following)])).encode()
            digest = ds.pit.digest(data)
            ds.pit.atomic(quote, data)
            ds.pit.write_json(quote.with_suffix(".receipt.json"),
                              dict(url=url, file=quote.name, sha256=digest, fields=fields, code="601801"))
            spec = dict(ts_code=code, trade_date=day, next_open=following, daily_close="5.32", daily_basic_close="5.33",
                        next_daily_pre_close="5.32", next_limit_pre_close="5.32", unchanged_adj_factor="2.3451",
                        daily_basic_row_sha256=ds.pit.digest(ds.pit.csv_bytes(ds.pit.APIS["daily_basic"], [wrong])),
                        document=dict(url=url, file=quote.name, sha256=digest))
            self.assertEqual(len(ds.final_conflicts.reconcile_close(frames, spec, raw)), 2)
            self.assertEqual(frames["daily_basic"][0]["close"], "5.32")
            self.assertEqual(wrong["close"], "5.33")
            frames["daily_basic"] = [dict(wrong, dv_ttm="1.5")]
            with self.assertRaisesRegex(ds.pit.Invalid, "精确匹配"):
                ds.final_conflicts.reconcile_close(frames, spec, raw)
            quote.write_bytes(data + b" ")
            with self.assertRaisesRegex(ds.pit.Invalid, "摘要"):
                ds.final_conflicts.reconcile_close(frames, spec, raw)

    def test_reorganization_without_holder_grant_preserves_reference(self):
        specs, _ = ds.reorg.load_evidence(ROOT)
        original_rows = {
            "600399.SH": ("20181221", "20181228", "0.517", "20181122", "20181106", "3.4408"),
            "601005.SH": ("20171223", "20171227", "1.15", "20171118", "20171102", "1.0505"),
        }
        for code, (notice, listed, conversion, announcement, period, factor) in original_rows.items():
            with self.subTest(code=code), patch.object(ds.reorg, "verified_documents", return_value={"fixture": "sha"}):
                spec = specs[code]
                past, record, ex, resume = (spec[k] for k in ("last_open", "record_date", "event_date", "resume_date"))
                frames = self.fixture(code, past, resume, spec["reference_price"], factor)
                frames["adj_factor"].append(dict(ts_code=code, trade_date=ex, adj_factor=factor))
                vendor = dict(ts_code=code, div_proc="实施", ex_date=ex, record_date=record, pay_date="",
                              imp_ann_date=notice, div_listdate=listed, cash_div_tax="", stk_bo_rate="",
                              stk_co_rate=conversion, ann_date=announcement, end_date=period)
                frames["dividend"] = [vendor]
                self.assertGreater(Decimal(conversion), 0)
                event, _ = ds.reorg.normalize(frames, spec, [past, record, ex, resume], Path("."))
                self.assertEqual(event["bonus_per_share"], 0)
                self.assertEqual(event["reference_price"], Decimal(spec["last_close"]))
                self.assertEqual(frames["dividend"], [])
                frames["dividend"] = [dict(vendor, stk_co_rate="0")]
                with self.assertRaisesRegex(ds.pit.Invalid, "精确匹配"):
                    ds.reorg.normalize(frames, spec, [past, record, ex, resume], Path("."))

    def test_holder_transfer_requires_pre_membership_and_keeps_other_actions(self):
        _, transfers, _ = ds.final_conflicts.load(ROOT)
        spec = transfers["600537.SH"]
        day, following, effective = spec["transfer_date"], spec["first_tradable"], spec["first_effective"]
        days = ["20150105", day, following, "20150130", effective]
        frames = self.fixture("600537.SH", day, following, "15.02", "2.0967")
        transfer = dict(ts_code="600537.SH", div_proc="实施", ex_date="", record_date="20141204", pay_date="",
                        imp_ann_date="20150129", div_listdate="20150129", cash_div_tax="0.0",
                        stk_bo_rate="0.1", stk_co_rate="", ann_date="20130427", end_date="20130427")
        ordinary = dict(transfer, ex_date="20150601")
        frames["dividend"] = [transfer, ordinary]
        with patch.object(ds.reorg, "verified_documents", return_value={"fixture": "sha"}):
            with self.assertRaisesRegex(ds.pit.Invalid, "首个可持有日"):
                ds.final_conflicts.isolate_transfer(frames, spec, days, following, Path("."))
            ds.final_conflicts.isolate_transfer(frames, spec, days, effective, Path("."))
        self.assertEqual(frames["dividend"], [ordinary])


class ReleaseTests(Offline):
    def test_inherited_protection_before_and_after(self):
        report = json.loads(RELEASE.read_bytes())
        inherited = json.loads(PHASE18A.read_bytes())
        self.assertEqual(len(inherited["after"]), 420)
        self.assertEqual(report["before"], report["after"])
        self.assertEqual(report["protected_paths"], len(report["before"]))
        self.assertGreaterEqual(report["protected_paths"], 420)
        for path, digest in inherited["after"].items():
            self.assertEqual(report["before"][path], digest, path)
        for path, digest in report["after"].items():
            with self.subTest(path=path):
                self.assertEqual(sha256((ROOT / path).read_bytes()).hexdigest(), digest)

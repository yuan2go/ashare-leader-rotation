"""Causal study, execution, and signed-data regression tests."""

from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
import json
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from research.v2 import phase18c_top_bottom_study as study
from scripts import probe_phase18c_industry_feeds as industry
from scripts import run_phase18c_top_bottom_study as runner
from scripts.run_phase5a_multi_shadow import forbid_http
from tushare_client import TushareClient


class Phase18CTests(TestCase):
    def setUp(self):
        self.network = self.enterContext(forbid_http())
        self.addCleanup(lambda: self.assertEqual(self.network["attempts"], 0))

    def test_future_quotes_and_flow_cannot_change_prefix_signals_or_fills(self):
        tape = study.load_muyuan(runner.ROOT / runner.LEGACY)
        cutoff = 1400
        actual_ratio = np.linspace(-.1, .1, len(tape.days))
        changed_ratio = actual_ratio.copy()
        changed_ratio[cutoff + 1:] *= -3
        altered = {}
        for field in ("opening", "high", "low", "close", "ref", "volume", "factor"):
            values = getattr(tape, field).copy()
            values[cutoff + 1:] *= 1.8
            altered[field] = values
        changed = replace(tape, **altered)
        orig, stats = study.features(tape, actual_ratio)
        edit, moved = study.features(changed, changed_ratio)
        self.assertEqual(set(orig), set(edit))
        for key in orig:
            np.testing.assert_array_equal(orig[key][:cutoff + 1], edit[key][:cutoff + 1], err_msg=key)
        for key in stats:
            np.testing.assert_equal(stats[key][:cutoff + 1], moved[key][:cutoff + 1], err_msg=key)
        for key in study.TOPS:
            base, variant = study.replay(tape, orig, key), study.replay(changed, edit, key)
            np.testing.assert_array_equal(base["nav"][:cutoff + 1], variant["nav"][:cutoff + 1], err_msg=key)
            day = tape.days[cutoff]
            self.assertEqual([r for r in base["trades"] if r["day"] <= day],
                             [r for r in variant["trades"] if r["day"] <= day])

    def test_next_open_forward_return_and_strict_split_boundary(self):
        dates = np.asarray([(date(2023, 1, 14) + timedelta(days=i)).isoformat() for i in range(32)])
        closes = np.arange(100., 132.)
        openings = closes - 10
        ones = np.ones(len(dates))
        tape = study.Tape(dates, openings, closes + 2, openings - 2, closes, closes, ones, ones,
                          ones.astype(bool))
        self.assertAlmostEqual(study.forward(tape, 5)[0], 105 / 91 - 1)
        signals = {study.TOP_LEFT: ones.astype(bool)}
        rows = study.event_rows("002714.SZ", tape, signals)
        by_key = {(r["window"], r["horizon"]): r for r in rows}
        self.assertEqual(by_key["IS", 5]["n"], 2)
        self.assertEqual(by_key["IS", 10]["n"], 0)
        self.assertEqual(by_key["OOS", 20]["n"], 5)
        halted = tape.opened.copy()
        halted[1] = False
        self.assertTrue(np.isnan(study.forward(replace(tape, opened=halted), 5)[0]))

    def test_fifo_tax_20_10_0_and_split_preserve_distribution_basis(self):
        ex = date(2023, 8, 25).toordinal()
        book = study.Book(10, ex - 366)
        book.position.buy(ex - 365, 100)
        book.position.buy(ex - 30, 100)
        old = book.cash
        book.start(ex, Decimal("0.5"), Decimal("1.5"))
        self.assertEqual(book.cash - old, 510_000)
        self.assertEqual(book.target(7000), 10_500)
        self.assertEqual(book.position.shares, 15_300)
        self.assertEqual(book.position.sell(ex, 15_150), 500)
        self.assertEqual(book.position.sell(ex, 150), 1_000)

    def test_t_plus_1_with_open_limits_stamp_switch_and_slippage(self):
        for day, stamp in (("2023-08-25", 2997), ("2023-08-28", 1499)):
            with self.subTest(day=day):
                ordinal = date.fromisoformat(day).toordinal()
                book = study.Book(10, ordinal - 400)
                self.assertIsNone(book.move(day, ordinal, 9, 10, 7000))
                self.assertIsNone(book.move(day, ordinal, 11, 10, 7000))
                sale = book.move(day, ordinal, 10, 10, 7000)
                self.assertEqual((sale["shares"], sale["holding"], sale["stamp_cents"], sale["slippage_cents"]),
                                 (3000, 7000, stamp, 3000))
                book.move(day, ordinal, 10, 10, 10000)
                self.assertEqual(book.position.locked, 3000)
                sale = book.move(day, ordinal, 10, 10, 0)
                self.assertEqual((sale["shares"], sale["holding"]), (7000, 3000))
                self.assertIsNone(book.move(day, ordinal, 10, 10, 0))
                book.start(ordinal + 1, Decimal(0), Decimal(1))
                self.assertEqual(book.move(day, ordinal + 1, 10, 10, 0)["shares"], 3000)

    def test_cross_stock_anchor_ignores_future_panel_and_static_classification(self):
        codes = [f"600{i:03d}.SH" for i in range(21)]
        caps = np.vstack([np.arange(21, 0, -1, dtype=float), np.arange(21, dtype=float)])
        flags = np.ones(caps.shape, dtype=bool)
        flags[0, 0] = False
        snapshot = dict(dates=np.asarray(["20151231", "20160104"]), codes=codes,
                        circ_mv=caps, is_csi300_pit=flags, is_open=np.ones(caps.shape, dtype=bool))
        catalog = [dict(ts_code=code, list_date="20000101", name=code, industry_clean="Sector") for code in codes]
        selected = study.select_cohort(snapshot, catalog)
        self.assertEqual([r[0] for r in selected], codes[1::2])
        snapshot["circ_mv"][1] *= -999
        snapshot["is_csi300_pit"][1] = False
        self.assertEqual(study.select_cohort(snapshot, catalog), selected)

    def test_cross_stock_counts_insufficient_labels_against_fixed_ten(self):
        bottom = study.BOTTOMS[0]
        rows = [dict(signal=signal, window=window, horizon=10, n=5 if i < testable else 4,
                     excess_mean_pp=value) for signal, testable, value in ((study.TOP_LEFT, 6, -1.5), (bottom, 5, 2.5))
                for window in ("IS", "OOS") for i in range(10)]
        result = study.generalization(rows, bottom)
        self.assertEqual(result[study.TOP_LEFT]["OOS"], dict(testable=6, expected_direction=6,
                         median_excess_pp=-1.5, passes=True))
        self.assertEqual(result[bottom]["OOS"], dict(testable=5, expected_direction=5,
                         median_excess_pp=2.5, passes=False))

    def test_protection_and_deliverables_verify_from_disk(self):
        manifest = json.loads((runner.REPORT / runner.MANIFEST).read_bytes())
        self.assertGreaterEqual(manifest["protected_paths"], 420)
        self.assertEqual(manifest["before"], runner.protected_baseline())
        self.assertEqual(manifest["before"], manifest["after"])
        self.assertEqual(runner.check_protected(manifest["before"]), manifest["after"])
        self.assertEqual(manifest["market_http_requests"], 0)
        for name, expected in manifest["artifacts_sha256"].items():
            self.assertEqual(runner.sha(runner.REPORT / name), expected)

    def test_probe_mock_throttle_permission_and_sensitive_response_rejection(self):
        sent = []
        clock = [0.]
        dummy = "mock-" + "only"
        payloads = iter([
            {"code": 0, "data": {"fields": ["symbol", "trade_date", "vol"], "items": [["CU.SHF", "20261120", 12]]}},
            {"code": -2000, "msg": "该接口没有权限"},
            {"code": 0, "data": {"fields": ["symbol"], "items": [[dummy]]}},
        ])

        def transport(request, timeout):
            sent.append(clock[0])
            self.assertEqual(request.get_method(), "POST")
            return BytesIO(json.dumps(next(payloads), ensure_ascii=False).encode())

        def advance(seconds):
            clock[0] += seconds

        with patch("tushare_client.local_settings", return_value={"TUSHARE_HTTP_URL": "https://example.test",
                                                                  "TUSHARE_TOKEN": dummy}):
            probe = industry.Probe(TushareClient(runner.ROOT, transport=transport),
                                   clock=lambda: clock[0], pause=advance)
        params, fields = industry.FEEDS["fut_wsr"]
        valid = probe.send("fut_wsr", params, fields)
        self.assertEqual(valid["product_rows"], {"AL": 0, "CU": 1, "LH": 0})
        self.assertEqual(probe.send("sge_daily", {}, {})["status"], "permission_denied")
        rejected = probe.send("sge_daily", {}, {})
        self.assertEqual(rejected, {"status": "credential_echo_rejected"})
        self.assertEqual(sent, [0., 2., 4.])
        self.assertEqual(probe.requests, 3)

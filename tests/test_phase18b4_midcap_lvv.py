"""Zero-HTTP regression checks for the Phase 18B.4 migration study."""

from datetime import date, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from research.v2 import phase18b4_midcap_lvv as lvv
from research.v2.phase18b_csi800_factors import BIG, MarketFeatures18B, flow_veto
from research.v2.phase18b_csi800_study import market_for, replay
from scripts import run_phase18b4_midcap_lvv as runner
from scripts.run_phase5a_multi_shadow import forbid_http


class MigrationTests(TestCase):
    def setUp(self):
        super().setUp()
        self.guard = self.enterContext(forbid_http())
        self.addCleanup(lambda: self.assertEqual(self.guard["attempts"], 0))

    def test_future_prices_turnover_valuation_and_moneyflow_cannot_change_orders(self):
        n, width, day = 84, 20, 68
        i, j = np.arange(n)[:, None], np.arange(width)[None, :]
        opening = 20 + .03 * i + np.sin(i / (j / 15 + 3))
        panel = dict(adj_factor=np.ones_like(opening), close=opening.copy(), pre_close=opening.copy(),
                     amount=1000 + j + i, pe_ttm=6. + j + i / 100, dv_ttm=.1 * (i + j),
                     turnover_rate_f=.5 + j / 10 + i / 90)
        flow = {f"{side}_{size}_amount": 5. + np.sin(i / 5 + j + k) for k, (side, size) in
                enumerate((side, size) for side in ("buy", "sell") for size in ("sm", "md", "lg", "elg"))}
        opened = np.ones_like(opening, dtype=bool)
        tape = SimpleNamespace(codes=list(map(str, range(width))), opened=opened,
                               index_close=3000 + 20 * np.sin(i[:, 0] / 11), panel=panel)
        before = MarketFeatures18B(tape, flow)
        new_panel = {key: np.vstack((a[:day + 1], a[day + 1:] * 8 + 37)) for key, a in panel.items()}
        new_flow = {key: np.vstack((a[:day + 1], a[day + 1:] * (2 + k))) for k, (key, a) in enumerate(flow.items())}
        index = np.r_[tape.index_close[:day + 1], 15 + tape.index_close[day + 1:] * .5]
        altered = SimpleNamespace(**(vars(tape) | dict(panel=new_panel, index_close=index)))
        changed = MarketFeatures18B(altered, new_flow)
        self.assertEqual(lvv.signal_orders(tape, opened, before, (day,)),
                         lvv.signal_orders(altered, opened, changed, (day,)))
        original = lvv.signal_orders(tape, opened, before, (day,))[day]
        self.assertTrue(all(rank for rank, _ in original.values()))
        for key, val in before.at(day, np.arange(width)).items():
            np.testing.assert_equal(val, changed.at(day, np.arange(width))[key], err_msg=key)

    def test_ep_has_no_dividend_field_dependency(self):
        class PeOnly(dict):
            def __getitem__(self, key):
                if key != "pe_ttm":
                    raise AssertionError("EP may only access the PE field")
                return super().__getitem__(key)

        raw = dict(IVOL_60D=np.zeros(4), LOW_TURN_20D=np.zeros(4))
        panel = PeOnly(pe_ttm=np.array([[8., -1., 16., 4.]]))
        result = lvv.family_orders(panel, 0, np.arange(4), raw, "EP", frozenset({3}))
        self.assertEqual(result["EP_LV_LT"][0], (3, 0, 2))
        self.assertEqual(result["EP_LV_LT_VETO"], ((3, 0, 2), frozenset({3})))

    def test_veto_blocks_new_buys_and_keeps_an_existing_low_flow_stock(self):
        start = date(2026, 1, 5)
        days = [(start + timedelta(days=i)).isoformat() for i in range(5)]
        marks = np.full((5, 20), 1000)
        allowed = np.ones_like(marks, dtype=bool)
        tape = SimpleNamespace(days=days, ordinals=[date.fromisoformat(d).toordinal() for d in days],
                               openmark=marks, marks=marks, buyable=allowed, sellable=allowed,
                               upper=marks + 100, lower=marks - 100, events={}, terminal={},
                               transfer_records={}, transfer_credit={})
        market = market_for(tape, allowed, np.full_like(marks, 45_000_000), set())
        ids = np.arange(20)
        pe = np.full((2, 20), np.nan)
        pe[0, 0] = 5
        pe[1, :4] = [6, 4, 5, 9]
        raw = dict(IVOL_60D=np.zeros(20), LOW_TURN_20D=np.zeros(20), **{BIG: np.arange(20.)})
        veto = flow_veto(ids, raw[BIG])
        self.assertEqual(veto, {0, 1, 2})
        schedule = {0: lvv.family_orders({"pe_ttm": pe}, 0, ids, raw, "EP", frozenset()),
                    1: lvv.family_orders({"pe_ttm": pe}, 1, ids, raw, "EP", veto)}
        book = replay(market, (days[1], days[-1]), 450_000, 2, schedule, "EP_LV_LT_VETO",
                      track_holdings=True)
        self.assertEqual(book["holdings"][:2], [(0,), (0, 3)])
        self.assertEqual(book["entries"], [(1, 0), (2, 3)])

    def test_signed_manifest_is_pinned_before_loading_and_rejects_mutation(self):
        self.assertEqual(runner.PINNED, "b55225859a2c6059472fe30d1a310e651ab4b6f81eebb42602d18ea0c6f89d3f")
        with TemporaryDirectory() as d:
            directory = Path(d)
            path = directory / runner.ds.MANIFEST
            path.write_text("signed test fixture", encoding="utf-8")
            expected = runner.sha256_file(path)
            with patch.object(runner, "PINNED", expected), patch.object(runner.ds, "verify") as verify:
                runner.verified_panel(directory)
                verify.assert_called_once_with(directory)
                path.write_bytes(path.read_bytes() + b" ")
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    runner.verified_panel(directory)
                self.assertEqual(verify.call_count, 1)

    def test_426_protected_hashes_and_study_artifacts(self):
        release = json.loads((runner.OUT / "phase18b4_manifest.json").read_bytes())
        prior = json.loads((runner.PRIOR / "phase18b_manifest.json").read_bytes())
        self.assertEqual(release["protected_paths"], 426)
        self.assertEqual(release["before"], prior["before"])
        self.assertEqual(release["before"], release["after"])
        self.assertEqual(runner.protected_snapshot(runner.ROOT, release["before"]), release["after"])
        self.assertEqual(release["market_http_requests"], 0)
        self.assertEqual(release["compiled_manifest_sha256"], runner.PINNED)
        self.assertEqual({name: runner.sha256_file(runner.OUT / name) for name in runner.OUTPUTS},
                         release["report_sha256"])

    def test_post_hoc_labels_require_all_signed_thresholds(self):
        alpha = dict(delta=.1, p_upper=.05)
        blend = dict(delta=.01, p_upper=.15)
        verdict, gates = lvv.adjudicate(np.float64(.70), np.float64(.74), alpha, blend)
        self.assertEqual(verdict, lvv.SHADOW)
        self.assertEqual(json.loads(json.dumps(gates)), gates)
        self.assertEqual(lvv.adjudicate(.70, .74, alpha, dict(blend, delta=0))[0], lvv.STANDALONE)
        self.assertEqual(lvv.adjudicate(.70, .75, alpha, blend)[0], lvv.ARCHIVE)
        self.assertEqual(lvv.adjudicate(.70, .74, dict(alpha, delta=-.1), blend)[0], lvv.ARCHIVE)

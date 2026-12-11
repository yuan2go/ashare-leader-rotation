import json
import sqlite3
import sys
import unittest
from datetime import datetime, timezone
from email.utils import format_datetime
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from backend.app.config import Settings
from backend.app.services import ops_service, shadow_scheduler as scheduler
from research.pit import forward_session as fs
from scripts import collect_forward_session as collector, sync_paper_portfolios as paper


DAY = "2026-12-08"
FOLLOWING = "2026-12-09"
MEMBER = "000001.SZ"


class ShadowCodeSchedulerTests(unittest.TestCase):
    def setUp(self):
        self.out = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict("os.environ", {
            "PHASE7A_DIR": str(self.out), "PHASE7A_OPS_LOCK": str(self.out / "ops" / "execution.lock"),
            "PHASE7A_API_READ_ONLY": "0", "API_READ_ONLY": "0",
        }))
        self.settings = Settings.from_env()
        self.status = self.settings.ops_lock.parent / scheduler.STATUS
        self.database = sqlite3.connect(self.settings.database)
        self.addCleanup(self.database.close)
        self.database.execute("CREATE TABLE sessions(day TEXT PRIMARY KEY, parts TEXT)")
        self.calendar = ["2026-11-30", "2026-12-04", "2026-12-07", DAY, FOLLOWING, "2026-12-11",
                         "2026-12-14", "2027-01-04"]
        self.commit("2026-12-07")
        self.parts = {"calendar": {"sessions": self.calendar}, "membership": {"codes": [MEMBER]},
                      "stocks_opening": {"rows": {MEMBER: {"status": "open"}}}}
        self.packet = self.out / "daypacks" / DAY / "session.json"
        self.collection = self.out / "collection_status" / f"{DAY}.json"
        self.staged = self.out / "factor_staging" / f"{DAY}.json"
        self.supplier_ready = False
        self.response = Mock(status=200)
        self.response.__enter__ = Mock(return_value=self.response)
        self.response.__exit__ = Mock(return_value=False)
        self.client = Mock(configured=True, _token="test-secret", _url="https://example.invalid")
        self.client._transport.side_effect = self.supplier
        self.enterContext(patch.object(collector, "TushareClient", return_value=self.client))
        self.enterContext(patch.object(collector, "Collector", partial(collector.Collector, interval=0)))
        self.modules = self.enterContext(patch.object(scheduler, "run_module", side_effect=self.run_module))
        self.execute = self.enterContext(patch.object(ops_service, "execute", side_effect=self.run_ledger))

    def commit(self, day):
        with self.database:
            self.database.execute("INSERT OR IGNORE INTO sessions VALUES (?, ?)",
                                  (day, json.dumps({"calendar": {"sessions": self.calendar}})))
        fs.write(self.out / "shadow_status.json", {"latest_session": day})

    def supplier(self, request, *, timeout):
        payload = json.loads(request.data)
        self.assertEqual((payload["api_name"], payload["params"]), ("daily_basic", {"trade_date": "20261208"}))
        self.response.headers = {"Date": format_datetime(self.stamp.astimezone(timezone.utc), usegmt=True)}
        items = [[MEMBER, "20261208", 12, 1.5, 3, 4]] if self.supplier_ready else []
        self.response.read.return_value = fs.encode({"code": 0, "data": {
            "fields": ["ts_code", "trade_date", *fs.FACTORS], "items": items}})
        return self.response

    def run_ledger(self, request, *, scheduled_catchup):
        self.assertTrue(scheduled_catchup)
        self.assertEqual(request.day.isoformat(), DAY)
        c = collector.Collector(self.out, self.client)
        status = {"day": DAY}
        collector.stage_next(c, DAY, FOLLOWING, {MEMBER}, {MEMBER}, status)
        fs.write(self.collection, status)
        self.packet.parent.mkdir(parents=True, exist_ok=True)
        fs.write(self.packet, {"day": DAY, "provenance_mode": fs.STRICT})
        self.commit(DAY)
        return 0

    def run_module(self, module, args):
        if module == "scripts.collect_forward_session":
            with (patch.object(sys, "argv", [module, *args]),
                  patch.object(fs, "read_packet", return_value=({"day": DAY}, self.parts, "digest"))):
                return collector.main()
        return 0

    def check(self, stamp):
        self.stamp = datetime.fromisoformat(stamp)
        with patch.object(collector, "datetime", wraps=datetime) as clock:
            clock.now.side_effect = lambda zone: self.stamp.astimezone(zone)
            return scheduler.poll(self.settings, self.stamp)

    def test_late_valuation_does_not_replay_ledger_or_paper_handoff(self):
        first = self.check("2026-12-08T11:01:00+00:00")
        self.assertEqual((first["state"], first["valuation"]), ("succeeded", {
            "state": "pending_upstream_publication", "http_requests": 1,
        }))
        self.assertFalse(self.staged.exists())
        history = self.collection.read_bytes(), self.packet.read_bytes()

        self.supplier_ready = True
        second = self.check("2026-12-08T20:30:01+08:00")
        self.assertEqual((second["state"], second["valuation"]), ("already_current", {
            "state": "stored", "http_requests": 1,
        }))
        self.assertEqual(first["paper_sync"], second["paper_sync"])
        self.assertEqual(fs.load(self.staged)["known_at"], "2026-12-08T20:30:01+08:00")
        _, _, receipts = collector.Collector(self.out, self.client).valuation(DAY)
        self.assertEqual(fs.classify(DAY, FOLLOWING, receipts), fs.STRICT)
        self.assertIsNone(self.check("2026-12-08T22:05:00+08:00"))
        self.assertEqual(self.client._transport.call_count, 2)
        self.assertEqual(history, (self.collection.read_bytes(), self.packet.read_bytes()))
        self.execute.assert_called_once()
        self.assertEqual([call.args[0] for call in self.modules.call_args_list], [
            "scripts.sync_phase19_hard_data", "scripts.sync_phase19_csi800_observer", "scripts.collect_forward_session",
        ])
        self.status.unlink()
        recovered = self.check("2026-12-08T22:06:00+08:00")
        self.assertEqual(recovered["valuation"], {"state": "stored", "http_requests": 0})
        self.assertEqual(recovered["paper_sync"], first["paper_sync"])
        self.assertEqual(self.client._transport.call_count, 2)

    def test_old_success_and_interrupted_slot_recover_from_existing_packet(self):
        self.check("2026-12-08T19:01:00+08:00")
        for state in ("succeeded", "running"):
            with self.subTest(state=state):
                fs.write(self.status, {"slot": "2026-12-08T20:30:00+08:00", "day": DAY, "state": state})
                receipt = self.check("2026-12-08T20:35:00+08:00")
                self.assertEqual(receipt["valuation"]["state"], "pending_upstream_publication")
        self.execute.assert_called_once()

    def test_next_verified_session_retries_before_cutoff(self):
        for stamp in ("2026-12-08T19:01:00+08:00", "2026-12-08T22:01:00+08:00"):
            self.check(stamp)
        self.assertIsNone(self.check("2026-12-09T08:59:00+08:00"))
        recovery = self.check("2026-12-09T09:00:00+08:00")
        self.assertEqual((recovery["day"], recovery["slot"], recovery["valuation"]["state"]),
                         (DAY, "2026-12-09T09:00:00+08:00", "pending_upstream_publication"))
        self.assertIsNone(self.check("2026-12-09T14:00:00+08:00"))
        self.supplier_ready = True
        final_recovery = self.check("2026-12-09T14:30:00+08:00")
        self.assertEqual(final_recovery["valuation"]["state"], "stored")
        self.assertIsNone(self.check("2026-12-09T14:59:00+08:00"))
        self.execute.assert_called_once()

    def test_known_holiday_and_weekend_never_select_closed_dates(self):
        for stamp, expected in (("2026-12-10T22:01:00+08:00", FOLLOWING),
                                ("2026-12-12T22:01:00+08:00", "2026-12-11"),
                                ("2026-12-14T08:55:00+08:00", "2026-12-11")):
            with self.subTest(stamp=stamp):
                self.assertEqual(scheduler.latest_slot(datetime.fromisoformat(stamp), self.calendar)[1], expected)

    def test_after_pit_deadline_does_not_collect_old_valuation(self):
        first = self.check("2026-12-08T19:01:00+08:00")
        self.status.unlink()
        receipt = self.check("2026-12-09T15:01:00+08:00")
        self.assertEqual(receipt["valuation"]["state"], "expired")
        self.assertEqual(receipt["paper_sync"], first["paper_sync"])
        self.assertEqual(self.client._transport.call_count, 1)
        self.execute.assert_called_once()

    def test_current_valuation_clock_failure_leaves_ledger_eligible_for_ingest(self):
        self.supplier_ready = True
        supplier = self.client._transport.side_effect

        def undated(request, *, timeout):
            response = supplier(request, timeout=timeout)
            response.headers = {}
            return response

        self.client._transport.side_effect = undated
        first = self.check("2026-12-08T19:01:00+08:00")
        self.assertEqual((first["state"], first["valuation"]["state"]),
                         ("succeeded", "pending_upstream_publication"))
        self.assertFalse(self.staged.exists())
        self.client._transport.side_effect = supplier
        second = self.check("2026-12-08T20:31:00+08:00")
        self.assertEqual(second["valuation"]["state"], "stored")

    def test_paper_enqueue_error_retries_without_repeating_valuation(self):
        self.supplier_ready = True
        with patch.object(paper, "enqueue", side_effect=OSError):
            receipt = self.check("2026-12-08T19:01:00+08:00")
        self.assertEqual(receipt["valuation"]["state"], "stored")
        self.assertEqual(receipt["paper_sync"]["state"], "failed")
        second = self.check("2026-12-08T20:31:00+08:00")
        self.assertEqual(second["paper_sync"]["state"], "queued")
        self.assertEqual(self.client._transport.call_count, 1)
        self.execute.assert_called_once()

    def test_ledger_pending_retries_at_later_slot_before_paper_handoff(self):
        self.execute.side_effect = [10, 1]
        for stamp, expected in (("2026-12-08T19:01:00+08:00", "pending_upstream_publication"),
                                ("2026-12-08T20:31:00+08:00", "failed")):
            receipt = self.check(stamp)
            self.assertEqual((receipt["state"], receipt["paper_sync"]["state"]),
                             (expected, "waiting_for_ledger"))
        self.assertFalse((self.out / "paper").exists())
        self.execute.side_effect = self.run_ledger
        self.assertEqual(self.check("2026-12-08T22:01:00+08:00")["state"], "succeeded")

    def test_existing_ingest_lock_leaves_slot_unclaimed(self):
        with ops_service.lock(self.settings.ops_lock):
            self.assertIsNone(self.check("2026-12-08T19:01:00+08:00"))
        self.execute.assert_not_called()
        self.assertEqual(self.check("2026-12-08T19:02:00+08:00")["state"], "succeeded")


if __name__ == "__main__":
    unittest.main()

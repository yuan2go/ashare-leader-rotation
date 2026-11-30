"""Offline supervisor coverage with a fake clock and bounded subprocess responses."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase

from research.pit import pit_dataset as pit
from scripts import run_phase18b_csi800_supervisor as daemon
from scripts.run_phase5a_multi_shadow import forbid_http


class SupervisorTests(TestCase):
    def setUp(self):
        super().setUp()
        self.net = self.enterContext(forbid_http())
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.folder = self.root / "raw/supervisor"
        self.folder.mkdir(parents=True)
        self.args = SimpleNamespace(output=self.root, settings_root=self.root, report_output=self.root / "reports",
                                    min_interval=4., rate_interval=13.5, max_interval=30., batch_budget=10)
        self.now = 1800000000.
        self.enterContext(redirect_stdout(StringIO()))
        self.addCleanup(lambda: self.assertEqual(self.net["attempts"], 0))

    def run_fake(self, child):
        def wait(seconds):
            self.now += seconds

        return daemon.run(self.args, self.folder, launch=child, clock=lambda: self.now,
                          mono=lambda: self.now, sleep=wait)

    def test_429_uses_server_cooldown_then_successfully_relaxes_pace(self):
        rate = daemon.RateState(13.5)
        self.assertEqual(rate.advance(dict(status="rate_limited", retry_after_seconds=170), 4, 30), 170)
        self.assertEqual(rate.interval, 20.25)
        self.assertEqual(rate.advance(dict(status="rate_limited", retry_after_seconds=2), 4, 30), 180)
        self.assertEqual(rate.interval, 30)
        completed = dict(status="request_budget_reached", market_http_requests=10, failures=[])
        rate.advance(completed, 4, 30)
        rate.advance(completed, 4, 30)
        self.assertEqual(rate.interval, 25.5)
        for _ in range(30):
            rate.advance(completed, 4, 30)
        self.assertEqual(rate.interval, 4)

    def test_only_starts_the_release_pipeline_after_verified_collection_complete(self):
        begun = self.now
        calls = []

        def launch(args):
            calls.append((args, self.now))
            if len(calls) == 1:
                return 2, dict(status="rate_limited", market_http_requests=4, total_dispatched=4, retry_after_seconds=121)
            if len(calls) == 2:
                return 0, dict(status="collection_complete", market_http_requests=6, total_dispatched=10)
            if "--compile" in args:
                pit.write_json(self.root / "compiled/pit_csi800_manifest.json", {"signed": True})
            if args[0] == daemon.STUDY:
                digest = pit.digest((self.root / "compiled/pit_csi800_manifest.json").read_bytes())
                pit.write_json(self.args.report_output / "phase18b_verdict.json",
                               dict(market_http_requests=0, evaluation_completed=True, compiled_manifest_sha256=digest))
            return 0, {"market_http_requests": 0}

        self.assertEqual(self.run_fake(launch), 0)
        self.assertEqual(calls[1][1] - begun, 121)
        self.assertEqual(calls[1][0][calls[1][0].index("--rate-interval") + 1], "20.25")
        self.assertEqual([args[1] if args[0] == daemon.COLLECTOR else args[0] for args, _ in calls],
                         ["--collect", "--collect", "--compile", "--verify-only", daemon.STUDY])
        status = daemon.read_json(self.folder / "status.json")
        self.assertEqual(status["status"], "finished")
        self.assertEqual(status["total_dispatched"], 10)
        self.assertTrue(all(row["market_http_requests"] == 0 for row in status["stages"].values()))

    def test_missing_local_artifact_blocks_study_after_compile_failure(self):
        calls = []

        def launch(args):
            calls.append(args)
            if "--collect" in args:
                return 0, dict(status="collection_complete", market_http_requests=0, total_dispatched=0)
            return 2, {}

        self.assertEqual(self.run_fake(launch), 2)
        self.assertEqual(len(calls), 2)
        status = daemon.read_json(self.folder / "status.json")
        self.assertEqual((status["status"], status["blocked_stage"]), ("blocked", "compiling"))

    def test_stop_during_retry_cooldown_keeps_resume_deadline(self):
        def launch(args):
            status = daemon.read_json(self.folder / "status.json")
            pit.write_json(self.folder / "stop.json", {"run_id": status["run_id"]})
            return 2, dict(status="rate_limited", market_http_requests=1, total_dispatched=1, retry_after_seconds=120)

        self.assertEqual(self.run_fake(launch), 0)
        status = daemon.read_json(self.folder / "status.json")
        self.assertEqual(status["status"], "stopped")
        self.assertEqual(status["not_before_unix"], self.now + 120)

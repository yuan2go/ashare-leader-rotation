"""Supervise Phase 18B receipt-based collection and the offline release pipeline."""

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research.pit import pit_dataset as pit
from scripts.run_phase5a_multi_shadow import forbid_http

COLLECTOR = "scripts/fetch_phase18b_csi800.py"
STUDY = "scripts/run_phase18b_csi800_study.py"
DATA = ROOT / "data/pit_phase18b"
ACTIVE = {"starting", "collecting", "batch_complete", "cooling_down", "compiling", "verifying", "studying"}
PROGRESS_KEYS = ("index_months", "financial_periods", "incremental_prices", "moneyflow_stocks",
                 "statement_stocks", "statement_stocks_required", "historical_incremental_stocks",
                 "historical_pool_stocks")


@dataclass
class RateState:
    interval: float
    clean_batches: int = 0
    throttle_streak: int = 0

    def advance(self, report, floor, ceiling):
        if report["status"] == "rate_limited":
            self.clean_batches = 0
            self.throttle_streak += 1
            self.interval = min(ceiling, self.interval * 1.5)
            retry_after = report.get("retry_after_seconds") or 0
            local_backoff = 90 * 2 ** min(self.throttle_streak - 1, 5)
            return max(retry_after, local_backoff)
        self.throttle_streak = 0
        calls = report["market_http_requests"]
        failures = sum(1 for _ in report.get("failures", ()))
        if report["status"] == "request_budget_reached" and calls and failures / calls <= .05:
            self.clean_batches += 1
            if self.clean_batches == 2:
                self.interval = max(floor, self.interval * .85)
                self.clean_batches = 0
        else:
            self.clean_batches = 0
        return 30 if report["status"] == "collection_incomplete" else 0


def read_json(path):
    if not path.is_file():
        return {}
    return json.loads(path.read_bytes())


def count_receipts(raw):
    return sum(p.parent.name not in {"catalog", "official_notices", "phase13_disclosure_date"}
               for p in raw.glob("*/*.receipt.json"))


def child(arguments):
    result = subprocess.run([sys.executable, "-B", "-X", "utf8", *arguments], cwd=ROOT,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    try:
        record = json.loads(result.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        record = {}
    return result.returncode, record


def clock_label(seconds):
    return datetime.fromtimestamp(seconds, tz=timezone.utc).isoformat()


def publish(path, state, clock, **fields):
    state.update(fields, as_of_utc=clock_label(clock()))
    pit.write_json(path, state)
    print(f"[Phase 18B supervisor] {state['status']} interval={state['rate']['interval']:.2f}s "
          f"batches={state['batches']} total={state.get('total_dispatched', 0)}", flush=True)


def run(args, folder, *, launch=child, clock=time.time, mono=time.monotonic, sleep=time.sleep):
    path = folder / "status.json"
    stop_file = folder / "stop.json"
    raw = args.output / "raw"
    previous = read_json(path)
    saved_rate = previous.get("rate", {})
    initial_rate = saved_rate.get("interval", args.rate_interval)
    rate = RateState(min(args.max_interval, max(initial_rate, args.min_interval)),
                     int(saved_rate.get("clean_batches", 0)), int(saved_rate.get("throttle_streak", 0)))
    old_status = read_json(raw / "collection_status.json")
    state = dict(version=1, run_id=str(uuid4()), pid=os.getpid(), status="starting",
                 rate=asdict(rate), batches=int(previous.get("batches", 0)), stages={},
                 market_http_requests_in_supervisor=0, total_dispatched=old_status.get("total_dispatched", 0))
    pause_until = float(previous.get("not_before_unix") or 0)
    if old_status.get("status") == "rate_limited" and old_status.get("total_dispatched", 0) > previous.get("total_dispatched", 0):
        updated = read_json(raw / "collection_progress.json").get("updated_utc")
        until = datetime.fromisoformat(updated).timestamp() if updated else clock()
        pause_until = max(pause_until, until + (old_status.get("retry_after_seconds") or 90))

    def stop_requested():
        return read_json(stop_file).get("run_id") == state["run_id"]

    def update(status, **fields):
        publish(path, state, clock, status=status, rate=asdict(rate), **fields)

    def stopped():
        update("stopped", not_before_unix=pause_until or None)
        return 0

    previous_count = count_receipts(raw)
    stagnant = 0
    update("starting")
    try:
        while True:
            delay = max(0., pause_until - clock())
            if delay:
                update("cooling_down", not_before_unix=pause_until, resume_at_utc=clock_label(pause_until))
            deadline = mono() + delay
            while deadline > mono():
                if stop_requested():
                    return stopped()
                sleep(min(15., max(0., deadline - mono())))
            if stop_requested():
                return stopped()
            update("collecting", not_before_unix=None, resume_at_utc=None)
            code, report = launch([COLLECTOR, "--collect", "--max-requests", str(args.batch_budget),
                                   "--workers", "1", "--rate-interval", str(rate.interval),
                                   "--output", str(args.output), "--settings-root", str(args.settings_root)])
            status = report.get("status")
            if code not in (0, 2) or status not in {"collection_complete", "collection_incomplete",
                                                   "request_budget_reached", "rate_limited"}:
                update("blocked", blocked_stage="collect", last_exit_code=code)
                return code or 2
            if (code == 0) != (status == "collection_complete"):
                update("blocked", blocked_stage="collect_status", last_exit_code=code)
                return 2
            calls, total = report["market_http_requests"], report["total_dispatched"]
            pit.require(type(calls) is int and 0 <= calls <= args.batch_budget
                        and type(total) is int and total >= state["total_dispatched"], "采集批次请求计数不符")
            progress = report.get("progress", {})
            state.update(batches=state["batches"] + 1, last_exit_code=code, last_collection_status=status,
                         last_batch_requests=calls, total_dispatched=total,
                         progress={k: progress[k] for k in PROGRESS_KEYS
                                   if type(progress.get(k)) is int})
            if status == "collection_complete":
                break
            receipts = count_receipts(raw)
            stagnant = stagnant + 1 if status != "rate_limited" and receipts <= previous_count else 0
            previous_count = receipts
            if stagnant >= 3 and status != "rate_limited":
                update("blocked", blocked_stage="collect_no_new_receipts")
                return 2
            delay = rate.advance(report, args.min_interval, args.max_interval)
            pause_until = clock() + delay if delay else 0
            update("cooling_down" if delay else "batch_complete", not_before_unix=pause_until or None,
                   resume_at_utc=clock_label(pause_until) if delay else None)
        for stage, arguments in (
            ("compiling", [COLLECTOR, "--compile", "--output", str(args.output)]),
            ("verifying", [COLLECTOR, "--verify-only", "--output", str(args.output)]),
            ("studying", [STUDY, "--data", str(args.output), "--output", str(args.report_output)]),
        ):
            if stop_requested():
                return stopped()
            update(stage)
            code, reply = launch(arguments)
            state["stages"][stage] = dict(exit_code=code, market_http_requests=reply.get("market_http_requests"))
            if code != 0:
                update("blocked", blocked_stage=stage, last_exit_code=code)
                return code
            if stage in {"compiling", "verifying"}:
                pit.require(reply.get("market_http_requests") == 0, "离线门禁未提供零 HTTP 凭证")
            else:
                verdict = read_json(args.report_output / "phase18b_verdict.json")
                signed = args.output / "compiled/pit_csi800_manifest.json"
                pit.require(verdict.get("market_http_requests") == 0 and verdict.get("evaluation_completed") is True
                            and verdict.get("compiled_manifest_sha256") == pit.digest(signed.read_bytes()),
                            "研究未提供已完成的零 HTTP 裁决")
                state["stages"][stage]["market_http_requests"] = 0
        update("finished")
        return 0
    except KeyboardInterrupt:
        return stopped()
    except (OSError, ValueError, KeyError):
        update("blocked", blocked_stage=state["status"], last_exit_code=2)
        return 2


def cli(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run", action="store_true")
    mode.add_argument("--status", action="store_true")
    mode.add_argument("--stop", action="store_true")
    parser.add_argument("--output", type=Path, default=DATA)
    parser.add_argument("--report-output", type=Path, default=ROOT / "reports/phase18b_csi800_and_muyuan_t")
    parser.add_argument("--settings-root", type=Path, default=ROOT)
    parser.add_argument("--batch-budget", type=int, default=220)
    parser.add_argument("--rate-interval", type=float, default=13.5)
    parser.add_argument("--min-interval", type=float, default=4.)
    parser.add_argument("--max-interval", type=float, default=30.)
    args = parser.parse_args(argv)
    for key in ("output", "report_output", "settings_root"):
        setattr(args, key, getattr(args, key).resolve())
    if (args.batch_budget < 1 or not all(math.isfinite(n) for n in
        (args.min_interval, args.rate_interval, args.max_interval))
        or not 1.15 <= args.min_interval <= args.rate_interval <= args.max_interval):
        parser.error("请求预算或节流区间无效")
    folder = args.output / "raw" / "supervisor"
    with forbid_http() as guard:
        try:
            if args.status or args.stop:
                status = read_json(folder / "status.json")
                if args.status:
                    print(json.dumps(status or {"status": "not_started"}, ensure_ascii=False))
                    return 0
                if status.get("status") not in ACTIVE:
                    print("续采当前未运行", file=sys.stderr)
                    return 2
                pit.write_json(folder / "stop.json", {"run_id": status["run_id"]})
                print("已请求在批次边界停止")
                return 0
            with pit.writer_lock(folder):
                return run(args, folder)
        except (OSError, ValueError, KeyError):
            print("托管续采状态或本地输入未通过核验", file=sys.stderr)
            return 2
        finally:
            assert guard["attempts"] == 0


if __name__ == "__main__":
    raise SystemExit(cli())

"""Run the cloud shadow update from a long-lived application process."""

import json
import os
import signal
import subprocess
import sys
from bisect import bisect_right
from contextlib import ExitStack
from datetime import date, datetime, time, timedelta
from threading import Event

from core.integrity import require_runtime_guard
from research.pit import forward_session as fs
from scripts.catch_up_shadow import latest_session

from ..config import ROOT, Settings
from ..schemas import Action, JobRequest
from . import ops_service

SLOTS = (time(19), time(20, 30), time(22))
RECOVERY_SLOTS = (time(9), time(14, 30))
VALUATION_DONE = {"stored", "expired", "unqualified", "not_applicable"}
POLL_SECONDS = 10
STATUS = "shadow_scheduler_status.json"
LOCK = "shadow_scheduler.lock"


def latest_slot(stamp, calendar):
    stamp = stamp.astimezone(fs.CN)
    today = stamp.date().isoformat()
    if calendar and today <= calendar[-1]:
        i = bisect_right(calendar, today)
        if today in calendar and i > 1 and stamp.time() < time(15):
            for clock in reversed(RECOVERY_SLOTS):
                if clock <= stamp.time():
                    return datetime.combine(stamp.date(), clock, fs.CN), calendar[i - 2]
        candidates = (date.fromisoformat(day) for day in reversed(calendar[:i]))
    else:
        candidates = (day for offset in range(4)
                      if (day := stamp.date() - timedelta(days=offset)).weekday() < 5)
    for day in candidates:
        for clock in reversed(SLOTS):
            slot = datetime.combine(day, clock, fs.CN)
            if slot <= stamp:
                return slot, day.isoformat()
    raise RuntimeError("could not determine the latest shadow update slot")


def read_status(path):
    try:
        return fs.load(path)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def emit(value):
    print(json.dumps(value, ensure_ascii=False), flush=True)


def run_module(module, args):
    try:
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", module, *args],
                                cwd=ROOT, stdin=subprocess.DEVNULL, check=False)
    except OSError as exc:
        emit(dict(state="auxiliary_warning", module=module, error_type=type(exc).__name__))
        return 1
    else:
        if result.returncode and not (module == "scripts.collect_forward_session" and result.returncode == 10):
            emit(dict(state="auxiliary_warning", module=module, exit_code=result.returncode))
        return result.returncode


def recover_valuation(out, day, latest, calendar, stamp, collection_before, prior):
    valuation = prior.get("valuation", {})
    if prior.get("day") == day and valuation.get("state") in VALUATION_DONE:
        if valuation["state"] != "stored" or (out / "factor_staging" / f"{day}.json").is_file():
            return dict(state=valuation["state"], http_requests=0)
    i = bisect_right(calendar, day)
    if (latest and latest > day) or (i < len(calendar) and stamp > fs.instant(calendar[i], 15)):
        return {"state": "expired"}

    collected = read_status(out / "collection_status" / f"{day}.json")
    if collected != collection_before and collected.get("factor_staging_state"):
        return dict(state=collected["factor_staging_state"], http_requests=collected["factor_http_requests"])
    if not (out / "daypacks" / day / "session.json").is_file():
        return {"state": "waiting_for_packet"}
    receipt = out / "valuation_status" / f"{day}.json"
    code = run_module("scripts.collect_forward_session", ["--profile", "v7a", "--date", day, "--stage-only"])
    current = read_status(receipt)
    if code in (0, 10) and current.get("day") == day:
        return dict(state=current["state"], http_requests=current["http_requests"])
    return dict(state="failed", exit_code=code)


def run_daily(settings, day, *, notify_pending, stamp, prior):
    from scripts.notify_shadow_event import CHANNELS
    from scripts.sync_paper_portfolios import enqueue

    out = settings.shadow_dir
    previous, _ = latest_session(out)
    published = read_status(out / "shadow_status.json").get("latest_session")
    already_current = bool(previous and previous >= day and published == previous)
    collection_before = read_status(out / "collection_status" / f"{day}.json")
    code = 0
    if not already_current:
        try:
            request = JobRequest(action=Action.DAILY, day=day, allow_market_http=True)
            code = ops_service.execute(request, scheduled_catchup=True)
        except Exception as exc:
            code = 1
            emit(dict(state="ledger_error", error_type=type(exc).__name__))
    latest, calendar = latest_session(out)
    closed = code == 0 and day not in calendar and bool(latest and latest < day)
    state = {0: "succeeded", 10: "pending_upstream_publication"}.get(code, "failed")
    if already_current:
        state = "already_current"
    if closed:
        return dict(state="no_trading_session", exit_code=0, latest_session=latest,
                    valuation={"state": "not_applicable"}, paper_sync={"state": "not_applicable"})

    try:
        valuation = recover_valuation(out, day, latest, calendar, stamp, collection_before, prior)
    except Exception as exc:
        valuation = dict(state="failed", error_type=type(exc).__name__)
    paper = {"state": "waiting_for_ledger"}
    if code == 0 and latest and latest >= day:
        if not already_current:
            run_module("scripts.sync_phase19_hard_data", ["--date", day])
            run_module("scripts.sync_phase19_csi800_observer", ["--date", day])
        try:
            queued = enqueue(settings, latest, only_if_missing=True)
            paper = {key: queued[key] for key in ("state", "day", "request_id") if key in queued}
        except Exception as exc:
            paper = dict(state="failed", error_type=type(exc).__name__)

    if not already_current and any(os.environ.get(key) for keys in CHANNELS.values() for key in keys):
        args = ["--status-dir", str(out), "--exit-code", str(code),
                "--action", str(Action.DAILY), "--date", day]
        if notify_pending:
            args.append("--notify-on-pending")
        if os.environ.get("SHADOW_NOTIFY_DRY_RUN") == "1":
            args.append("--dry-run")
        run_module("scripts.notify_shadow_event", args)
    return dict(state=state, exit_code=code, latest_session=latest, valuation=valuation, paper_sync=paper)


def poll(settings, stamp, *, run=run_daily):
    directory = settings.ops_lock.parent
    target = directory / STATUS
    try:
        with ops_service.lock(directory / LOCK), ExitStack() as execution:
            _, calendar = latest_session(settings.shadow_dir)
            slot, day = latest_slot(stamp, calendar)
            slot_text = slot.isoformat()
            prior = read_status(target)
            if prior and (prior["slot"] > slot_text or
                          (prior["slot"] == slot_text and prior["state"] != "running" and "valuation" in prior)):
                return None
            if (prior.get("day") == day and prior.get("exit_code") == 0 and
                    prior.get("valuation", {}).get("state") in VALUATION_DONE and
                    prior.get("paper_sync", {}).get("state") in ("queued", "read_only", "not_applicable")):
                return None

            with ops_service.lock(ops_service.queue_lock(settings)):
                if any(job.state in ("queued", "running") for job in ops_service.reconcile(settings)):
                    return None
                execution.enter_context(ops_service.lock(settings.ops_lock))

            started = dict(slot=slot_text, day=day, started_at=stamp.astimezone(fs.CN).isoformat())
            fs.write(target, started | {"state": "running"})
            emit(started | {"state": "running"})
            try:
                outcome = run(settings, day, notify_pending=slot.time() == SLOTS[-1], stamp=stamp, prior=prior)
            except Exception as exc:
                outcome = dict(state="failed", exit_code=1, error_type=type(exc).__name__,
                               valuation={"state": "unknown"}, paper_sync={"state": "unknown"})
            receipt = started | outcome | dict(finished_at=datetime.now(fs.CN).isoformat())
            fs.write(target, receipt)
            return receipt
    except ops_service.Busy:
        return None


def main():
    require_runtime_guard()
    settings = Settings.from_env()
    stop = Event()

    def shutdown(*_):
        stop.set()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)
    emit(dict(state="scheduler_ready", timezone=str(fs.CN), slots=[slot.isoformat() for slot in SLOTS],
              valuation_recovery_slots=[slot.isoformat() for slot in RECOVERY_SLOTS]))
    while not stop.is_set():
        receipt = poll(settings, datetime.now(fs.CN))
        if receipt:
            emit(receipt)
        stop.wait(POLL_SECONDS)


if __name__ == "__main__":
    main()

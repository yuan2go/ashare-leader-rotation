"""Receipt-based collection estimates and live progress for the Phase 18B collector."""

from collections import deque
from datetime import datetime, timedelta, timezone
import json
import sys
from threading import Lock

from research.pit import pit_csi800_dataset as ds
from research.pit import pit_dataset as pit


def eta_text(seconds):
    seconds = max(0, round(seconds))
    hours, tail = divmod(seconds, 3600)
    minutes, seconds = divmod(tail, 60)
    return (f"{hours}h{minutes:02}m" if hours else f"{minutes}m{seconds:02}s") if minutes or hours else f"{seconds}s"


def estimate(remaining, budget, requests, spacing):
    available = max(0, budget - requests) if budget else remaining
    return dict(batch_seconds=min(remaining, available) * spacing, remaining_seconds=remaining * spacing)


def pending_requests(archive, api, params, fields):
    """Count absent receipts, including known split windows and offset pages."""
    from datetime import date

    if api == "index_weight" or "start_date" in params:
        path = archive.paths(api, params, fields)[1]
        if not path.is_file():
            return 1
        record = json.loads(path.read_bytes())
        if not ds.saturated(api, range(record["rows"]), record.get("has_more") is True):
            return 0
        start, end = (date.fromisoformat(params[k]) for k in ("start_date", "end_date"))
        if start == end:
            return 0
        mid = start + (end - start) // 2
        return (pending_requests(archive, api, dict(params, end_date=mid.strftime("%Y%m%d")), fields)
                + pending_requests(archive, api, dict(params, start_date=(mid + timedelta(days=1)).strftime("%Y%m%d")), fields))
    while True:
        path = archive.paths(api, params, fields)[1]
        if not path.is_file():
            return 1
        record = json.loads(path.read_bytes())
        count = record["rows"]
        if not count or not ds.saturated(api, range(count), record.get("has_more") is True):
            return 0
        params = dict(params, offset=params.get("offset", 0) + count)


class Progress:
    def __init__(self, output, previous, budget, interval):
        self.path = output / "raw/collection_progress.json"
        self.previous, self.budget, self.interval = previous, budget, interval
        self.lock = Lock()
        self.rates = deque(maxlen=21)
        self.requests = 0
        self.left = {}
        self.groups = {}
        self.completed = {}
        self.stage = "index_months"
        self.current = None
        self.stock_plan_known = False

    def phase(self, groups, *, stocks=False):
        with self.lock:
            for name, tasks in groups.items():
                self.groups[name] = len(tasks)
                self.completed[name] = {key for key, count in tasks.items() if count == 0}
                self.left[name] = dict(tasks)
            self.stock_plan_known |= stocks

    def dispatch(self, count, instant):
        with self.lock:
            self.requests = max(self.requests, count)
            self.rates.append((count, instant))
            if count % 10 == 0:
                self.write()

    def begin(self, stage, current):
        with self.lock:
            self.stage, self.current = stage, current

    def mark(self, stage, task, ok, outstanding=0):
        with self.lock:
            if stage not in self.groups:
                return
            was_pending = self.left[stage].get(task, 0)
            self.left[stage][task] = outstanding if not ok else 0
            if ok:
                self.completed[stage].add(task)
            if ok and was_pending:
                self.stage, self.current = stage, task
                self.write()

    def write(self, status="collecting", *, display=True):
        remaining = sum(sum(tasks.values()) for tasks in self.left.values())
        elapsed = 0.
        count = 0
        if len(self.rates) > 1:
            first, last = self.rates[0], self.rates[-1]
            elapsed, count = last[1] - first[1], last[0] - first[0]
        spacing = max(self.interval, (elapsed + 3 * self.interval) / (count + 3))
        eta = estimate(remaining, self.budget, self.requests, spacing)
        now = datetime.now(timezone.utc)
        stages = {name: dict(done=len(self.completed[name]), total=total,
                             remaining=max(0, total - len(self.completed[name])))
                  for name, total in self.groups.items()}
        finished = status == "collection_complete"
        eta_known = self.stock_plan_known or finished
        record = dict(status=status, stages=stages, current=self.current, stage=self.stage,
                      request_budget=self.budget, market_http_requests=self.requests,
                      total_dispatched=self.previous + self.requests, remaining_request_estimate=remaining,
                      average_seconds_per_request=round(spacing, 3), **eta,
                      estimated_complete_utc=(now + timedelta(seconds=eta["remaining_seconds"])).isoformat() if eta_known else None,
                      stock_plan_known=self.stock_plan_known, updated_utc=now.isoformat())
        pit.write_json(self.path, record)
        if display:
            stats = stages.get(self.stage, dict(done=0, total=0))
            done, total = stats["done"], stats["total"]
            ratio = done / total if total else 0
            bar = "#" * round(ratio * 20) + "." * (20 - round(ratio * 20))
            budget = self.budget or "无上限"
            full = eta_text(eta["remaining_seconds"]) if eta_known else "等待母池"
            print(f"[Phase 18B][{self.stage}] {done}/{total} ({ratio:.1%}) [{bar}] | 本轮请求 {self.requests}/{budget}"
                  f" | 当前 {self.current or '-'} | 速率 {spacing:.2f}s/req"
                  f" | 本批ETA {eta_text(eta['batch_seconds'])} | 全量剩余ETA {full}",
                  file=sys.stderr, flush=True)

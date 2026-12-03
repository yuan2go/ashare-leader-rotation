"""Probe or explicitly backfill the Phase 25 financial lake."""

import argparse
from datetime import date, timedelta
import json
from pathlib import Path
import sys
from urllib.request import build_opener

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.integrity import require_runtime_guard
from research.lake.cn_pit_financials import (BUYBACK_FIELDS, BUYBACK_LIMIT, IDENTITY, LIMITS, STATEMENTS, SUBDIR,
                                            date_window, synchronize)
from research.lake.schemas import lake_root
from scripts.phase19_market import request_failure
from tushare_client import NoRedirect, TushareClient, TushareError

ROOT = Path(__file__).resolve().parents[1]
PROBE_MAX_REQUESTS = 15


class RequestCounter:
    def __init__(self, transport, cap=None):
        self.transport = transport
        self.cap = cap
        self.count = 0

    def __call__(self, request, **kwargs):
        if self.cap is not None and self.count >= self.cap:
            raise TushareError("Probe request budget exhausted")
        self.count += 1
        return self.transport(request, **kwargs)


def probe_call(client, api, params, fields, limit):
    """Use single attempts and return counts and fixed codes only."""
    try:
        rows = client._frame(api, params, fields, api, retry=False)["rows"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        diagnostic, _ = request_failure(api, exc)
        kind = diagnostic.diagnostic
        reason = "schema_mismatch" if str(exc) == f"{api} 响应列与请求不一致" else "request_failed"
        return dict(status=reason, **kind)
    populated = {name: sum(row[name] is not None and str(row[name]).strip() != "" for row in rows) for name in fields}
    result = dict(status="empty" if not rows else "possibly_truncated" if len(rows) >= limit else "ok",
                  rows=len(rows), guard_rows=limit, populated=populated,
                  securities=len({row["ts_code"] for row in rows if row["ts_code"]}))
    if "period" in params:
        identity_ok = all(row["end_date"] == params["period"] and str(row["report_type"]) == "1" for row in rows)
        if not identity_ok:
            result["status"] = "report_scope_mismatch"
    if api == "repurchase" and any(not row["ann_date"] or not params["start_date"] <= row["ann_date"] <= params["end_date"]
                                   for row in rows):
        result["status"] = "announcement_scope_mismatch"
    return result


def probe(client):
    result = {}
    for name, amounts in STATEMENTS.items():
        fields = (*IDENTITY, *amounts)
        vip = name + "_vip"
        windows = [probe_call(client, vip, {"period": period, "report_type": "1"}, fields, LIMITS[name])
                   for period in ("20161231", "20260630")]
        fallback = probe_call(client, name, {"ts_code": "601398.SH", "start_date": "20230101",
                                             "end_date": "20261120", "report_type": "1"}, fields, LIMITS[name])
        result[vip] = dict(historical_period=windows[0], recent_period=windows[1], single_security=fallback,
                           batch_supported=all(w["status"] == "ok" and w["securities"] > 1 for w in windows),
                           verified_uncapped_max=max((w.get("rows", 0) for w in windows if w["status"] == "ok"), default=0))
    end = date(2026, 11, 20)
    result["repurchase"] = {
        f"{size}_calendar_days": probe_call(client, "repurchase",
            date_window(end - timedelta(days=size-1), end), BUYBACK_FIELDS, BUYBACK_LIMIT) for size in (7, 90, 365)
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--probe", action="store_true")
    action.add_argument("--sync", action="store_true")
    parser.add_argument("--start-date", type=date.fromisoformat, default=date(2014, 1, 1))
    parser.add_argument("--end-date", type=date.fromisoformat, default=date(2026, 11, 20))
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    require_runtime_guard()
    owner = ROOT.with_name("ashare-leader-rotation")
    config_root = owner if ROOT != owner and not (ROOT / ".env").is_file() and (owner / ".env").is_file() else ROOT
    root = lake_root(ROOT)
    counter = RequestCounter(build_opener(NoRedirect()).open, PROBE_MAX_REQUESTS if args.probe else None)
    try:
        client = TushareClient(config_root, transport=counter, request_interval=2.)
        if not client.configured:
            raise ValueError("Market configuration unavailable")
        if args.probe:
            output = {"interfaces": probe(client), "request_budget": PROBE_MAX_REQUESTS}
        else:
            client.cache = root / SUBDIR / "provider_cache"
            output = synchronize(root, ROOT, client, args.start_date, args.end_date, resume=args.resume)
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print(json.dumps(dict(status="failed", error_type=type(exc).__name__, market_http_requests=counter.count)))
        return 1
    print(json.dumps(dict(status="ok", market_http_requests=counter.count, **output), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

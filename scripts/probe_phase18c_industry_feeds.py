"""Explicit, bounded, read-only check of four Tushare industry feeds."""

import argparse
from datetime import datetime, timezone
from http.client import HTTPException
import json
from pathlib import Path
import re
import sys
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.pit.pit_dataset import write_json
from tushare_client import TushareClient, TushareError

OUT = ROOT / "reports/phase18c_top_bottom/industry_feeds_probe.json"
RATE_SECONDS = 2.0
MAX_REQUESTS = 8
MAX_RESPONSE_BYTES = 2_000_000
FEEDS = {
    "tmt_twincome": ({}, {
        "period": ("date", "month", "trade_date"), "symbol": ("symbol", "ts_code"),
        "sales": ("op_income", "revenue", "income"),
    }),
    "fut_wsr": ({"trade_date": "20261120"}, {
        "date": ("trade_date",), "product": ("symbol", "ts_code", "fut_code"),
        "warehouse_quantity": ("vol", "receipt", "volume", "qty"),
    }),
    "sge_daily": ({"trade_date": "20261120"}, {
        "date": ("trade_date",), "contract": ("ts_code", "symbol"), "close": ("close",),
    }),
    "fx_daily": ({"trade_date": "20261120", "ts_code": "USDCNH.FXCM"}, {
        "date": ("trade_date",), "pair": ("ts_code", "symbol"),
        "closing_quote": ("bid_close", "ask_close", "close"),
    }),
}
PRODUCTS = {"tmt_twincome": ("2330",), "fut_wsr": ("CU", "AL", "LH"), "fx_daily": ("USDCNH",)}


class Probe:
    def __init__(self, client, *, clock=monotonic, pause=sleep):
        self.client = client
        self.clock = clock
        self.pause = pause
        self.requests = 0
        self.last_request = None

    def send(self, api, params, required):
        if self.requests >= MAX_REQUESTS:
            return {"status": "budget_exhausted"}
        # No requested fields forces discovery of the provider's real response schema.
        body = json.dumps(dict(api_name=api, token=self.client._token, params=params, fields=""))
        request = Request(self.client._url, data=body.encode(), method="POST",
                          headers={"Content-Type": "application/json", "Accept": "application/json"})
        while self.last_request is not None:
            remaining = RATE_SECONDS - (self.clock() - self.last_request)
            if remaining <= 0:
                break
            self.pause(remaining)
        self.last_request = self.clock()
        self.requests += 1
        try:
            with self.client._transport(request, timeout=15) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
        except HTTPError as error:
            code = error.code
            error.close()
            status = "rate_limited" if code == 429 else "permission_denied" if code in (401, 403) else "http_rejected"
            return dict(status=status, http_status=code)
        except (URLError, HTTPException, OSError):
            return {"status": "transport_error"}
        if len(raw) > MAX_RESPONSE_BYTES:
            return {"status": "response_size_limit"}
        if self.client._token.encode() in raw:
            return {"status": "credential_echo_rejected"}
        try:
            payload = json.loads(raw)
            if not isinstance(payload, dict) or type(payload.get("code")) is not int:
                return {"status": "malformed_response"}
            if self.client._token in json.dumps(payload, ensure_ascii=False):
                return {"status": "credential_echo_rejected"}
            code = payload["code"]
            if code:
                message = str(payload.get("msg", "")).lower()
                if code == 429 or any(marker in message for marker in ("限流", "频率", "too many requests")):
                    status = "rate_limited"
                elif code in (401, 403) or any(marker in message for marker in ("权限", "permission", "unauthorized")):
                    status = "permission_denied"
                elif any(marker in message for marker in ("参数", "parameter", "required field")):
                    status = "parameter_rejected"
                elif any(marker in message for marker in ("接口不存在", "api not found", "unknown api")):
                    status = "api_unavailable"
                else:
                    status = "provider_rejected"
                return dict(status=status, provider_code=code)
            data = payload["data"]
            fields, items = data["fields"], data["items"]
            if (not isinstance(fields, list) or not isinstance(items, list)
                    or not all(isinstance(f, str) and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,63}", f) for f in fields)
                    or len(fields) != len(set(fields))
                    or not all(isinstance(row, list) and len(row) == len(fields)
                               and not any(isinstance(v, (dict, list)) for v in row) for row in items)):
                return {"status": "malformed_response"}
        except (ValueError, KeyError, TypeError):
            return {"status": "malformed_response"}
        completeness = {}
        for label, aliases in required.items():
            cols = [fields.index(field) for field in aliases if field in fields]
            completeness[label] = dict(present=bool(cols),
                                       nonempty_rows=sum(any(row[col] not in (None, "") for col in cols) for row in items))
        indices = [fields.index(f) for f in ("symbol", "ts_code", "fut_code") if f in fields]
        hits = {}
        for product in PRODUCTS.get(api, ()):
            pattern = re.compile(rf"{product}[0-9]*" if product != "2330" else product)
            hits[product] = sum(any(pattern.fullmatch(str(row[index]).upper().split(".")[0]) is not None
                                    for index in indices) for row in items)
        return dict(status="sample_returned" if items else "permitted_empty", provider_code=0, rows=len(items),
                    fields=fields, completeness=completeness, product_rows=hits)


def run(settings_root, *, client=None, tmt_month=None):
    results = {}
    feeds = FEEDS if tmt_month is None else {"tmt_twincome": ({"date": tmt_month}, FEEDS["tmt_twincome"][1])}
    try:
        if client is None:
            client = TushareClient(settings_root, request_interval=RATE_SECONDS)
        configured = client.configured
        reason = "missing_local_configuration"
    except (TushareError, OSError, UnicodeError):
        configured, reason = False, "invalid_local_configuration"
    if not configured:
        return dict(status="blocked", reason=reason, market_http_requests=0,
                    feeds={name: {"status": "not_requested"} for name in feeds})
    probe = Probe(client)
    throttled = False
    for api, (params, fields) in feeds.items():
        result = probe.send(api, params, fields) if not throttled else {"status": "skipped_after_rate_limit"}
        results[api] = dict(params=params, **result)
        throttled |= result["status"] == "rate_limited"
    return dict(status="partial_rate_limited" if throttled else "completed",
                retrieved_at_utc=datetime.now(timezone.utc).isoformat(),
                market_http_requests=probe.requests, request_interval_seconds=RATE_SECONDS,
                max_requests=MAX_REQUESTS, feeds=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", action="store_true", required=True)
    parser.add_argument("--settings-root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--tmt-month", metavar="YYYYMM", help="单独复核一个月的台湾营收接口")
    args = parser.parse_args()
    if args.tmt_month and not re.fullmatch(r"\d{4}(?:0[1-9]|1[0-2])", args.tmt_month):
        parser.error("--tmt-month 需要 YYYYMM")
    result = run(args.settings_root, tmt_month=args.tmt_month)
    write_json(args.out, result)
    print(f'Phase 18C probe {result["status"]} | market_http_requests={result["market_http_requests"]}')

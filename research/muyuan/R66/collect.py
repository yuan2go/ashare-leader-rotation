"""Optional one-stock capture. Store only response tables outside the checkout."""

import datetime
import getpass
import http.client
import json
import sys
import time
from pathlib import Path

dest = Path(sys.argv[1]).resolve()
assert not dest.is_relative_to(Path.cwd().resolve())
dest.mkdir(parents=True, exist_ok=True)
code = json.loads(Path("policy.json").read_text())["reference"] + ".SZ"
token = getpass.getpass("stock_api: ")
start = datetime.datetime.now(datetime.timezone.utc).isoformat()
specs = {}


def get(api, name, params, fields):
    file = dest / (name + ".json")
    if file.exists():
        return
    conn = http.client.HTTPSConnection("t.xiaodefa.top", timeout=18)
    try:
        conn.request(
            "POST",
            "/",
            json.dumps(dict(api_name=api, token=token, params=params, fields=fields)),
            {"Content-Type": "application/json"},
        )
        response = conn.getresponse()
        assert response.status == 200, response.status
        raw = response.read()
        assert token.encode() not in raw
        body = json.loads(raw)
        if body.get("code") != 0:
            print(
                name,
                "API error",
                body.get("code"),
                flush=True,
            )
            return
        table = body["data"]
        assert set(fields.split(",")) <= set(table["fields"])
        print(name, len(table["items"]), table["fields"], flush=True)
        file.write_text(
            json.dumps(
                dict(fields=table["fields"], items=table["items"]), ensure_ascii=False
            )
        )
        specs[name] = dict(
            api=api,
            params=params,
            fields=fields,
            received=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        )
    except Exception as e:
        print(name, "failed", type(e).__name__, flush=True)
    finally:
        conn.close()
        time.sleep(0.35)


span = dict(start_date="20211201", end_date="20261225")
p = dict(ts_code=code, **span)
get("daily", "daily", p, "ts_code,trade_date,open,high,low,close,pre_close,vol,amount")
get("trade_cal", "calendar", dict(exchange="SZSE", **span), "exchange,cal_date,is_open")
get("stk_limit", "limit", p, "ts_code,trade_date,up_limit,down_limit")
get("adj_factor", "factor", p, "ts_code,trade_date,adj_factor")
get("suspend_d", "susp", p, "ts_code,trade_date,suspend_type")
get(
    "dividend",
    "dividend",
    dict(ts_code=code),
    "ts_code,ann_date,imp_ann_date,ex_date,pay_date,cash_div_tax,stk_div",
)
for m, end in [(12, 25), (11, 30), (10, 31), (9, 30), (8, 31), (7, 31)]:
    name = "min" + str(m)
    get(
        "stk_mins",
        name,
        dict(
            ts_code=code,
            freq="5min",
            start_date=f"2026-{m:02}-01 09:00:00",
            end_date=f"2026-{m:02}-{end} 15:00:00",
        ),
        "ts_code,trade_time,open,close,high,low,vol,amount",
    )
    if not (dest / (name + ".json")).exists():
        break
(dest / "receipt.json").write_text(
    json.dumps(dict(start=start, queries=specs), indent=2)
)

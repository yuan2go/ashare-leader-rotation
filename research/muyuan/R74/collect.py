"""Stock API tables in external storage. One exact request per table."""

import datetime as dt
import getpass
import http.client
import json
import sys
import time
from pathlib import Path


def main(dest):
    assert not dest.resolve().is_relative_to(Path.cwd().resolve())
    dest.mkdir(parents=True, exist_ok=True)
    peers = json.loads(Path(__file__).with_name("peers.json").read_text())
    target = json.loads(Path("policy.json").read_text())["reference"] + ".SZ"
    token = getpass.getpass("stock_api: ")
    failed = []
    for code in [target] + peers:
        for api, fields in [
            ("daily", "open,high,low,close,pre_close,vol,amount"),
            (
                "moneyflow",
                "buy_lg_amount,sell_lg_amount,buy_elg_amount,sell_elg_amount",
            ),
            ("suspend_d", "suspend_type,suspend_timing"),
        ]:
            file = dest / f"{code}_{api}.json"
            if file.exists():
                continue
            params = dict(ts_code=code, start_date="20150101", end_date="20261225")
            req = dict(
                api_name=api, params=params, fields="ts_code,trade_date," + fields
            )
            conn = http.client.HTTPSConnection("t.xiaodefa.top", timeout=50)
            try:
                conn.request(
                    "POST",
                    "/",
                    json.dumps(dict(**req, token=token)),
                    {"Content-Type": "application/json"},
                )
                res = conn.getresponse()
                raw = res.read()
                assert res.status == 200, res.status
                assert token.encode() not in raw
                body = json.loads(raw)
                if body["code"] != 0:
                    print(file.name, body["code"])
                    failed.append(file.name)
                    continue
                t = body["data"]
                # No events can be returned as empty columns and empty rows.
                # Only accept an empty event table, never create market bars.
                if api == "suspend_d" and t.get("items") == [] and not t.get("fields"):
                    print(file.name, "empty event response")
                    continue
                assert set(req["fields"].split(",")) <= set(t["fields"])
                print(file.name, len(t["items"]), flush=True)
                file.write_text(
                    json.dumps(
                        dict(
                            request=req,
                            utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                            fields=t["fields"],
                            items=t["items"],
                        )
                    )
                )
            except Exception as e:
                print(
                    file.name,
                    type(e).__name__,
                    e.args if isinstance(e, AssertionError) else "",
                    flush=True,
                )
                failed.append(file.name)
            finally:
                conn.close()
                time.sleep(0.45)
    if failed:
        raise SystemExit(failed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

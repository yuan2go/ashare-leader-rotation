import json
import sys
from pathlib import Path

sys.path.insert(0, "research/muyuan/R63")
from gateway63 import FIELDS, client, get

FIELDS.update(
    moneyflow="ts_code trade_date "
    + " ".join(
        f"{s}_{g}_{k}"
        for g in ["sm", "md", "lg", "elg"]
        for s in ["buy", "sell"]
        for k in ["vol", "amount"]
    )
)


def collect(alr, folder):
    c = client(alr)
    folder.mkdir(exist_ok=True, parents=True)
    for api in [
        "daily",
        "moneyflow",
        "adj_factor",
        "stk_limit",
        "trade_cal",
        "suspend_d",
    ]:
        for tag, start, end in [
            ("early", "20150101", "20201231"),
            ("later", "20210101", "20261228"),
        ]:
            params = {"start_date": start, "end_date": end}
            if api == "trade_cal":
                params["exchange"] = "SSE"
            else:
                params["ts_code"] = "002714.SZ"
            file = folder / (api + "_" + tag + ".json")
            if not file.exists():
                obj = get(c, api, params)
                assert len(obj["rows"]) < 3000
                with file.open("x", encoding="utf8") as fp:
                    json.dump(
                        {
                            "api": api,
                            "params": params,
                            "fields": FIELDS[api],
                            "retrieved": obj["retrieved"],
                            "rows": obj["rows"],
                        },
                        fp,
                        ensure_ascii=False,
                        allow_nan=False,
                    )
            print(file.name, len(json.loads(file.read_bytes())["rows"]), flush=True)


if __name__ == "__main__":
    collect(Path(sys.argv[1]), Path(sys.argv[2]))

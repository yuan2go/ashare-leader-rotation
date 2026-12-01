"""Exact Phase 18B conflict corrections backed by official, hash-bound evidence."""

import json
from pathlib import Path
from urllib.parse import urlencode

from research.pit import phase18b_reorganizations as reorg
from research.pit import pit_dataset as pit
from research.pit.pit_dataset import number

SPEC = Path("data/verified/phase18b_final_conflicts.json")
CLOSE = "VERIFIED_PHASE18B_SSE_CLOSE"
TRANSFER = "VERIFIED_PHASE18B_PRE_MEMBERSHIP_HOLDER_TRANSFER"
QUOTE_FIELDS = ("date", "open", "high", "low", "close", "volume", "amount")


def load(repo):
    path = repo / SPEC
    if not path.is_file():
        return {}, {}, None
    raw = path.read_bytes()
    spec = json.loads(raw)
    closes = {row["ts_code"]: row for row in spec["sse_closes"]}
    transfers = {row["ts_code"]: row for row in spec["pre_membership_transfers"]}
    pit.require(len(closes) == len(spec["sse_closes"]) and len(transfers) == len(spec["pre_membership_transfers"]),
                "末批核销底稿重复")
    return closes, transfers, pit.digest(raw)


def selected(frames, api, code, day):
    rows = [row for row in frames[api] if row["trade_date"] == day]
    pit.require(len(rows) == 1 and rows[0]["ts_code"] == code, f"{code} {day} {api} 核销行不唯一")
    return rows[0]


def unchanged_reference(frames, code, day, following, price, factor):
    bar, next_bar = (selected(frames, "daily", code, d) for d in (day, following))
    bounds = selected(frames, "stk_limit", code, following)
    adjusted = [selected(frames, "adj_factor", code, d)["adj_factor"] for d in (day, following)]
    pit.require(min((row["trade_date"] for row in frames["daily"] if row["trade_date"] > day), default=None)
                == following and all(number(v, "reference") == price
                                     for v in (bar["close"], next_bar["pre_close"], bounds["pre_close"]))
                and all(number(v, "adj_factor") == factor for v in adjusted),
                f"{code} {day} 前收或因子与白名单见证不符")
    return bar, next_bar


def official_quote(raw_dir, document, code, day, following):
    symbol = code.removesuffix(".SH")
    name = f"{symbol}-{day}.json"
    query = urlencode(dict(begin=day, end=following, select=",".join(QUOTE_FIELDS)))
    url = f"https://yunhq.sse.com.cn:32042/v1/sh1/dayk/{symbol}?{query}"
    pit.require(code.endswith(".SH") and pit.SHSZ.fullmatch(code) and
                (document["file"], document["url"]) == (name, url), "上交所行情来源不符")
    path = raw_dir / "official_quotes" / name
    receipt = path.with_suffix(".receipt.json")
    try:
        body, proof = path.read_bytes(), receipt.read_bytes()
        meta, response = json.loads(proof), json.loads(body)
        rows = response["kline"]
        pit.require(pit.digest(body) == meta["sha256"] == document["sha256"] and
                    (meta["code"], meta["file"], meta["url"], tuple(meta["fields"])) == (symbol, name, url, QUOTE_FIELDS)
                    and response["code"] == symbol and all(len(row) == len(QUOTE_FIELDS) for row in rows)
                    and [str(row[0]) for row in rows] == [day, following],
                    "上交所行情代码、日期、字段或凭证摘要不符")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        if isinstance(exc, pit.Invalid):
            raise
        raise pit.Invalid("上交所行情凭证缺失或损坏") from None
    return rows, {path.relative_to(raw_dir).as_posix(): document["sha256"],
                  receipt.relative_to(raw_dir).as_posix(): pit.digest(proof)}


def reconcile_close(frames, spec, raw_dir):
    code, day, following = (spec[field] for field in ("ts_code", "trade_date", "next_open"))
    price, basic, factor = (number(spec[field], field)
                            for field in ("daily_close", "daily_basic_close", "unchanged_adj_factor"))
    witness = [number(spec[key], key) for key in ("next_daily_pre_close", "next_limit_pre_close")]
    pit.require(price > 0 and price != basic and witness == [price, price], "收盘价冲突底稿不一致")
    official, hashes = official_quote(raw_dir, spec["document"], code, day, following)
    bars = unchanged_reference(frames, code, day, following, price, factor)
    pit.require(all(number(bar[key], key) == number(value, key)
                    for bar, row in zip(bars, official, strict=True)
                    for key, value in zip(QUOTE_FIELDS[1:5], row[1:5], strict=True)),
                "日线开高低收与上交所原始回包不符")
    wrong = selected(frames, "daily_basic", code, day)
    pit.require(number(wrong["close"], "daily_basic.close") == basic and
                pit.digest(pit.csv_bytes(pit.APIS["daily_basic"], [wrong])) == spec["daily_basic_row_sha256"],
                "估值冲突源行未精确匹配")
    frames["daily_basic"] = [dict(row, close=spec["daily_close"]) if row is wrong else row
                             for row in frames["daily_basic"]]
    return hashes


def isolate_transfer(frames, spec, days, first_member, raw_dir):
    documents = reorg.verified_documents(spec["documents"], raw_dir)
    code = spec["ts_code"]
    record, transfer, trading, confirmation, effective = (pit.stamp(spec[key]) for key in
        ("record_date", "transfer_date", "first_tradable", "confirmation_date", "first_effective"))
    pit.require(record < days[0] <= transfer < trading <= confirmation < first_member == effective
                and {transfer, trading, effective} <= set(days) and days[days.index(transfer) + 1] == trading,
                "盘前赠股并非完整发生在首个可持有日前")
    rows = [row for row in frames["dividend"]
            if pit.digest(pit.csv_bytes(pit.APIS["dividend"], [row])) == spec["vendor_row_sha256"]]
    pit.require(len(rows) == 1, "盘前赠股底稿未精确匹配回包")
    row = rows[0]
    ratio = number(spec["per_share"], "per_share")
    issued = number(spec["transferred_shares"], "transferred_shares")
    eligible = number(spec["eligible_old_shares"], "eligible_old_shares")
    pit.require(row["ts_code"] == code and row["div_proc"] == "实施" and not row["ex_date"] and
                row["end_date"] == spec["end_date"] and row["record_date"] == record and
                row["imp_ann_date"] == spec["vendor_implementation_date"] and row["div_listdate"] == trading and
                not row["pay_date"] and not any(number(row[f] or "0", f) for f in ("cash_div_tax", "stk_co_rate"))
                and number(row["stk_bo_rate"], "stk_bo_rate") == ratio and 0 < ratio < 1
                and eligible > issued > 0 and abs(eligible * ratio - issued) < 1, "盘前赠股金额或时点与证据不符")
    unchanged_reference(frames, code, transfer, trading, number(spec["reference_price"], "reference_price"),
                        number(spec["unchanged_adj_factor"], "unchanged_adj_factor"))
    frames["dividend"] = [r for r in frames["dividend"] if r is not row]
    return documents

"""Bounded Tushare availability survey. No trading, scoring or universe construction."""

from collections import Counter
from datetime import UTC, date, datetime
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import time

import requests

from ..config import PROJECT_ROOT, load_settings
from ..probe import FIELD_NAME, _new_session, _provider_status
from .base import RAW, RateLimiter, RateLimitError, RawEnvelope, canonical, digest
from .ths_probe import ProbeLog

PROVIDER = "tushare_alpha_probe"
LIMITS = {"A": 9, "B": 9, "C": 8, "D": 6}
MAX_ATTEMPTS = 35
DATES = ("20160115", "20180615", "20200715", "20220615", "20240205", "20261120")
PERIODS = ("20151231", "20161231", "20201231", "20260930")
DAILY = "ts_code trade_date "
REPORT = "ts_code ann_date f_ann_date end_date comp_type report_type update_flag "
FIELDS = {
    "index_classify": "index_code industry_name level industry_code src",
    "index_member_all": "ts_code l1_code l2_code l3_code in_date out_date is_new",
    "top_list": DAILY + "reason net_amount l_buy l_sell amount_rate",
    "top_inst": DAILY + "exalter buy sell net_buy side",
    "moneyflow": DAILY + "buy_elg_amount sell_elg_amount buy_lg_amount sell_lg_amount net_mf_amount",
    "margin_detail": DAILY + "rzye rqye",
    "cashflow_vip": REPORT + "n_cashflow_act",
    "balancesheet_vip": REPORT + "total_assets",
}
CAP = {"index_member_all": 2000, "top_list": 10000, "top_inst": 10000,
       "moneyflow": 6000, "margin_detail": 6000}
DOCS = dict(zip(FIELDS, (181, 335, 106, 107, 170, 59, 44, 36), strict=True))
IS_PATH = PROJECT_ROOT / "data/lake/step1b_catalogs/2016-01-01-2022-12-31-0c4932fcbede084b"


def plan():
    yield "A", "index_classify", {"src": "SW2021"}
    for key, code, flags in (("l1_code", "801120.SI", "YN"), ("l2_code", "801016.SI", "YN"),
                             ("ts_code", "600519.SH", "Y"), ("ts_code", "000066.SZ", "YN"),
                             ("ts_code", "000748.SZ", "N")):
        for flag in flags:
            yield "A", "index_member_all", {key: code, "is_new": flag}
    for group, api, anchors in (("B", "top_list", DATES), ("B", "top_inst", (DATES[0], DATES[2], DATES[-1])),
                                ("C", "moneyflow", DATES), ("C", "margin_detail", DATES[::5])):
        for day in anchors:
            yield group, api, {"trade_date": day}
    for api, periods in (("cashflow_vip", PERIODS), ("balancesheet_vip", PERIODS[1::2])):
        for period in periods:
            yield "D", api, {"period": period, "limit": "5000", "offset": "0"}


def arguments(api, params):
    return {"params": params, "fields": ",".join(FIELDS[api].split())}


def survivor_reference():
    """Only the two pinned IS instrument shards. No prices, OOS or live securities list."""
    import duckdb
    delisted = {}
    for exchange, expected in (
        ("SSE", "792aea7f768ea90b4c9a78363b99d74e8318a70fa0228739728f929cd70a5e2e"),
        ("SZSE", "447c6bf8ac2a59fb74475e2bfe9f53aaaee1d14383708f91cde211c18ef11267"),
    ):
        path = IS_PATH / f"instruments_all/exchange={exchange}/part-000.parquet"
        if path.resolve() != path or sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Unverified IS instrument reference")
        with duckdb.connect(":memory:") as con:
            for code, day in con.execute(
                "SELECT ts_code, delist_date FROM read_parquet(?) WHERE delist_date <= DATE '2022-12-31'",
                [str(path)],
            ).fetchall():
                delisted[code] = day.isoformat()
    changes = json.loads(Path(__file__).parents[1].joinpath("verified_code_changes.json").read_bytes())
    return delisted, {r["old_code"]: r["effective_date"] for r in changes}


def decode(response, api, args, token):
    try:
        body = response.json()
    except ValueError:
        body = None
    body = body if isinstance(body, dict) else {}
    code = body.get("code")
    if type(code) is not int and not (isinstance(code, str) and re.fullmatch("-?[0-9]{1,12}", code)):
        code = None
    status = _provider_status(response.status_code, code, body.get("msg"))
    data = body.get("data")
    data = data if isinstance(data, dict) else {}
    fields, items = data.get("fields"), data.get("items")
    more = [x.get("has_more") for x in (body, data) if type(x.get("has_more")) is bool]
    if status == "ok":
        if (not isinstance(fields, list) or not all(isinstance(f, str) and FIELD_NAME.fullmatch(f)
                                                    for f in fields) or len(set(fields)) != len(fields)
                or not isinstance(items, list) or (items and not fields)
                or any(not isinstance(row, list) or len(row) != len(fields) for row in items)):
            status = "invalid_response"
    # No request body, gateway messages, headers or exception text in storage.
    payload = {"status": status, "has_more": any(more) if more else None,
               "fields": fields if status == "ok" else [], "items": items if status == "ok" else []}
    return RawEnvelope.capture(provider=PROVIDER, endpoint=api, params=args, http_status=response.status_code,
                               business_code=code, row_count=len(payload["items"]), payload=payload,
                               secrets=(token,))


class Journal(ProbeLog):
    """Reuse ProbeLog.reserve exactly. Bind each reservation to its timing and immutable receipt."""

    def __init__(self, root=RAW, *, clock=time.perf_counter, sleep=time.sleep):
        self.root = Path(root).absolute()
        self.folder = self.root / PROVIDER / "probe"
        self.log = self.folder / "attempts"
        if self.log.resolve() != self.log:
            raise ValueError("Redirected journal")
        self.limiter = RateLimiter(MAX_ATTEMPTS, .8, clock=clock, sleep=sleep)
        self.records, self.spent, self.cache, self.times = [], set(), {}, []
        self.counts = Counter()
        for i, path in enumerate(sorted(self.log.glob("*.json")), 1):
            record = json.loads(path.read_bytes())
            key = record["request"]
            if path.stem != f"{i:03}" or key in self.spent:
                raise ValueError("Noncontiguous or duplicate attempts")
            self.check_budget(record["group"])
            self.records.append(record)
            self.spent.add(key)
            self.counts[record["group"]] += 1
            end = json.loads(path.with_suffix(".done").read_bytes())
            if end["request"] != key or end["end"] < end["start"]:
                raise ValueError("Unmatched response timing")
            self.times.append(end)
            receipt = None
            if end["receipt"] is not None:
                if not re.fullmatch("[a-f0-9]{64}", end["receipt"]):
                    raise ValueError("Invalid receipt path")
                receipt = RawEnvelope.replay(self.folder / (end["receipt"] + ".json"))
                if (receipt.provider != PROVIDER or digest([receipt.endpoint, receipt.params]) != key
                        or receipt.row_count != len(receipt.payload["items"])):
                    raise ValueError("Request mismatch")
            self.cache[key] = receipt
        if {f.stem for f in self.folder.glob("*.json")} != {r["receipt"] for r in self.times if r["receipt"]}:
            raise ValueError("Unaccounted receipt")
        self.limiter.count = len(self.records)
        if self.records:
            self.limiter.last = clock()
        self.audit()

    def check_budget(self, group):
        if len(self.records) >= MAX_ATTEMPTS or self.counts[group] >= LIMITS[group]:
            raise RateLimitError("Attempt budget exhausted")

    def audit(self):
        gaps = [b["start"] - a["start"] for a, b in zip(self.times, self.times[1:])]
        waits = [b["start"] - a["end"] for a, b in zip(self.times, self.times[1:])]
        if any(s < .5 for s in gaps) or any(s < .6 for s in waits):
            raise ValueError("Timing gate failed")
        return {"attempts": len(self.records), "by_domain": dict(self.counts), "limit": MAX_ATTEMPTS,
                "intervals": len(gaps), "send_ge_0.5": sum(x >= .5 for x in gaps),
                "cooldown_ge_0.6": sum(x >= .6 for x in waits), "minimum_send_s": min(gaps, default=None),
                "minimum_cooldown_s": min(waits, default=None), "clock": "perf_counter", "events": self.times}

    def fetch(self, group, api, params, session, settings):
        args = arguments(api, params)
        key = digest([api, args])
        if key in self.spent:
            return self.cache[key]
        self.check_budget(group)
        self.log.mkdir(parents=True, exist_ok=True)
        self.limiter.acquire()
        self.reserve(group, api, args)
        self.counts[group] += 1
        token = settings.tushare_token
        body = {"api_name": api, "token": token, **args}
        receipt = None
        start = self.limiter.clock()
        try:
            with session.post(settings.tushare_http_url, json=body, timeout=(8, 45),
                              allow_redirects=False) as response:
                receipt = decode(response, api, args, token)
        except requests.RequestException:
            pass  # No fabricated HTTP status on transport failure.
        finally:
            end = self.limiter.last = self.limiter.clock()
        evidence = {"request": key, "start": start, "end": end, "utc": self.records[-1]["utc"],
                    "receipt": receipt.archive("probe", self.root).stem if receipt else None}
        with (self.log / f"{len(self.records):03}.done").open("xb") as stream:
            stream.write(canonical(evidence))
        self.times.append(evidence)
        self.cache[key] = receipt
        self.audit()
        return receipt


def collect():
    journal = Journal()
    settings = load_settings()
    if not settings.token_configured or not settings.endpoint_configured or not settings.tushare_http_url.startswith("https://"):
        raise ValueError("No verified configuration")
    with _new_session() as session:
        for group, api, params in plan():
            receipt = journal.fetch(group, api, params, session, settings)
            status = receipt.payload["status"] if receipt else "transport_error"
            print(group, api, status, receipt.row_count if receipt else "-", flush=True)
            if status in ("invalid_credentials", "rate_limited", "transport_error"):
                raise RuntimeError("Probe paused")
    return journal


def day(value):
    if not re.fullmatch(r"\d{8}", str(value)):
        return None
    try:
        return date.fromisoformat(str(value)).isoformat()
    except ValueError:
        return None


def present(value):
    if isinstance(value, str):
        return value.strip().lower() not in ("", "--", "null", "none", "nan", "n/a")
    return value is not None and (not isinstance(value, float) or math.isfinite(value))


def describe(receipt, references):
    dl, old = references
    api, q = receipt.endpoint, receipt.params["params"]
    data = receipt.payload
    fields = data["fields"]
    rows = [dict(zip(fields, row, strict=True)) for row in data["items"]]
    size = len(rows)
    codes = {x["ts_code"] for x in rows if x.get("ts_code")}
    keys = FIELDS[api].split()
    counts = {k: sum(present(r.get(k)) for r in rows) for k in keys}
    dates = {}
    for k in keys:
        if k.endswith("_date"):
            valid = [d for r in rows if (d := day(r.get(k)))]
            dates[k] = {"valid": len(valid), "min": min(valid, default=None), "max": max(valid, default=None)}
    anchor = q.get("trade_date") or q.get("period")
    clock = "trade_date" if "trade_date" in q else "end_date" if "period" in q else "in_date"
    mismatches = sum(day(r.get(clock)) != day(anchor) for r in rows) if anchor else 0
    cap = int(q["limit"]) if "limit" in q else CAP.get(api)
    result = {
        "endpoint": api, "params": q, "status": data["status"], "http": receipt.http_status,
        "business_code": receipt.business_code, "sha256": receipt.response_sha256, "fields": fields,
        "fetched_at_utc": receipt.fetched_at_utc, "rows": size, "unique_stocks": len(codes),
        "non_null": counts, "coverage": {k: n / size if size else None for k, n in counts.items()},
        "dates": dates, "anchor_mismatches": mismatches, "missing_fields": sorted(set(keys) - set(fields)),
        "first": dates.get(clock, {}).get("min") if not mismatches else None,
        "page_size": cap, "at_limit": bool(cap and size >= cap), "has_more": data["has_more"],
        "delisted": sorted(codes.intersection(dl)), "former_codes": sorted(codes.intersection(old)),
        "pre_delisting": sorted({r["ts_code"] for r in rows if r.get("ts_code") in dl
                                 and (d := day(r.get(clock))) and d <= dl[r["ts_code"]]}),
        "after_delisting_rows": sum(1 for r in rows if r.get("ts_code") in dl
                                    and (d := day(r.get(clock))) and d > dl[r["ts_code"]]),
        "seen_000748": "000748.SZ" in codes,
    }
    if api == "index_classify":
        result.update(levels=dict(Counter(r.get("level") for r in rows)), invalid_codes=sum(
            not re.fullmatch(r"\d{6}\.SI", str(r.get("index_code"))) or
            not re.fullmatch(r"\d{6}", str(r.get("industry_code"))) or r.get("src") != "SW2021"
            for r in rows))
    elif api == "index_member_all":
        result.update(query_mismatches=sum(any(r.get(k) != v for k, v in q.items()) for r in rows),
                      invalid_intervals=sum(not day(r.get("in_date")) or
                          (r.get("is_new") == "N" and not day(r.get("out_date"))) or
                          (present(r.get("out_date")) and (day(r["out_date"]) or "") < day(r["in_date"]))
                          for r in rows),
                      open_delisted=sorted({r["ts_code"] for r in rows if r.get("ts_code") in dl
                                            and not present(r.get("out_date"))}))
    elif api.endswith("_vip"):
        clocks = [(day(r.get("ann_date")), day(r.get("f_ann_date")), day(r.get("end_date"))) for r in rows]
        result.update(disclosure_disagreements=sum(a != b for a, b, _ in clocks),
                      invalid_clocks=sum(not a or not b or not e or min(a, b) < e for a, b, e in clocks),
                      after_window=sum(1 for a, b, _ in clocks if a and b and max(a, b) > "2026-11-30"),
                      update_flags=dict(Counter(str(r.get("update_flag")) for r in rows)),
                      repeated_stock_period_rows=size - len({(r.get("ts_code"), r.get("end_date")) for r in rows}))
    return result


NAMES = {"A": "申万行业", "B": "龙虎榜及席位", "C": "资金流及两融", "D": "现金流及资产负债表"}
BUDGET = {
    "A": "约 63 次起，目录 1 次，加 31 个一级行业各查 Y/N，满 2,000 行续页，另核旧版分类",
    "B": "约 5,284 次，两接口各 2,642 个交易日，每日一页起",
    "C": "约 5,284 次，资金流、两融各 2,642 次，满 6,000 行续页",
    "D": "47 季含 2015 预热，两表首屏 94 次，已见续页另计，按每表每季 2–3 页预留 188–282 次",
}
CLOCK = {
    "A": "受限。按有效期和上市区间取交集，另需分类版本及当时公告证据。不得将 SW2021 回填为 2016 年已知分类",
    "B": "有条件。榜单按收盘后信息处理，核对发布时刻，最早次交易日开盘。席位缺值保留为空",
    "C": "有条件。资金流最早次交易日开盘。两融滞后更新，缺到达证据时再顺延一会话，禁止当日使用",
    "D": "受限。按两表各自较晚公告日再取两表皆可见时点，次交易日准入。隔离无效日期、退市后期间与窗外公告，保留所有版本并核验同日冲突",
}


def summarize(group, samples):
    coverage = {}
    for api in dict.fromkeys(s["endpoint"] for s in samples):
        part = [s for s in samples if s["endpoint"] == api]
        n = sum(x["rows"] for x in part)
        totals = {k: sum(x["non_null"].get(k, 0) for x in part) for k in FIELDS[api].split()}
        coverage[api] = {"rows": n, "first": min((s["first"] for s in part if s["first"]), default=None),
                         "non_null": totals, "coverage": {k: v / n if n else None for k, v in totals.items()}}
    flags = Counter(s["status"] for s in samples)
    issues = []
    if flags["ok"] != LIMITS[group]:
        issues.append("请求未全部成功")
    if any(not x["rows"] for x in samples):
        issues.append("存在空样本")
    if any(x["missing_fields"] or any(n < x["rows"] for k, n in x["non_null"].items()
                                     if k != "out_date" or x["params"].get("is_new") == "N") for x in samples):
        issues.append("核心字段不齐")
    if any(x["at_limit"] or x["has_more"] for x in samples):
        issues.append("需要续页")
    if any(x["anchor_mismatches"] or x.get("query_mismatches") or x.get("invalid_codes")
           or x.get("invalid_intervals") or x.get("invalid_clocks") for x in samples):
        issues.append("存在日期、分类或代码异常")
    if any(x.get("open_delisted") for x in samples):
        issues.append("退市代码仍有开放区间")
    if group == "A":
        issues.append("缺历史版本发布时间")
    if group == "D":
        issues.append("需核验财报版本链")
    if any(x["after_delisting_rows"] for x in samples):
        issues.append("存在退市日后记录")
    first = min((x["first"] for x in samples if x["first"]), default=None)
    if not first or not flags["ok"]:
        verdict = "NO-GO"
    else:
        verdict = "PARTIAL" if issues else "GO"
    return {"domain": NAMES[group], "permission": dict(flags), "first": first, "endpoints": coverage,
            "pre_delisting": sorted({c for x in samples for c in x["pre_delisting"]}),
            "former_codes": sorted({c for x in samples for c in x["former_codes"]}),
            "pit": CLOCK[group], "estimated_requests": BUDGET[group], "verdict": verdict, "issues": issues}


def report(journal, references):
    queries = list(plan())
    if len(journal.records) != len(queries):
        raise ValueError("Incomplete survey")
    samples = {g: [] for g in LIMITS}
    for record, (group, api, params) in zip(journal.records, queries, strict=True):
        key = digest([api, arguments(api, params)])
        if record["group"] != group or record["request"] != key:
            raise ValueError("Survey plan mismatch")
        receipt = journal.cache[key]
        if receipt is None:
            raise ValueError("No HTTP receipt")
        samples[group].append(describe(receipt, references))
    return {"window": ["2016-01-01", "2026-11-30"], "attempt_audit": journal.audit(),
            "offline_replay": {"http": 0, "byte_identical": True},
            "docs": {k: f"https://tushare.pro/document/2?doc_id={v}" for k, v in DOCS.items()},
            "reference": {"is_delisted": len(references[0]), "former_codes": len(references[1]),
                          "sha256": digest(references)},
            "domains": {g: summarize(g, part) for g, part in samples.items()}, "samples": samples}


def markdown(result):
    audit = result["attempt_audit"]
    n = audit["intervals"]
    samples = result["samples"]
    text = [
        "# Tushare 历史 PIT 接口实测",
        "",
        "目标窗为 2016-01-01 至 2026-11-30，另取 2015 年报预热。仅核验数据能力，未运行交易或因子统计。",
        f"实发 {audit['attempts']}/35 次，四域顺序为 9、9、8、6。禁用重试及重定向。"
        f"发送间隔 ≥0.5 秒 {audit['send_ge_0.5']}/{n}，最短 {audit['minimum_send_s']:.6f} 秒。"
        f"响应关闭后冷却 ≥0.6 秒 {audit['cooldown_ge_0.6']}/{n}，最短 {audit['minimum_cooldown_s']:.6f} 秒。"
        "两项均为 100%。以单调高精度计时器包围同步 POST 和响应解析，原始读数见 JSON。"
        "重读本地回执、逐个校验 SHA-256，零 HTTP 重建 Markdown 和 JSON，两份均逐字节相同。",
        "",
        "## 回填裁决",
        "",
        "|域|成功/尝试|最早实测|退市前命中代码数 / 改码旧码数|预算估计|裁决|",
        "|---|---:|---|---:|---|---|",
    ]
    for g, x in result["domains"].items():
        text.append(f"|{g} {x['domain']}|{x['permission'].get('ok', 0)}/{LIMITS[g]}|{x['first'] or '无'}|"
                    f"{len(x['pre_delisting'])} / {len(x['former_codes'])}|{x['estimated_requests']}|**{x['verdict']}**|")
    text += [
        "",
        "GO 仅表示可以规划回填。PARTIAL 需要补齐字段、分页或版本证据。缺乏有效日期样本则为 NO-GO。"
        "日频预算按 131 个月 × 242/12 取整，未计重试。锚点命中不能证明全年连续覆盖。",
        f"只对照签发 IS 证券名录的 {result['reference']['is_delisted']} 个退市代码和 "
        f"{result['reference']['former_codes']} 个核验旧码。退市命中要求事件日、纳入日或报告期末不晚于退市日。"
        "命中表明样本保留部分老股，不能排除幸存者偏差。未读取 OOS 目录。",
    ]
    for g, x in result["domains"].items():
        part = samples[g]
        text += ["", f"## {g}　{x['domain']} · {x['verdict']}", "", x["pit"] + "。",
                 "观察到" + "、".join(x["issues"]) + "。" if x["issues"] else "所有抽样字段完整，锚点与分页信号一致。",
                 "", "### 接口非空率", "", "按行汇总，有效零值计入。空样本不计分母，日期合法性另验。", ""]
        for api, endpoint in x["endpoints"].items():
            cover = "，".join(f"{k} {v:.2%}" if v is not None else f"{k} 无样本"
                              for k, v in endpoint["coverage"].items())
            text.append(f"- [{api}]({result['docs'][api]}) 共 {endpoint['rows']:,} 行，"
                        f"最早 {endpoint['first'] or '无日期'}。{cover}。")
        text += ["", "### 逐请求证据", "",
                 "|接口|条件|HTTP / 业务码|行数|最早日期|页长 / 续页|退市前命中|退市样本 000748|",
                 "|---|---|---|---:|---|---|---:|---|"]
        for s in part:
            params = " ".join(f"{k}={v}" for k, v in sorted(s["params"].items()) if k not in ("limit", "offset"))
            text.append(f"|{s['endpoint']}|{params}|{s['http']} / {s['business_code']}|{s['rows']}|"
                        f"{s['first'] or '—'}|{s['page_size'] or '—'} / {s['has_more']}|"
                        f"{len(s['pre_delisting'])}|{'是' if s['seen_000748'] else '否'}|")
        text.append("")
        if g == "A":
            cat = part[0]
            text.append(f"SW2021 各级行数为 {cat['levels']}。指数代码按六位数字加 .SI、行业代码按六位数字校验，"
                        f"代码或来源异常 {cat['invalid_codes']} 行。")
            for flag in ("Y", "N"):
                subset = [s for s in part if s["params"].get("is_new") == flag]
                text.append(f"查询 is_new={flag} 得到 {sum(s['rows'] for s in subset)} 行，"
                            f"有退出日 {sum(s['dates']['out_date']['valid'] for s in subset)} 行，"
                            f"与查询条件不符 {sum(s['query_mismatches'] for s in subset)} 行。")
            unclosed = sorted({c for s in part[1:] for c in s["open_delisted"]})
            text.append("全历史需联合 Y 与 N。开放区间内已退市代码为 " + ("、".join(unclosed) or "无") +
                        "。单股 N 为空只说明未见退出行，无法据此推断所有历史归属。")
        elif g == "B":
            text.append("按上榜原因或席位一股可有多行。仅测试 2016 年 1 月的一个交易日。"
                        "不得把席位买卖缺值补成零，也不能把所有席位当作机构。")
        elif g == "C":
            text.append("两融只抽首尾两天。旧码命中 " + ("、".join(x["former_codes"]) or "无") +
                        "。未达单页上限也须核对逐日股票集合和到达时点。")
        else:
            text += ["页长 5,000 为请求设置。下表按原始行统计，后续应按报告口径、可见日期和版本对齐，"
                     "排查退市后沿用代码或报表延续，禁止直接拼接两张首屏。", "",
                     "|表与期间|最早公告|公告日与实际公告日不同|时钟无效|较晚公告超窗|期末晚于退市|同股同周期额外行|",
                     "|---|---|---:|---:|---:|---:|---:|"]
            for s in part:
                text.append(f"|{s['endpoint']} {s['params']['period']}|{s['dates']['ann_date']['min']}|"
                            f"{s['disclosure_disagreements']}|{s['invalid_clocks']}|{s['after_window']}|"
                            f"{s['after_delisting_rows']}|{s['repeated_stock_period_rows']}|")
            text += ["", f"若按 47 季双表首屏加实测已确认的续页，至少 {94 + sum(s['has_more'] is True for s in part)} 次。"
                     "预算区间仅用于规划，真实页数需回填时核验。"]
    return "\n".join(text) + "\n"


def render(journal, references):
    result = report(journal, references)
    return {"md": markdown(result).encode("utf-8"),
            "json": (json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")}


def publish(replay_only):
    references = survivor_reference()
    journal = Journal() if replay_only else collect()
    outputs = render(journal, references)
    if outputs != render(Journal(), survivor_reference()):
        raise ValueError("Replay drift")
    files = {PROJECT_ROOT / f"reports/probe_tushare_alpha.{ext}": data for ext, data in outputs.items()}
    if any(path.is_symlink() or path.resolve() != path for path in files):
        raise ValueError("Redirected output")
    for path, data in files.items():
        if path.exists() and path.read_bytes() != data:
            raise ValueError("Existing report differs from replay")
    for path, data in files.items():
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(data)
        print(path.name, sha256(data).hexdigest())

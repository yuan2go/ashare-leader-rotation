"""Documentation-gated availability sampling. No return series or strategy inputs."""

from collections import defaultdict
from datetime import UTC, date, datetime
from hashlib import sha256
import json
from math import ceil
import re

import requests

from .base import AuthError, EndpointUnavailableError, GatewayPayloadError, RateLimitError
from .ths_financial import GROUP_LIMITS, HOST, rows_of

DATES = ("2016-01-15", "2018-06-15", "2020-07-15", "2022-06-15", "2024-02-05", "2026-11-20")
SNAPSHOT = "/api/a-share/prices/snapshot"
BOARD = "/api/a-share/special-data/dragon-tiger-list"
UP = "/api/a-share/special-data/limit-up-pool"
INDEX = "/api/a-share-index/catalog/ths-index-list"
NAMES = {"A": "龙虎榜", "B": "涨跌停与炸板", "C": "行业与概念", "D": "公司行动"}
PATH = re.compile(r"/api/[a-z0-9_-]+(?:/[a-z0-9_-]+)+")
DAY_KEYS = ("trade_date", "date", "tradeDate", "query_date", "trading_date")
CODE_KEYS = ("thscodes", "thscode", "index_code", "indexCode", "code")
KNOWN_DELISTED = "000748"


def documents():
    """Use a different, unauthenticated session. Do not follow links from the documents."""
    texts = {}
    with requests.Session() as session:
        session.trust_env = False
        for name in ("llms.txt", "llms-full.txt"):
            try:
                response = session.get(f"{HOST}/{name}", timeout=(5, 30), allow_redirects=False)
            except requests.RequestException:
                raise EndpointUnavailableError("Official documentation unavailable") from None
            if response.status_code != 200:
                if name == "llms.txt":
                    raise EndpointUnavailableError("Missing official endpoint index")
                break
            texts[name] = response.content.decode("utf-8-sig")
            if name == "llms.txt" and all(k in texts[name] for k in (
                    SNAPSHOT, "thscodes", BOARD, "board_type", "hot_money", UP, INDEX, "参数说明", "分红", "成分")):
                break
    return texts


def contracts(texts):
    """Bind parameter evidence to the cited path, never send a constructed endpoint."""
    sections = defaultdict(list)
    for text in texts.values():
        active = None
        for line in text.splitlines():
            found = set(PATH.findall(line))
            if found:
                active = next(iter(found)) if len(found) == 1 else None
            elif re.match(r"^#{1,3}\s", line):
                active = None
            if active:
                sections[active].append(line)
    return {k: "\n".join(v) for k, v in sections.items()}


def parameter(section, names):
    for key in names:
        if re.search(r"(?<![a-zA-Z0-9_])" + re.escape(key) + r"(?![a-zA-Z0-9_])", section):
            return key
    return None


def choose(spec, pattern):
    matches = [path for path, section in spec.items()
               if re.search(pattern, path + " " + section.splitlines()[0], re.I)]
    return matches[0] if len(matches) == 1 else None


def historical(section, day):
    key = parameter(section, DAY_KEYS)
    if not key:
        return None
    compact = re.search(r"yyyyMMdd|20\d{6}\b", section, re.I) and "yyyy-mm-dd" not in section.lower()
    return {key: day.replace("-", "") if compact else day}


def _date(value):
    try:
        return date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        return None


def describe(receipt, rows, anchor):
    keys = sorted({k for row in rows for k in row})
    valid = {k: sum(row.get(k) not in (None, "", "--", "N/A", "null") for row in rows) for k in keys}
    coverage = {k: n / len(rows) for k, n in valid.items()}
    date_fields = {}
    for key in keys:
        if re.search(r"date|日期|交易日|除息日|除权日|生效日|剔除日", key, re.I):
            values = sorted({day for row in rows if (day := _date(row.get(key)))})
            if values:
                date_fields[key] = [values[0], values[-1]]
    trading = [span for k, span in date_fields.items() if k in (*DAY_KEYS, "交易日", "交易日期", "日期")]
    pagination = {}
    for obj in (receipt.payload, receipt.payload.get("data")):
        if isinstance(obj, dict):
            pagination.update({k: v for k, v in obj.items() if re.fullmatch(
                "page|pages|page_size|pageSize|limit|offset|has_more|hasMore|total|total_count", k)
                and type(v) in (int, bool)})
    return {"http_status": receipt.http_status, "code": receipt.business_code, "rows": len(rows),
            "sha256": receipt.response_sha256, "fields": coverage, "dates": date_fields,
            "anchor_match": (all(pair == [anchor, anchor] for pair in trading) if anchor and trading else None),
            "pagination": pagination, "known_delisted_seen": any(
                str(v).split(".")[0] == KNOWN_DELISTED for row in rows for v in row.values())}


class Survey:
    def __init__(self, client, spec):
        self.api, self.spec = client, spec
        self.samples = defaultdict(list)
        self.notes = defaultdict(list)

    def ask(self, group, path, params, anchor=None):
        if self.api.counts[group] >= GROUP_LIMITS[group]:
            self.notes[group].append("分组请求预算已用尽")
            return []
        if path not in self.spec or params is None or any(
                not parameter(self.spec[path], [key]) for key in params):
            self.notes[group].append("官方清单未能唯一确认路径或参数，未调用")
            return []
        sample = {"endpoint": path, "params": params, "anchor": anchor}
        self.samples[group].append(sample)
        try:
            receipt = self.api.get(path, params, group=group)
            rows = rows_of(receipt.payload)
            sample.update(describe(receipt, rows, anchor))
            return rows
        except AuthError:
            raise
        except (EndpointUnavailableError, RateLimitError, GatewayPayloadError) as exc:
            sample["error"] = type(exc).__name__
            return []

    def boards(self):
        section = self.spec.get(BOARD, "")
        days = []
        for day in DATES:
            params = historical(section, day)
            if params and parameter(section, ["all"]):
                rows = self.ask("A", BOARD, {**params, "board_type": "all"}, day)
                if rows and self.samples["A"][-1]["anchor_match"] is not False:
                    days.append(day)
        for day in dict.fromkeys(days[:1] + days[-1:]):
            for kind in ("org", "hot_money"):
                if parameter(section, [kind]):
                    self.ask("A", BOARD, {**historical(section, day), "board_type": kind}, day)
        self.notes["A"].append("抽样未见退市股不能证明存在幸存者偏差，见到个例也不能排除该偏差")

    def limits(self):
        paths = (UP, choose(self.spec, r"limit-down-pool|跌停池"),
                 choose(self.spec, r"(?:broken|break|failed|open)-limit(?:-up)?-pool|炸板池"))
        for path in paths:
            if path not in self.spec:
                self.notes["B"].append("清单未唯一定位一个池，未请求")
                continue
            for day in (DATES if path == UP else (DATES[0], DATES[-1])):
                self.ask("B", path, historical(self.spec[path], day), day)
        self.notes["B"].append("10 次上限内优先涨停池六锚点，跌停与炸板各首尾两点")

    def classifications(self):
        text = self.spec.get(INDEX, "")
        key = parameter(text, ("index_type", "type", "category", "indexType"))
        member = choose(self.spec, r"ths.*(?:constituent|member|component)|同花顺.*成分")
        member_text = self.spec.get(member, "")
        code_key = parameter(member_text, CODE_KEYS)
        for kind in ("industry", "concept"):
            if not key or not parameter(text, [kind]):
                self.notes["C"].append(f"未核实 {kind} 分类参数")
                continue
            rows = self.ask("C", INDEX, {key: kind})
            if not rows or not code_key:
                continue
            code = next((str(rows[0][k]) for k in CODE_KEYS if rows[0].get(k)), None)
            if not code or not re.fullmatch(r"[A-Za-z0-9.]+", code):
                continue
            if not historical(member_text, DATES[-1]):
                self.ask("C", member, {code_key: code})
                self.notes["C"].append("成分接口未确认历史日期参数")
                continue
            snapshots = []
            for day in ("2016-06-30", DATES[-1]):
                data = self.ask("C", member, {code_key: code, **historical(member_text, day)}, day)
                if data:
                    ids = {str(row[k]) for row in data for k in (*CODE_KEYS, "ts_code", "股票代码") if row.get(k)}
                    snapshots.append(ids)
            if len(snapshots) == 2 and all(snapshots):
                self.notes["C"].append(f"{kind} 两日期成分对称差 {len(snapshots[0] ^ snapshots[1])} 个")
        self.notes["C"].append("未独立核实历史生效、剔除及可见时点前禁止历史行业归因")

    def actions(self):
        path = choose(self.spec, r"dividend|分红送转|分红配股|权益分派")
        section = self.spec.get(path, "")
        key = parameter(section, CODE_KEYS)
        if not key:
            self.notes["D"].append("未唯一确认分红端点及证券参数")
            return
        for code in ("600519.SH", "000748.SZ"):
            params = {key: code}
            if all(parameter(section, [k]) for k in ("start_date", "end_date")):
                params.update(start_date="2016-01-01", end_date="2026-11-30")
            self.ask("D", path, params)
        self.notes["D"].append("抽样无法验证完整分红、送转和退市链，保留现有复权口径")


    def assessment(self, group):
        samples = self.samples[group]
        usable = [r for r in samples if r.get("rows") and r.get("anchor_match") is not False]
        observed = [r["anchor"] for r in usable if r["anchor"] and r["anchor_match"]]
        if group == "D":
            observed.extend(lo for r in usable for key, (lo, _) in r["dates"].items()
                            if re.search(r"除权|除息|ex_?date", key, re.I))
        first = min(observed, default=None)
        budget = {"A": "约 7,926 次，3 类榜单 × 2,642 日 × 每日 1 页",
                  "B": "约 7,926 次，3 个独立池 × 2,642 日 × 每日 1 页",
                  "C": "按日快照约 2,642 × 每日指数数 × 页数，完整变更表约指数数 × 页数",
                  "D": "全历史单股查询约证券数 × 页数，若逐年则再乘 11"}[group]
        pages = []
        for r in usable:
            meta = r["pagination"]
            total = meta.get("total") or meta.get("total_count")
            if total:
                pages.append(ceil(total / r["rows"]))
        notes = list(dict.fromkeys(self.notes[group]))
        if not observed:
            notes.append("未取得可核实的历史日期，不能从非空返回推断最早覆盖年份")
        if pages:
            notes.append(f"按样本总数与返回行数估算，单次查询需 {min(pages)} 至 {max(pages)} 页")
        return {"name": NAMES[group], "attempts": self.api.counts[group], "first_verified": first,
                "earliest_verified_year": int(first[:4]) if first else None,
                "verdict": "PARTIAL" if usable and group != "C" else "NO-GO",
                "pit": "NO-GO for historical PIT industry" if group == "C" else "公告和版本时钟未验证",
                "estimated_backfill": budget, "notes": notes, "samples": samples}


def render(result):
    lines = ["# 同花顺历史数据能力探针", f"实发数据请求 {result['requests']} 次，包含重试。"
             "仅核验接口和字段。最早日期为已核实样本下界，回填预算按每年 242 个交易日粗估，"
             "实际页数及重试另计。", "## 官方契约", *[f"- [{k}]({HOST}/{k}) · SHA-256 {v}"
             for k, v in result["documentation"].items()]]
    for name, domain in result["domains"].items():
        label = "🔴 **NO-GO for historical PIT industry**" if name == "C" else domain["pit"]
        lines.extend([f"## {name} · {domain['name']} · {domain['verdict']}", label,
                      f"最早核实日期 {domain['first_verified'] or '未确认'}。实发 {domain['attempts']} 次。"
                      f"估算回填 {domain['estimated_backfill']}。", *domain["notes"]])
        for row in domain["samples"]:
            lines.append(f"### {row['endpoint']} " + json.dumps(row["params"], ensure_ascii=False))
            if "error" in row:
                lines.append("请求未完成，错误类型为 " + row["error"])
                continue
            lines.append(f"返回 {row['rows']} 行。锚点匹配 {row['anchor_match']}。"
                         f"已知退市样本 000748 命中 {row['known_delisted_seen']}。"
                         f"分页证据 {row['pagination']}。")
            lines.append("、".join(f"{k} {rate:.1%}" for k, rate in row["fields"].items()))
    return "\n\n".join(lines) + "\n"


def probe(client, root):
    texts = documents()
    spec = contracts(texts)
    if not parameter(spec.get(SNAPSHOT, ""), ["thscodes"]):
        raise EndpointUnavailableError("Cannot verify official snapshot contract")
    survey = Survey(client, spec)
    connected = survey.ask("auth", SNAPSHOT, {"thscodes": "600519.SH"})
    if connected:
        survey.boards()
        survey.limits()
        survey.classifications()
        survey.actions()
    result = {"status": "measured" if connected else "snapshot_unconfirmed",
              "fetched_at_utc": datetime.now(UTC).isoformat(), "requests": client.limiter.count,
              "budget": GROUP_LIMITS, "snapshot": survey.samples["auth"],
              "documentation": {name: sha256(text.encode()).hexdigest() for name, text in texts.items()},
              "domains": {group: survey.assessment(group) for group in NAMES}}
    output = root / "reports"
    output.mkdir(exist_ok=True)
    (output / "probe_ths_alpha.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (output / "probe_ths_alpha.md").write_text(render(result), encoding="utf-8")
    return result

"""Documentation-gated availability sampling. No return series or strategy inputs."""

from collections import Counter, defaultdict
from datetime import UTC, date, datetime, time
from hashlib import sha256
import json
import re

import requests

from ..config import SHANGHAI
from .base import (AuthError, EndpointUnavailableError, GatewayPayloadError, RateLimitError,
                   RawEnvelope, canonical, digest)
from .ths_financial import GROUP_LIMITS, HOST, rows_of

DATES = ("2016-01-15", "2018-06-15", "2020-07-15", "2022-06-15", "2024-02-05", "2026-11-20")
SNAPSHOT = "/api/a-share/prices/snapshot"
BOARD = "/api/a-share/special-data/dragon-tiger-list"
UP = "/api/a-share/special-data/limit-up-pool"
INDEX = "/api/a-share-index/catalog/ths-index-list"
MEMBERS = "/api/a-share-index/constituents/ths-stock-list"
ACTION = "/api/a-share/corporate-actions/adjustment-factors"
DOWN = "/api/a-share/special-data/limit-down-pool"
BREAK = "/api/a-share/special-data/limit-break-pool"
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
    # Only parse GET signature blocks and their own query tables in the full reference.
    full = texts.get("llms-full.txt", "")
    if full:
        parts = re.split(r"(?m)^GET (/api/[\w/-]+)[ \t]*\r?$", full)
        result = {}
        for path, part in zip(parts[1::2], parts[2::2]):
            section = re.split(r"(?m)^#{2,4} 请求示例", part, maxsplit=1)[0]
            fields = re.findall(r"(?m)^\|\s*\x60(\w+)\x60\s*\|\s*query\s*\|.*$", section)
            if fields:
                result[path] = "\n".join(line for line in section.splitlines() if "| query |" in line)
        return result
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
    if parameter(section, ["date_ms"]):
        midnight = datetime.combine(date.fromisoformat(day), time.min, SHANGHAI)
        return {"date_ms": int(midnight.timestamp() * 1000), "page": 1, "size": 200}
    key = parameter(section, DAY_KEYS)
    if not key:
        return None
    compact = re.search(r"yyyyMMdd|20\d{6}\b", section, re.I) and "yyyy-mm-dd" not in section.lower()
    return {key: day.replace("-", "") if compact else day}


def _date(value):
    try:
        if isinstance(value, int) and 100_000_000_000 < abs(value) < 10_000_000_000_000:
            return datetime.fromtimestamp(value / 1000, SHANGHAI).date().isoformat()
        return date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        return None


def describe(receipt, rows, anchor):
    keys = sorted({k for row in rows for k in row})
    def present(value):
        if isinstance(value, str):
            return value.strip().lower() not in ("", "--", "n/a", "null")
        return value is not None and value != [] and value != {}

    valid = {k: sum(present(row.get(k)) for row in rows) for k in keys}
    coverage = {k: n / len(rows) for k, n in valid.items()}
    date_fields = {}
    for key in keys:
        if re.search(r"date|日期|交易日|除息日|除权日|生效日|剔除日", key, re.I):
            values = sorted({day for row in rows if (day := _date(row.get(key)))})
            if values:
                date_fields[key] = [values[0], values[-1]]
    data = receipt.payload.get("data")
    data = data if isinstance(data, dict) else {}
    echoed = _date(data.get("trade_date"))
    ready = _date(data.get("timestamp"))
    if echoed:
        date_fields["trade_date"] = [echoed, echoed]
    trading = [span for k, span in date_fields.items() if k in (*DAY_KEYS, "交易日", "交易日期", "日期")]
    pagination = {}
    for obj in (receipt.payload, data, data.get("pagination")):
        if isinstance(obj, dict):
            pagination.update({k: v for k, v in obj.items() if re.fullmatch(
                "page|size|pages|page_size|pageSize|limit|offset|has_more|hasMore|total|total_count", k)
                and type(v) in (int, bool)})
    details = {}
    if receipt.endpoint == ACTION:
        events = [(_date(row.get("ex_date_ms")), row) for row in rows]
        dated = [(day, row) for day, row in events if day]
        window = [(d, r) for d, r in dated if "2016-01-01" <= d <= "2026-11-30"]
        observed = datetime.fromisoformat(receipt.fetched_at_utc).astimezone(SHANGHAI).date().isoformat()
        details = {"window_events": len(window), "post_fetch_ex_dates": sorted(d for d, _ in dated if d > observed),
                   "window_first": min((d for d, _ in window), default=None),
                   "window_last": max((d for d, _ in window), default=None),
                   "window_cash_positive": sum(float(r.get("dividend_per_share") or 0) > 0 for _, r in window),
                   "window_bonus_positive": sum(float(r.get("per_share_bonus") or 0) > 0 for _, r in window),
                   "duplicate_dates": len(dated) - len({d for d, _ in dated})}
    if receipt.endpoint == BOARD:
        details.update(delisting_label_rows=sum("退" in str(r.get("name", "")) for r in rows),
                       missing_thscode_tickers=sorted({r["ticker"] for r in rows if not r.get("thscode") and r.get("ticker")}),
                       unique_tickers=len({r["ticker"] for r in rows if r.get("ticker")}))
    return {**details, "http_status": receipt.http_status, "code": receipt.business_code, "rows": len(rows),
            "fetched_at_utc": receipt.fetched_at_utc, "non_null": valid,
            "sha256": receipt.response_sha256, "fields": coverage, "dates": date_fields,
            "trade_date": echoed, "timestamp_day": ready,
            "echoed_board": data.get("board_type"), "echoed_code": data.get("thscode"),
            "groups": len(data.get("hot_money_items") or []), "source_count": data.get("count"),
            "unique_stocks": len({r["thscode"] for r in rows if r.get("thscode")}),
            "cash_positive": sum(float(row.get("dividend_per_share") or 0) > 0 for row in rows),
            "bonus_positive": sum(float(row.get("per_share_bonus") or 0) > 0 for row in rows),
            "anchor_match": (all(pair == [anchor, anchor] for pair in trading) if anchor and trading else None),
            "pagination": pagination, "known_delisted_seen": any(
                str(row.get(k)).split(".")[0] == KNOWN_DELISTED for row in rows for k in ("thscode", "ticker"))}


class ProbeLog:
    """Replay by exact endpoint and arguments. Charge each attempt before transport, across invocations."""

    def __init__(self, api):
        self.api = api
        self.cache, self.spent = {}, set()
        self.records = []
        if api.archive_root is None:
            return
        folder = api.archive_root / "ths_financial/probe"
        self.log = folder / "attempts"
        if self.log.resolve() != self.log.absolute():
            raise ValueError("Redirected probe journal")
        self.log.mkdir(parents=True, exist_ok=True)
        for i, path in enumerate(sorted(self.log.glob("*.json")), 1):
            record = json.loads(path.read_bytes())
            if path.stem != f"{i:03}" or record["group"] not in GROUP_LIMITS:
                raise ValueError("Invalid attempt journal")
            self.spent.add(record["request"])
            self.records.append(record)
        counts = Counter(r["group"] for r in self.records)
        if len(self.records) > api.limiter.limit or any(counts[k] > v for k, v in GROUP_LIMITS.items()):
            raise ValueError("Attempt budget already exceeded")
        api.limiter.count = len(self.records)
        api.counts.update(counts)
        if self.records:
            api.limiter.last = api.limiter.clock()
        for path in sorted(folder.glob("*.json")):
            receipt = RawEnvelope.replay(path)
            key = digest([receipt.endpoint, receipt.params])
            if key not in self.spent or receipt.provider != "ths_financial":
                raise ValueError("Unaccounted receipt")
            old = self.cache.get(key)
            if old is None or old.fetched_at_utc < receipt.fetched_at_utc:
                self.cache[key] = receipt
        api.before_request = self.reserve

    def reserve(self, group, endpoint, params):
        fingerprint = digest([endpoint, params])
        record = {"group": group, "request": fingerprint, "utc": datetime.now(UTC).isoformat()}
        with (self.log / f"{len(self.records) + 1:03}.json").open("xb") as stream:
            stream.write(canonical(record))
        self.records.append(record)
        self.spent.add(fingerprint)


class Survey:
    def __init__(self, client, spec):
        self.api, self.spec = client, spec
        self.log = ProbeLog(client)
        self.samples = defaultdict(list)
        self.notes = defaultdict(list)

    def ask(self, group, path, params, anchor=None):
        key = digest([path, params])
        if key not in self.log.spent and self.api.counts[group] >= GROUP_LIMITS[group]:
            self.notes[group].append("分组请求预算已用尽")
            return []
        if path not in self.spec or params is None or any(
                not parameter(self.spec[path], [key]) for key in params):
            self.notes[group].append("官方清单未能唯一确认路径或参数，未调用")
            return []
        sample = {"endpoint": path, "params": params, "anchor": anchor, "request": key}
        self.samples[group].append(sample)
        try:
            receipt = self.log.cache.get(key)
            if receipt is None:
                if key in self.log.spent:
                    # One snapshot, up to two transport retries across interrupted invocations.
                    if group != "auth" or self.api.counts[group] >= GROUP_LIMITS[group]:
                        sample["error"] = "NoReceipt"
                        return []
                    self.api.limiter.sleep(2 ** (self.api.counts[group] - 1))
                receipt = self.api.get(path, params, group=group)
                self.log.cache[key] = receipt
            elif receipt.http_status != 200 or type(receipt.business_code) is not int or receipt.business_code != 0:
                raise GatewayPayloadError("Cached gateway error")
            rows = rows_of(receipt.payload)
            sample.update(describe(receipt, rows, anchor))
            return rows
        except AuthError:
            raise
        except (EndpointUnavailableError, RateLimitError, GatewayPayloadError) as exc:
            receipt = self.log.cache.get(key) or self.api.last_receipt
            if receipt and (receipt.endpoint, receipt.params) == (path, params):
                self.log.cache[key] = receipt
                sample.update(http_status=receipt.http_status, code=receipt.business_code,
                              sha256=receipt.response_sha256, fetched_at_utc=receipt.fetched_at_utc)
                message = receipt.payload.get("message")
                if message in ("date must be within one year", "Invalid parameter format",
                               "Unknown thscode: 000748.SZ"):
                    sample["message"] = message
            sample["error"] = type(exc).__name__
            if isinstance(exc, EndpointUnavailableError) and receipt is None:
                sample["transport"] = str(exc)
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
        paths = (UP, DOWN if DOWN in self.spec else choose(self.spec, r"limit-down-pool|跌停池"),
                 BREAK if BREAK in self.spec else choose(self.spec, r"broken-limit-up-pool|炸板池"))
        for path in paths:
            if path not in self.spec:
                self.notes["B"].append("清单未唯一定位一个池，未请求")
                continue
            for day in (DATES if path == UP else (DATES[0], DATES[-1])):
                self.ask("B", path, historical(self.spec[path], day), day)
        self.notes["B"].append("10 次上限内优先涨停池六锚点，跌停与炸板各首尾两点")

    def classifications(self):
        text = self.spec.get(INDEX, "")
        key = parameter(text, ("tag", "index_type", "type", "category", "indexType"))
        member = MEMBERS if MEMBERS in self.spec else choose(self.spec, r"ths.*(?:constituent|member|component)|同花顺.*成分")
        member_text = self.spec.get(member, "")
        code_key = parameter(member_text, CODE_KEYS)
        for kind in ("industry", "cn_concept" if key == "tag" else "concept"):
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
        path = ACTION if ACTION in self.spec else choose(self.spec, r"dividend|分红送转|分红配股|权益分派")
        section = self.spec.get(path, "")
        key = parameter(section, CODE_KEYS)
        if not key:
            self.notes["D"].append("未唯一确认分红端点及证券参数")
            return
        for code in ("600519.SH", "000001.SZ", "000748.SZ"):
            params = {key: code}
            if all(parameter(section, [k]) for k in ("start_date", "end_date")):
                params.update(start_date="2016-01-01", end_date="2026-11-30")
            self.ask("D", path, params)
        self.notes["D"].append("抽样无法验证完整分红、送转和退市链，保留现有复权口径")

    def assessment(self, group):
        from .ths_assessment import assess
        return assess(group, self.samples[group], self.api.counts[group], self.notes[group])


class Replay:
    """No key or HTTP session. Abort on an unrecorded query."""

    def __init__(self, root):
        from .base import RateLimiter
        self.archive_root = root / "data/raw"
        self.limiter = RateLimiter()
        self.counts = dict.fromkeys(GROUP_LIMITS, 0)
        self.last_receipt = None

    def get(self, *args, **kwargs):
        raise ValueError("Missing offline receipt")


def probe(client, root):
    folder = root / "data/raw/ths_financial/contracts"
    names = ("llms.txt", "llms-full.txt")
    if all((folder / name).is_file() for name in names):
        texts = {k: (folder / k).read_bytes().decode("utf-8-sig") for k in names}
        # Check the public catalog on the same TLS connection before sending credentials.
        # A completely archived run remains offline.
        stored = root / "data/raw/ths_financial/probe"
        if not isinstance(client, Replay) and not any(stored.glob("*.json")):
            for attempt in range(3):
                try:
                    response = client.session.get(HOST + "/llms.txt", timeout=(15, 45), allow_redirects=False)
                    break
                except requests.ConnectionError:
                    if attempt == 2:
                        raise EndpointUnavailableError("Documentation transport failed") from None
                    client.limiter.sleep(2 ** attempt)
            if response.status_code != 200 or response.content.decode("utf-8-sig") != texts["llms.txt"]:
                raise EndpointUnavailableError("Public contract index changed")
    elif isinstance(client, Replay):
        raise ValueError("Missing offline contract")
    else:
        texts = documents()
        if "llms-full.txt" in texts:
            folder.mkdir(parents=True, exist_ok=True)
            for name, text in texts.items():
                (folder / name).write_bytes(text.encode("utf-8"))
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
    from .ths_assessment import render, timing
    stamps = [v.fetched_at_utc for v in survey.log.cache.values()]
    result = {"status": "measured" if connected else "snapshot_unconfirmed",
              "fetched_at_utc": max(stamps, default=None), "requests": client.limiter.count,
              "attempts": survey.log.records, "timing": timing(survey.log.records),
              "receipt_count": len(survey.log.cache), "budget": GROUP_LIMITS,
              "snapshot": survey.samples["auth"],
              "documentation": {name: sha256(text.encode()).hexdigest() for name, text in texts.items()},
              "domains": {group: survey.assessment(group) for group in NAMES}}
    output = root / "reports"
    output.mkdir(exist_ok=True)
    (output / "probe_ths_alpha.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    (output / "probe_ths_alpha.md").write_text(render(result), encoding="utf-8", newline="\n")
    return result

"""Isolated financial-indicator receipts, PIT projections and bounded as-of reads."""

from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import UTC, date, datetime, time
from hashlib import sha256
import json
import math
from pathlib import Path
import time as clock

from .config import PROJECT_ROOT, SHANGHAI
from .probe import TushareProbe
from .step1b_source import (Archive, Chunk, EvidenceError, calendar_chunk, CODE, digest,
                            encode, number, read_calendar, vendor_day)

API = "fina_indicator_vip"
METRICS = ("roe_dt", "q_roe", "q_profit_yoy", "q_dtprofit", "q_gr_yoy")
FIELDS = ("ts_code", "ann_date", "end_date", *METRICS, "update_flag")
PERIODS = tuple(f"{year}{suffix}" for year in range(2015, 2027)
                for suffix in ("0331", "0630", "0930", "1231") if (year, suffix) <= (2026, "0930"))
PROBES = ("20220331", "20161231")
PAGE = 5000
MAX_BATCH, MAX_TOTAL, INTERVAL = 35, 200, .35
RAW = PROJECT_ROOT / "data/raw/step5_fundamentals"
LAKE = PROJECT_ROOT / "data/lake"
CUTOFF, END = date(2022, 12, 31), date(2026, 11, 30)
IDENTITY = "2e08f0b5fb963e6deb9df3a1cc978901f2d8752796084fd580f9053fda758083"


def check(valid, reason):
    if not valid:
        raise EvidenceError(reason)


def page(period, offset=0):
    check(period in PERIODS and offset >= 0, "Invalid report page")
    args = {"period": period, "offset": str(offset), "limit": str(PAGE)}
    return Chunk(API, tuple(sorted(args.items())), ",".join(FIELDS))


class BudgetStop(Exception):
    pass


class Batch:
    """Reserve each attempt durably before HTTP. Existing receipts cost nothing."""

    def __init__(self, root, settings, limit=MAX_BATCH, interval=INTERVAL, *, session=None):
        check(1 <= limit <= MAX_BATCH and math.isfinite(interval) and interval >= INTERVAL, "Unsafe batch limits")
        check(settings.token_configured and settings.endpoint_configured, "Invalid local gateway configuration")
        check(root.resolve() == root.absolute(), "Unsafe archive path")
        self.archive = Archive(root, settings.tushare_token)
        self.attempts = root / "attempts"
        self.attempts.mkdir(parents=True, exist_ok=True)
        self.limit, self.interval = limit, interval
        self.probe = TushareProbe(settings, fetch=True, session=session)
        self.batch = datetime.now(UTC).isoformat()
        self.last = clock.monotonic()

    def get(self, item):
        old = self.archive.get(item)
        if old is not None:
            return old
        if self.probe.request_count >= self.limit:
            raise BudgetStop("batch")
        clock.sleep(max(0, self.last + self.interval - clock.monotonic()))
        n = len(list(self.attempts.glob("*.json"))) + 1
        if n > MAX_TOTAL:
            raise BudgetStop("total")
        stamp = {"batch": self.batch, "request": item.request, "utc": datetime.now(UTC).isoformat()}
        with (self.attempts / f"{n:03}.json").open("xb") as out:
            out.write(encode(stamp))
        self.last = clock.monotonic()
        result = self.probe.call("step5a", item.api, dict(item.args), item.fields)
        self.last = clock.monotonic()
        status = result.record["status"]
        print(f"{n:03} {item.api} {dict(item.args)} {status} rows={len(result.rows)} "
              f"more={result.record.get('provider_has_more')}", flush=True)
        if status not in ("ok", "empty"):
            raise BudgetStop(status)
        return self.archive.save(item, status=status, fields=result.fields, items=result.rows,
                                 provider_has_more=result.record["provider_has_more"])

    def close(self):
        if self.probe.session is not None:
            self.probe.session.close()


def probe(batch):
    for period in PROBES:
        r = batch.get(page(period))
        print("Returned fields", r.fields)
        print("Nonempty", {k: sum(row[i] not in (None, "") for row in r.items)
                           for i, k in enumerate(r.fields)})


EARLY_CALENDAR = (date(2015, 1, 1), date(2015, 4, 30))


def pages(period, get):
    offset, seen = 0, set()
    while True:
        item = page(period, offset)
        r = get(item)
        check(r is not None and r.status in ("ok", "empty"), f"Missing {period} offset {offset}")
        check(len(r.items) <= PAGE and (r.items or offset > 0), "Unexpected page size")
        if r.items:
            check(set(FIELDS) <= set(r.fields), f"Missing financial fields in {period}")
            k = r.fields.index("end_date")
            check(all(vendor_day(x[k]) == vendor_day(period) for x in r.items), "Mismatched period")
            check(r.response_sha256 not in seen, "Repeated page, offset possibly ignored")
            seen.add(r.response_sha256)
        yield item, r
        if not r.truncated and len(r.items) < PAGE:
            break
        check(bool(r.items), "Continuation without rows")
        offset += len(r.items)


def seam_receipts(period, parts, get):
    """A tie in vendor ordering may split two versions into two copies of just one.
    Retrieve both positions in one response and retain the original pages as evidence.
    """
    for (_, previous), (item, current) in zip(parts, parts[1:]):
        if not current.items or previous.items[-1] != current.items[0]:
            continue
        params = dict(item.args)
        params.update(offset=str(int(params["offset"]) - 1), limit="2")
        pair = Chunk(API, tuple(sorted(params.items())), item.fields)
        r = get(pair)
        check(r is not None and r.status == "ok" and r.fields == current.fields and len(r.items) == 2
              and current.items[0] in r.items, f"Unverified offset boundary for {period}")
        k = r.fields.index("ts_code")
        check(all(v[k] == current.items[0][k] for v in r.items), "Unexpected boundary stock")
        yield pair, r


def collect(batch):
    batch.get(calendar_chunk(*EARLY_CALENDAR))
    for period in dict.fromkeys((*PROBES, *PERIODS)):
        parts = list(pages(period, batch.get))
        list(seam_receipts(period, parts, batch.get))


def fetch(limit, interval, probe_only=False):
    from .config import load_settings
    from .step1b_backfill import _run_lock

    with _run_lock(RAW / "collector.lock"):
        batch = Batch(RAW, load_settings(), min(2, limit) if probe_only else limit, interval)
        try:
            (probe if probe_only else collect)(batch)
        except BudgetStop as exc:
            print(f"Stopped: {exc}", flush=True)
            return 75 if str(exc) in {"batch", "transport_error", "rate_limited"} else 1
        finally:
            batch.close()
            print(f"Batch attempts: {batch.probe.request_count}", flush=True)
    return 0


def calendar():
    # Reuse only the two previously verified raw calendar receipts, never a price catalog.
    from .step1b_backfill import CALENDAR_SPANS
    old = Archive(PROJECT_ROOT / "data/raw/step1b/v1")
    spans = [(Archive(RAW), EARLY_CALENDAR), *((old, span) for span in CALENDAR_SPANS)]
    result, evidence = [], []
    for archive, span in spans:
        sessions = read_calendar(archive, *span)
        check(sessions, "Incomplete SSE calendar")
        result.extend(sessions)
        evidence.append(archive.get(calendar_chunk(*span)).response_sha256)
    check(result == sorted(set(result)) and END in result and
          sum(date(2016, 1, 1) <= d <= CUTOFF for d in result) == 1703, "Calendar coverage")
    return tuple(result), evidence


def opens_at(day):
    return datetime.combine(day, time(9, 30), tzinfo=SHANGHAI)


def first_session(ann, sessions):
    # bisect_right gives the next session even if ann is itself a session.
    i = bisect_right(sessions, ann)
    check(ann >= EARLY_CALENDAR[0] and i < len(sessions), "Announcement outside verified calendar")
    return sessions[i]


def project(period, receipts, sessions):
    """Deduplicate only within the same raw security, period, date and flag."""
    from .step1b_daily import historical_code
    end_date = vendor_day(period)
    counts, versions = Counter(), {}
    for item, receipt in receipts:
        request_key = item.key
        for index, values in enumerate(receipt.items):
            x = dict(zip(receipt.fields, values, strict=True))
            counts["raw"] += 1
            check(vendor_day(x["end_date"]) == end_date, "Unexpected period")
            code = x["ts_code"]
            if isinstance(code, str) and code.endswith(".BJ"):
                counts["bj"] += 1
                continue
            if not isinstance(code, str) or not CODE.fullmatch(code):
                counts["invalid_code"] += 1
                continue
            try:
                ann = vendor_day(x["ann_date"])
            except ValueError:
                counts["invalid_ann"] += 1
                continue
            if ann < end_date:
                counts["early_ann"] += 1
                continue
            if ann >= END:
                counts["after_window"] += 1
                continue
            day = first_session(ann, sessions)
            if day > END:
                counts["after_window"] += 1
                continue
            flag = str(x["update_flag"])
            check(flag in {"0", "1"}, "Unrecognized revision flag")
            key = code, end_date, ann, flag
            metrics = {k: number(x[k]) for k in METRICS}
            if key in versions:
                check(all(versions[key][k] == v for k, v in metrics.items()),
                      f"Conflicting duplicate version in {period}")
                counts["duplicate"] += 1
                continue
            versions[key] = {
                "raw_ts_code": code, "ts_code": historical_code(code, day),
                "ann_date": ann, "end_date": end_date, "update_flag": flag,
                "first_tradable_session": day, "first_tradable_at": opens_at(day),
                "ts_precision": "date_only_conservative", **metrics,
                "request_key": request_key, "row_index": index, "row_sha256": digest(x),
            }
    groups = {"is": [], "oos": []}
    for key in sorted(versions):
        v = versions[key]
        scope = "is" if v["first_tradable_session"] <= CUTOFF else "oos"
        groups[scope].append(v)
        counts[scope] += 1
    check(counts["raw"] == sum(n for k, n in counts.items() if k != "raw"), "Row balance")
    return groups, counts


def schema():
    import pyarrow as pa
    return pa.schema([
        pa.field("raw_ts_code", pa.string(), False), pa.field("ts_code", pa.string(), False),
        pa.field("ann_date", pa.date32(), False), pa.field("end_date", pa.date32(), False),
        pa.field("update_flag", pa.string(), False),
        pa.field("first_tradable_session", pa.date32(), False),
        pa.field("first_tradable_at", pa.timestamp("us", tz="Asia/Shanghai"), False),
        pa.field("ts_precision", pa.string(), False),
        *(pa.field(k, pa.float64()) for k in METRICS),
        pa.field("request_key", pa.string(), False), pa.field("row_index", pa.int32(), False),
        pa.field("row_sha256", pa.string(), False),
    ])


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def metadata(path, table, scope):
    import pyarrow.compute as pc
    check(scope in ("is", "oos") and table.num_rows and table.schema == schema(), "Wrong sidecar schema")
    check(all(not table[f.name].null_count for f in table.schema if not f.nullable), "Missing required value")
    lo, hi = pc.min_max(table["first_tradable_session"]).as_py().values()
    check((date(2015, 1, 1) <= lo <= hi <= CUTOFF if scope == "is" else CUTOFF < lo <= hi <= END),
          "Sidecar date boundary violation")
    check(pc.all(pc.less(table["ann_date"], table["first_tradable_session"])).as_py()
          and pc.all(pc.less_equal(table["end_date"], table["ann_date"])).as_py()
          and pc.all(pc.equal(table["ts_precision"], "date_only_conservative")).as_py(),
          "Noncausal admission clock")
    local = pc.local_timestamp(table["first_tradable_at"])
    check(pc.all(pc.equal(pc.cast(local, "date32", safe=False), table["first_tradable_session"])).as_py()
          and pc.all(pc.equal(pc.hour(local), 9)).as_py() and pc.all(pc.equal(pc.minute(local), 30)).as_py()
          and pc.all(pc.equal(pc.second(local), 0)).as_py(), "Wrong admission timestamp")
    for k in ("raw_ts_code", "ts_code"):
        check(pc.all(pc.match_substring_regex(table[k], r"^[0-9]{6}\.(SH|SZ)$")).as_py(), "Wrong market")
    end = table["end_date"][0].as_py()
    check(end.strftime("%Y%m%d") in PERIODS and path.name == f"{end:%Y%m%d}.parquet"
          and pc.count_distinct(table["end_date"]).as_py() == 1, "Period mismatch")
    keys = ["raw_ts_code", "end_date", "ann_date", "update_flag"]
    check(table.select(keys).group_by(keys).aggregate([]).num_rows == table.num_rows, "Duplicate version key")
    return {"path": path.name, "rows": table.num_rows, "sha256": file_hash(path),
            "first_session": lo.isoformat(), "last_session": hi.isoformat()}


def verify(root, scope, expected_id=None):
    """Read only the selected sidecar. Reject wrong scopes, altered files and unlisted partitions."""
    import pyarrow.parquet as pq
    check(root.resolve() == root.absolute() and scope in {"is", "oos"}, "Unsafe sidecar path")
    path = root / "snapshot_manifest.json"
    check(not path.is_symlink(), "Linked manifest")
    m = json.loads(path.read_bytes())
    seal = m.pop("snapshot_id")
    check(seal == digest(m) and (expected_id is None or expected_id == seal)
          and m["scope"] == scope and m["source"] == API and m["format"] == 1
          and m["code_changes_sha256"] == file_hash(Path(__file__).with_name("verified_code_changes.json")),
          "Manifest identity mismatch")
    names = [e["path"] for e in m["files"]]
    check(names and names == sorted(set(names)) and set(names) <= {q + ".parquet" for q in PERIODS}
          and set(names) | {path.name} == {f.name for f in root.iterdir()}, "Unexpected sidecar files")
    for e in m["files"]:
        part = root / e["path"]
        check(not part.is_symlink() and file_hash(part) == e["sha256"], "Partition hash mismatch")
        check(metadata(part, pq.ParquetFile(part).read(), scope) == e, "Partition metadata mismatch")
    return {**m, "snapshot_id": seal}


def publish(root, scope, tables):
    """Build a complete sibling directory, verify and rename without replacing a previous release."""
    from tempfile import TemporaryDirectory
    import pyarrow.parquet as pq

    check(scope in {"is", "oos"} and tables, "Empty or unknown scope")
    check(root.resolve() == root.absolute(), "Unsafe publication path")
    root.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root.parent, prefix=".step5-") as temporary:
        staging = Path(temporary) / "release"
        staging.mkdir()
        files = []
        for period, table in sorted(tables.items()):
            check(period in PERIODS, "Unknown partition")
            path = staging / (period + ".parquet")
            pq.write_table(table, path, compression="zstd")
            files.append(metadata(path, table, scope))
        payload = {"scope": scope, "source": API, "format": 1, "files": files,
                   "clock": "date_only_conservative", "timezone": "Asia/Shanghai",
                   "code_changes_sha256": file_hash(Path(__file__).with_name("verified_code_changes.json"))}
        seal = digest(payload)
        (staging / "snapshot_manifest.json").write_bytes(encode({**payload, "snapshot_id": seal}) + b"\n")
        manifest = verify(staging, scope, seal)
        if root.exists():
            return verify(root, scope, seal)
        staging.rename(root)
        return manifest


def _effective(frame, day):
    from .step1b_daily import CODE_CHANGES
    for old, new, effective, _, _ in CODE_CHANGES:
        frame.loc[frame["raw_ts_code"].isin((old, new)), "ts_code"] = old if day < effective else new
    return frame


def _resolve(frame):
    """At the latest visible announcement, disclose only values shared by all same-date versions."""
    keys = ["ts_code", "end_date"]
    latest = frame.groupby(keys)["ann_date"].transform("max")
    candidates = frame.loc[frame.ann_date == latest].copy()
    # No reliable publication time within the same day. The flag is never a clock.
    groups = candidates.groupby(keys, sort=True)
    consensus = groups[list(METRICS)].nunique(dropna=False).eq(1)
    result = groups[["ann_date", "first_tradable_session", "first_tradable_at", *METRICS]].first()
    result[list(METRICS)] = result[list(METRICS)].where(consensus)
    result["same_day_conflict"] = ~consensus.all(axis=1)
    result["source_versions"] = groups.size()
    return result.reset_index()


def as_of(table, at):
    """IS only. A date denotes the Shanghai open, a timestamp must be timezone-aware."""
    if isinstance(at, datetime):
        check(at.utcoffset() is not None, "Timezone required for an intraday query")
        stamp = at.astimezone(SHANGHAI)
    else:
        stamp = opens_at(vendor_day(at))
    check(stamp.date() <= CUTOFF, "IS query boundary")
    import pyarrow.compute as pc
    check(table.schema == schema(), "Wrong financial table")
    visible = table.filter(pc.less_equal(table["first_tradable_at"], stamp))
    return _resolve(_effective(visible.to_pandas(), stamp.date()))


def read_is(expected_id, root=LAKE / "step5_fundamentals_is"):
    """Step 5B entry. Requires the IS seal. No OOS or raw source dependency."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    check(bool(expected_id), "An IS snapshot ID is required")
    m = verify(root, "is", expected_id)
    return pa.concat_tables([pq.ParquetFile(root / e["path"]).read() for e in m["files"]])


def coverage(table):
    import pyarrow.compute as pc
    check(pc.max(table["first_tradable_session"]).as_py() <= CUTOFF, "Coverage is restricted to IS")
    frame = table.to_pandas()
    years = frame.first_tradable_at.dt.year
    annual = {}
    for year in range(2016, 2023):
        raw = frame.loc[years == year].copy()
        resolved = _resolve(_effective(raw.copy(), date(year, 12, 31)))
        annual[year] = raw, resolved
    return annual


def audit_attempts(root):
    batches, requests = Counter(), Counter()
    files = sorted((root / "attempts").glob("*.json"))
    previous = None
    for n, file in enumerate(files, 1):
        check(file.name == f"{n:03}.json", "Missing request reservation")
        event = json.loads(file.read_bytes())
        stamp = datetime.fromisoformat(event["utc"])
        check(previous is None or (stamp - previous).total_seconds() >= INTERVAL, "Throttle violation")
        previous = stamp
        batches[event["batch"]] += 1
        requests[digest(event["request"])] += 1
    check(0 < len(files) <= MAX_TOTAL and max(batches.values()) <= MAX_BATCH, "Budget violation")
    return list(batches.values()), requests


def build():
    import pyarrow as pa
    from .backtest.protocol import research_identity
    from .step1b_backfill import _run_lock

    check(research_identity() == IDENTITY, "Frozen research identity mismatch")
    with _run_lock(RAW / "collector.lock"):
        batches, requests = audit_attempts(RAW)
        sessions, cal_hashes = calendar()
        archive = Archive(RAW)
        expected = {calendar_chunk(*EARLY_CALENDAR).key}
        data, stats, totals, samples = {"is": {}, "oos": {}}, {}, Counter(), {}
        for period in PERIODS:
            parts = list(pages(period, archive.get))
            seams = list(seam_receipts(period, parts, archive.get))
            expected.update(item.key for item, _ in parts + seams)
            if period in PROBES:
                first = parts[0][1]
                samples[period] = (len(first.items), first.truncated, {
                    k: sum(x[i] not in (None, "") for x in first.items) for i, k in enumerate(first.fields)})
            groups, counts = project(period, parts + seams, sessions)
            stats[period] = ([len(r.items) for _, r in parts], counts, len(seams))
            totals.update(counts)
            for scope, rows in groups.items():
                if rows:
                    data[scope][period] = pa.Table.from_pylist(rows, schema=schema())
            archive = Archive(RAW)  # release parsed page cache
        check(set(requests) == expected, "Unexpected request inventory")
        check({x.stem for x in RAW.glob("*.json")} == expected, "Unexpected receipt inventory")
        seals = {}
        for scope in ("is", "oos"):
            root = LAKE / ("step5_fundamentals_" + scope)
            m = publish(root, scope, data[scope])
            check(sum(e["rows"] for e in m["files"]) == totals[scope], "Published row balance")
            seals[scope] = m
            print(scope, totals[scope], m["snapshot_id"], flush=True)
        check(research_identity() == IDENTITY, "Research identity changed during build")
        report(seals, totals, batches, requests, stats, samples, cal_hashes)


def probe_row(samples, field):
    cells = []
    for period in PROBES:
        size, _, counts = samples[period]
        n = counts[field]
        cells.append(f"{n:,} ({n/size:.2%})")
    return "|" + "|".join([field, *cells]) + "|"


def report(seals, totals, batches, requests, stats, samples, cal_hashes):
    """Only IS is opened for indicator coverage. OOS evidence stops at structural counts."""
    table = read_is(seals["is"]["snapshot_id"])
    annual = coverage(table)
    basic = sum(len(pages_) for pages_, _, _ in stats.values())
    seams = sum(n for _, _, n in stats.values())
    lines = [
        "# Step 5A · 财报指标旁路验收", "",
        "47 个季度均取得末页。按上交所日历及公告日期完成历史重建，两个旁路独立签发。"
        "OOS 只验收键、日期、行数、文件及哈希，未进行因子或策略统计。", "",
        "## 采集与预算", "",
        f"- 本轮共 {sum(batches)} 次 HTTP 尝试，分批为 {'、'.join(map(str, batches))}，"
        f"总上限 {MAX_TOTAL}，单批上限 {MAX_BATCH}。请求间隔至少 {INTERVAL} 秒。"
        f"独立请求 {len(requests)} 个，重复尝试 {sum(requests.values()) - len(requests)} 次。",
        f"- 财报常规页 {basic} 次（含两次首屏探针），翻页边界验证 {seams} 次。"
        "另用 1 次请求补齐 2015 年 1–4 月 SSE 日历，其余日历复用已验证的原始回执。"
        "未挂载 Step 1B 行情目录。",
        "- 每页上限 5,000。遇到满页或网关提示还有数据则按实际行数递增 offset，直到无续页且不足上限。"
        "相邻两页交界若重复同一行，再用一次两行窗口同时取回两条版本，原页和补证页均保留。",
        "- 原始回执与请求预算记录位于 `data/raw/step5_fundamentals/`，逐页保存字段、请求参数、"
        "原始行、采集时钟和 SHA-256。旁路以 request_key、row_index、row_sha256 追溯。",
        "", "## 权限与字段探针", "",
        "两个报告期均获网关许可。表中为第一张常规页非空数及占比，分母含尚未过滤的原始证券。", "",
        "|字段|" + "|".join(f"{p}（{samples[p][0]} 行，续页 {'是' if samples[p][1] else '否'}）"
                             for p in PROBES) + "|", "|---|---:|---:|",
    ]
    for k in FIELDS:
        lines.append(probe_row(samples, k))
    lines.extend(["", "全量保留这九个来源字段。单季 ROE 使用 q_roe，roe_dt 独立保留。"
                  "不以累计指标填补单季缺失，不插值。", "", "## 独立快照", "",
                  "|范围|目录|分区|行数|首末准入日|主清单 ID|", "|---|---|---:|---:|---|---|"])
    for scope, m in seals.items():
        first = min(x["first_session"] for x in m["files"])
        last = max(x["last_session"] for x in m["files"])
        lines.append(f"|{scope.upper()}|`data/lake/step5_fundamentals_{scope}/`|{len(m['files'])}|"
                     f"{totals[scope]:,}|{first} 至 {last}|`{m['snapshot_id']}`|")
    lines.extend(["", "按 first_tradable_session 划界。IS 包含 2015 年预热，截止 2022-12-31。"
                  "OOS 从 2023-01-01 至 2026-11-30。早期报告期的晚披露版本可进入后一目录。",
                  "", "原始行平衡（含边界补证页，按下表顺序互斥计数）", "",
                  "|分类|行数|", "|---|---:|"])
    for k, label in (("raw", "原始总行数"), ("bj", "北交所后缀"), ("invalid_code", "非标准沪深代码"),
                     ("invalid_ann", "缺失或无效公告日"), ("early_ann", "公告早于报告期末"),
                     ("after_window", "超过准入截止日"), ("duplicate", "四字段键重复且指标相同"),
                     ("is", "IS 入库"), ("oos", "OOS 入库")):
        lines.append(f"|{label}|{totals[k]:,}|")
    lines.extend(["", "## 版本与准入", "",
                  "- 日期粒度采用 date_only_conservative。公告日严格之后的首个上交所开市日北京时间 09:30 准入。"
                  "不消费同日开盘，月末或节假日不按自然日顺延。",
                  "- 按原始代码、报告期、公告日、update_flag 保留不同版本。同键指标冲突即停止。"
                  "保留原始代码，按 verified_code_changes.json 生成准入日有效代码，时点查询再按交易日对齐。",
                  "- Step 5B 仅用 read_is(主清单 ID) 加载 IS，调用 as_of(table, t) 取得同证券同季度"
                  "可见的最新公告。日期视为上海开盘，精确时点必须带时区。多个标志共用同一公告日时，"
                  "无法由标志验证先后，保留一致数值，冲突字段置空并标识 same_day_conflict。"
                  "不以较早公告或其他指标补空。",
                  "- 本次是依据供应商现有历史回执进行的重建。缺乏每次更正独立发布时钟时，"
                  "无法排除供应商已在原公告日下静默改值，亦无法验证未返回的历史版本。", ""])
    for resolved in (False, True):
        lines.extend(["## IS 年度" + ("可用覆盖率" if resolved else "原始版本覆盖率"), "",
                      ("按首次可交易日所在年分组。每年当年准入的证券与报告期取截至当年末的最新公告，"
                       "同日冲突按字段剔除。冲突组为五项指标中至少一项有分歧的证券季度数。"
                       if resolved else "按首次可交易日所在年统计已入库版本。分子为有限且非缺失的行数，分母含全部标志版本。"),
                      "", "|年|分母|" + ("冲突组|" if resolved else "") + "|".join(METRICS) + "|",
                      "|---|---:|" + ("---:|" if resolved else "") + "---:|" * len(METRICS)])
        for year, frames in annual.items():
            frame = frames[int(resolved)]
            check(len(frame) > 0, "Missing IS year")
            extra = f"{int(frame.same_day_conflict.sum()):,}|" if resolved else ""
            row = "|".join(f"{frame[k].count():,} ({frame[k].count()/len(frame):.2%})" for k in METRICS)
            lines.append(f"|{year}|{len(frame):,}|{extra}{row}|")
        lines.append("")
    lines.extend(["## 逐季分页", "", "常规页按 offset 顺序列出，补证列为额外双行窗口数。入库列按准入时钟划分。",
                  "", "|报告期|页数|各页原始行数|补证|IS 行|OOS 行|", "|---|---:|---|---:|---:|---:|"])
    for period, (sizes, c, n) in stats.items():
        lines.append(f"|{period}|{len(sizes)}|{' + '.join(map(str, sizes))}|{n}|{c['is']:,}|{c['oos']:,}|")
    lines.extend(["", "## 身份与复核", "",
                  f"- 起点 8c745a7 和本次构建前后 protocol.research_identity() 均为 `{IDENTITY}`。",
                  f"- 三份 SSE 日历回执响应哈希的有序列表指纹为 `{digest(cal_hashes)}`。",
                  "- 离线复核命令为 `uv run python -B -X utf8 scripts/backfill_step5_fundamentals.py --build`。"
                  "重建时比较现有快照指纹，不覆盖已签发目录。",
                  "- 原始回执与 Parquet 仅保留在本机。此项验收不授权任何样本外策略回放。", ""])
    out = PROJECT_ROOT / "reports/step5a_fundamentals_acceptance.md"
    raw = "\n".join(lines).encode("utf-8")
    if out.exists():
        check(out.read_bytes() == raw, "Existing acceptance report differs")
    else:
        with out.open("xb") as handle:
            handle.write(raw)

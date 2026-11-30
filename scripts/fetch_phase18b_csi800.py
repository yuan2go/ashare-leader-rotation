
"""Explicit network boundary for Phase 18B. Compile and verify always run offline."""

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from http.client import HTTPException
import gzip
import json
import math
from pathlib import Path
import re
import sys
from threading import Lock
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research.pit import pit_csi800_dataset as ds
from research.pit.phase18b_collection_progress import Progress, pending_requests
from research.pit import pit_dataset as pit
from scripts.run_phase5a_multi_shadow import forbid_http
from tushare_client import NoRedirect, TushareClient

INTERVAL = 1.15
ALLOWLIST = {"index_weight", "disclosure_date", "stock_basic", "moneyflow", "fina_indicator_vip",
             "income", "balancesheet", *pit.APIS}


class BudgetReached(Exception):
    pass


class ProviderFailure(Exception):
    pass


class RateLimited(ProviderFailure):
    def __init__(self, retry_after):
        super().__init__("网关限流 429")
        self.retry_after = retry_after


def retry_after_seconds(headers):
    value = headers.get("Retry-After") if headers is not None else None
    if not value:
        return 90
    try:
        seconds = int(value)
    except (TypeError, ValueError):
        try:
            until = parsedate_to_datetime(value)
            seconds = math.ceil((until - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return 90
    return max(60, seconds)


class Provider:
    def __init__(self, archive, settings_root, budget, interval, *, transport=None,
                 clock=time.monotonic, pause=time.sleep):
        if not math.isfinite(interval) or interval < INTERVAL or budget < 0:
            raise ValueError("采集间隔至少 1.15 秒且请求预算非负")
        self.client = TushareClient(settings_root, offline=True)
        self.archive = archive
        self.transport = transport or build_opener(NoRedirect()).open
        self.clock, self.pause = clock, pause
        self.budget, self.interval = budget, interval
        self.requests, self.minimum = 0, None
        self.dispatch_lock = Lock()
        self.retry_after = None
        self.observer = None
        # The first dispatch also waits, including a restart immediately after a budget stop.
        self.last = self.clock()

    def limited(self, headers):
        cooldown = retry_after_seconds(headers)
        with self.dispatch_lock:
            self.retry_after = max(self.retry_after or 0, cooldown)
        return RateLimited(self.retry_after)

    def get(self, api, params, fields, *, refresh_empty=False):
        pit.require(api in ALLOWLIST and not (api == "income" and "basic_eps" in fields), "接口或字段未获授权")
        try:
            cached = self.archive.read(api, params, fields)
            if cached[0] or not refresh_empty:
                return cached
        except ds.Missing:
            pass
        if not self.client.configured:
            raise ProviderFailure("本地采集配置不完整")
        secrets = (self.client._token, self.client._url)
        wire = json.dumps(dict(api_name=api, params=params, fields=",".join(fields), token=secrets[0])).encode()
        req = Request(secrets[1], data=wire,
                      headers={"Content-Type": "application/json", "Accept": "application/json"}, method="POST")
        raw, headers = self.send(req)
        try:
            decoded = raw.decode("utf-8")
            if ds.secret_in(decoded, secrets):
                raise ProviderFailure("回包含私密配置，已拒收")
            body = json.loads(decoded)
            if body["code"] != 0:
                code = body["code"]
                if code == 429 or code == "429":
                    raise self.limited(headers)
                raise ProviderFailure(f"服务拒绝，代码 {code}" if type(code) is int else "服务拒绝")
            data = body["data"]
            # Retain the provider's rows and pagination flag. Free-text gateway messages are discarded.
            data = {key: data[key] for key in ("fields", "items", "has_more") if key in data}
            rows = ds.decode_rows(data, fields)
            if any(ds.secret_in(v, secrets) for row in rows for v in row.values()):
                raise ProviderFailure("回包含私密配置，已拒收")
            if "has_more" in data and type(data["has_more"]) is not bool:
                raise ProviderFailure("服务分页标记无效")
            self.archive.write(api, params, fields, data, datetime.now(timezone.utc).isoformat(), secrets)
        except (ValueError, TypeError, KeyError, AttributeError):
            raise ProviderFailure("回包结构不符或含私密配置") from None
        return self.archive.read(api, params, fields)


    def send(self, req):
        with self.dispatch_lock:
            if self.retry_after is not None:
                raise RateLimited(self.retry_after)
            if self.budget and self.requests >= self.budget:
                raise BudgetReached
            now = self.clock()
            while now - self.last < self.interval:
                self.pause(self.interval - (now - self.last))
                now = self.clock()
            if self.requests:
                delta = now - self.last
                self.minimum = delta if self.minimum is None else min(self.minimum, delta)
            self.last = now
            self.requests += 1
            if self.observer is not None:
                self.observer(self.requests, now)
        try:
            with self.transport(req, timeout=30) as response:
                headers = getattr(response, "headers", None)
                raw = response.read()
        except HTTPError as exc:
            if exc.code == 429:
                raise self.limited(exc.headers) from None
            raise ProviderFailure(f"HTTP {exc.code}") from None
        except (OSError, HTTPException):
            raise ProviderFailure("传输失败") from None
        return raw, headers


CNINFO = "https://www.cninfo.com.cn"
CNINFO_STATIC = "https://static.cninfo.com.cn"


def official_document(provider, directory, url, *, query=None, pdf=False):
    pit.require((pdf and bool(re.fullmatch(re.escape(CNINFO_STATIC) + r"/finalpage/\d{4}-\d{2}-\d{2}/\d+\.pdf",
                    url, re.IGNORECASE))) or (not pdf and url in
                    (CNINFO + "/new/data/szse_stock.json", CNINFO + "/new/hisAnnouncement/query")),
                "官方公告来源不在允许范围")
    directory.mkdir(parents=True, exist_ok=True)
    identity = pit.digest(json.dumps([url, query], sort_keys=True).encode())
    receipt = directory / (identity + ".receipt.json")
    payload = directory / (identity + (".pdf" if pdf else ".json.gz"))
    if receipt.is_file():
        info = json.loads(receipt.read_bytes())
        packed = payload.read_bytes()
        pit.require(info["url"] == url and info["query"] == query and pit.digest(packed) == info["sha256"],
                    "官方公告凭证或摘要不符")
        return (payload, info) if pdf else json.loads(gzip.decompress(packed))
    headers = {"User-Agent": "Mozilla/5.0", "Referer": CNINFO + "/new/fulltextSearch",
               "X-Requested-With": "XMLHttpRequest"}
    form = urlencode(query).encode() if query else None
    if query:
        headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
    raw, _ = provider.send(Request(url, data=form, headers=headers))
    if pdf:
        pit.require(raw.startswith(b"%PDF-"), "公告附件不是有效 PDF")
    else:
        try:
            decoded = json.loads(raw)
        except (ValueError, UnicodeError):
            raise ProviderFailure("官方公告索引回包无法解析") from None
        pit.require(isinstance(decoded, dict), "官方公告索引回包结构不符")
    packed = raw if pdf else gzip.compress(raw, mtime=0)
    info = dict(url=url, query=query, retrieved_utc=datetime.now(timezone.utc).isoformat(),
                sha256=pit.digest(packed), file=payload.name)
    pit.atomic(payload, packed)
    pit.write_json(receipt, info)
    return (payload, info) if pdf else decoded


def collect_official_notices(provider, output, requests):
    """Read approved CNINFO searches under the same writer lock and dispatch budget."""
    directory = output / "raw" / "official_notices"
    catalog = official_document(provider, directory, CNINFO + "/new/data/szse_stock.json")
    ids = {row["code"]: row["orgId"] for row in catalog["stockList"]}
    downloaded, metadata = {}, []
    for task in requests:
        code, start, end, term = (task[k] for k in ("code", "start", "end", "term"))
        lo, hi = date.fromisoformat(start), date.fromisoformat(end)
        accepted_codes = {code, *task.get("historical_codes", ())}
        pit.require(all(re.fullmatch(r"[036]\d{5}", candidate) for candidate in accepted_codes),
                    "官方公告历史证券代码格式不符")
        pit.require(re.fullmatch(r"[036]\d{5}", code) and code in ids and
                    re.fullmatch(r"[A-Za-z0-9_-]+", ids[code]) and 0 <= (hi - lo).days <= 60 and term,
                    "官方公告证券或日期范围无效")
        params = dict(stock=f"{code},{ids[code]}", searchkey=term, column="sse" if code.startswith("6") else "szse",
                      tabName="fulltext", isHLtitle="true", seDate=f"{start}~{end}", pageSize=30)
        seen, page = set(), 1
        while True:
            result = official_document(provider, directory, CNINFO + "/new/hisAnnouncement/query",
                                       query=dict(params, pageNum=page))
            hits = result.get("announcements") or []
            total, pages = int(result["totalAnnouncement"]), int(result["totalpages"])
            pit.require(0 <= pages <= 10 and (hits or not total), "官方公告索引分页不完整")
            for row in hits:
                path = row["adjunctUrl"]
                valid = re.fullmatch(r"finalpage/\d{4}-\d{2}-\d{2}/\d+\.pdf", path, re.IGNORECASE)
                pit.require(row["secCode"] in accepted_codes and valid and start <= path.split("/")[1] <= end,
                            "官方公告返回其他证券、日期或非 PDF 路径")
                seen.add(path)
                title = re.sub(r"<[^>]+>", "", row["announcementTitle"])
                if path not in downloaded and any(value in title for value in task["titles"]):
                    file, info = official_document(provider, directory, CNINFO_STATIC + "/" + path, pdf=True)
                    downloaded[path] = dict(code=code, title=title, date=path.split("/")[1],
                                            source=info["url"], file=file.name, sha256=info["sha256"])
            if page >= pages:
                pit.require(len(seen) == total, "官方公告索引总数不一致")
                break
            page += 1
        metadata.append(dict(code=code, start=start, end=end, term=term, matches=len(seen)))
    pit.write_json(directory / "review_index.json", dict(queries=metadata, notices=list(downloaded.values())))
    return len(downloaded)


def collect_terminal(provider, days, warnings, *, include=False):
    if not include:
        return
    month, _, _, params = tuple(ds.month_requests(days))[-1]
    try:
        rows = ds.dated(lambda *args: provider.get(*args, refresh_empty=True), "index_weight", params, pit.WEIGHT)
        if not rows:
            warnings.append(dict(month=month, issue="终端月成分尚未归档", terminal_month_snapshot_available=False))
    except RateLimited:
        raise
    except (ProviderFailure, pit.Invalid):
        warnings.append(dict(month=month, issue="可选终端月成分暂不可用", terminal_month_snapshot_available=False))


def collect(args):
    archive = ds.Archive(args.output)
    provider = Provider(archive, args.settings_root, args.max_requests, args.rate_interval)
    csi300 = args.signed / "pit_membership_monthly.csv"
    signed = json.loads((args.signed / "pit_manifest.json").read_bytes())
    pit.require(signed["complete_full_dataset"]
                and pit.digest(csi300.read_bytes()) == signed["compiled_sha256"][csi300.name],
                "CSI300 签发成分摘要不符")
    days = pit.market_days(ROOT)
    progress = dict(index_months=0, financial_periods=0, incremental_prices=0, moneyflow_stocks=0,
                    statement_stocks=0, effective_index_months=0, historical_pool_stocks=0,
                    historical_incremental_stocks=0)
    previous = ds.status(args.output).get("total_dispatched", 0)
    live = Progress(args.output, previous, args.max_requests, args.rate_interval)
    if live.path.is_file():
        previous = max(previous, json.loads(live.path.read_bytes())["total_dispatched"])
        live.previous = previous
    provider.observer = live.dispatch
    live.phase({"index_months": {m: pending_requests(archive, "index_weight", p, pit.WEIGHT)
                               for m, expected, _, p in ds.month_requests(days) if expected is not None},
                "financial_periods": {p: pending_requests(archive, "fina_indicator_vip", {"period": p}, ds.FINANCE)
                                      for p in ds.PERIODS}})
    live.write(display=False)
    state = "collection_complete"
    retry_after = None
    errors = []
    warnings = []
    terminal_archive = None

    def attempt(api, key, fetch):
        try:
            return fetch()
        except RateLimited:
            raise
        except (ProviderFailure, pit.Invalid) as exc:
            errors.append(dict(api=api, task=key, issue=str(exc)))
            if len(errors) >= 5 and progress["index_months"] == 0 and progress["financial_periods"] == 0:
                raise ProviderFailure("前五项无法获取，已停止该批次") from None
            return None

    try:
        queue = args.output / "raw" / "official_notice_requests.json"
        if queue.is_file():
            try:
                tasks = json.loads(queue.read_bytes())
                progress["official_notice_pdfs"] = collect_official_notices(provider, args.output, tasks)
            except RateLimited:
                raise
            except (ProviderFailure, pit.Invalid, KeyError, OSError, ValueError) as exc:
                errors.append(dict(api="official_notices", issue=str(exc) if isinstance(exc, ProviderFailure)
                                   else "官方公告索引或附件未验收"))
        for month, expected, _, params in ds.month_requests(days):
            if expected is None:
                # The last calendar month has no effective date inside the replay.
                continue
            live.begin("index_months", month)
            frame = attempt("index_weight", month, lambda: ds.dated(
                provider.get, "index_weight", params, pit.WEIGHT))
            if frame:
                progress["index_months"] += 1
            live.mark("index_months", month, bool(frame), 1)
        collect_terminal(provider, days, warnings, include=args.include_terminal_month)
        financial = []
        for period in ds.PERIODS:
            live.begin("financial_periods", period)
            rows = attempt("fina_indicator_vip", period, lambda: ds.finance_period(provider.get, period))
            if rows is not None:
                progress["financial_periods"] += 1
                financial.extend(rows)
            live.mark("financial_periods", period, rows is not None, 1)
        membership = attempt("index_weight", "membership", lambda: ds.membership_rows(
            archive.read, days, allow_unpublished_terminal=True))
        if membership is not None:
            progress["effective_index_months"] = sum(bool(r["effective"]) for r in membership[1].values())
            terminal_month = days[-1][:6]
            terminal_archive = dict(month=terminal_month, **membership[1][terminal_month])
            if terminal_archive["status"] != "verified" and not warnings:
                warnings.append(dict(month=terminal_month, issue="终端月成分单独留档",
                                     terminal_month_snapshot_available=False))
            rows = ds.csv_rows(csi300)
            merged, _ = ds.combine_membership(rows, membership[0])
            codes = sorted({r["con_code"] for r in merged if r["effective_from_date"]})
            catalog_path = args.signed / "pit_universe_catalog.csv"
            pit.require(pit.digest(catalog_path.read_bytes()) == signed["compiled_sha256"][catalog_path.name],
                        "CSI300 签发名录摘要不符")
            catalog = {r["ts_code"]: r for r in ds.csv_rows(catalog_path) if r["stock_validation_status"] == "passed"}
            progress["historical_pool_stocks"] = len(codes)
            progress["historical_incremental_stocks"] = len(set(codes) - catalog.keys())
            market_catalog, _ = ds.signed_catalog(args.output, signed)
            pool_codes = set(codes)
            references, _ = ds.signed_disclosures(ROOT, args.output, pool_codes, ds.phase13_dates(ROOT))
            early = []
            early_periods = 0
            for period in ds.EARLY_DISCLOSURE_PERIODS:
                try:
                    available = ds.early_disclosure_period(provider.get, period)
                except RateLimited:
                    raise
                except (ProviderFailure, pit.Invalid):
                    # Unavailable supplementary evidence leaves those checks with the single-stock endpoints.
                    continue
                early.extend(available)
                early_periods += bool(available)
            early_references = ds.early_disclosure_dates(early, pool_codes)
            references = early_references | references
            progress["supplemental_early_disclosure_periods"] = early_periods
            progress["supplemental_early_disclosure_pairs"] = len(early_references)
            checks = set(ds.statement_targets(financial, pool_codes, references))
            progress["statement_stocks_required"] = len(checks)
            progress["reused_signed_catalog_stocks"] = len((set(codes) - catalog.keys()) & market_catalog.keys())
            aliases, _ = ds.load_aliases(ROOT)

            known = catalog | market_catalog
            prices, flows, statements = {}, {}, {}
            for code in codes:
                record = known.get(code)
                if code not in catalog:
                    prices[code] = (sum(pending_requests(archive, api, pit.stock_request(api, record, days), fields)
                                        for api, fields in pit.APIS.items()) if record else len(pit.APIS) + 1)
                    if record and code in aliases:
                        old, _ = ds.alias_limit_request(record, days, aliases[code], archive.root)
                        prices[code] += pending_requests(archive, "stk_limit", old, pit.APIS["stk_limit"])
                flows[code] = pending_requests(archive, "moneyflow", pit.stock_request("moneyflow", record, days), ds.FLOW) if record else 1
                statement_params = dict(ts_code=code, start_date="20140101", end_date=ds.FREEZE)
                statements[code] = (sum(pending_requests(archive, api, statement_params, fields)
                                        for api, fields in (("income", ds.INCOME), ("balancesheet", ds.BALANCE)))
                                    if code in checks else 0)
            live.phase(dict(incremental_prices=prices, moneyflow_stocks=flows, statement_stocks=statements), stocks=True)
            live.write()

            def collect_stock(code):
                price_complete = flow_complete = statements_complete = False
                record = catalog.get(code)
                if record is None:
                    live.begin("incremental_prices", code)
                    record = market_catalog.get(code)
                    if record is None:
                        record = attempt("stock_basic", code, lambda: ds.instruments(provider.get, code))
                    if record is None:
                        return False, False, False
                    price_complete = True
                    for api, fields in pit.APIS.items():
                        params = pit.stock_request(api, record, days)
                        query = ds.paged if api == "dividend" else ds.dated
                        rows = attempt(api, code, lambda: query(provider.get, api, params, fields))
                        price_complete &= rows is not None
                    if code in aliases:
                        def get_old_limits():
                            old, _ = ds.alias_limit_request(record, days, aliases[code], archive.root)
                            return ds.dated(provider.get, "stk_limit", old, pit.APIS["stk_limit"])
                        price_complete &= attempt("stk_limit_alias", code, get_old_limits) is not None
                    left = sum(pending_requests(archive, api, pit.stock_request(api, record, days), fields)
                               for api, fields in pit.APIS.items()) if not price_complete else 0
                    live.mark("incremental_prices", code, price_complete, max(1, left))
                live.begin("moneyflow_stocks", code)
                params = pit.stock_request("moneyflow", record, days)
                rows = attempt("moneyflow", code, lambda: ds.dated(provider.get, "moneyflow", params, ds.FLOW))
                flow_complete = rows is not None
                live.mark("moneyflow_stocks", code, flow_complete, 1)
                if code in checks:
                    live.begin("statement_stocks", code)
                    income = attempt("income", code, lambda: ds.statement_rows(provider.get, code, "income", ds.INCOME))
                    balance = attempt("balancesheet", code, lambda: ds.statement_rows(
                        provider.get, code, "balancesheet", ds.BALANCE))
                    statements_complete = income is not None and balance is not None
                    live.mark("statement_stocks", code, statements_complete, 1)
                return price_complete, flow_complete, statements_complete

            fields = ("incremental_prices", "moneyflow_stocks", "statement_stocks")
            with ThreadPoolExecutor(args.workers) as pool:
                queue = iter(codes)
                pending = {pool.submit(collect_stock, next(queue)) for _ in range(min(len(codes), args.workers))}
                while pending:
                    done, pending = wait(pending, return_when=FIRST_COMPLETED)
                    for result in done:
                        for name, completed in zip(fields, result.result(), strict=True):
                            progress[name] += completed
                        code = next(queue, None)
                        if code is not None:
                            pending.add(pool.submit(collect_stock, code))
    except BudgetReached:
        state = "request_budget_reached"
    except RateLimited as exc:
        state = "rate_limited"
        retry_after = exc.retry_after
        errors.append(dict(issue=str(exc)))
    except KeyboardInterrupt:
        state = "interrupted"
    except ProviderFailure as exc:
        state = "provider_blocked"
        errors.append(dict(issue=str(exc)))
    if errors and state == "collection_complete":
        state = "collection_incomplete"
    report = dict(status=state, market_http_requests=provider.requests, request_budget=args.max_requests,
                  total_dispatched=previous + provider.requests, minimum_dispatch_interval=provider.minimum,
                  progress=progress, terminal_archive=terminal_archive,
                  terminal_month_snapshot_available=bool(terminal_archive and terminal_archive["status"] == "verified"),
                  retry_after_seconds=retry_after, failures=errors, warnings=warnings)
    ds.write_status(args.output, **report)
    live.write(state)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if state == "collection_complete" else 2


def collect_with_resume(args):
    stalls = 0
    while True:
        previous = ds.status(args.output).get("progress", {})
        code = collect(args)
        if code == 0 or args.max_requests:
            return code
        current = ds.status(args.output)
        if current["status"] not in {"rate_limited", "collection_incomplete"}:
            return code
        progress = current["progress"]
        moved = any(progress.get(key, 0) > previous.get(key, 0) for key in progress)
        stalls = 0 if moved else stalls + 1
        if stalls >= 3:
            return code
        if current["status"] == "rate_limited":
            args.rate_interval = min(max(args.rate_interval, 30.), args.rate_interval * 1.5)
        delay = max(current.get("retry_after_seconds") or 30, 30 * 2 ** stalls)
        print(f"[Phase 18B] {delay}s 后从已落盘凭证继续，当前最小间隔 {args.rate_interval:g}s",
              file=sys.stderr, flush=True)
        time.sleep(delay)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--collect", action="store_true")
    mode.add_argument("--compile", action="store_true")
    mode.add_argument("--verify-only", action="store_true")
    parser.add_argument("--max-requests", type=int, default=0, help="0 leaves the request budget unlimited")
    parser.add_argument("--include-terminal-month", action="store_true", help="refresh the optional out-of-freeze archive")
    parser.add_argument("--rate-interval", type=float, default=INTERVAL)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=1,
                        help="collect stock responses concurrently under one shared dispatch interval")
    parser.add_argument("--output", type=Path, default=ROOT / "data/pit_phase18b")
    parser.add_argument("--signed", type=Path, default=ROOT / "data/pit_csi300/compiled")
    parser.add_argument("--settings-root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    try:
        if args.collect:
            with pit.writer_lock(args.output):
                return collect_with_resume(args)
        with forbid_http() as guard, pit.writer_lock(args.output):
            try:
                if args.compile:
                    progress = ds.compile_dataset(ROOT, args.output, args.signed)
                else:
                    record = ds.verify(args.output / "compiled", verify_receipts=True)
                    progress = {k: record[k] for k in ("status", "sessions", "stocks")}
                print(json.dumps(dict(progress, market_http_requests=guard["attempts"]), ensure_ascii=False))
                return 0
            finally:
                assert guard["attempts"] == 0
    except (ValueError, OSError, KeyError) as exc:
        if isinstance(exc, pit.Invalid):
            print(f"Phase 18B 输入未验收。{exc}", file=sys.stderr)
        else:
            print("Phase 18B 输入或文件未就绪", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

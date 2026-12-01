
"""Offline PIT500/800 input contracts, receipts, and signed panel compilation."""

import csv
import gzip
import json
from bisect import bisect_left
from calendar import monthrange
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from research.pit import phase18b_final_conflicts as final_conflicts
from research.pit import phase18b_reorganizations as reorg
from research.pit import pit_dataset as pit

CSI500 = "000905.SH"
CSI800 = "000906.SH"
FLOW = tuple("ts_code trade_date buy_sm_amount sell_sm_amount buy_md_amount sell_md_amount buy_lg_amount "
             "sell_lg_amount buy_elg_amount sell_elg_amount net_mf_amount".split())
FINANCE = tuple("ts_code ann_date end_date roe roe_dt q_roe q_eps q_dtprofit q_netprofit_yoy "
                "q_sales_yoy update_flag".split())
DISCLOSURE_FIELDS = tuple("ts_code ann_date end_date pre_date actual_date modify_date".split())
EARLY_DISCLOSURE_PERIODS = ("20140331", "20140630", "20140930")
INCOME = tuple("ts_code ann_date f_ann_date end_date report_type update_flag n_income_attr_p".split())
BALANCE = tuple("ts_code ann_date f_ann_date end_date report_type update_flag total_hldr_eqy_exc_min_int".split())
FREEZE = pit.FREEZE
PERIODS = tuple(f"{y}{q}" for y in range(2014, 2027) for q in ("0331", "0630", "0930", "1231")
                if f"{y}{q}" <= "20260930")
CAPS = {"index_weight": 5000, "disclosure_date": 3000, "moneyflow": 6000, "fina_indicator_vip": 12000, "daily": 6000,
        "stk_limit": 5800, "dividend": 2000, "income": 2000, "balancesheet": 2000}
PANEL = "pit_csi800_panel.npz"
FINANCIALS = "pit_csi800_financials.npz"
MONEYFLOW = "pit_csi800_moneyflow.npz"
AUDIT = "pit_csi800_coverage.json"
INPUT_ISSUES = "pit_csi800_stock_input_issues.json"
MANIFEST = "pit_csi800_manifest.json"
CSI500_MEMBERS = "pit_csi500_membership_monthly.csv"
CSI800_MEMBERS = "pit_csi800_membership_monthly.csv"
MEMBERSHIP_AUDIT = "pit_csi800_membership_audit.json"
EARNINGS = Path("data/pit_phase13/compiled/pit_earnings_dates.csv")
ALIASES = Path("data/verified/phase18b_symbol_aliases.json")
FILES = {PANEL, FINANCIALS, MONEYFLOW, AUDIT, CSI500_MEMBERS, CSI800_MEMBERS, MEMBERSHIP_AUDIT,
         pit.ACTIONS_FILE, "reconciliation_audit.csv"}


class Missing(pit.Invalid):
    pass


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_status(root, **values):
    pit.write_json(root / "raw/collection_status.json", values)


def status(root):
    path = root / "raw/collection_status.json"
    return json.loads(path.read_bytes()) if path.is_file() else {}


def secret_in(text, secrets):
    return any(value and value in text for value in secrets)


class Archive:
    """Save successful provider data with a receipt that binds request identity and bytes."""

    def __init__(self, directory):
        self.root = directory / "raw"
        self.used = {}

    def paths(self, api, params, fields):
        identity = json.dumps([api, params, fields], sort_keys=True, separators=(",", ":"))
        key = pit.digest(identity.encode())
        return self.root / api / (key + ".json.gz"), self.root / api / (key + ".receipt.json")

    def write(self, api, params, fields, data, retrieved, secrets):
        raw = json.dumps(dict(code=0, data=data), ensure_ascii=False, allow_nan=False,
                         separators=(",", ":")).encode()
        receipt = dict(api=api, params=params, fields=list(fields), retrieved_utc=retrieved,
                       rows=len(data["items"]), has_more=data.get("has_more") is True, body_sha256=pit.digest(raw))
        metadata = json.dumps(receipt, ensure_ascii=False)
        pit.require(not secret_in(raw.decode(), secrets) and not secret_in(metadata, secrets),
                    "回包或凭证含私密配置")
        body, marker = self.paths(api, params, fields)
        packed = gzip.compress(raw, mtime=0)
        receipt["compressed_sha256"] = pit.digest(packed)
        pit.atomic(body, packed)
        pit.write_json(marker, receipt)

    def read(self, api, params, fields):
        body, marker = self.paths(api, params, fields)
        if not marker.is_file():
            raise Missing(f"{api} 缺续采凭证")
        try:
            meta_bytes = marker.read_bytes()
            meta = json.loads(meta_bytes)
            packed = body.read_bytes()
            raw = gzip.decompress(packed)
            data = json.loads(raw)["data"]
            pit.require(meta["api"] == api and meta["params"] == params and meta["fields"] == list(fields)
                        and meta["compressed_sha256"] == pit.digest(packed)
                        and meta["body_sha256"] == pit.digest(raw) and meta["rows"] == len(data["items"]),
                        f"{api} 回包摘要或请求参数不符")
            rows = decode_rows(data, fields)
        except (OSError, EOFError, ValueError, KeyError, TypeError) as exc:
            if isinstance(exc, pit.Invalid):
                raise
            raise pit.Invalid(f"{api} 回包或凭证损坏") from None
        self.used[marker.relative_to(self.root).as_posix()] = pit.digest(meta_bytes)
        return rows, data.get("has_more") is True


def decode_rows(data, fields):
    columns, items = data["fields"], data["items"]
    if columns == [] and items == []:
        columns = list(fields)
    required = set(fields)
    allowed = required - {"update_flag"} if "update_flag" in required else required
    pit.require(isinstance(columns, list) and isinstance(items, list) and len(set(columns)) == len(columns)
                and allowed <= set(columns) <= required, "服务回包字段不符")
    rows = []
    for values in items:
        pit.require(isinstance(values, list) and len(values) == len(columns) and
                    all(v is None or type(v) in (int, float, str, bool) for v in values), "服务回包行结构无效")
        row = {k: "" if v is None else str(v) for k, v in zip(columns, values, strict=True)}
        if "update_flag" in required:
            row.setdefault("update_flag", "")
        rows.append(row)
    return rows


def saturated(api, rows, more):
    return more or len(rows) >= CAPS.get(api, 5000)


def dated(get, api, args, fields):
    rows, more = get(api, args, fields)
    if not saturated(api, rows, more):
        return rows
    start, end = (date.fromisoformat(args[k]) for k in ("start_date", "end_date"))
    pit.require(start < end, f"{api} 单日触及返回上限")
    mid = start + (end - start) // 2
    left = dated(get, api, dict(args, end_date=mid.strftime("%Y%m%d")), fields)
    right = dated(get, api, dict(args, start_date=(mid + timedelta(days=1)).strftime("%Y%m%d")), fields)
    return left + right


def paged(get, api, args, fields):
    rows, more = get(api, args, fields)
    all_rows = list(rows)
    seen = {tuple(row[k] for k in fields) for row in rows}
    while saturated(api, rows, more):
        rows, more = get(api, dict(args, offset=len(all_rows)), fields)
        fresh = {tuple(row[k] for k in fields) for row in rows}
        pit.require((not more or rows) and not (fresh & seen), f"{api} 分页未前进或重复")
        all_rows.extend(rows)
        seen.update(fresh)
    return all_rows


def month_requests(days):
    boundaries = pit.month_boundaries(days)
    months = [*boundaries, days[-1][:6]]
    for month in months:
        expected, effective = boundaries.get(month, (None, ""))
        if expected is None:
            # The November archive may contain dates after freeze and cannot affect any replay signal.
            end = month + str(monthrange(int(month[:4]), int(month[4:]))[1])
        else:
            end = expected
        yield month, expected, effective, dict(index_code=CSI500, start_date=month + "01", end_date=end)


def membership_rows(get, days, *, allow_unpublished_terminal=False):
    rows = []
    counts = {}
    for month, expected, effective, args in month_requests(days):
        try:
            snapshot = dated(get, "index_weight", args, pit.WEIGHT)
        except Missing:
            if expected is not None or not allow_unpublished_terminal:
                raise
            counts[month] = dict(observed=None, effective=None, raw=0, excluded_star=0, status="not_collected")
            continue
        by_day = defaultdict(list)
        for row in snapshot:
            day = pit.stamp(row["trade_date"])
            pit.require(args["start_date"] <= day <= args["end_date"] and row["index_code"] == CSI500,
                        f"{month} 指数或观察日期不符")
            by_day[day].append(row)
        observed = expected if expected in by_day else max(by_day, default=None)
        if observed is None and expected is None and allow_unpublished_terminal:
            counts[month] = dict(observed=None, effective=None, raw=0, excluded_star=0, status="unpublished")
            continue
        pit.require(observed is not None, f"{month} 无 CSI500 月度快照")
        frame = by_day[observed]
        codes = {r["con_code"] for r in frame}
        weights = [pit.number(r["weight"], "index_weight") for r in frame]
        pit.require(len(codes) == len(frame) == 500 and all(pit.SHSZ.fullmatch(c) for c in codes)
                    and min(weights) >= 0 and abs(sum(weights) - 100) <= pit.Decimal(".5"),
                    f"{month} CSI500 权重快照不完整")
        # A stale in-month snapshot cannot be relabelled as the signed month-end observation.
        pit.require(not expected or observed == expected, f"{month} 未返回交易月末快照")
        filtered = [r for r in frame if not r["con_code"].startswith(("688", "689"))]
        counts[month] = dict(observed=observed, effective=effective or None, raw=len(frame),
                             excluded_star=len(frame) - len(filtered), status="verified")
        rows.extend(dict(r, effective_from_date=effective) for r in sorted(filtered, key=lambda v: v["con_code"]))
    return rows, counts


def combine_membership(csi300, csi500):
    excluded = Counter()
    duplicates = Counter()
    lookup = {}
    for row in (*csi300, *csi500):
        # The signed CSI300 side has only activated snapshots; do not fabricate a terminal CSI800 snapshot.
        if not row["effective_from_date"]:
            continue
        month, code = row["trade_date"][:6], row["con_code"]
        if code.startswith(("688", "689")):
            excluded[month] += 1
            continue
        key = month, code
        if key in lookup:
            duplicates[month] += 1
            old = lookup[key]
            pit.require(old["effective_from_date"] == row["effective_from_date"], "指数合并生效日不一致")
            old["source_index"] = pit.INDEX + "+" + CSI500
        else:
            lookup[key] = dict(row, index_code=CSI800, source_index=row["index_code"])
    # Weight is retained as source evidence. The merged research universe uses membership, not synthetic index weights.
    return [lookup[k] for k in sorted(lookup)], dict(excluded_csi300_star=dict(excluded), cross_index_duplicates=dict(duplicates))


def instruments(get, code):
    for active in ("L", "D", "P"):
        rows, more = get("stock_basic", dict(ts_code=code, list_status=active), pit.CATALOG)
        if rows:
            pit.require(not more and len(rows) == 1 and rows[0]["ts_code"] == code and
                        rows[0]["symbol"] == code[:6] and rows[0]["list_status"] == active, f"{code} 名录冲突")
            record = rows[0]
            pit.stamp(record["list_date"])
            if active == "D" or record["delist_date"]:
                pit.require(pit.stamp(record["delist_date"]) >= record["list_date"], f"{code} 退市期不符")
            return record
    raise pit.Invalid(f"{code} 缺证券状态名录")


def finance_period(get, period):
    rows = paged(get, "fina_indicator_vip", {"period": period}, FINANCE)
    pit.require(rows and all(r["end_date"] == period for r in rows), f"{period} 财务批次为空或越界")
    return rows


def quarter_rows(rows, codes, references):
    versions = defaultdict(list)
    counts = Counter()
    for r in rows:
        symbol = r["ts_code"]
        if symbol not in codes:
            continue
        ann, end = pit.stamp(r["ann_date"]), pit.stamp(r["end_date"])
        if not end <= ann <= FREEZE:
            counts["outside_date"] += 1
            continue
        flag = r["update_flag"]
        pit.require(flag in ("0", "1", ""), "财务修订标记不符")
        versions[symbol, end].append(r)
        counts["input_rows"] += 1
        counts["flag_observed"] += bool(flag)
        counts["revision_rows"] += flag == "1"
    for (symbol, end), values in sorted(versions.items()):
        initial = [r for r in values if r["update_flag"] == "0"]
        if not initial:
            initial = [r for r in values if not r["update_flag"]]
        if not initial:
            counts["no_initial_version"] += 1
            continue
        ann = min(r["ann_date"] for r in initial)
        first = [r for r in initial if r["ann_date"] == ann]
        if len({tuple(r[k] for k in FINANCE[3:-1]) for r in first}) != 1:
            counts["conflicting_initial_rows"] += 1
            continue
        actual = references.get((symbol, end))
        counts["aligned_actual"] += actual is not None
        counts["ann_date_only"] += actual is None
        visible_after = max(ann, actual or ann)
        if visible_after <= FREEZE:
            counts["usable_quarters"] += 1
            yield dict(first[0], visible_after=visible_after), counts
    # Return audit information even if every quarter was rejected.
    yield None, counts


def phase13_dates(repo):
    source = repo / EARNINGS
    evidence = json.loads(source.with_name("pit_earnings_audit.json").read_bytes())
    pit.require(evidence["stage1_status"] == "verified" and evidence["freeze_date"].replace("-", "") == FREEZE
                and evidence["compiled_sha256"] == pit.digest(source.read_bytes()), "Phase13 公告日摘要不符")
    rows = csv_rows(source)
    dates = {(r["ts_code"], pit.stamp(r["end_date"].replace("-", ""))): pit.stamp(r["actual_date"].replace("-", ""))
             for r in rows}
    pit.require(len(dates) == len(rows) == evidence["compiled_rows"]
                and all(end <= actual <= FREEZE for (_, end), actual in dates.items()), "Phase13 公告日记录无效")
    return dates


def signed_catalog(output, signed):
    """Reuse the complete L/D/P catalog bound by the CSI300 signature."""
    raw = output / "raw"
    if not (raw / "catalog").is_dir():
        return {}, {}
    store = pit.Store(output)
    by_status, hashes = {}, {}
    for status in "LDP":
        key = f"catalog/stock_basic_{status}"
        by_status[status] = store.read(key, pit.CATALOG, dict(list_status=status))
        pit.require(store.verified_sha256[key] == signed["raw_csv_sha256"][key], f"签发证券名录 {status} 摘要不符")
        for path in store.paths(key):
            hashes[path.relative_to(raw).as_posix()] = pit.digest(path.read_bytes())
    return pit.catalog_index(by_status), hashes


def signed_disclosures(repo, output, codes, references):
    """Recover all-market publication dates from the original Phase 13 accepted receipts."""
    raw = output / "raw"
    folder = raw / "phase13_disclosure_date"
    if not folder.is_dir():
        return references, {}
    from scripts.fetch_phase13_earnings_dates import LIMIT, clean, response_rows

    audit = json.loads((repo / EARNINGS).with_name("pit_earnings_audit.json").read_bytes())
    records, hashes, pages = [], {}, defaultdict(dict)
    periods = set(audit["completed_periods"])
    for name, checksum in audit["receipt_sha256"].items():
        pit.require(Path(name).name == name, "Phase13 原始回执路径无效")
        path = folder / name
        data = path.read_bytes()
        pit.require(pit.digest(data) == checksum, "Phase13 原始回执摘要不符")
        meta = json.loads(data)
        params = meta["params"]
        period, offset = params["end_date"], params["offset"]
        pit.require(meta["api"] == "disclosure_date" and meta["http_status"] == 200 and params["limit"] == LIMIT
                    and period in periods and type(offset) is int and offset >= 0 and offset not in pages[period],
                    "Phase13 原始分页参数不符")
        filename = meta["response"]
        pit.require(Path(filename).name == filename, "Phase13 原始回包路径无效")
        body_path = folder / filename
        body = body_path.read_bytes()
        pit.require(pit.digest(body) == meta["compressed_sha256"], "Phase13 原始回包摘要不符")
        payload = json.loads(gzip.decompress(body))
        pit.require(payload["code"] == 0, "Phase13 原始回包未成功")
        rows = response_rows(payload)
        pit.require(all(r["end_date"].replace("-", "") == period for r in rows), "Phase13 原始回包跨报告期")
        pages[period][offset] = len(rows)
        records.extend(rows)
        hashes[path.relative_to(raw).as_posix()] = checksum
        hashes[body_path.relative_to(raw).as_posix()] = meta["compressed_sha256"]
    pit.require(set(pages) == periods and len(records) == audit["raw_rows"], "Phase13 原始回包覆盖不符")
    for page in pages.values():
        expected = 0
        ordered = sorted(page.items())
        for offset, count in ordered:
            pit.require(offset == expected, "Phase13 原始分页有缺口")
            expected += count
        pit.require(ordered[0][1] > 0 and ordered[-1][1] not in (LIMIT, 4000, 5000), "Phase13 原始末页未结束")
    selected, _ = clean(records, codes)
    expanded = {(c, p.replace("-", "")): row["actual_date"].replace("-", "") for (c, p), row in selected.items()}
    pit.require(all(expanded[key] == references[key] for key in expanded.keys() & references.keys()),
                "Phase13 签发公告日与原始回包不一致")
    return expanded | references, hashes


def early_disclosure_period(get, period):
    pit.require(period in EARLY_DISCLOSURE_PERIODS, "补充公告日超出已批准报告期")
    rows = paged(get, "disclosure_date", dict(end_date=period, limit=3000, offset=0), DISCLOSURE_FIELDS)
    pit.require(all(r["end_date"].replace("-", "") == period for r in rows), "补充披露日跨报告期")
    return rows


def early_disclosure_dates(rows, codes):
    from scripts.fetch_phase13_earnings_dates import clean

    selected, _ = clean(rows, codes)
    return {(c, p.replace("-", "")): row["actual_date"].replace("-", "") for (c, p), row in selected.items()}


def statement_targets(finance, codes, references):
    return sorted({row["ts_code"] for row, _ in quarter_rows(finance, codes, references)
                   if row is not None and (row["ts_code"], row["end_date"]) not in references})


def statement_rows(get, code, api, fields):
    return dated(get, api, dict(ts_code=code, start_date="20140101", end_date=FREEZE), fields)


def disclosure_dates(rows, code, references, equity=None):
    for r in rows:
        pit.require(r["ts_code"] == code, "单股核对返回代码不符")
        if r["report_type"] != "1" or r["update_flag"] == "1" or not r["f_ann_date"]:
            continue
        end, f_ann = (pit.stamp(r[k]) for k in ("end_date", "f_ann_date"))
        if not end <= f_ann <= FREEZE:
            continue
        key = (code, end)
        if equity is None:
            references[key] = min(references.get(key, f_ann), f_ann)
        elif r[equity] != "":
            pit.number(r[equity], equity)
            references.add(key)


def save_npz(path, arrays):
    # Use a sibling temporary file so interrupted compression cannot publish a partial product.
    from tempfile import NamedTemporaryFile
    with NamedTemporaryFile(dir=path.parent, suffix=".npz", delete=False) as stream:
        temp = Path(stream.name)
    try:
        np.savez_compressed(temp, **arrays)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def load_aliases(repo):
    source = repo / ALIASES
    if not source.is_file():
        return {}, None
    raw = source.read_bytes()
    rows = json.loads(raw)
    result = {r["ts_code"]: r for r in rows}
    pit.require(len(rows) == len(result), "证券代码变更底稿重复")
    return result, pit.digest(raw)


def alias_limit_request(item, days, spec, raw_dir):
    current, previous = spec["ts_code"], spec["previous_ts_code"]
    effective = pit.stamp(spec["effective_date"])
    published = pit.stamp(spec["announcement_date"])
    i = bisect_left(days, effective)
    pit.require(current == item["ts_code"] and current != previous and pit.SHSZ.fullmatch(previous)
                and previous[-3:] == current[-3:] and published <= effective and 0 < i < len(days)
                and days[i] == effective and max(days[0], item["list_date"]) <= days[i - 1],
                "证券代码、公告日期或历史行情区间不符")
    hashes = reorg.verified_documents(spec["documents"], raw_dir)
    return dict(ts_code=previous, start_date=max(days[0], item["list_date"]), end_date=days[i - 1]), hashes


def supplement_alias_limits(get, item, days, spec, raw_dir, frames, audit):
    params, hashes = alias_limit_request(item, days, spec, raw_dir)
    old = dated(get, "stk_limit", params, pit.APIS["stk_limit"])
    pit.require(old and all(row["ts_code"] == params["ts_code"] and
                           params["start_date"] <= row["trade_date"] <= params["end_date"] for row in old),
                "旧证券代码涨跌停为空或超出披露区间")
    by_day = {row["trade_date"]: row for row in frames["stk_limit"]}
    pit.require(len(by_day) == len(frames["stk_limit"]) and len({row["trade_date"] for row in old}) == len(old),
                "新旧证券代码涨跌停项目重复")
    daily = {row["trade_date"]: row for row in frames["daily"]}
    added = 0
    for row in old:
        day = row["trade_date"]
        if day in daily:
            old_close = pit.number(row["pre_close"], "old_symbol_limit_reference")
            observed = pit.number(daily[day]["pre_close"], "current_symbol_daily_reference")
            pit.require(abs(old_close - observed) <= pit.Decimal(".005"), f"{day} 旧代码参考价与日线不符")
        canonical = dict(row, ts_code=item["ts_code"])
        if day in by_day:
            pit.require(by_day[day] == canonical, "新旧证券代码涨跌停价冲突")
        else:
            by_day[day] = canonical
            added += 1
    frames["stk_limit"] = list(by_day.values())
    audit.append(pit.audit_row(item["ts_code"], "VERIFIED_PHASE18B_SYMBOL_ALIAS",
                               params["start_date"], params["end_date"], added,
                               previous_ts_code=params["ts_code"], official_evidence=spec))
    return hashes


def one_stock(get, item, days, audit, overrides, *, evidence=None, alias=None,
              pre_member_compensation=None, initial_suspension=None, deferred_transfer=None,
              verified_close=None, pre_member_transfer=None, source_hashes=None):
    frames = {}
    for api, fields in pit.APIS.items():
        args = pit.stock_request(api, item, days)
        frames[api] = (paged(get, api, args, fields) if api == "dividend" else dated(get, api, args, fields))
    if alias is not None:
        alias_sources = supplement_alias_limits(get, item, days, alias, overrides.store.root / "raw", frames, audit)
        if source_hashes is not None:
            source_hashes.update(alias_sources)
    # Reconstitute the canonical CSV only for exact prior override evidence.
    for record in overrides.by_code.get(item["ts_code"], {}).values():
        api = Path(record["raw_file"]).parent.name
        fields = pit.APIS[api]
        request = pit.stock_request(api, item, days)
        overrides.store.save(pit.stock_key(api, item["ts_code"]), fields, request, frames[api], "phase18b_receipts")
    if verified_close is not None:
        used = final_conflicts.reconcile_close(frames, verified_close, overrides.store.root / "raw")
        if source_hashes is not None:
            source_hashes.update(used)
        audit.append(pit.audit_row(item["ts_code"], final_conflicts.CLOSE, verified_close["trade_date"],
                                  official_evidence=verified_close))
    if pre_member_transfer is not None:
        terms, first_member = pre_member_transfer
        used = final_conflicts.isolate_transfer(frames, terms, days, first_member, overrides.store.root / "raw")
        if source_hashes is not None:
            source_hashes.update(used)
        audit.append(pit.audit_row(item["ts_code"], final_conflicts.TRANSFER, terms["transfer_date"],
                                  terms["first_tradable"], official_evidence=terms))
    if initial_suspension is not None:
        notice, first_member = initial_suspension
        added, used = reorg.restore_initial_suspension(item, frames, notice, days, first_member,
                                                      overrides.store.root / "raw")
        if source_hashes is not None:
            source_hashes.update(used)
        audit.append(pit.audit_row(item["ts_code"], reorg.SUSPENSION_ACTION, days[0],
                                  days[days.index(notice["resume_date"]) - 1], len(added),
                                  first_effective=first_member, official_evidence=notice))
    if pre_member_compensation is not None:
        terms, first_member = pre_member_compensation
        used = reorg.isolate_pre_membership_compensation(frames, terms, days, first_member, overrides.store.root / "raw")
        if source_hashes is not None:
            source_hashes.update(used)
        for payment in terms["payments"]:
            audit.append(pit.audit_row(item["ts_code"], reorg.COMPENSATION_ACTION, payment["record_date"],
                                      payment["pay_date"], official_evidence=payment, first_effective=first_member))
    transfer = None
    if deferred_transfer is not None:
        transfer, used = reorg.isolate_deferred_transfer(frames, deferred_transfer, days, overrides.store.root / "raw")
        if source_hashes is not None:
            source_hashes.update(used)
    if evidence is not None:
        event, used = reorg.normalize(frames, evidence, days, overrides.store.root / "raw")
    observations, summary = pit.aligned_stock(item, frames, days, reconciliation=audit, overrides=overrides)
    if transfer is not None:
        record, credit = transfer["record_date"], transfer["possible_credit_dates"][0]
        booked = summary["holder_transfers"].setdefault(record, [])
        pit.require(all(n["notice_id"] != transfer["notice_id"] for n in booked), "已核验的延后过户有重复")
        booked.append(transfer)
        audit.append(pit.audit_row(item["ts_code"], reorg.TRANSFER_ACTION, record, credit,
                                  official_evidence=deferred_transfer))
    if evidence is None:
        return observations, summary
    ex_date, resume = evidence["event_date"], evidence["resume_date"]
    pit.require(not any(o["ex_events"] for day, o in observations.items() if ex_date <= day <= resume),
                "已核验重整期间还存在其他权益事件")
    if event["bonus_per_share"]:
        observations[ex_date]["ex_events"].append(event)
        summary["published_reference"] = dict(ex_date=ex_date, resume_date=resume, price=float(event["reference_price"]))
        summary["ex_events"] += 1
    audit.append(pit.audit_row(item["ts_code"], reorg.ACTION, ex_date, official_evidence=evidence,
                              holder_bonus_per_share=event["bonus_per_share"],
                              published_reference=event["reference_price"], resume_date=resume))
    if source_hashes is not None:
        source_hashes.update(used)
    return observations, summary


def compile_dataset(repo, output, signed_dir):
    days = pit.market_days(repo)
    archive = Archive(output)
    get = archive.read
    csi500, month_audit = membership_rows(get, days, allow_unpublished_terminal=True)
    signed = pit.load_pit_snapshot(signed_dir)
    pit.require(list(signed["dates"]) == days, "CSI300 签发日历不符")
    merged, membership_audit = combine_membership(csv_rows(signed_dir / "pit_membership_monthly.csv"), csi500)
    first_membership = {}
    for row in merged:
        if effective := row["effective_from_date"]:
            c = row["con_code"]
            first_membership[c] = min(first_membership.get(c, effective), effective)
    codes = sorted(first_membership)
    pit.require(codes and all(pit.SHSZ.fullmatch(c) for c in codes), "合并池代码无效")
    original = {str(c): i for i, c in enumerate(signed["codes"])}
    incremental = set(codes) - set(original)
    dest = output / "compiled"
    dest.mkdir(parents=True, exist_ok=True)
    market_catalog, catalog_sources = signed_catalog(output, signed["manifest"])
    terminal_published = bool(month_audit[days[-1][:6]]["raw"])
    dated_csi500 = sum(bool(m["effective"]) for m in month_audit.values())
    membership_audit.update(csi500_months=month_audit, effective_complete=dated_csi500,
                            requested_months=len(month_audit), terminal_snapshot_available=terminal_published,
                            membership_rows_500=len(csi500), membership_rows_800=len(merged),
                            overwrite_count=0, reused_csi300_stocks=len(codes) - len(incremental),
                            incremental_stocks=len(incremental), csi800_stocks=len(codes),
                            reused_signed_catalog_stocks=len(incremental & market_catalog.keys()))
    csv_outputs = {CSI500_MEMBERS: pit.csv_bytes(pit.MEMBERSHIP, csi500),
                   CSI800_MEMBERS: pit.csv_bytes((*pit.MEMBERSHIP, "source_index"), merged)}
    for name, content in csv_outputs.items():
        pit.atomic(dest / name, content)
    pit.write_json(dest / MEMBERSHIP_AUDIT, dict(membership_audit, status="monthly_verified" if terminal_published
                                               else "effective_through_freeze_terminal_unpublished",
                                               compiled_sha256={k: pit.digest(v) for k, v in csv_outputs.items()}))
    catalog = {r["ts_code"]: r for r in csv_rows(signed_dir / "pit_universe_catalog.csv")}
    builder = pit.PanelCompiler(days, codes, ())
    reconciliation = []
    stock_checks = {}
    issues = []
    reorganizations, reorg_manifest_sha = reorg.load_evidence(repo)
    compensation, compensation_manifest_sha = reorg.load_evidence(repo, reorg.COMPENSATION)
    suspensions, suspension_manifest_sha = reorg.load_evidence(repo, reorg.INITIAL_SUSPENSIONS)
    transfers, transfer_manifest_sha = reorg.load_evidence(repo, reorg.DEFERRED_TRANSFERS)
    aliases, alias_manifest_sha = load_aliases(repo)
    verified_closes, pre_member_transfers, final_conflicts_sha = final_conflicts.load(repo)
    pit.require((verified_closes.keys() | pre_member_transfers.keys()) <= incremental,
                "末批核销白名单包含非增量股票")
    review_sources = {}
    override_store = pit.Store(output)
    overrides = pit.VerifiedOverrides(override_store, codes=incremental)
    for c in sorted(incremental):
        try:
            catalog[c] = market_catalog[c] if c in market_catalog else instruments(get, c)
            first_member = first_membership[c]
            observations, audit = one_stock(
                get, catalog[c], days, reconciliation, overrides, evidence=reorganizations.get(c),
                alias=aliases.get(c), deferred_transfer=transfers.get(c), source_hashes=review_sources,
                verified_close=verified_closes.get(c),
                pre_member_transfer=(pre_member_transfers[c], first_member) if c in pre_member_transfers else None,
                pre_member_compensation=(compensation[c], first_member) if c in compensation else None,
                initial_suspension=(suspensions[c], first_member) if c in suspensions else None)
            builder.add_stock(c, observations, audit)
            if reference := audit.get("published_reference"):
                event, = (e for e in builder.actions[c]["events"] if e["ex_date"] == reference["ex_date"])
                event.update(published_reference=reference["price"], resume_date=reference["resume_date"])
            stock_checks[c] = {k: audit[k] for k in ("open_days", "interface_rows")}
        except pit.Invalid as exc:
            issues.append(dict(ts_code=c, kind="missing_receipt" if isinstance(exc, Missing) else "invalid_input",
                               detail=str(exc)))
    if issues:
        pit.write_json(dest / INPUT_ISSUES, dict(status="blocked", freeze=FREEZE,
                       verified_incremental_stocks=len(stock_checks), expected_incremental_stocks=len(incremental),
                       stock_issues=len(issues), issues=issues))
        pit.require(not issues, f"增量行情有 {len(issues)} 项未通过，见 {INPUT_ISSUES}")
    overrides.check_applied(reconciliation)
    for c in set(codes) & set(original):
        j, k = builder.code_index[c], original[c]
        builder.actions[c] = signed["corporate_actions"][c]
        stock_checks[c] = {k: signed["manifest"]["stock_checks"][c][k] for k in ("open_days", "interface_rows")}
        for field in (*[f for group in pit.PANEL_FIELDS.values() for f in group], *pit.PANEL_FLAGS):
            builder.arrays[field][:, j] = signed[field][:, k]
    memberships = {"is_csi500_pit": csi500, "is_csi800_pit": merged}
    for key, rows in memberships.items():
        mask = np.zeros((len(days), len(codes)), dtype=bool)
        for row in rows:
            effective, c = row["effective_from_date"], row["con_code"]
            if effective:
                lo = builder.day_index[effective]
                hi = np.searchsorted(builder.arrays["dates"], effective[:6] + "32")
                mask[lo:hi, builder.code_index[c]] = True
        first = min(row["effective_from_date"] for row in rows if row["effective_from_date"])
        pit.require(mask[builder.day_index[first]:].any(axis=1).all(), f"{key} 生效区间有缺失截面")
        builder.arrays[key] = mask
    builder.arrays["mainboard"] = np.asarray([catalog[c]["board"] == "主板" if "board" in catalog[c]
                                            else pit.board(c, catalog[c]["market"]) == "主板" for c in codes])
    builder.arrays["industry"] = np.asarray([catalog[c].get("industry_clean") or catalog[c]["industry"] for c in codes])
    finance = [r for period in PERIODS for r in finance_period(get, period)]
    base_references = phase13_dates(repo)
    references, disclosure_sources = signed_disclosures(repo, output, builder.code_index, base_references)
    early = []
    early_periods = 0
    for period in EARLY_DISCLOSURE_PERIODS:
        try:
            rows = early_disclosure_period(get, period)
        except Missing:
            continue
        early.extend(rows)
        early_periods += bool(rows)
    early_references = early_disclosure_dates(early, builder.code_index)
    references = early_references | references
    checks = statement_targets(finance, builder.code_index, references)
    extra_disclosure_pairs = len(references.keys() - base_references.keys())
    income, equity = {}, set()
    for c in checks:
        disclosure_dates(statement_rows(get, c, "income", INCOME), c, income)
        disclosure_dates(statement_rows(get, c, "balancesheet", BALANCE), c, equity, "total_hldr_eqy_exc_min_int")
    # Prefer the signed Phase 13 evidence, followed by independently requested single-stock f_ann_date.
    references = income | references
    records = []
    for row, financial_audit in quarter_rows(finance, builder.code_index, references):
        if row is not None:
            records.append(row)
    pit.require(records, "无可用的初始财报记录")
    finance_arrays = {field: np.asarray([r[field] for r in records]) for field in ("ts_code", "end_date", "visible_after")}
    for field in FINANCE[3:-1]:
        finance_arrays[field] = np.array([float(pit.number(r[field], field)) if r[field] else np.nan for r in records])
    finance_arrays["codes"] = builder.arrays["codes"]
    finance_arrays["dates"] = builder.arrays["dates"]
    shape = builder.arrays["is_open"].shape
    flow = dict(codes=builder.arrays["codes"], dates=builder.arrays["dates"],
                **{f: np.full(shape, np.nan) for f in FLOW[2:]})
    for c, j in builder.code_index.items():
        args = pit.stock_request("moneyflow", catalog[c], days)
        seen = set()
        for row in dated(get, "moneyflow", args, FLOW):
            d = pit.stamp(row["trade_date"])
            pit.require(row["ts_code"] == c and args["start_date"] <= d <= args["end_date"]
                        and d in builder.day_index and d not in seen, "资金流出现重复、代码或日期不符")
            seen.add(d)
            for key in FLOW[2:]:
                if row[key]:
                    flow[key][builder.day_index[d], j] = float(pit.number(row[key], key))
    features = np.logical_and.reduce([np.isfinite(flow[key]) & (flow[key] >= 0) for key in FLOW[2:-1]])
    active = builder.arrays["is_open"] & builder.arrays["is_csi800_pit"]
    covered = int((features & active).sum())
    pit.require(covered > 0, "资金流截面完全缺失")

    matched_equity = sum((r["ts_code"], r["end_date"]) in equity for r in records)
    observed_fin = dict(financial_audit, single_stock_checks=len(checks), net_asset_matches=matched_equity,
                        extra_signed_disclosure_pairs=extra_disclosure_pairs - len(early_references),
                        supplemental_early_disclosure_periods=early_periods,
                        supplemental_early_disclosure_pairs=len(early_references),
                        net_asset_field="total_hldr_eqy_exc_min_int",
                        period_count=len(PERIODS), symbols=len(set(finance_arrays["ts_code"])),
                        first_version_revision_coverage=(financial_audit["flag_observed"] / financial_audit["input_rows"]
                                                         if financial_audit["input_rows"] else None),
                        aligned_fraction=(financial_audit["aligned_actual"] /
                                          max(1, financial_audit["aligned_actual"] + financial_audit["ann_date_only"])))
    coverage = dict(memberships=membership_audit, financials=observed_fin,
                    verified_reorganizations=sorted({r["ts_code"] for r in reconciliation if r["rule"] == reorg.ACTION}),
                    verified_pre_membership_compensation=sorted({r["ts_code"] for r in reconciliation
                                                                if r["rule"] == reorg.COMPENSATION_ACTION}),
                    verified_initial_suspensions=sorted({r["ts_code"] for r in reconciliation
                                                         if r["rule"] == reorg.SUSPENSION_ACTION}),
                    verified_deferred_transfers=sorted({r["ts_code"] for r in reconciliation
                                                        if r["rule"] == reorg.TRANSFER_ACTION}),
                    verified_sse_close_conflicts=sorted({r["ts_code"] for r in reconciliation
                                                         if r["rule"] == final_conflicts.CLOSE}),
                    verified_pre_membership_holder_transfers=sorted({r["ts_code"] for r in reconciliation
                                                                    if r["rule"] == final_conflicts.TRANSFER}),
                    moneyflow=dict(member_open_rows=int(active.sum()), complete_member_open_rows=covered,
                                   missing_fraction=1 - covered / int(active.sum())),
                    stock_issues=0, etf_issues=None, production_replay=False)
    for filename, arrays in ((PANEL, builder.arrays), (FINANCIALS, finance_arrays), (MONEYFLOW, flow)):
        save_npz(dest / filename, arrays)
    pit.write_json(dest / pit.ACTIONS_FILE, builder.actions)
    pit.atomic(dest / "reconciliation_audit.csv", pit.csv_bytes(pit.AUDIT_FIELDS, reconciliation))
    pit.write_json(dest / AUDIT, coverage)
    pit.write_json(dest / MANIFEST, dict(version=1, status="verified", freeze=FREEZE, sessions=len(days), stocks=len(codes), stock_checks=stock_checks,
                                        calendar_sha256=signed["manifest"]["calendar_sha256"],
                                        csi300_manifest_sha256=pit.digest((signed_dir / "pit_manifest.json").read_bytes()),
                                        phase13_dates_sha256=pit.digest((repo / EARNINGS).read_bytes()),
                                        receipt_sha256=archive.used, reused_sources_sha256=catalog_sources | disclosure_sources | review_sources,
                                        verified_reorganization_spec_sha256=reorg_manifest_sha,
                                        verified_pre_membership_compensation_spec_sha256=compensation_manifest_sha,
                                        verified_initial_suspension_spec_sha256=suspension_manifest_sha,
                                        verified_deferred_transfer_spec_sha256=transfer_manifest_sha,
                                        verified_alias_spec_sha256=alias_manifest_sha,
                                        verified_final_conflicts_spec_sha256=final_conflicts_sha,
                                        compiled_sha256={f: pit.digest((dest / f).read_bytes()) for f in sorted(FILES)}))
    return coverage


def verify(dest, *, verify_receipts=False):
    manifest = json.loads((dest / MANIFEST).read_bytes())
    pit.require(manifest["status"] == "verified" and manifest["version"] == 1 and manifest["freeze"] == FREEZE and
                set(manifest["compiled_sha256"]) == FILES, "编译清单状态、冻结日或文件集不符")
    for f, digest in manifest["compiled_sha256"].items():
        pit.require(pit.digest((dest / f).read_bytes()) == digest, f"{f} 编译摘要不符")
    if verify_receipts:
        raw = dest.parent / "raw"
        for rel, checksum in manifest["receipt_sha256"].items():
            marker = raw / rel
            path = Path(rel)
            pit.require(path.as_posix() == rel and len(path.parts) == 2 and
                        ".." not in path.parts and not path.is_absolute() and marker.name.endswith(".receipt.json"),
                        "清单回执路径无效")
            record = marker.read_bytes()
            pit.require(pit.digest(record) == checksum, f"{path.parts[0]} 回执摘要不符")
            packed = marker.with_name(marker.name.removesuffix(".receipt.json") + ".json.gz").read_bytes()
            pit.require(pit.digest(packed) == json.loads(record)["compressed_sha256"],
                        f"{path.parts[0]} 压缩回包摘要不符")
        for rel, checksum in manifest.get("reused_sources_sha256", {}).items():
            path = Path(rel)
            pit.require(path.as_posix() == rel and len(path.parts) == 2 and
                        path.parts[0] in ("catalog", "phase13_disclosure_date", "official_notices", "official_quotes"),
                        "签发复用路径无效")
            pit.require(pit.digest((raw / path).read_bytes()) == checksum, "签发复用底稿摘要不符")
    return manifest

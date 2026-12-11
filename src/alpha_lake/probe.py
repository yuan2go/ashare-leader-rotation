"""Deliberately bounded, non-ingesting Tushare capability probe."""

import argparse
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from math import isfinite, isclose
from time import monotonic
from typing import Any

import requests
from requests.adapters import HTTPAdapter

from .config import SHANGHAI, Settings, load_settings
from .schemas import INDEX_CODES

MAX_REQUESTS = 35
SPAN = {"start_date": "20160101", "end_date": "20251231"}
YEAR_PROBES = (2016, 2020, 2025)
DAILY_DATES = ("20160615", "20250616")
EXPECTED_MEMBERS = {"000905.SH": 500, "000852.SH": 1000}
ST_SAMPLES = ("000656.SZ", "600870.SH")
SAMPLE_CODE = "600000.SH"
FIELD_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")
STOCK_CODE = re.compile(r"[0-9]{6}\.(SH|SZ|BJ)")
DOCUMENTED_LIMITS = {"forecast": 3500, "disclosure_date": 6000, "report_rc": 3000, "stk_mins": 8000}
CLOCK_FIELDS = {
    "ann_date", "f_ann_date", "first_ann_date", "ann_time", "ann_datetime", "publish_date",
    "publish_time", "pub_time", "published_at", "publish_datetime", "created_at", "create_time", "report_date",
    "disclosure_time", "exchange_published_at", "provider_received_at", "update_time", "actual_date",
    "pre_date", "modify_date",
}
DATE_FIELDS = ("ann_date", "report_date", "pub_date", "trade_date", "trade_time",
               "cal_date", "start_date", "list_date", "actual_date", "pre_date", "end_date")
MARKDOWN_NAME = "probe_tushare_lake.md"
JSON_NAME = "probe_tushare_lake.json"


class RequestBudgetExceeded(RuntimeError):
    """The next request would exceed the hard cap."""


@dataclass(frozen=True)
class Sample:
    record: dict
    fields: tuple[str, ...] = ()
    rows: tuple[tuple[Any, ...], ...] = ()

    def values(self, field: str) -> list[Any]:
        if field not in self.fields:
            return []
        index = self.fields.index(field)
        return [row[index] for row in self.rows]


def _date(value: Any) -> date | None:
    if type(value) not in (str, int):
        return None
    text = str(value)
    try:
        return date.fromisoformat(text[:10] if "-" in text else text[:8])
    except ValueError:
        return None


def _clock(value: Any) -> datetime | None:
    if not isinstance(value, str) or not re.match(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}", value):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed.replace(tzinfo=SHANGHAI) if parsed.tzinfo is None else parsed.astimezone(SHANGHAI)


def _date_stats(sample: Sample, field: str) -> dict:
    dates = [day for value in sample.values(field) if (day := _date(value)) is not None]
    counts = Counter(day.year for day in dates)
    return {
        "field": field,
        "first": min(dates).isoformat() if dates else None,
        "last": max(dates).isoformat() if dates else None,
        "rows_by_year": {str(year): counts[year] for year in YEAR_PROBES},
    }


def _provider_status(http: int, code: int | None, message: Any) -> str:
    message = message.casefold() if isinstance(message, str) else ""
    if http == 401 or any(text in message for text in ("token无效", "token 无效", "token不正确", "invalid token", "token is invalid", "token is not valid")):
        return "invalid_credentials"
    if http == 429 or any(text in message for text in ("每分钟最多", "限流", "访问频率", "rate limit", "too many requests")):
        return "rate_limited"
    if http == 403 or (code not in (None, 0) and any(
        text in message for text in ("权限", "积分", "permission", "not authorized", "access denied")
    )):
        return "permission_denied"
    if http != 200:
        return "http_error"
    return "ok" if code == 0 else ("provider_error" if code is not None else "invalid_response")


def _new_session() -> requests.Session:
    session = requests.Session()
    session.trust_env = False
    session.mount("https://", HTTPAdapter(max_retries=0))
    session.mount("http://", HTTPAdapter(max_retries=0))
    return session


class TushareProbe:
    def __init__(self, settings: Settings, *, fetch: bool = False, session=None):
        self.settings = settings
        self.fetch = fetch
        self.session = session
        self.request_count = 0
        self.records: list[dict] = []
        self.stop_reason: str | None = None

    def call(self, group: str, api: str, params: dict, fields: str = "") -> Sample:
        if not self.fetch:
            raise RuntimeError("Market HTTP is disabled without --fetch")
        if self.request_count >= MAX_REQUESTS:
            raise RequestBudgetExceeded("The 35-request market HTTP budget is exhausted")
        if self.stop_reason:
            raise RuntimeError("The probe has already stopped")
        if not self.settings.token_configured or not self.settings.endpoint_configured:
            raise ValueError("Missing or invalid local probe configuration")

        if self.session is None:
            self.session = _new_session()
        record = {"group": group, "api": api, "params": params, "requested_fields": fields.split(",") if fields else [],
                  "status": "transport_error", "permission": "unknown", "http_status": None, "provider_status": None,
                  "fields": [], "rows": 0, "duration_ms": 0, "sample": {}}
        start = monotonic()
        self.request_count += 1
        try:
            with self.session.post(
                self.settings.tushare_http_url,
                json={"api_name": api, "token": self.settings.tushare_token, "params": params, "fields": fields},
                timeout=(8, 25), allow_redirects=False,
            ) as response:
                record["http_status"] = int(response.status_code)
                try:
                    body = response.json()
                except ValueError:
                    body = None
                if not isinstance(body, dict):
                    record["status"] = _provider_status(record["http_status"], None, "")
                    return Sample(record)
                code = body.get("code")
                record["provider_status"] = code if type(code) is int else None
                record["status"] = _provider_status(record["http_status"], record["provider_status"], body.get("msg"))
                if record["status"] == "permission_denied":
                    record["permission"] = "denied"
                if record["status"] != "ok":
                    return Sample(record)

                data = body.get("data")
                if not isinstance(data, dict) or not isinstance(data.get("items"), list):
                    record["status"] = "invalid_response"
                    return Sample(record)
                fields_ = data.get("fields")
                items = data["items"]
                if fields_ is None and not items:
                    fields_ = []
                if (not isinstance(fields_, list) or any(not isinstance(name, str) or not FIELD_NAME.fullmatch(name)
                                                       for name in fields_) or len(set(fields_)) != len(fields_)
                        or (items and not fields_)
                        or any(not isinstance(row, list) or len(row) != len(fields_) for row in items)):
                    record["status"] = "invalid_response"
                    return Sample(record)
                record.update(fields=list(fields_), rows=len(items), permission="response_accepted")
                record["status"] = "ok" if items else "empty"
                cap = DOCUMENTED_LIMITS.get(api)
                more = data.get("has_more") is True or body.get("has_more") is True
                record.update(documented_row_cap=cap, provider_has_more=more,
                              truncation_risk=("reported_more" if more else "at_documented_cap" if cap and len(items) >= cap
                                               else "unknown_cap" if cap is None else "below_cap_not_proof"))
                return Sample(record, tuple(fields_), tuple(map(tuple, items)))
        except requests.RequestException:
            # Exceptions may carry the request object, gateway URL or reflected credentials.
            return Sample(record)
        finally:
            record["duration_ms"] = round((monotonic() - start) * 1000, 1)
            self.records.append(record)
            if record["status"] in {"invalid_credentials", "rate_limited"}:
                self.stop_reason = record["status"]

    def _sample(self, group: str, api: str, params: dict, fields: str = "") -> Sample:
        if self.stop_reason:
            return Sample({})
        return self.call(group, api, params, fields)

    def run(self) -> dict:
        if not self.fetch or not self.settings.token_configured or not self.settings.endpoint_configured:
            return self.report()

        calendar_params = {"exchange": "SSE", "start_date": "20160101", "end_date": "20261231"}
        sample = self._sample("calendar", "trade_cal", calendar_params)
        if sample.record:
            days = [_date(value) for value in sample.values("cal_date")]
            known = {day for day in days if day is not None}
            first, last = date(2016, 1, 1), date(2026, 12, 31)
            expected = {first + timedelta(days=offset) for offset in range((last - first).days + 1)}
            opens = sample.values("is_open")
            sample.record["sample"] = {
                "date_span": _date_stats(sample, "cal_date"),
                "expected_calendar_days": len(expected),
                "distinct_dates": len(known),
                "missing_days": len(expected - known),
                "extra_days": len(known - expected),
                "open_sessions": sum(value in (1, "1") for value in opens),
                "complete_calendar_sample": bool(opens and all(str(value) in {"0", "1"} for value in opens)
                                                 and known == expected and len(days) == len(known)),
            }
            if sample.rows and not sample.record["sample"]["complete_calendar_sample"]:
                _raise_truncation_risk(sample.record, "calendar_incomplete")

        for status in ("L", "D", "P"):
            fields = "ts_code,symbol,name,exchange,market,list_status,list_date,delist_date"
            sample = self._sample("instruments", "stock_basic", {"list_status": status}, fields)
            if sample.record:
                count = sum(_date(value) is not None for value in sample.values("delist_date"))
                sample.record["sample"] = {"distinct_codes": len(_stock_codes(sample)),
                                           "date_span": _date_stats(sample, "list_date"),
                                           "delist_date_present": count,
                                           "delist_date_coverage": (count / len(sample.rows) if sample.rows else None)}

        memberships = {}
        for code in INDEX_CODES:
            for year in YEAR_PROBES:
                sample = self._sample("index_membership", "index_weight",
                                      {"index_code": code, "start_date": f"{year}0601", "end_date": f"{year}0630"})
                if not sample.record:
                    continue
                by_day = defaultdict(set)
                for day, member in zip(sample.values("trade_date"), sample.values("con_code")):
                    if (stamp := _date(day)) and isinstance(member, str) and STOCK_CODE.fullmatch(member):
                        by_day[stamp].add(member)
                complete = {day: codes for day, codes in by_day.items() if len(codes) == EXPECTED_MEMBERS[code]}
                if complete:
                    memberships[(code, year)] = complete[max(complete)]
                sample.record["sample"] = {
                    "date_span": _date_stats(sample, "trade_date"),
                    "expected_members_per_snapshot": EXPECTED_MEMBERS[code],
                    "distinct_members_by_date": {day.isoformat(): len(codes) for day, codes in sorted(by_day.items())},
                    "snapshot_count": len(by_day),
                    "observed_cadence": ("multiple_dates_in_month" if len(by_day) > 1 else
                                         "one_date_in_month" if by_day else "unobserved"),
                }
                if by_day and len(complete) != len(by_day):
                    _raise_truncation_risk(sample.record, "member_count_mismatch")

        for code in ST_SAMPLES:
            sample = self._sample("st_name_intervals", "namechange", {"ts_code": code})
            if sample.record:
                names = sample.values("name")
                sample.record["sample"] = {
                    "date_span": _date_stats(sample, "start_date"),
                    "st_name_rows": sum(isinstance(name, str) and bool(re.match(r"^(?:S\*)?\*?ST", name, re.I))
                                        for name in names),
                    "interval_fields_present": all(name in sample.fields for name in ("start_date", "end_date", "ann_date")),
                    "reason_field_present": "change_reason" in sample.fields,
                }

        daily_reference = None
        first_limit_day = None
        for day in DAILY_DATES:
            for api in ("daily", "adj_factor", "daily_basic", "stk_limit"):
                sample = self._sample("daily_microstructure", api, {"trade_date": day})
                if not sample.record:
                    continue
                sample.record["sample"] = {"date_span": _date_stats(sample, "trade_date"),
                                           "distinct_codes": len(_stock_codes(sample))}
                if api == "daily" and day == DAILY_DATES[-1] and sample.rows:
                    daily_reference = sample
                elif api == "daily_basic":
                    sample.record["sample"]["turnover_rate_f_present"] = "turnover_rate_f" in sample.fields
                elif api == "stk_limit":
                    usable = sum(_date(when) == _date(day) and _number(upper) is not None and _number(lower) is not None
                                 and 0 < float(lower) < float(upper)
                                 for when, upper, lower in zip(sample.values("trade_date"),
                                                               sample.values("up_limit"), sample.values("down_limit")))
                    sample.record["sample"]["bounded_price_rows"] = usable
                    if usable and first_limit_day is None:
                        first_limit_day = _date(day).isoformat()

        for api in ("forecast", "express"):
            # A single reporting period tests bulk mode without requesting multiple years.
            sample = self._sample("events", api + "_vip", {"period": "20250331"})
            _event_stats(sample, bulk=True)
            if sample.record.get("status") == "permission_denied":
                historical_api = api
            elif sample.record.get("status") in {"ok", "empty"}:
                historical_api = api + "_vip"
            else:
                continue
            _event_stats(self._sample("events", historical_api, {"ts_code": SAMPLE_CODE, **SPAN}), bulk=False)
        _event_stats(self._sample("events", "disclosure_date", {"ts_code": SAMPLE_CODE},
                                  "ts_code,ann_date,end_date,pre_date,actual_date,modify_date"), bulk=False)
        _event_stats(self._sample("events", "report_rc", {"ts_code": SAMPLE_CODE, **SPAN},
                                  "ts_code,report_date,quarter,np,eps,create_time"), bulk=False)

        for index in INDEX_CODES:
            previous = memberships.get((index, 2020), set())
            current = memberships.get((index, 2025), set())
            candidates = sorted(previous & current or current or previous)
            code = candidates[0] if candidates else ("600000.SH" if index == "000905.SH" else "000045.SZ")
            for year, session, freq in ((2020, "2020-06-15", "5min"), (2025, "2025-06-16", "5min"),
                                        (2025, "2025-06-16", "15min")):
                last = date.fromisoformat(session) + timedelta(days=2)
                sample = self._sample("minutes", "stk_mins", {"ts_code": code, "freq": freq,
                                      "start_date": f"{session} 09:00:00", "end_date": f"{last.isoformat()} 15:05:00"})
                if sample.record:
                    sample.record["sample"] = _minute_stats(sample, daily_reference if year == 2025 else None, freq)
                    sample.record["sample"].update(index_sample=index, membership_in_sampled_month=code in memberships.get((index, year), set()))

        return self.report(first_limit_day=first_limit_day)

    def report(self, *, first_limit_day: str | None = None) -> dict:
        observed_max = {}
        for row in self.records:
            if row["status"] in {"ok", "empty"}:
                observed_max[row["api"]] = max(observed_max.get(row["api"], 0), row["rows"])
        mode = "fetch" if self.fetch else "offline"
        return _redact({
            "created_at": datetime.now(UTC).isoformat(),
            "mode": mode,
            "status": (self.stop_reason or ("sampled" if self.records else "configuration_only")),
            "token_configured": self.settings.token_configured,
            "endpoint_configured": self.settings.endpoint_configured,
            "market_http_requests": self.request_count,
            "max_requests": MAX_REQUESTS,
            "observed_max_rows_by_api": observed_max,
            "earliest_sampled_stk_limit_day_with_bounds": first_limit_day,
            "requests": self.records,
        }, self.settings.tushare_token if self.settings.token_configured else None)


def _raise_truncation_risk(record: dict, reason: str) -> None:
    if record.get("truncation_risk") not in {"reported_more", "at_documented_cap"}:
        record["truncation_risk"] = reason


def _stock_codes(sample: Sample) -> set[str]:
    return {code for code in sample.values("ts_code") if isinstance(code, str) and STOCK_CODE.fullmatch(code)}


def _event_stats(sample: Sample, *, bulk: bool) -> None:
    if not sample.record:
        return
    timestamp_fields = {
        field: {
            "non_null_values": sum(value is not None for value in sample.values(field)),
            "time_values": sum(_clock(value) is not None for value in sample.values(field)),
        }
        for field in sorted(CLOCK_FIELDS.intersection(sample.fields))
    }
    sample.record["sample"] = {
        "bulk_requested": bulk,
        "distinct_codes": len(_stock_codes(sample)),
        "date_spans": [_date_stats(sample, field) for field in DATE_FIELDS if field in sample.fields],
        "clock_fields": timestamp_fields,
        "minute_evidence": ("provider_time_values_observed_exchange_unverified" if any(
            evidence["time_values"] for evidence in timestamp_fields.values()) else
            "date_only_observed" if timestamp_fields and sample.rows else "unobserved"),
    }
    if sample.record["api"] == "report_rc":
        sample.record["sample"].update(np_field_present="np" in sample.fields,
                                       non_null_np=sum(value is not None for value in sample.values("np")),
                                       eps_field_present="eps" in sample.fields,
                                       non_null_eps=sum(value is not None for value in sample.values("eps")),
                                       np_parent_profit_basis="unverified")


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if isfinite(number) else None


def _minute_stats(sample: Sample, reference: Sample | None, freq: str) -> dict:
    name = next((name for name in ("trade_time", "datetime", "bar_time", "trade_date") if name in sample.fields), "")
    by_day = defaultdict(list)
    for offset, value in enumerate(sample.values(name)):
        if stamp := _clock(value):
            by_day[stamp.date()].append((stamp, offset))
    opening = {day.isoformat(): min(bars)[0].strftime("%H:%M:%S") for day, bars in sorted(by_day.items())}
    basis = "unverified_no_complete_daily_overlap"
    if reference is not None and name and all(field in sample.fields and field in reference.fields for field in ("open", "high", "low", "close")):
        for index, (code, day) in enumerate(zip(reference.values("ts_code"), reference.values("trade_date"))):
            bars = sorted(by_day.get(_date(day), ()))
            expected_count = 48 if freq == "5min" else 16
            if code != sample.record["params"]["ts_code"] or len(bars) not in {expected_count, expected_count + 1}:
                continue
            times = {stamp.strftime("%H:%M:%S") for stamp, _ in bars}
            if len(times) != len(bars) or min(times) not in {"09:30:00", "09:35:00", "09:45:00"} or max(times) != "15:00:00":
                continue
            opens, closes = sample.values("open"), sample.values("close")
            highs = [_number(sample.rows[offset][sample.fields.index("high")]) for _, offset in bars]
            lows = [_number(sample.rows[offset][sample.fields.index("low")]) for _, offset in bars]
            if None in highs or None in lows:
                continue
            ohlc = (_number(opens[bars[0][1]]), max(highs), min(lows), _number(closes[bars[-1][1]]))
            comparison = tuple(_number(reference.rows[index][reference.fields.index(field)]) for field in ("open", "high", "low", "close"))
            if None not in ohlc and None not in comparison:
                basis = ("matches_unadjusted_daily_ohlc_sample" if all(
                    isclose(left, right, abs_tol=0.005, rel_tol=0) for left, right in zip(ohlc, comparison))
                         else "differs_from_unadjusted_daily_ohlc_sample")
                break
    return {"date_span": _date_stats(sample, name), "clock_field": name or None,
            "first_bar_timestamp_by_date": opening,
            "bars_by_date": {day.isoformat(): len(bars) for day, bars in sorted(by_day.items())},
            "price_basis_evidence": basis}


def _redact(value: Any, token: str | None) -> Any:
    if isinstance(value, str):
        return value.replace(token, "[redacted]") if token else value
    if isinstance(value, dict):
        return {_redact(key, token): _redact(item, token) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_redact(item, token) for item in value]
    return value


def render_markdown(report: dict) -> str:
    lines = [
        "# Tushare 数据源能力探针", "",
        f"模式 `{report['mode']}`，状态 `{report['status']}`，行情 HTTP 尝试 "
        f"**{report['market_http_requests']} / {report['max_requests']}**。",
        f"本地令牌配置 {'已就绪' if report['token_configured'] else '待配置'}。",
        "",
        "| 分组 | 接口与抽样参数 | 结果 / 权限 | 行数 | 截断证据 |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for row in report["requests"]:
        params = ", ".join(f"{key}={value}" for key, value in row["params"].items())
        lines.append(f"| {row['group']} | `{row['api']}` {params} | {row['status']} / {row['permission']} "
                     f"| {row['rows']} | {row.get('truncation_risk', '—')} |")
    if not report["requests"]:
        lines.append("| — | 尚未执行实测 | 未验证 | 0 | 未验证 |")

    lines.extend(["", "## 抽样结论", ""])
    earliest = report["earliest_sampled_stk_limit_day_with_bounds"]
    lines.append(f"- 涨跌停最早有有效双板价的试探日为 {earliest or '未观察到'}。两天抽样无法定位接口真实起始日。")
    for row in report["requests"]:
        sample = row["sample"]
        if row["group"] == "calendar" and sample:
            lines.append(f"- 上交所日历样本覆盖 {sample['distinct_dates']} 个自然日，缺 {sample['missing_days']} 日，"
                         f"识别 {sample['open_sessions']} 个开市会话。")
        elif row["api"] == "stock_basic" and row["params"]["list_status"] == "D" and sample:
            coverage = sample["delist_date_coverage"]
            rate = f"{coverage:.1%}" if coverage is not None else "无样本"
            lines.append(f"- 退市样本 {sample['distinct_codes']} 只，{sample['delist_date_present']} 行有退市日期，覆盖率 {rate}。")
        elif row["api"] == "index_weight" and sample:
            lines.append(f"- 指数 {row['params']['index_code']}，{row['params']['start_date'][:4]} 年 6 月成分快照 "
                         f"`{sample['distinct_members_by_date']}`。单月样本只说明观察到的频次。")
        elif row["api"] == "daily_basic" and sample:
            lines.append(f"- 日指标 {row['params']['trade_date']} 的 `turnover_rate_f` 字段"
                         f"{'可见' if sample['turnover_rate_f_present'] else '未观察到'}。")
        elif row["group"] == "events" and sample:
            line = f"- `{row['api']}` 的时钟证据为 `{sample['minute_evidence']}`。"
            if row["api"] == "report_rc":
                line += (f"`np` 字段{'可见' if sample['np_field_present'] else '未观察到'}，"
                         f"非空 {sample['non_null_np']} 行，`eps` 非空 {sample['non_null_eps']} 行。"
                         "研报更新时间和归母净利润口径需独立核验。")
            lines.append(line)
        elif row["api"] == "stk_mins" and sample:
            lines.append(f"- {row['params']['ts_code']} {row['params']['freq']} 首柱时点 "
                         f"`{sample['first_bar_timestamp_by_date']}`，价格证据 `{sample['price_basis_evidence']}`。"
                         f"月度成分样本可核对 {'是' if sample['membership_in_sampled_month'] else '否'}。")
    lines.extend([
        "", "## Step 1B 日频与事件库", "",
        "- 历史日历按交易所逐年分块并核对自然日集合。证券按 L/D/P 与交易所分块，保留退市记录；退市日缺失的记录进入待核验区。",
        "- 成分按指数和月份取回，核对每个有效日 500/1000 只及公告时点。缺口查指数公司公告及生效证据，冻结受影响的历史信号窗口。",
        "- 日线、因子、指标、板价先按交易日采集，命中上限或覆盖不足时改为证券和短日期区间。缺板价标记 `missing`；无板或规则推导需可追溯证据。",
        "- ST 按证券拆分更名区间，重叠和断点查公告。事件 VIP 按公告日或报告期小窗口，非 VIP 按股票与短时间块保留版本和首次见证时间。",
        "- 只取得日期时按次一交易日开盘准入。仅当研报 `np` 有足够的历史覆盖、单位和时点证据时才启动共识双轨，否则先做公告与 ORJ。",
        "", "## Step 1C 日内执行切片", "",
        "- 每次仅取一只股票和一个频度，从短交易日窗口开始。遇截断按交易日拆分，按证券、交易日和柱时钟校验缺失、重叠与去重。",
        "- 先用同日未复权 OHLC 和成交额核对分钟口径，确认柱时间映射后再物化。09:30 只接受独立开盘见证，缺证保留空值。",
        "- 5 分钟证据不足时，将对应切片标记缺失。15 分钟样本只用于独立覆盖评估。板价缺失阻断执行信号。",
    ])
    return "\n".join(lines) + "\n"


def write_reports(settings: Settings, report: dict) -> None:
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    if settings.reports_dir.is_symlink() or settings.reports_dir.resolve().parent != settings.root:
        raise ValueError("Linked report directories are forbidden")
    json_path = settings.reports_dir / JSON_NAME
    markdown_path = settings.reports_dir / MARKDOWN_NAME
    if report["mode"] == "offline" and json_path.is_file():
        try:
            previous = json.loads(json_path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            previous = {}
        if isinstance(previous, dict) and previous.get("mode") == "fetch" and previous.get("market_http_requests", 0):
            return
    if any(path.is_symlink() for path in (json_path, markdown_path)):
        raise ValueError("Linked report files are forbidden")
    secret = settings.tushare_token if settings.token_configured else None
    serialized = json.dumps(_redact(report, secret), indent=2, ensure_ascii=False, allow_nan=False)
    markdown = _redact(render_markdown(report), secret)
    if secret and secret in serialized + markdown:
        raise ValueError("Unsafe probe report payload")
    json_path.write_text(serialized + "\n", encoding="utf-8", newline="\n")
    markdown_path.write_text(markdown, encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None, *, settings: Settings | None = None, session=None) -> int:
    parser = argparse.ArgumentParser(description="Probe Tushare permissions and data coverage without ingesting data.")
    parser.add_argument("--fetch", action="store_true", help="Allow at most 35 market HTTP attempts")
    args = parser.parse_args(argv)
    try:
        settings = settings or load_settings()
    except (OSError, ValueError):
        print("Unable to read local probe configuration")
        return 2
    probe = TushareProbe(settings, fetch=args.fetch, session=session)
    try:
        report = probe.run()
        write_reports(settings, report)
    except Exception:
        # CLI output must never include a provider exception or request representation.
        print(f"Probe stopped safely. market_http_requests={probe.request_count}")
        return 2
    finally:
        if session is None and probe.session is not None:
            probe.session.close()
    print(_redact(f"{report['mode']}: market_http_requests={report['market_http_requests']}, "
                  f"token_configured={str(settings.token_configured).lower()}", settings.tushare_token))
    invalid = not settings.token_configured or not settings.endpoint_configured
    no_provider_response = not any(record["provider_status"] is not None or record["permission"] == "denied"
                                   for record in probe.records)
    return 2 if args.fetch and (invalid or probe.stop_reason or no_provider_response) else 0

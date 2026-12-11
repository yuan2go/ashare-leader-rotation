"""Arrow fields, storage metadata and write-time invariants."""

from dataclasses import dataclass
from datetime import UTC, datetime

import pyarrow as pa
import pyarrow.compute as pc

from .config import SHANGHAI
from .pit_rules import EXEC_WINDOWS

SCHEMA_VERSION = "1"
MONTHLY_PROXY = "monthly_lagged_proxy"
OFFICIAL_MEMBERSHIP = "daily_official_weightnextday"
INDEX_CODES = ("000905.SH", "000852.SH")
DATE = pa.date32()
CLOCK = pa.timestamp("us", tz="Asia/Shanghai")
FLOAT = pa.float64()
TEXT = pa.string()
BOOL = pa.bool_()
CALENDAR_PARTITIONS = ("year", "month")


def required(name: str, dtype: pa.DataType = TEXT) -> pa.Field:
    return pa.field(name, dtype, nullable=False)


def optional(name: str, dtype: pa.DataType = TEXT) -> pa.Field:
    return pa.field(name, dtype)


@dataclass(frozen=True)
class DatasetContract:
    name: str
    schema: pa.Schema
    primary_key: tuple[str, ...]
    partition_keys: tuple[str, ...]
    date_field: str


def contract(
    name: str, layer: int, source: str, fields: list[pa.Field], primary_key: tuple[str, ...],
    *, date_field: str = "trade_date", partition_keys: tuple[str, ...] = CALENDAR_PARTITIONS,
    schema_version: str = SCHEMA_VERSION,
) -> DatasetContract:
    metadata = {
        "alpha_lake.schema_version": schema_version,
        "alpha_lake.dataset": name,
        "alpha_lake.layer": str(layer),
        "alpha_lake.source": source,
        "alpha_lake.primary_key": ",".join(primary_key),
        "alpha_lake.partition_keys": ",".join(partition_keys),
        "alpha_lake.date_field": date_field,
        "alpha_lake.timezone": "Asia/Shanghai",
    }
    return DatasetContract(name, pa.schema(fields, metadata), primary_key, partition_keys, date_field)


DAILY_KEY = [required("ts_code"), required("trade_date", DATE)]
OHLC = ("open", "high", "low", "close")
EVENTS = [
    required("event_id"), required("ts_code"), required("fiscal_period", DATE),
    required("stage"), required("revision_seq", pa.int32()), required("ann_date", DATE),
    *[optional(name, CLOCK) for name in ("exchange_published_at", "provider_received_at", "first_seen_at", "admitted_at")],
    required("ts_precision"), required("provenance_mode"), required("first_tradable_session", DATE),
    required("first_tradable_window"), required("raw_sha256"),
]


def event_contract(
    name: str, source: str, payload: list[pa.Field], *, schema_version: str = SCHEMA_VERSION,
) -> DatasetContract:
    return contract(name, 2, source, EVENTS + payload, ("event_id", "revision_seq"), date_field="ann_date",
                    schema_version=schema_version)


EXPRESS_FIELDS_V1 = [
    *[optional(name, FLOAT) for name in ("revenue", "net_profit", "deducted_net_profit", "eps")], optional("summary"),
]
EXPRESS_NEW_FIELDS = ("yoy_net_profit", "net_profit_yoy_pct")
EXPRESS_SOURCE = "tushare:express_vip/express; exchange disclosure evidence"
EXPRESS_SCHEMA_V1 = event_contract("events_express", EXPRESS_SOURCE, EXPRESS_FIELDS_V1).schema


DATASETS = {item.name: item for item in (
    contract("instruments_all", 1, "tushare:stock_basic", [
        *[required(name) for name in ("ts_code", "symbol", "name", "exchange")],
        optional("market"), required("list_status"), required("list_date", DATE), optional("delist_date", DATE),
        optional("code_valid_from", DATE), optional("code_valid_through", DATE), optional("code_change_source_ref"),
    ], ("ts_code",), date_field="list_date", partition_keys=("exchange",)),
    contract("pit_index_members", 1, "tushare:index_weight; lagged month-end or verified official release", [
        required("index_code"), required("trade_date", DATE), required("con_code"),
        required("weight", FLOAT), optional("source_asof", CLOCK), required("source_snapshot_date", DATE),
        required("membership_tier"), required("provenance_mode"), required("snapshot_sha256"),
    ], ("index_code", "trade_date", "con_code")),
    contract("raw_daily_bars", 1, "tushare:daily,adj_factor,suspend_d; unadjusted prices", [
        *DAILY_KEY, *[optional(name, FLOAT) for name in (*OHLC, "pre_close", "vol", "amount", "adj_factor")],
        required("is_suspended", BOOL),
    ], ("ts_code", "trade_date")),
    contract("daily_basic", 1, "tushare:daily_basic", [
        *DAILY_KEY, *[optional(name, FLOAT) for name in (
            "turnover_rate", "turnover_rate_f", "volume_ratio", "pe_ttm", "pb", "total_mv", "circ_mv",
        )],
    ], ("ts_code", "trade_date")),
    contract("daily_stk_limit", 1, "tushare:stk_limit; evidence-backed rule fallback", [
        *DAILY_KEY, optional("up_limit", FLOAT), optional("down_limit", FLOAT),
        required("limit_status"), optional("limit_source"),
    ], ("ts_code", "trade_date")),
    contract("pit_st_status", 1, "tushare:namechange,stock_st,suspend_d; effective risk status", [
        *DAILY_KEY, required("is_st", BOOL), optional("st_reason"), optional("name_asof"), required("status_source"),
        optional("is_suspended_at_open", BOOL),
    ], ("ts_code", "trade_date")),
    contract("trading_sessions", 1, "tushare:trade_cal; rule universe calendar", [
        required("trade_date", DATE), required("in_snapshot_window", BOOL),
    ], ("trade_date",)),
    event_contract("events_forecast", "tushare:forecast_vip/forecast; exchange disclosure evidence", [
        optional("forecast_type"), *[optional(name, FLOAT) for name in (
            "p_change_min", "p_change_max", "net_profit_min", "net_profit_max",
        )], optional("summary"),
    ]),
    event_contract("events_express", EXPRESS_SOURCE, [
        *EXPRESS_FIELDS_V1, *[optional(name, FLOAT) for name in EXPRESS_NEW_FIELDS],
    ], schema_version="2"),
    event_contract("events_disclosure", "tushare:disclosure_date; exchange disclosure evidence", [
        optional("scheduled_disclosure_date", DATE), optional("actual_disclosure_date", DATE),
        optional("disclosure_revision_date", DATE),
    ]),
    contract("raw_bars_5m", 3, "tushare:stk_mins; unadjusted; bar_time is interval close", [
        *DAILY_KEY, required("bar_time", CLOCK),
        *[required(name, FLOAT) for name in (*OHLC, "vol", "amount")],
    ], ("ts_code", "trade_date", "bar_time")),
    contract("intraday_exec_slices", 3, "derived:unadjusted bars and daily_stk_limit", [
        *DAILY_KEY, required("slice_window"), optional("slice_price", FLOAT),
        optional("cumulative_amount", FLOAT), optional("vwap", FLOAT),
        optional("is_limit_up_at_slice", BOOL), optional("is_limit_down_at_slice", BOOL),
        required("limit_check_status"),
    ], ("ts_code", "trade_date", "slice_window")),
)}
SCHEMAS = {name: item.schema for name, item in DATASETS.items()}


def validate_schema(dataset: str, schema: pa.Schema, *, allow_legacy: bool = False) -> None:
    expected = DATASETS[dataset].schema
    if dataset == "events_express" and allow_legacy and schema.names == EXPRESS_SCHEMA_V1.names:
        expected = EXPRESS_SCHEMA_V1
    if not schema.equals(expected, check_metadata=False) or any(
        (schema.metadata or {}).get(key) != value for key, value in expected.metadata.items()
    ):
        raise ValueError(f"Arrow schema or metadata mismatch for {dataset}")


def _require(condition: pa.Array | pa.ChunkedArray, message: str) -> None:
    if pc.any(pc.fill_null(pc.invert(condition), True)).as_py():
        raise ValueError(message)


def _is_one_of(column: pa.ChunkedArray, values: tuple[str, ...]) -> pa.ChunkedArray:
    return pc.is_in(column, value_set=pa.array(values))


def minute_clocks(table: pa.Table) -> list[datetime]:
    """Decode Arrow UTC instants with the project's portable Python zone database."""
    instants = table["bar_time"].cast(pa.timestamp("us")).to_pylist()
    return [instant.replace(tzinfo=UTC).astimezone(SHANGHAI) for instant in instants]


def validate_table(dataset: str, table: pa.Table) -> None:
    """Enforce required values, in-batch uniqueness, and key domain invariants."""
    item = DATASETS[dataset]
    validate_schema(dataset, table.schema)
    for field in item.schema:
        col = table[field.name]
        if not field.nullable and col.null_count:
            raise ValueError(f"{dataset}.{field.name} cannot be null")
        if pa.types.is_floating(field.type):
            _require(pc.or_(pc.is_null(col), pc.fill_null(pc.is_finite(col), False)),
                     f"{dataset}.{field.name} must be finite or null")
    if any(pa.types.is_string(table.schema.field(key).type)
           and pc.any(pc.equal(table[key], "")).as_py() for key in item.primary_key):
        raise ValueError(f"Empty primary key in {dataset}")
    if table.select(item.primary_key).group_by(item.primary_key).aggregate([]).num_rows != table.num_rows:
        raise ValueError(f"Duplicate primary key in {dataset}")

    if dataset in {"instruments_all", "pit_index_members", "raw_daily_bars", "daily_basic",
                   "daily_stk_limit", "pit_st_status"}:
        code = "con_code" if dataset == "pit_index_members" else "ts_code"
        _require(pc.match_substring_regex(table[code], r"^[0-9]{6}[.](SH|SZ)$"), "Only Shanghai and Shenzhen stocks")

    if dataset == "instruments_all":
        _require(_is_one_of(table["list_status"], ("L", "D", "P")), "Unknown listing status")
        _require(pc.or_(pc.is_null(table["delist_date"]),
                       pc.fill_null(pc.greater_equal(table["delist_date"], table["list_date"]), False)),
                 "Delisting precedes listing")
    elif dataset == "pit_index_members":
        _require(_is_one_of(table["index_code"], INDEX_CODES), "Unexpected index code")
        _require(pc.greater(table["weight"], 0), "Index weights must be positive")
        tier = table["membership_tier"]
        _require(_is_one_of(tier, (MONTHLY_PROXY, OFFICIAL_MEMBERSHIP)), "Unknown membership tier")
        _require(_is_one_of(table["provenance_mode"], ("live_captured", "historical_reconstruction")),
                 "Unknown membership provenance")
        proxy = pc.equal(tier, MONTHLY_PROXY)
        _require(pc.if_else(proxy, pc.and_(pc.is_null(table["source_asof"]),
                            pc.equal(table["provenance_mode"], "historical_reconstruction")),
                            pc.is_valid(table["source_asof"])), "Invalid tier publication clock or provenance")
        _require(pc.if_else(proxy, pc.less(pc.floor_temporal(table["source_snapshot_date"], unit="month"),
                                           pc.floor_temporal(table["trade_date"], unit="month")),
                            pc.less_equal(table["source_snapshot_date"], table["trade_date"])),
                 "Membership source violates its required lag")
        _require(pc.match_substring_regex(table["snapshot_sha256"], r"^[0-9a-f]{64}$"), "Invalid index SHA-256")
    elif dataset == "pit_st_status":
        source = table["status_source"]
        _require(_is_one_of(source, ("namechange", "stock_st")), "Unknown ST evidence source")
        _require(pc.if_else(pc.equal(source, "stock_st"), pc.is_valid(table["is_suspended_at_open"]),
                            pc.is_valid(table["name_asof"])), "Incomplete PIT status evidence")
    elif dataset == "daily_stk_limit":
        _require(_is_one_of(table["limit_status"], ("bounded", "unbounded", "missing")), "Unknown daily limit status")
        _require(pc.or_(pc.is_null(table["limit_source"]),
                        _is_one_of(table["limit_source"], ("official", "derived_rule", "exchange_notice", "exchange_ipo_rule"))),
                 "Unknown daily limit source")
        bounded = pc.equal(table["limit_status"], "bounded")
        unbounded = pc.equal(table["limit_status"], "unbounded")
        bounds = pc.and_(pc.greater(table["down_limit"], 0), pc.greater(table["up_limit"], table["down_limit"]))
        both_null = pc.and_(pc.is_null(table["up_limit"]), pc.is_null(table["down_limit"]))
        _require(pc.if_else(bounded, pc.and_(bounds, pc.is_valid(table["limit_source"])), True), "Invalid bounded limits")
        _require(pc.if_else(unbounded, pc.and_(both_null, pc.is_valid(table["limit_source"])), True),
                 "Unbounded limits require positive evidence and null prices")
        _require(pc.if_else(_is_one_of(table["limit_source"], ("exchange_notice", "exchange_ipo_rule")), unbounded, True),
                 "Exchange evidence in this table identifies verified unbounded sessions")
    elif dataset == "raw_daily_bars":
        for column in (*OHLC, "pre_close", "adj_factor"):
            _require(pc.or_kleene(pc.and_(table["is_suspended"], pc.is_null(table[column])),
                                 pc.greater(table[column], 0)), f"Missing or invalid raw daily {column}")
        for column in ("vol", "amount"):
            _require(pc.or_kleene(pc.and_(table["is_suspended"], pc.is_null(table[column])),
                                 pc.greater_equal(table[column], 0)), f"Missing or invalid raw daily {column}")
    elif dataset.startswith("events_"):
        stage = {"events_forecast": "forecast", "events_express": "express", "events_disclosure": "financial"}[dataset]
        _require(pc.equal(table["stage"], stage), "Event stage does not match its dataset")
        _require(pc.greater_equal(table["revision_seq"], 0), "Negative event revision")
        _require(pc.match_substring_regex(table["raw_sha256"], r"^[0-9a-f]{64}$"), "Invalid event raw SHA-256")
        _require(_is_one_of(table["first_tradable_window"], EXEC_WINDOWS), "Unknown event execution window")
        _require(_is_one_of(table["ts_precision"], ("minute_verified", "date_only_conservative")), "Unknown event precision")
        _require(_is_one_of(table["provenance_mode"], ("live_captured", "historical_reconstruction")), "Unknown provenance mode")
        date_only = pc.equal(table["ts_precision"], "date_only_conservative")
        _require(pc.if_else(date_only, pc.greater(table["first_tradable_session"], table["ann_date"]),
                            pc.greater_equal(table["first_tradable_session"], table["ann_date"])),
                 "Event execution precedes its permitted session")
        _require(pc.or_(date_only, pc.is_valid(table["exchange_published_at"])), "Missing exchange publication clock")
        live = pc.equal(table["provenance_mode"], "live_captured")
        for name in ("provider_received_at", "first_seen_at", "admitted_at"):
            _require(pc.or_(pc.invert(live), pc.is_valid(table[name])), "Missing live event clock")
        clocks = ("exchange_published_at", "provider_received_at", "first_seen_at", "admitted_at")
        for index, earlier in enumerate(clocks):
            for later in clocks[index + 1:]:
                _require(pc.fill_null(pc.less_equal(table[earlier], table[later]), True), "Event clocks are out of order")
    elif dataset == "raw_bars_5m":
        local_dates = pa.array((instant.date() for instant in minute_clocks(table)), type=DATE)
        _require(pc.equal(local_dates, table["trade_date"]),
                 "Minute bar clock disagrees with its trading date")
        for column in OHLC:
            _require(pc.greater(table[column], 0), f"Invalid minute bar {column}")
        for column in ("vol", "amount"):
            _require(pc.greater_equal(table[column], 0), f"Negative minute bar {column}")
    elif dataset == "intraday_exec_slices":
        _require(_is_one_of(table["slice_window"], EXEC_WINDOWS), "Unknown execution slice")
        states = ("normal", "limit_up", "limit_down", "unbounded", "missing_limit", "missing_price")
        _require(_is_one_of(table["limit_check_status"], states), "Unknown execution slice limit status")
        blocked = _is_one_of(table["limit_check_status"], ("missing_price", "missing_limit"))
        _require(pc.if_else(pc.equal(table["limit_check_status"], "missing_price"),
                            pc.is_null(table["slice_price"]), pc.greater(table["slice_price"], 0)),
                 "Inconsistent execution slice price")
        for column, state in (("is_limit_up_at_slice", "limit_up"), ("is_limit_down_at_slice", "limit_down")):
            expected = pc.equal(table["limit_check_status"], state)
            _require(pc.if_else(blocked, pc.is_null(table[column]), pc.equal(table[column], expected)),
                     "Inconsistent execution slice flags")

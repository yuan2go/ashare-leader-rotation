import json
from datetime import date, datetime
from unittest.mock import MagicMock

import duckdb
import numpy as np
import pandas as pd
import pyarrow as pa
import pytest
import requests

from alpha_lake.catalog import (
    SnapshotError,
    create_snapshot_manifest,
    register_parquet_views,
    verify_snapshot_manifest,
    write_partition,
)
from alpha_lake.config import Settings, load_settings
from alpha_lake.intraday import materialize_exec_slices
from alpha_lake.pit_rules import (
    EXEC_WINDOWS,
    classify_slice_limit_state,
    compute_asof_adjusted_prices,
    map_event_tradable_clock,
)
from alpha_lake.probe import MAX_REQUESTS, RequestBudgetExceeded, TushareProbe, main
from alpha_lake.schemas import SCHEMAS, validate_table


@pytest.fixture(autouse=True)
def disable_market_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Offline tests may not make market HTTP requests")

    monkeypatch.setattr(requests.sessions.Session, "request", forbidden)


def test_asof_prices_and_returns_are_bitwise_prefix_stable():
    early = pd.DataFrame({
        "ts_code": ["000001.SZ", "600000.SH", "000001.SZ", "600000.SH"],
        "trade_date": ["2025-06-12", "2025-06-12", "2025-06-13", "2025-06-13"],
        "close": [10.0, 30.0, 11.0, 29.0],
        "open": [9.9, 31.0, 10.5, 30.0],
        "adj_factor": [1.0, 3.0, 1.0, 3.0],
    })
    future = pd.DataFrame({
        "ts_code": ["000001.SZ", "600000.SH", "000001.SZ"],
        "trade_date": ["2025-06-16", "2025-06-16", "2025-06-17"],
        "close": [5.5, 27.0, 5.65],
        "open": [5.49, 28, 5.60],
        "adj_factor": [2.0, 3.2, 2.0],
    })
    full = pd.concat([early, future], ignore_index=True)
    names = ["adj_open", "adj_close", "adj_return"]
    prefix = compute_asof_adjusted_prices(early, "2025-06-13")
    assert prefix["adj_close"].tolist() == [10.0, 11.0, 30.0, 29.0]
    raw = prefix[names].to_numpy(dtype="<f8").tobytes()
    assert compute_asof_adjusted_prices(full, "2025-06-13")[names].to_numpy(dtype="<f8").tobytes() == raw
    later = compute_asof_adjusted_prices(full, "2025-06-17")
    assert later.loc[later["ts_code"].eq("000001.SZ"), "adj_close"].tolist() == [5.0, 5.5, 5.5, 5.65]
    full.loc[full["trade_date"].gt("2025-06-13"), "adj_factor"] = [250.0, np.nan, -1.0]
    assert compute_asof_adjusted_prices(full, "2025-06-13")[names].to_numpy(dtype="<f8").tobytes() == raw


CALENDAR = ["2025-09-29", "2025-09-30", "2025-10-09", "2025-10-10", "2025-10-13", "2025-10-14"]


@pytest.mark.parametrize(("clock", "expected_day", "window"), [
    ("2025-10-09T08:30:00+08:00", "2025-10-09", "09:30"),
    ("2025-10-09T09:15:00+08:00", "2025-10-09", "09:35"),
    ("2025-10-09T10:00:00+08:00", "2025-10-09", "10:30"),
    ("2025-10-09T11:00:00+08:00", "2025-10-09", "14:30"),
    ("2025-10-09T14:14:59+08:00", "2025-10-09", "14:30"),
    ("2025-10-09T14:15:00+08:00", "2025-10-10", "09:30"),
    ("2025-10-09T18:00:00+08:00", "2025-10-10", "09:30"),
    ("2025-10-10T18:00:00+08:00", "2025-10-13", "09:30"),
    ("2025-09-30T18:00:00+08:00", "2025-10-09", "09:30"),
    ("2025-10-12T08:30:00+08:00", "2025-10-13", "09:30"),
])
def test_verified_event_clock(clock, expected_day, window):
    result = map_event_tradable_clock(ann_date=clock[:10], ts_precision="minute_verified",
                                     exchange_published_at=clock, trading_calendar=CALENDAR)
    assert (result.first_tradable_session.isoformat(), result.first_tradable_window) == (expected_day, window)


def test_date_only_has_next_session_floor_and_receipt_can_delay_the_window():
    day_only = map_event_tradable_clock(ann_date="2025-09-30", ts_precision="date_only_conservative",
                                       trading_calendar=CALENDAR)
    assert (day_only.first_tradable_session, day_only.first_tradable_window) == (date(2025, 10, 9), "09:30")
    result = map_event_tradable_clock(
        ann_date="2025-10-09", ts_precision="minute_verified", trading_calendar=CALENDAR,
        exchange_published_at="2025-10-09T00:30:00+00:00", provider_received_at="2025-10-09T09:40:00+08:00",
        first_seen_at="2025-10-09T09:50:00+08:00", admitted_at="2025-10-09T10:01:00+08:00",
        provenance_mode="live_captured",
    )
    assert (result.first_tradable_session, result.first_tradable_window) == (date(2025, 10, 9), "10:30")
    result = map_event_tradable_clock(ann_date="2025-10-09", ts_precision="minute_verified",
                                     exchange_published_at="2025-10-09T11:00:00", intraday_policy="next_session",
                                     trading_calendar=CALENDAR)
    assert (result.first_tradable_session, result.first_tradable_window) == (date(2025, 10, 10), "09:30")


def test_event_fails_closed_without_clock_or_calendar_evidence():
    with pytest.raises(ValueError, match="exchange publication"):
        map_event_tradable_clock(ann_date="2025-10-10", ts_precision="minute_verified", trading_calendar=CALENDAR)
    with pytest.raises(ValueError, match="next eligible session"):
        map_event_tradable_clock(ann_date="2025-10-14", ts_precision="date_only_conservative", trading_calendar=CALENDAR)
    with pytest.raises(ValueError, match="causal order"):
        map_event_tradable_clock(ann_date="2025-10-09", ts_precision="minute_verified", trading_calendar=CALENDAR,
                                 exchange_published_at="2025-10-09T11:00:00",
                                 provider_received_at="2025-10-09T08:00:00")


@pytest.mark.parametrize(("price", "upper", "lower", "state", "expected"), [
    (10, 11, 9, "bounded", "normal"),
    (11, 11, 9, "bounded", "limit_up"),
    (9, 11, 9, "bounded", "limit_down"),
    (10, None, None, "unbounded", "unbounded"),
    (10, None, None, "missing", "missing_limit"),
    (10, float("nan"), 9, "bounded", "missing_limit"),
    (10, None, 9, "bounded", "missing_limit"),
    (10, 11, 9, "unbounded", "missing_limit"),
])
def test_limit_states(price, upper, lower, state, expected):
    assert classify_slice_limit_state(price, upper, lower, state) == expected


def _daily(session):
    return {"ts_code": "600000.SH", "trade_date": session, "open": 10., "high": 11., "low": 9.,
            "close": 10., "pre_close": 10., "vol": 1000., "amount": 10000., "adj_factor": 1., "is_suspended": False}


def _partition(root, month):
    day = date(2025, int(month), 16)
    table = pa.Table.from_pylist([_daily(day)], schema=SCHEMAS["raw_daily_bars"])
    return write_partition(root, "raw_daily_bars", {"year": "2025", "month": month}, table)


def test_parquet_duckdb_catalog_and_tamper_detection(tmp_path):
    first = _partition(tmp_path, "06")
    _partition(tmp_path, "07")
    manifest = create_snapshot_manifest(tmp_path)
    assert manifest == verify_snapshot_manifest(tmp_path)
    assert len(manifest["snapshot_id"]) == 64
    assert [part["rows"] for part in manifest["files"]] == [1, 1]
    assert [part["first_date"] for part in manifest["files"]] == ["2025-06-16", "2025-07-16"]
    with register_parquet_views(tmp_path) as db:
        assert db.execute("SELECT count(*), typeof(min(trade_date)), typeof(min(close)), "
                          "typeof(bool_and(is_suspended)) FROM raw_daily_bars").fetchone() == (2, "DATE", "DOUBLE", "BOOLEAN")
        with pytest.raises(duckdb.Error):
            db.execute("DELETE FROM raw_daily_bars")
    with pytest.raises(FileExistsError):
        create_snapshot_manifest(tmp_path)
    tampered = bytearray(first.read_bytes())
    tampered[len(tampered) // 2] ^= 1
    first.write_bytes(tampered)
    with pytest.raises(SnapshotError, match="SHA-256"):
        verify_snapshot_manifest(tmp_path)


def test_manifest_rejects_extra_and_missing_parquet(tmp_path):
    first = _partition(tmp_path, "06")
    create_snapshot_manifest(tmp_path)
    extra = _partition(tmp_path, "07")
    with pytest.raises(SnapshotError, match="extra="):
        verify_snapshot_manifest(tmp_path)
    extra.unlink()
    first.unlink()
    with pytest.raises(SnapshotError, match="missing="):
        verify_snapshot_manifest(tmp_path)


def test_snapshot_rejects_a_duplicate_split_across_files(tmp_path):
    _partition(tmp_path, "06")
    table = pa.Table.from_pylist([_daily(date(2025, 6, 16))], schema=SCHEMAS["raw_daily_bars"])
    write_partition(tmp_path, "raw_daily_bars", {"year": "2025", "month": "06"}, table, filename="part-001.parquet")
    with pytest.raises(SnapshotError, match="Duplicate primary key across Parquet files"):
        create_snapshot_manifest(tmp_path)


def test_arrow_contract_rejects_duplicates_and_missing_bounded_limits():
    row = _daily(date(2025, 6, 16))
    with pytest.raises(ValueError, match="Duplicate primary key"):
        validate_table("raw_daily_bars", pa.Table.from_pylist([row, row], schema=SCHEMAS["raw_daily_bars"]))
    invalid = {"ts_code": "600000.SH", "trade_date": row["trade_date"], "limit_status": "bounded", "limit_source": "official"}
    with pytest.raises(ValueError, match="Invalid bounded limits"):
        validate_table("daily_stk_limit", pa.Table.from_pylist([invalid], schema=SCHEMAS["daily_stk_limit"]))


def test_slices_never_use_unfinished_bar_and_block_missing_limits():
    session = date(2025, 6, 16)
    bars = pa.Table.from_pylist([{
        "ts_code": "600000.SH", "trade_date": session, "bar_time": datetime.fromisoformat("2025-06-16T09:35:00+08:00"),
        "open": 10., "high": 11., "low": 10., "close": 11., "vol": 100., "amount": 1050.,
    }], schema=SCHEMAS["raw_bars_5m"])
    rows = materialize_exec_slices("600000.SH", session, bars, limit_status="missing").to_pylist()
    assert tuple(row["slice_window"] for row in rows) == EXEC_WINDOWS
    assert rows[0]["slice_price"] is None and rows[0]["cumulative_amount"] == 0
    assert rows[1]["slice_price"] == 11 and rows[1]["vwap"] == 10.5
    assert rows[1]["limit_check_status"] == "missing_limit" and rows[1]["is_limit_up_at_slice"] is None
    assert rows[2]["cumulative_amount"] is None
    bounded = materialize_exec_slices("600000.SH", session, bars, opening_price=10, limit_status="bounded",
                                       up_limit=11, down_limit=9).to_pylist()
    assert bounded[0]["slice_price"] == 10 and bounded[1]["is_limit_up_at_slice"] is True


def _response(session, status=200, payload=None):
    response = MagicMock(status_code=status)
    response.__enter__.return_value = response
    response.json.return_value = payload or {"code": 0, "data": {"fields": [], "items": []}}
    session.post.return_value = response
    return response


def test_probe_default_has_zero_requests_even_with_token(tmp_path, capsys):
    settings = Settings(tmp_path, "private-test-token-61")
    session = MagicMock()
    assert main([], settings=settings, session=session) == 0
    session.post.assert_not_called()
    report = (settings.reports_dir / "probe_tushare_lake.json").read_text(encoding="utf-8")
    assert json.loads(report)["market_http_requests"] == 0
    assert settings.tushare_token not in report + capsys.readouterr().out


def test_budget_breaker_counts_failed_attempts_and_redacts_http_errors(tmp_path, capsys):
    settings = Settings(tmp_path, "private-test-token-91")
    session = MagicMock()
    session.post.side_effect = requests.ConnectionError(settings.tushare_token)
    probe = TushareProbe(settings, fetch=True, session=session)
    for _ in range(MAX_REQUESTS):
        probe.call("calendar", "trade_cal", {})
    with pytest.raises(RequestBudgetExceeded) as blocked:
        probe.call("calendar", "trade_cal", {})
    assert MAX_REQUESTS == 35 and session.post.call_count == 35
    assert settings.tushare_token not in str(blocked.value) + json.dumps(probe.report())
    assert session.post.call_args.kwargs["allow_redirects"] is False
    assert not capsys.readouterr().err


def test_probe_permission_fallback_and_provider_echoes_do_not_reach_reports(tmp_path, capsys):
    settings = Settings(tmp_path, "private_test_token_echo")
    session = MagicMock()

    def respond(_url, *, json, **_kwargs):
        if json["api_name"].endswith("_vip"):
            return _response(MagicMock(), payload={"code": -1, "msg": f"权限不足 {settings.tushare_token}"})
        return _response(MagicMock(), payload={"code": 0, "msg": settings.tushare_token, "data": {
            "fields": [settings.tushare_token], "items": [[settings.tushare_token]],
        }})

    session.post.side_effect = respond
    assert main(["--fetch"], settings=settings, session=session) == 0
    report_text = (settings.reports_dir / "probe_tushare_lake.json").read_text(encoding="utf-8")
    markdown = (settings.reports_dir / "probe_tushare_lake.md").read_text(encoding="utf-8")
    report = json.loads(report_text)
    assert report["market_http_requests"] == 32 == session.post.call_count
    counts = {name: sum(row["api"] == name for row in report["requests"]) for name in ("forecast", "express", "stk_mins")}
    assert counts == {"forecast": 1, "express": 1, "stk_mins": 6}
    assert settings.tushare_token not in report_text + markdown + capsys.readouterr().out


def test_probe_missing_local_configuration_and_placeholder_make_zero_attempts(tmp_path):
    (tmp_path / ".env").write_text("TUSHARE_TOKEN=your_tushare_token\n", encoding="utf-8")
    settings = load_settings(tmp_path)
    session = MagicMock()
    assert not settings.token_configured
    assert main(["--fetch"], settings=settings, session=session) == 2
    session.post.assert_not_called()

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import requests

from alpha_lake.catalog import register_parquet_views, verify_snapshot_manifest
from alpha_lake.config import SHANGHAI, Settings
from alpha_lake.step1b import acceptance, lake_plan, main
from alpha_lake.step1b_audit import diagnostics
from alpha_lake.step1b_daily import IndexRelease, index_inventory, membership_chunks
from alpha_lake.step1b_events import event_requests
from alpha_lake.step1b_source import (
    Archive, EvidenceError, audit_chunks, calendar_chunk, chunk, compact, daily_chunk, days, fetch_chunks,
)

A, B, C = ("000001.SZ", "000002.SZ", "600000.SH")
IDX = ("000905.SH", "000852.SH")
SESSION = date(2016, 6, 16)
PREVIOUS = SESSION - timedelta(days=1)


@pytest.fixture(autouse=True)
def no_market_http(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Step 1B unit tests forbid actual market HTTP")

    monkeypatch.setattr(requests.sessions.Session, "request", blocked)


def add(archive, part, rows=(), *, more=False, denied=False):
    rows = list(rows)
    fields = part.fields.split(",")
    return archive.save(part, status="permission_denied" if denied else "ok" if rows else "empty",
                        fields=fields, items=[[row.get(name) for name in fields] for row in rows],
                        provider_has_more=more)


def calendar(archive, first, last):
    add(archive, calendar_chunk(first, last), (
        {"exchange": "SSE", "cal_date": compact(day), "is_open": int(day.weekday() < 5)}
        for day in days(first, last)
    ))


def test_default_plan_and_diagnostics_never_use_configured_gateway(tmp_path):
    settings = Settings(tmp_path, "fake-credential-mock")
    transport = MagicMock()
    assert main([], settings=settings, session=transport) == 0
    assert main(["--diagnostics"], settings=settings, session=transport) == 0
    transport.post.assert_not_called()
    plan = json.loads((settings.reports_dir / "step1b_plan.json").read_bytes())
    assert plan["fetch"]["market_http_requests"] == 0
    assert {row["api"] for row in plan["pending_requests"]} == {"trade_cal", "stock_basic", "index_weight"}
    assert plan["verified_dual_index_sessions"] == 0


def test_offline_diagnostics_preserve_live_batch_accounting(tmp_path):
    settings = Settings(tmp_path)
    settings.reports_dir.mkdir()
    previous = settings.reports_dir / "step1b_2016_limits_and_np.json"
    previous.write_text('{"fetch":{"market_http_requests":28}}\n', encoding="utf-8")
    assert main(["--diagnostics"], settings=settings) == 0
    assert json.loads(previous.read_bytes())["fetch"]["market_http_requests"] == 28
    assert (settings.reports_dir / "step1b_2016_limits_and_np_offline.json").is_file()


def test_archive_immutable_verifies_hash_and_rejects_reflected_credential(tmp_path):
    archive = Archive(tmp_path, "fake-credential-mock")
    part = chunk("daily", trade_date="20160616")
    first = {"ts_code": A, "trade_date": "20160616", "close": 10.0}
    add(archive, part, [first])
    with pytest.raises(EvidenceError, match="Conflicting source versions"):
        add(archive, part, [{**first, "close": 11.0}])
    path = tmp_path / f"{part.key}.json"
    payload = path.read_bytes()
    path.write_bytes(payload.replace(b"10.0", b"11.0"))
    with pytest.raises(EvidenceError, match="hash"):
        Archive(tmp_path).get(part)
    with pytest.raises(EvidenceError, match="reflected credential"):
        archive.save(chunk("namechange", ts_code=A), status="ok", fields=("name",),
                     items=[["fake-credential-mock"]])
    assert not (tmp_path / f"{chunk('namechange', ts_code=A).key}.json").exists()


def test_resumption_visits_new_chunk_only_and_enforces_budget(tmp_path):
    archive = Archive(tmp_path)
    settings = Settings(tmp_path, "fake-credential-mock")
    transport = MagicMock()
    reply = MagicMock(status_code=200)
    reply.__enter__.return_value = reply
    reply.json.return_value = {"code": 0, "data": {"fields": [], "items": []}}
    transport.post.return_value = reply
    first, second = daily_chunk("daily", PREVIOUS), daily_chunk("daily", SESSION)
    plan = lambda: [first, first, second]
    assert fetch_chunks(archive, plan, settings, 1, session=transport)["market_http_requests"] == 1
    assert fetch_chunks(archive, plan, settings, 1, session=transport)["market_http_requests"] == 1
    assert fetch_chunks(archive, plan, settings, 1, session=transport)["market_http_requests"] == 0
    assert transport.post.call_count == 2
    with pytest.raises(EvidenceError, match="budget"):
        fetch_chunks(archive, plan, settings, 36, session=transport)


def test_vip_denial_and_truncation_choose_distinct_children(tmp_path):
    archive = Archive(tmp_path)
    parts, _ = event_requests(archive, PREVIOUS, SESSION, {A})
    forecast = next(part for part in parts if part.api == "forecast_vip")
    express = next(part for part in parts if part.api == "express_vip")
    add(archive, forecast, denied=True)
    add(archive, express, more=True)
    parts, leaves = event_requests(archive, PREVIOUS, SESSION, {A})
    assert chunk("forecast", ts_code=A, start_date=compact(PREVIOUS), end_date=compact(SESSION)) in parts
    assert len([part for part in parts if part.api == "express_vip"]) == 3
    assert all(leaf.request not in {forecast, express} for leaf in leaves)


@pytest.fixture
def complete_window(tmp_path, monkeypatch):
    from alpha_lake import step1b_daily

    monkeypatch.setattr(step1b_daily, "INDEX_SIZE", dict.fromkeys(IDX, 2))
    settings = Settings(tmp_path)
    archive = Archive(settings.raw_root)
    calendar(archive, SESSION - timedelta(days=40), SESSION + timedelta(days=40))
    index_parts = membership_chunks(SESSION, SESSION, ())
    for index, symbols in zip(IDX, ((A, B), (B, C)), strict=True):
        current = next(part for part in index_parts if dict(part.args)["index_code"] == index
                       and dict(part.args)["start_date"] == "20160601")
        add(archive, current, [
            {"index_code": index, "trade_date": compact(PREVIOUS), "con_code": symbol, "weight": 50.0}
            for symbol in symbols
        ])
    _, evidence = index_inventory(archive, index_parts)
    releases = tuple(
        IndexRelease(row["index_code"], PREVIOUS, SESSION, SESSION,
                     datetime(2016, 6, 15, 18, tzinfo=SHANGHAI), row["snapshot_sha256"], "synthetic test release")
        for row in evidence
    )

    for status in ("L", "D", "P"):
        add(archive, chunk("stock_basic", list_status=status), [
            {"ts_code": symbol, "symbol": symbol[:6], "name": "样本", "exchange": "SSE" if symbol.endswith(".SH") else "SZSE",
             "list_status": status, "list_date": "20100101"} for symbol in (A, B, C)
        ] if status == "L" else [])
    for symbol in (A, B, C):
        add(archive, chunk("namechange", ts_code=symbol), [
            {"ts_code": symbol, "name": "*ST 样本" if symbol == B else "样本", "start_date": "20150105",
             "ann_date": "20150102", "change_reason": "历史核验"}])
    base = [{"ts_code": symbol, "trade_date": compact(SESSION)} for symbol in (A, C)]
    add(archive, daily_chunk("daily", SESSION), [{**row, "open": 10., "high": 10.5, "low": 9.5, "close": 10.,
                                               "pre_close": 10., "vol": 30., "amount": 40.} for row in base])
    add(archive, daily_chunk("adj_factor", SESSION), [{**row, "adj_factor": 2.} for row in base])
    add(archive, daily_chunk("daily_basic", SESSION), [{**row, "turnover_rate_f": 2.} for row in base])
    add(archive, daily_chunk("stk_limit", SESSION), [{**row, "up_limit": 11., "down_limit": 9.} for row in base])
    add(archive, daily_chunk("suspend_d", SESSION), [
        {"ts_code": B, "trade_date": compact(SESSION), "suspend_type": "S", "suspend_timing": None}])
    plan = lake_plan(archive, SESSION, SESSION, releases)
    for leaf in plan.event_leaves:
        rows = []
        if leaf.api == "forecast":
            rows = [{"ts_code": A, "ann_date": compact(PREVIOUS), "first_ann_date": "20160501",
                     "end_date": "20160630", "type": "预增", "net_profit_min": 12.5}]
        elif leaf.api == "disclosure_date" and leaf.start == PREVIOUS and leaf.disclosure_filter == "actual_date":
            rows = [{"ts_code": C, "ann_date": "20160201", "end_date": "20160331",
                     "pre_date": "20160203", "actual_date": compact(PREVIOUS)}]
        add(archive, leaf.request, rows)
    return archive, settings, releases


def test_monthly_snapshot_joins_membership_uses_next_session_and_preserves_raw_units(complete_window):
    archive, settings, releases = complete_window
    plan = lake_plan(archive, SESSION, SESSION, releases)
    result = acceptance(archive, plan, settings, SESSION, SESSION, releases)
    assert result["status"] == "accepted", result
    path = settings.root / result["snapshot"]
    assert verify_snapshot_manifest(path)["snapshot_id"] == result["snapshot_id"]
    with register_parquet_views(path) as db:
        assert db.execute("select vol, amount, adj_factor from raw_daily_bars where ts_code = ?", [A]).fetchone() == (3000., 40000., 2.)
        assert db.execute("select is_suspended, close from raw_daily_bars where ts_code = ?", [B]).fetchone() == (True, None)
        assert db.execute("select limit_status from daily_stk_limit where ts_code = ?", [B]).fetchone() == ("missing",)
        assert db.execute("select is_st from pit_st_status where ts_code = ?", [B]).fetchone() == (True,)
        assert db.execute("select ann_date, first_tradable_session, net_profit_min from events_forecast").fetchone() == (PREVIOUS, SESSION, 125000.)
        assert db.execute("select ann_date, first_tradable_session from events_disclosure").fetchone() == (PREVIOUS, SESSION)
    assert acceptance(archive, plan, settings, SESSION, SESSION, releases)["snapshot_id"] == result["snapshot_id"]


def test_future_constituent_evidence_cannot_be_used(complete_window):
    from dataclasses import replace

    archive, settings, releases = complete_window
    revised = (replace(releases[0], published_at=datetime(2016, 6, 16, 9, 15, tzinfo=SHANGHAI)), releases[1])
    plan = lake_plan(archive, SESSION, SESSION, revised)
    result = acceptance(archive, plan, settings, SESSION, SESSION, revised)
    assert result["status"] == "blocked"
    assert result["snapshot"] is None
    assert result["membership_gaps"][0]["reason"] == "missing_pit_release"


def test_active_stock_with_missing_board_blocks_snapshot(complete_window):
    archive, settings, releases = complete_window
    part = daily_chunk("stk_limit", SESSION)
    (archive.directory / f"{part.key}.json").unlink()
    archive = Archive(archive.directory)
    add(archive, part, [{"ts_code": C, "trade_date": compact(SESSION), "up_limit": 11.0, "down_limit": 9.0}])
    plan = lake_plan(archive, SESSION, SESSION, releases)
    result = acceptance(archive, plan, settings, SESSION, SESSION, releases)
    assert result["status"] == "blocked"
    assert result["snapshot"] is None
    assert result["blocking_issues"]["missing_board_for_active_member"] == 1
    assert daily_chunk("stk_limit", SESSION, A) in plan.chunks


def test_conflicting_same_day_versions_are_quarantined(complete_window):
    archive, settings, releases = complete_window
    first = lake_plan(archive, SESSION, SESSION, releases)
    part = next(leaf.request for leaf in first.event_leaves if leaf.api == "forecast")
    (archive.directory / f"{part.key}.json").unlink()
    archive = Archive(archive.directory)
    original = {"ts_code": A, "ann_date": compact(PREVIOUS), "end_date": "20160630", "net_profit_min": 12.5}
    add(archive, part, [original, {**original, "net_profit_min": 25.0}])
    plan = lake_plan(archive, SESSION, SESSION, releases)
    result = acceptance(archive, plan, settings, SESSION, SESSION, releases)
    assert result["status"] == "blocked"
    assert result["row_counts"]["events_forecast"] == 0
    assert result["blocking_issues"]["conflicting_same_day_event_versions"] == 1


def test_pre_opening_bse_label_is_not_a_complete_index_snapshot(tmp_path, monkeypatch):
    from alpha_lake import step1b_daily

    monkeypatch.setattr(step1b_daily, "INDEX_SIZE", dict.fromkeys(IDX, 1))
    archive = Archive(tmp_path)
    part = chunk("index_weight", index_code=IDX[0], start_date="20160601", end_date="20160630")
    add(archive, part, [{"index_code": IDX[0], "trade_date": "20160615", "con_code": "920001.BJ", "weight": 100}])
    accepted, candidates = index_inventory(archive, [part])
    assert not accepted
    assert candidates[0]["pre_opening_bse_labels"] == 1


def test_diagnostics_compare_security_keys_and_rc_does_not_become_pit(tmp_path):
    archive = Archive(tmp_path)
    calendar(archive, date(2016, 1, 1), date(2016, 12, 31))
    parts, sessions = audit_chunks(archive)
    session = sessions[0]
    add(archive, daily_chunk("daily", session), [
        {"ts_code": code, "trade_date": compact(session)} for code in (A, B, "920001.BJ")
    ])
    add(archive, daily_chunk("stk_limit", session), [
        {"ts_code": code, "trade_date": compact(session), "up_limit": 11, "down_limit": 9} for code in (A, C)])
    add(archive, parts[-1], [
        {"ts_code": C, "report_date": "20160615", "create_time": "2020-01-01T21:15:00", "np": 12.0, "eps": 1.0},
        {"ts_code": C, "report_date": "20160615", "create_time": "2016-06-15T16:00:00", "np": "bad"},
    ])
    report = diagnostics(archive)
    assert report["planned_requests"] == 28 and report["selected_sessions"] == 13
    assert report["compared_sessions"] == 1 and report["stock_limit_coverage"][0]["daily_board_coverage"] == 1 / 3
    assert report["coverage_by_vendor_venue"]["BJ"] == {"daily_codes": 1, "with_boards": 0, "without_boards": 1}
    assert not report["full_year_coverage_verified"]
    assert report["report_rc"]["finite_np_rows"] == 1
    assert report["report_rc"]["provider_update_buckets"] == {"later_than_next_calendar_day": 1, "same_day": 1}
    assert report["report_rc"]["pit_admitted_rows"] == 0

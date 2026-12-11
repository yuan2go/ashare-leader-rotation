from dataclasses import replace
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import requests

from alpha_lake.catalog import register_parquet_views, verify_snapshot_manifest
from alpha_lake.config import SHANGHAI, Settings
from alpha_lake.schemas import MONTHLY_PROXY, validate_table
from alpha_lake.step1b import _publish_lake, acceptance, lake_plan, main
from alpha_lake.step1b_audit import diagnostics
from alpha_lake.step1b_daily import (
    IndexRelease, _deduplicate_codes, earlier_cached_membership, index_inventory, membership_by_session, membership_chunks,
)
from alpha_lake.step1b_events import _normalize_values, event_requests
from alpha_lake.step1b_source import (
    LEGACY_EXPRESS_FIELDS, Archive, EvidenceError, audit_chunks, calendar_chunk, chunk, compact, daily_chunk, days,
    digest, fetch_chunks, paged_chunks,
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


def test_lagged_membership_uses_only_a_verified_previous_month_end():
    from alpha_lake.schemas import SCHEMAS
    import pyarrow as pa

    dec = date(2015, 12, 31)
    jan_last = date(2016, 1, 29)
    jan_open, feb_open = date(2016, 1, 4), date(2016, 2, 1)
    calendar_days = (dec, jan_open, jan_last, feb_open)
    code = "001914.SZ"
    inventory = {(index, day): ("a" * 64, {symbol: 100.0})
                 for index in IDX for day, symbol in ((dec, code), (jan_open, B), (jan_last, C))}
    selected, gaps = membership_by_session((jan_open, jan_last, feb_open), (), inventory,
                                           tier=MONTHLY_PROXY, calendar=calendar_days)
    assert not gaps
    for day, expected_date, expected_code in ((jan_open, dec, "000043.SZ"), (jan_last, dec, "000043.SZ"),
                                                (feb_open, jan_last, C)):
        release, weights = selected[day][IDX[0]]
        assert (release.snapshot_date, release.published_at, weights) == (expected_date, None, {expected_code: 100.0})
    row = {"index_code": IDX[0], "trade_date": jan_open, "con_code": A, "weight": 100.0,
           "source_snapshot_date": dec, "source_asof": None, "snapshot_sha256": "a" * 64,
           "membership_tier": MONTHLY_PROXY, "provenance_mode": "historical_reconstruction"}
    schema = SCHEMAS["pit_index_members"]
    validate_table("pit_index_members", pa.Table.from_pylist([row], schema=schema))
    with pytest.raises(ValueError, match="required lag"):
        validate_table("pit_index_members", pa.Table.from_pylist([{**row, "source_snapshot_date": jan_last}], schema=schema))
    selected, gaps = membership_by_session((jan_open,), (), {(IDX[0], jan_last): inventory[IDX[0], jan_last]},
                                           tier=MONTHLY_PROXY, calendar=calendar_days)
    assert not selected and len(gaps) == 2


def test_code_change_only_deduplicates_equal_raw_bars_with_provenance():
    old, new = "000043.SZ", "001914.SZ"
    quote = dict.fromkeys(("open", "high", "low", "close", "pre_close", "vol", "amount"), 12.0)
    records = {"daily": {old: {**quote, "ts_code": old}, new: {**quote, "ts_code": new}},
               "stk_limit": {old: {"up_limit": 13.20}}, "adj_factor": {new: {"adj_factor": 2.1}}}
    audit = _deduplicate_codes(SESSION, records)
    assert set(records["daily"]) == {old}
    assert records["adj_factor"][old] == {"ts_code": old, "adj_factor": 2.1}
    assert audit[0]["kept"] == old and audit[0]["excluded"] == new and len(audit[0]["daily_row_sha256"]) == 64
    with pytest.raises(EvidenceError, match="Inconsistent daily prices"):
        _deduplicate_codes(SESSION, {"daily": {old: quote, new: {**quote, "vol": 1.0}}})


def test_verified_code_change_relabels_only_valid_boards_with_equal_traded_bars():
    old, new = "000022.SZ", "001872.SZ"
    day = date(2018, 12, 19)
    quote = dict.fromkeys(("open", "high", "low", "close", "pre_close", "vol", "amount"), 12.0)
    limits = {"ts_code": new, "up_limit": 13.2, "down_limit": 10.8}
    for volume, alias_bounds in ((12.0, limits), (12.0, {**limits, "down_limit": None}), (0.0, limits)):
        traded = {**quote, "vol": volume}
        records = {"daily": {old: {**traded, "ts_code": old}, new: {**traded, "ts_code": new}},
                   "stk_limit": {new: alias_bounds}}
        audit, = _deduplicate_codes(day, records)
        if volume > 0 and alias_bounds == limits:
            assert records["stk_limit"] == {old: {**limits, "ts_code": old}}
            assert audit["relabelled_stk_limit_sha256"] == digest(limits)
        else:
            assert not records["stk_limit"] and "relabelled_stk_limit_sha256" not in audit
    known = {**limits, "ts_code": old}
    records = {"daily": {old: quote, new: quote},
               "stk_limit": {old: known, new: {**limits, "up_limit": 13.3}}}
    audit, = _deduplicate_codes(day, records)
    assert records["stk_limit"] == {old: known} and "relabelled_stk_limit_sha256" not in audit


@pytest.mark.parametrize("board_evidence", ["bounded", "missing", "verified_unbounded", "verified_unbounded_block_open", "changed_row"])
def test_lagged_monthly_delisting_and_forward_transition_preserve_membership(tmp_path, monkeypatch, board_evidence):
    from alpha_lake import step1b_daily

    monkeypatch.setattr(step1b_daily, "INDEX_SIZE", dict.fromkeys(IDX, 2))
    settings = Settings(tmp_path)
    archive = Archive(settings.raw_root)
    first, delisted, effective = (date(2018, 12, day) for day in (24, 25, 26))
    anchor = date(2018, 11, 30)
    calendar_days = tuple(day for day in days(date(2018, 5, 1), date(2019, 1, 3)) if day.weekday() < 5)
    old, new = "000022.SZ", "001872.SZ"
    for index, codes in zip(IDX, ((A, old), (B, new)), strict=True):
        part = chunk("index_weight", index_code=index, start_date="20181101", end_date="20181130")
        add(archive, part, [{"index_code": index, "trade_date": compact(anchor), "con_code": code, "weight": 50}
                            for code in codes])
    instruments = [{"ts_code": code, "symbol": code[:6], "name": "样本", "exchange": "SZSE",
                    "list_status": "D" if end else "L", "list_date": "20000101", "delist_date": end}
                   for code, end in ((A, compact(delisted)), (B, None), (old, compact(effective)), (new, None))]
    for status in ("L", "D", "P"):
        add(archive, chunk("stock_basic", list_status=status), [row for row in instruments if row["list_status"] == status])
    verified = None
    for day, symbols in ((anchor, (A, B, old)), (first, (A, B, old)), (delisted, (B, old)), (effective, (B, new))):
        rows = [{"ts_code": code, "trade_date": compact(day)} for code in symbols]
        daily = [{**r, "open": 10, "high": 11, "low": 9, "close": 10,
                  "pre_close": 10, "vol": 30, "amount": 40} for r in rows]
        add(archive, daily_chunk("daily", day), daily)
        add(archive, daily_chunk("daily_basic", day), [{**r, "total_mv": 20} for r in rows])
        if day == anchor:
            continue
        add(archive, daily_chunk("adj_factor", day), [{**r, "adj_factor": 1} for r in rows])
        add(archive, daily_chunk("suspend_d", day))
        add(archive, daily_chunk("stock_st", day), [{"ts_code": C, "trade_date": compact(day)}])
        bounds = [{**r, "up_limit": 11, "down_limit": 9} for r in rows
                  if not (board_evidence == "missing" and day == effective and r["ts_code"] == B)]
        add(archive, daily_chunk("stk_limit", day), bounds)
        if day == effective and board_evidence in (
                "verified_unbounded", "verified_unbounded_block_open", "changed_row"):
            daily_row = next(row for row in daily if row["ts_code"] == B)
            limit_row = next(row for row in bounds if row["ts_code"] == B)
            verified = {"ts_code": B, "trade_date": day.isoformat(), "daily_sha256": digest(daily_row),
                        "limit_sha256": "0" * 64 if board_evidence == "changed_row" else digest(limit_row),
                        "suspended_at_open": board_evidence == "verified_unbounded"}
            if board_evidence == "verified_unbounded_block_open":
                verified["block_opening"] = True
            monkeypatch.setitem(step1b_daily.UNBOUNDED_SESSIONS, (day, B), verified)
    plan = lake_plan(archive, first, effective, (), MONTHLY_PROXY, calendar_override=calendar_days,
                     shared_names=[], periods=())
    assert all(daily_chunk(api, day, A) not in plan.chunks for day in (delisted, effective)
               for api in ("daily", "adj_factor", "daily_basic", "stk_limit", "suspend_d"))
    if board_evidence == "changed_row":
        with pytest.raises(EvidenceError, match="Raw rows differ from the verified unbounded session"):
            acceptance(archive, plan, settings, first, effective, ())
        return
    result = acceptance(archive, plan, settings, first, effective, ())
    assert result["mid_month_delisted_exclusions"] == [
        {"index_code": IDX[0], "ts_code": A, "delist_date": delisted.isoformat(),
         "first_excluded_session": delisted.isoformat(), "excluded_sessions": 2}
    ]
    assert all(r["active_member_count"] + r["delisted_excluded_count"] == r["source_snapshot_member_count"] == 2
               for r in result["membership_conservation"])
    assert {(r["index_code"], r["old_code"], r["new_code"], r["first_switched_session"], r["switched_sessions"])
            for r in result["mid_month_code_transitions"]} == {(index, old, new, effective.isoformat(), 1) for index in IDX}
    assert {r["index_code"]: r["source_snapshot_code"] for r in result["mid_month_code_transitions"]} == {
        IDX[0]: old, IDX[1]: new,
    }
    if board_evidence == "missing":
        assert result["status"] == "blocked" and result["snapshot"] is None
        assert result["blocking_issues"] == {"missing_board_for_active_member": 1}
        return
    assert result["status"] == "accepted", result["blocking_issues"]
    with register_parquet_views(settings.root / result["snapshot"]) as db:
        rows = db.sql("SELECT trade_date, index_code, con_code FROM pit_index_members").fetchall()
        assert len(rows) == len(set(rows)) == 10
        assert (first, IDX[0], A) in rows and all(code != A or day < delisted for day, _, code in rows)
        for index in IDX:
            assert (delisted, index, old) in rows and (effective, index, new) in rows
        if verified is not None:
            assert result["sh_sz_board_match_rate"] == 1
            assert result["market_coverage"]["sh_sz_verified_unbounded_rows"] == 1
            assert result["session_issues"][-1]["verified_unbounded_sessions"] == [verified]
            assert db.execute("""
                SELECT limit_status, up_limit, down_limit, is_suspended, is_suspended_at_open
                FROM daily_stk_limit JOIN raw_daily_bars USING (trade_date, ts_code)
                JOIN pit_st_status USING (trade_date, ts_code)
                WHERE trade_date = ? AND ts_code = ?
            """, (effective, B)).fetchone() == ("unbounded", None, None, False, True)
    duplicated_source = {(index, anchor): ("a" * 64, {old: 50, new: 50}) for index in IDX}
    selected, gaps = membership_by_session((effective,), (), duplicated_source, tier=MONTHLY_PROXY, calendar=calendar_days)
    assert not selected and {g["reason"] for g in gaps} == {"duplicate_security_in_snapshot"}


def test_rule_universe_uses_previous_close_cap_and_known_eligibility(tmp_path):
    session, anchor = date(2016, 1, 4), date(2015, 12, 31)
    codes = [f"{600000 + n}.SH" for n in range(306)]
    output = {
        "trading_sessions": [{"trade_date": day, "in_snapshot_window": day == session}
                             for day in days(date(2015, 3, 1), session) if day.weekday() < 5],
        "instruments_all": [
            {"ts_code": code, "symbol": code[:6], "name": "Sample", "exchange": "SSE", "list_status": "L",
             "list_date": anchor if i == 303 else date(2000, 1, 1), "delist_date": session if i == 305 else None}
            for i, code in enumerate(codes)
        ],
        "daily_basic": [
            {"ts_code": code, "trade_date": day, "total_mv": (500 - i if day == anchor else 500 + i)}
            for day in (anchor, session) for i, code in enumerate(codes)
        ],
        "pit_st_status": [
            {"ts_code": code, "trade_date": session, "is_st": i == 301, "status_source": "stock_st",
             "is_suspended_at_open": i == 302}
            for i, code in enumerate(codes) if i != 304
        ],
    }
    path, _ = _publish_lake(Settings(tmp_path), session, session, output, ())
    with register_parquet_views(tmp_path / path) as db:
        assert db.execute("SELECT trade_date, ts_code, market_cap_date, market_cap_rank "
                          "FROM v_rule_mid_small_universe").fetchall() == [(session, codes[300], anchor, 301)]


def test_archived_older_month_is_available_when_immediate_snapshot_is_incomplete(tmp_path, monkeypatch):
    from alpha_lake import step1b_daily

    archive = Archive(tmp_path)
    monkeypatch.setattr(step1b_daily, "INDEX_SIZE", dict.fromkeys(IDX, 1))
    november = date(2015, 11, 30)
    december = date(2015, 12, 31)
    sessions = (date(2015, 11, 2), november, date(2015, 12, 1), december, date(2016, 1, 4))
    for index in IDX:
        add(archive, chunk("index_weight", index_code=index, start_date="20151101", end_date="20151130"),
            [{"index_code": index, "trade_date": "20151130", "con_code": A, "weight": 100.0}])
    requests, found, _, observed = earlier_cached_membership(archive, december, {}, sessions)
    assert not requests and set(found) == {(index, november) for index in IDX}
    selected, gaps = membership_by_session((sessions[-1],), (), found, tier=MONTHLY_PROXY, calendar=observed)
    assert not gaps and all(release.snapshot_date == november for release, _ in selected[sessions[-1]].values())


def test_express_date_chunks_replace_misfiltered_ranges_and_disclosure_uses_last_revision(tmp_path):
    archive = Archive(tmp_path)
    parts, _ = event_requests(archive, PREVIOUS, SESSION, {A})
    broad = next(part for part in parts if part.api == "express_vip")
    add(archive, broad, [{"ts_code": A, "ann_date": "20160731", "end_date": "20160331"}])
    _, leaves = event_requests(archive, PREVIOUS, SESSION, {A})
    assert {leaf.request for leaf in leaves if leaf.api == "express"} == {
        chunk("express_vip", ann_date=compact(PREVIOUS)), chunk("express_vip", ann_date=compact(SESSION)),
    }
    fields = _normalize_values("disclosure_date", {"modify_date": "20160623,20160620,20160715"})
    assert fields["disclosure_revision_date"] == date(2016, 7, 15)


def test_express_keeps_legacy_archive_keys_and_paged_request_fields(tmp_path):
    archive = Archive(tmp_path)
    root = chunk("express_vip", period="20151231")
    old_root = replace(root, fields_override=LEGACY_EXPRESS_FIELDS)
    legacy = add(archive, old_root, [
        {"ts_code": A, "end_date": "20151231", "ann_date": "20160615"},
    ], more=True)
    assert root.key != old_root.key
    assert archive.get(root) == legacy
    parts, replies = paged_chunks(archive, root)
    modern_root, = parts
    assert replies is None and modern_root.key == root.key and archive.get(modern_root) is None
    assert {"n_income", "yoy_net_profit", "yoy_dedu_np"} <= set(modern_root.fields.split(","))
    old_page = replace(chunk("express_vip", period="20151231", limit="1", offset="1"),
                       fields_override=LEGACY_EXPRESS_FIELDS)
    add(archive, old_page, [{"ts_code": B, "end_date": "20151231", "ann_date": "20160615"}])
    parts, replies = paged_chunks(archive, root)
    assert parts[-1] == old_page and len(replies) == 2

    modern = add(archive, root, [
        {"ts_code": A, "end_date": "20151231", "ann_date": "20160615",
         "yoy_net_profit": 1_000_000.0, "yoy_dedu_np": 30.0},
    ], more=True)
    assert archive.get(root) == modern and archive.get(old_root) == legacy
    assert next(iter(modern.rows(allow_truncated=True)))["yoy_dedu_np"] == 30.0
    parts, replies = paged_chunks(archive, root)
    assert replies is None and parts[-1].fields == root.fields and parts[-1].key != old_page.key

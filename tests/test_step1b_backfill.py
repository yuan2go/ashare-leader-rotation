"""Offline coverage for quarterly requests, replay and the backfill coordinator."""

from dataclasses import replace
from datetime import date
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import requests

from alpha_lake import step1b_backfill, step1b_source
from alpha_lake.catalog import combine_snapshots, register_parquet_views, verify_snapshot_manifest
from alpha_lake.config import Settings
from alpha_lake.schemas import INDEX_CODES, MONTHLY_PROXY
from alpha_lake.step1b import LakePlan, _publish_lake, acceptance, lake_plan
from alpha_lake.step1b_backfill import PAUSED, run
from alpha_lake.step1b_daily import (
    CODE_CHANGES, LaggedMembership, _canonicalize_suspension_codes, _market_symbols, _registration_ipo_sessions,
    build_daily_rows, code_change_candidates, suspension_conflict,
)
from alpha_lake.step1b_events import _normalize_values, build_event_rows, quarterly_requests
from alpha_lake.step1b_source import (
    LEGACY_EXPRESS_FIELDS, Archive, EvidenceError, Receipt, chunk, compact, daily_chunk, days, digest,
)

A, B, C = "000001.SZ", "000002.SZ", "000003.SZ"
JAN = date(2016, 1, 4)
FEB = date(2016, 2, 1)
PRIOR = date(2015, 12, 31)
PERIOD = date(2016, 3, 31)
CALENDAR = (PRIOR, JAN, date(2016, 1, 5), date(2016, 1, 29), FEB, date(2016, 2, 2))


@pytest.fixture(autouse=True)
def forbid_market_http(monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("Backfill unit tests forbid market HTTP")

    monkeypatch.setattr(requests.sessions.Session, "request", fail)


def save(archive, part, rows=(), *, more=False):
    fields = part.fields.split(",")
    return archive.save(part, status="ok" if rows else "empty", fields=fields,
                        items=[[row.get(key) for key in fields] for row in rows], provider_has_more=more)


def membership(day, *codes):
    return {day: {"000905.SH": (None, dict.fromkeys(codes, 1.0))}}


def test_quarter_pages_are_cached_once_and_sliced_by_admission_day(tmp_path, monkeypatch):
    monkeypatch.setitem(step1b_source.CAPS, "forecast_vip", 2)
    archive = Archive(tmp_path)
    roots, _ = quarterly_requests(archive, (PERIOD,))
    assert {(item.api, tuple(dict(item.args))) for item in roots} == {
        ("forecast_vip", ("period",)), ("express_vip", ("period",)), ("disclosure_date", ("end_date",)),
    }
    express = next(item for item in roots if item.api == "express_vip")
    assert {"n_income", "yoy_net_profit", "yoy_dedu_np"} <= set(express.request["fields"].split(","))
    forecast = roots[0]
    rows = [
        {"ts_code": A, "ann_date": "20160101", "end_date": "20160331"},
        {"ts_code": B, "ann_date": "20160129", "end_date": "20160331"},
    ]
    save(archive, forecast, rows)
    for part in roots[1:]:
        save(archive, part)
    calls, leaves = quarterly_requests(archive, (PERIOD,))
    page = chunk("forecast_vip", period="20160331", limit="2", offset="2")
    assert page in calls and not any(leaf.verified_page for leaf in leaves if leaf.api == "forecast")
    save(archive, page, [{"ts_code": C, "ann_date": "20160129", "end_date": "20160331"}])
    calls, leaves = quarterly_requests(archive, (PERIOD,))
    assert all(archive.get(part) for part in calls)
    portions = []
    for day in (JAN, FEB):
        outputs, issues, _ = build_event_rows(archive, leaves, membership(day, A, B, C), CALENDAR)
        assert not issues
        portions.append([(row["ts_code"], row["first_tradable_session"], row["first_tradable_window"])
                         for row in outputs["events_forecast"]])
    assert portions == [[(A, JAN, "09:30")], [(B, FEB, "09:30"), (C, FEB, "09:30")]]


def test_repeated_vendor_page_fails_without_further_requests(tmp_path, monkeypatch):
    monkeypatch.setitem(step1b_source.CAPS, "forecast_vip", 1)
    archive = Archive(tmp_path)
    first = chunk("forecast_vip", period="20160331")
    page = chunk("forecast_vip", period="20160331", limit="1", offset="1")
    row = {"ts_code": A, "ann_date": "20160101", "end_date": "20160331"}
    save(archive, first, [row])
    save(archive, page, [row])
    with pytest.raises(EvidenceError, match="overlapping rows"):
        quarterly_requests(archive, (PERIOD,))


def test_actual_disclosure_survives_later_schedule_revision(tmp_path):
    archive = Archive(tmp_path)
    roots, _ = quarterly_requests(archive, (PRIOR,))
    save(archive, roots[0])
    save(archive, roots[1])
    raw = {"ts_code": A, "ann_date": "20160120", "end_date": "20151231",
           "pre_date": "20160617", "actual_date": "20160101", "modify_date": "20160617,,20160802"}
    save(archive, roots[2], [
        raw, {**raw, "pre_date": "20160901"}, {**raw, "ts_code": B, "actual_date": None},
        {**raw, "ts_code": "A22045.BJ"},
    ])
    _, leaves = quarterly_requests(archive, (PRIOR,))
    result, issues, excluded = build_event_rows(archive, leaves, membership(JAN, A, B), CALENDAR)
    assert not issues and excluded["schedule_only"] == 1 and excluded["duplicate_disclosure_schedule_variants"] == 1
    assert excluded["outside_sh_sz_event_venue"] == 1
    row, = result["events_disclosure"]
    assert row["ann_date"] == row["actual_disclosure_date"] == date(2016, 1, 1)
    assert (row["first_tradable_session"], row["first_tradable_window"]) == (JAN, "09:30")
    assert row["scheduled_disclosure_date"] is None and row["disclosure_revision_date"] is None
    assert row["raw_sha256"] in {digest(receipt_row) for receipt_row in archive.get(roots[2]).rows()}
    assert _normalize_values("disclosure_date", {"modify_date": " , , "})["disclosure_revision_date"] is None
    with pytest.raises(EvidenceError, match="malformed vendor date"):
        _normalize_values("disclosure_date", {"modify_date": "20160217,unknown,20160802"})


def _response(status=200):
    reply = MagicMock(status_code=status)
    reply.__enter__.return_value = reply
    reply.json.return_value = {"code": 0, "data": {"fields": [], "items": []}}
    return reply


def _runner(tmp_path, monkeypatch, count):
    settings = Settings(tmp_path, "offline-fixture-token")
    planned = [chunk("namechange", ts_code=f"{i:06d}.SZ") for i in range(count)]
    monkeypatch.setattr(step1b_backfill, "_shared", lambda *args: (planned, []))
    transport = MagicMock()
    transport.post.return_value = _response()

    def invoke(maximum, *, resume=False):
        return run(settings, date(2016, 1, 1), date(2016, 1, 31), date(2017, 1, 1), "v1",
                   maximum, 0, fetch=True, resume=resume, session=transport)

    return invoke, transport


def test_resume_spans_probe_batches_without_replaying_receipts(tmp_path, monkeypatch):
    invoke, transport = _runner(tmp_path, monkeypatch, 40)
    code, first = invoke(36)
    assert code == PAUSED and first["stop_reason"] == "budget_exhausted"
    assert first["last_batch_sizes"] == [35, 1]
    code, resumed = invoke(2, resume=True)
    assert code == PAUSED and resumed["total_market_http_attempts"] == 38
    assert resumed["last_run_market_http_requests"] == 2
    queries = [str(call.kwargs["json"]["params"]) for call in transport.post.call_args_list]
    assert len(queries) == len(set(queries)) == 38
    checkpoint, = (tmp_path / "data" / "raw" / "step1b" / "backfill_state").glob("*.json")
    assert json.loads(checkpoint.read_bytes())["total_market_http_attempts"] == 38


def test_through_month_never_plans_december(tmp_path, monkeypatch):
    args = []

    def fake_run(settings, first, end, as_of, *rest, **options):
        args.append((first, end, as_of, options))
        return PAUSED, {}

    monkeypatch.setattr(step1b_backfill, "run", fake_run)
    status = step1b_backfill.main(["--start-year", "2026", "--end-year", "2026", "--through-month", "2026-11",
                                  "--as-of", "2026-12-11", "--continue-on-month-block"], settings=Settings(tmp_path))
    assert status == PAUSED
    first, end, as_of, options = args.pop()
    assert (first, end) == (date(2026, 1, 1), date(2026, 11, 30))
    assert options["continue_on_month_block"]
    windows = step1b_backfill._completed_windows(first, end, as_of)
    assert len(windows) == 11 and windows[-1][0] == date(2026, 11, 1)
    assert len(step1b_backfill._completed_windows(date(2019, 1, 1), end, as_of)) == 95
    assert step1b_backfill._completed_windows(first, date(2026, 12, 31), as_of) == windows


def test_missing_constituents_still_collect_all_market_sessions(tmp_path):
    archive = Archive(tmp_path)
    plan = lake_plan(archive, JAN, date(2016, 1, 29), (), MONTHLY_PROXY,
                     calendar_override=CALENDAR, shared_names=[], periods=())
    assert plan.membership_gaps and not plan.membership
    assert all(daily_chunk(api, day) in plan.chunks
               for day in CALENDAR[1:4] for api in (*step1b_source.DAILY_APIS, "stock_st"))


def test_month_block_mode_does_not_swallow_failed_collection(tmp_path, monkeypatch):
    settings = Settings(tmp_path)
    monkeypatch.setattr(step1b_backfill, "_shared", lambda *args: ([], []))
    monkeypatch.setattr(step1b_backfill, "_calendar", lambda *args: CALENDAR)
    monkeypatch.setattr(step1b_backfill, "quarterly_requests",
                        lambda *args: ([], [SimpleNamespace(verified_page=True)]))
    monkeypatch.setattr(step1b_backfill, "listing_chunks", lambda *args: ([], []))

    def failed_plan(archive, first, *args, **kwargs):
        assert first.month == 1
        raise EvidenceError("Raw archive hash or request identity mismatch")

    monkeypatch.setattr(step1b_backfill, "lake_plan", failed_plan)
    code, state = run(settings, date(2016, 1, 1), date(2016, 2, 29), date(2017, 1, 1), "v1", 10, 0,
                      fetch=False, resume=False, continue_on_month_block=True)
    assert code == 2 and state["stop_reason"] == "evidence_or_io_error"
    assert not state["blocked_months"] and not (settings.reports_dir / "backfill_blocked_months.json").exists()


def test_failed_duckdb_check_leaves_no_published_snapshot(tmp_path):
    settings = Settings(tmp_path)

    def reject(candidate):
        assert verify_snapshot_manifest(candidate)["snapshot_id"]
        raise EvidenceError("Admission counts differ")

    with pytest.raises(EvidenceError, match="Admission counts differ"):
        _publish_lake(settings, JAN, JAN, {
            "trading_sessions": [{"trade_date": JAN, "in_snapshot_window": True}],
        }, (), verify_candidate=reject)
    assert not list((settings.lake_root / "step1b").iterdir())


@pytest.mark.parametrize("raised", [True, False])
def test_month_block_continues_and_resume_retries_only_the_block(tmp_path, monkeypatch, capsys, raised):
    settings = Settings(tmp_path)
    calls = []
    failing = {1}
    monkeypatch.setattr(step1b_backfill, "_shared", lambda *args: ([], []))
    monkeypatch.setattr(step1b_backfill, "_calendar", lambda *args: CALENDAR)
    monkeypatch.setattr(step1b_backfill, "quarterly_requests",
                        lambda *args: ([], [SimpleNamespace(verified_page=True)]))
    monkeypatch.setattr(step1b_backfill, "listing_chunks", lambda *args: ([], []))

    def plan(archive, first, *args, **kwargs):
        return SimpleNamespace(chunks=[])

    def accept(archive, plan, settings, first, last, releases):
        calls.append(first.month)
        if first.month in failing:
            if raised:
                raise EvidenceError("A monthly receipt failed verification")
            return {"status": "blocked", "blocking_issues": {"missing_board_for_active_member": 1}}
        root, snapshot_id = _publish_lake(settings, first, last, {
            "trading_sessions": [{"trade_date": first, "in_snapshot_window": True}],
        }, ())
        return {"status": "accepted", "first": first.isoformat(), "last": last.isoformat(),
                "snapshot": root, "snapshot_id": snapshot_id, "verified_dual_index_sessions": 1, "blocking_issues": {}}

    monkeypatch.setattr(step1b_backfill, "lake_plan", plan)
    monkeypatch.setattr(step1b_backfill, "acceptance", accept)
    params = (settings, date(2016, 1, 1), date(2016, 2, 29), date(2017, 1, 1), "v1", 1000, 0)
    code, state = run(*params, fetch=False, resume=False, continue_on_month_block=True)
    block_path = settings.reports_dir / "backfill_blocked_months.json"
    assert code == 2 and calls == [1, 2]
    assert state["stop_reason"] == "unresolved_months" and list(state["months"]) == ["2016-02"]
    assert "Step 1B unresolved months: 2016-01" in capsys.readouterr().out
    entry = json.loads(block_path.read_bytes())["months"]["2016-01"]
    if raised:
        assert entry["evidence_error"] == "A monthly receipt failed verification"
    else:
        assert entry["blocking_issues"] == {"missing_board_for_active_member": 1}
    assert "catalog" not in state
    calls.clear()
    failing.clear()
    code, state = run(*params, fetch=False, resume=True, continue_on_month_block=True)
    assert code == 0 and calls == [1] and state["last_run_market_http_requests"] == 0
    assert sorted(state["months"]) == ["2016-01", "2016-02"]
    assert json.loads(block_path.read_bytes()) == {"months": {}}
    assert step1b_backfill.main(["--combine-months", "2016-01", "2016-02"], settings=settings) == 0
    combined, = [p for p in (settings.lake_root / "step1b_catalogs").iterdir()
                 if p.name != Path(state["catalog"]["snapshot"]).name]
    source = settings.root / state["months"]["2016-01"]["snapshot"]
    for part in source.rglob("*.parquet"):
        assert not part.samefile(combined / part.relative_to(source))


def test_early_express_refresh_archives_full_fields_alongside_legacy(tmp_path, monkeypatch):
    settings = Settings(tmp_path)
    archive = Archive(settings.raw_root / "step1b" / "v1")
    for period in step1b_backfill.EARLY_EXPRESS_PERIODS:
        line = {"ts_code": A, "ann_date": "20170301", "end_date": compact(period), "n_income": 3}
        legacy = replace(chunk("express_vip", period=compact(period)), fields_override=LEGACY_EXPRESS_FIELDS)
        save(archive, legacy, [line])
    status, before = step1b_backfill._refresh_early_express(settings, archive, budget=5, rate=0, fetch=False)
    assert status == PAUSED and before["periods"] == {}

    def fetch(source, planner, configured, maximum, **kwargs):
        parts = list(planner())
        assert len(parts) == maximum == 5
        for part in parts:
            assert part.api == "express_vip" and source.get(part) is None
            save(source, part, [{"ts_code": A, "ann_date": "20170301", "end_date": dict(part.args)["period"],
                                 "n_income": 3, "yoy_net_profit": 2}])
        return {"market_http_requests": len(parts)}

    monkeypatch.setattr(step1b_backfill, "fetch_chunks", fetch)
    args = ["--refresh-express-periods", "20151231,20160331,20160630,20160930,20161231"]
    assert step1b_backfill.main(args + ["--fetch", "--max-requests", "5"], settings=settings) == 0
    report = settings.reports_dir / "step1b_early_express_refresh.json"
    after = json.loads(report.read_bytes())
    assert after["market_http_requests"] == 5 and len(list(archive.directory.glob("*.json"))) == 10
    status, again = step1b_backfill._refresh_early_express(settings, archive, budget=5, rate=0, fetch=True)
    assert status == 0 and again["market_http_requests"] == 0 and again["periods"] == after["periods"]
    assert json.loads(report.read_bytes()) == after
    with pytest.raises(SystemExit, match="2"):
        step1b_backfill.main(["--refresh-express-periods", "20161231,20161231"], settings=settings)
    with pytest.raises(SystemExit, match="2"):
        step1b_backfill.main(["--refresh-express-periods", "20160201"], settings=settings)


@pytest.mark.parametrize(("code", "first"), [
    ("688001.SH", date(2019, 7, 22)), ("300001.SZ", date(2020, 8, 24)),
    ("301001.SZ", date(2020, 8, 24)), ("600001.SH", date(2023, 4, 10)), ("001001.SZ", date(2023, 4, 10)),
])
def test_registration_ipo_uses_five_exchange_sessions(code, first):
    calendar = tuple(day for day in days(first, first.replace(day=28)) if day.weekday() < 5)
    assert len(calendar) >= 5
    assert _registration_ipo_sessions(code, first, calendar) == calendar[:5]
    assert _registration_ipo_sessions(code, first, calendar[1:]) == ()
    assert _registration_ipo_sessions("002001.SZ", JAN, (JAN, FEB)) == ()
    earlier = first.replace(day=first.day - 1)
    assert _registration_ipo_sessions(code, earlier, (earlier, *calendar)) == ()


def test_ipo_across_month_end_preserves_valid_limits_and_audits_opening_blocks(tmp_path):
    settings = Settings(tmp_path)
    archive = Archive(settings.raw_root)
    listed, anchor = date(2023, 8, 30), date(2023, 8, 31)
    # No September 4 session in this synthetic calendar. Only the September
    # window is built, so the first two sessions must come from the calendar.
    third, fourth, fifth, sixth = (date(2023, 9, n) for n in (1, 5, 6, 7))
    history = tuple(d for d in days(date(2023, 1, 1), anchor) if d.weekday() < 5)
    calendar = (*history, third, fourth, fifth, sixth)
    ipos = ("688100.SH", "300100.SZ", "301100.SZ", "601100.SH", "001100.SZ")
    codes = (*ipos, A)
    save(archive, chunk("stock_basic", list_status="L"), [
        {"ts_code": code, "symbol": code[:6], "name": "样本", "list_status": "L",
         "exchange": "SSE" if code.endswith(".SH") else "SZSE", "list_date": compact(listed if code in ipos else JAN)}
        for code in codes
    ])
    for status in ("D", "P"):
        save(archive, chunk("stock_basic", list_status=status))
    for day in (anchor, third, fourth, fifth, sixth):
        keys = [{"ts_code": code, "trade_date": compact(day)} for code in codes]
        bars = [{**key, "open": 10, "high": 11, "low": 9, "close": 10,
                 "pre_close": 10, "vol": n, "amount": 40} for n, key in enumerate(keys, 1)]
        save(archive, daily_chunk("daily", day), bars)
        save(archive, daily_chunk("daily_basic", day), [{**key, "total_mv": 20} for key in keys])
        if day == anchor:
            continue
        save(archive, daily_chunk("adj_factor", day), [{**key, "adj_factor": 1} for key in keys])
        save(archive, daily_chunk("stock_st", day), [keys[-1]])
        save(archive, daily_chunk("suspend_d", day), [
            {**keys[0], "suspend_type": "S", "suspend_timing": "10:55"},
            {**keys[1], "suspend_type": "R", "suspend_timing": None},
            {**keys[-1], "suspend_type": "S", "suspend_timing": "下午停牌"},
        ])
        bounds = [{**key, "up_limit": 11, "down_limit": 9} for key in keys]
        if day == third:
            bounds = [{**keys[-1], "up_limit": 11, "down_limit": 9}]
        elif day == fifth:
            bounds = [{**key, "up_limit": up, "down_limit": down}
                      for key, (up, down) in zip(keys, [(None, None), ("inf", 9), (11, None),
                                                         (9, 11), (10, 10), (11, 9)], strict=True)]
        elif day == sixth:
            bounds = []
        save(archive, daily_chunk("stk_limit", day), bounds)
    release = LaggedMembership(anchor, "a" * 64, len(codes))
    members = {index: (release, dict.fromkeys(codes, 1.0)) for index in INDEX_CODES}

    def admit(sessions):
        plan = LakePlan([], calendar, sessions, dict.fromkeys(sessions, members), [], [], [],
                        calendar, anchor, MONTHLY_PROXY, [])
        return acceptance(archive, plan, settings, sessions[0], sessions[-1], ())

    result = admit((third, fourth, fifth))
    assert result["status"] == "accepted", result["blocking_issues"]
    assert result["market_coverage"]["sh_sz_ipo_unbounded_rows"] == 10
    assert result["market_coverage"]["sh_sz_notice_unbounded_rows"] == 0
    assert result["sh_sz_board_match_rate"] == 1.
    detail = result["session_issues"][-1]
    assert {entry["listing_session"] for entry in detail["ipo_unbounded_sessions"]} == {5}
    assert {item["ts_code"] for item in detail["observed_intraday_halts"]} == {ipos[0], ipos[1], A}
    assert all(item["resolution"] == "retain_observed_daily_bar_intraday_halt"
               for item in detail["observed_intraday_halts"])
    with register_parquet_views(tmp_path / result["snapshot"]) as db:
        assert db.sql("""
            SELECT count(*) FROM daily_stk_limit JOIN raw_daily_bars USING (ts_code, trade_date)
            JOIN pit_st_status USING (ts_code, trade_date)
            WHERE limit_status = 'unbounded' AND limit_source = 'exchange_ipo_rule'
              AND up_limit IS NULL AND down_limit IS NULL AND NOT is_suspended AND is_suspended_at_open
        """).fetchone() == (10,)
        assert db.execute("""
            SELECT count(*) FROM daily_stk_limit WHERE trade_date = ? AND limit_status = 'bounded'
              AND limit_source = 'official'
        """, (fourth,)).fetchone() == (6,)
    blocked = admit((sixth,))
    assert blocked["blocking_issues"] == {"missing_board_for_active_member": 6}
    assert blocked["snapshot"] is None and blocked["market_coverage"]["sh_sz_ipo_unbounded_rows"] == 0


def test_ipo_fifth_sixth_and_partial_vs_full_halt_in_admission(tmp_path):
    archive = Archive(tmp_path)
    first, fifth, sixth = (date(2020, 8, n) for n in (24, 28, 31))
    calendar = tuple(day for day in days(first, sixth) if day.weekday() < 5)
    code, partial, full = "300001.SZ", "000010.SZ", "000011.SZ"
    for status in ("L", "D", "P"):
        save(archive, chunk("stock_basic", list_status=status), [
            {"ts_code": s, "symbol": s[:6], "exchange": "SZSE", "market": "创业板", "list_status": "L",
             "name": "样本", "list_date": compact(first if s == code else JAN)}
            for s in (code, partial, full) if status == "L"
        ])
    for day in (fifth, sixth):
        rows = [{"ts_code": s, "trade_date": compact(day)} for s in (code, partial, full)]
        save(archive, daily_chunk("daily", day), [{**r, "open": 10, "high": 11, "low": 9, "close": 10,
                                                  "pre_close": 10, "vol": 20, "amount": 40} for r in rows])
        save(archive, daily_chunk("daily_basic", day), [{**r, "total_mv": 20} for r in rows])
        save(archive, daily_chunk("adj_factor", day), [{**r, "adj_factor": 1} for r in rows])
        save(archive, daily_chunk("stk_limit", day), [{**r, "up_limit": 11, "down_limit": 9} for r in rows[1:]])
        save(archive, daily_chunk("suspend_d", day), [
            {**rows[1], "suspend_type": "S", "suspend_timing": "09:30-10:00"},
            {**rows[2], "suspend_type": "S", "suspend_timing": "全天停牌"},
        ])
    release = LaggedMembership(date(2020, 7, 31), "a" * 64, 3)
    members = {day: {"000905.SH": (release, dict.fromkeys((code, partial, full), 1.0))} for day in (fifth, sixth)}
    outputs, issues, audit, _ = build_daily_rows(archive, members, calendar=calendar)
    assert issues["missing_board_for_active_member"] == 1 and issues["conflicting_suspension_and_bar"] == 2
    assert audit[0]["ipo_unbounded_sessions"][0]["listing_session"] == 5
    assert audit[1]["missing_boards"][0]["ts_code"] == code and "ipo_unbounded_sessions" not in audit[1]
    assert audit[0]["observed_intraday_halts"][0]["suspended_at_open"] is True
    assert audit[0]["unverified_suspension_conflict_codes"] == [full]
    limits = {(r["trade_date"], r["ts_code"]): r for r in outputs["daily_stk_limit"]}
    assert limits[fifth, code]["limit_source"] == "exchange_ipo_rule"
    assert limits[fifth, code]["limit_status"] == "unbounded"
    assert limits[sixth, code]["limit_status"] == "missing"
    assert any(r["trade_date"] == fifth and r["ts_code"] == partial and not r["is_suspended"]
               for r in outputs["raw_daily_bars"])


@pytest.mark.parametrize(("failure", "reason"), [
    (_response(429), "rate_limited"), (requests.ConnectionError("offline"), "transport_error"),
])
def test_429_and_network_pause_retry_only_unfinished_request(tmp_path, monkeypatch, failure, reason):
    invoke, transport = _runner(tmp_path, monkeypatch, 3)
    transport.post.side_effect = [_response(), failure]
    code, first = invoke(10)
    assert code == PAUSED and first["stop_reason"] == reason and first["failed_attempts"] == 1
    transport.post.side_effect = None
    code, resumed = invoke(1, resume=True)
    assert code == PAUSED and resumed["total_market_http_attempts"] == 3
    calls = [call.kwargs["json"]["params"] for call in transport.post.call_args_list]
    assert calls[0] != calls[1] == calls[2]


def test_candidate_requires_equal_traded_bars_and_one_missing_side(tmp_path):
    assert len(CODE_CHANGES) == 3
    bar = dict.fromkeys(("open", "high", "low", "close", "pre_close", "vol", "amount"), 12.0)
    records = {"daily": {A: {**bar, "ts_code": A}, B: {**bar, "ts_code": B},
                         C: {**bar, "ts_code": C, "amount": 13.0}},
               "stk_limit": {A: {"up_limit": 13, "down_limit": 11}, B: {"up_limit": 13}}}
    candidate, = code_change_candidates(JAN, records)
    assert (candidate["code_with_boards"], candidate["code_without_boards"]) == (A, B)
    assert set(candidate["daily_sha256"]) == {A, B}
    assert candidate["status"] == "requires_verification" and set(records["daily"]) == {A, B, C}
    report = {"session_issues": [{"unverified_code_changes": [candidate]}]}
    settings = Settings(tmp_path)
    assert step1b_backfill._record_candidates(settings, JAN, report) == 1
    assert step1b_backfill._record_candidates(settings, JAN, report) == 1
    artifact = settings.reports_dir / "unverified_code_change_candidates.json"
    assert json.loads(artifact.read_bytes())["candidates"] == [candidate]


def test_combined_catalog_keeps_one_master_key_and_merges_calendar_flags(tmp_path):
    settings = Settings(tmp_path)
    instrument = {"ts_code": A, "symbol": "000001", "name": "test", "exchange": "SZSE", "list_status": "L",
                  "list_date": date(2000, 1, 1)}
    anchor = {"ts_code": A, "trade_date": JAN, "total_mv": 100.0}
    snapshots = []
    for day, first_flag in ((JAN, True), (FEB, False)):
        rows = {"instruments_all": [instrument], "daily_basic": [anchor],
                "trading_sessions": [{"trade_date": JAN, "in_snapshot_window": first_flag}]}
        if day == FEB:
            rows["trading_sessions"].append({"trade_date": FEB, "in_snapshot_window": True})
        snap, _ = _publish_lake(settings, day, day, rows, ())
        snapshots.append(Path(tmp_path) / snap)
    combined = tmp_path / "catalog"
    outcome = combine_snapshots(combined, snapshots)
    assert outcome["snapshot_id"] == verify_snapshot_manifest(combined)["snapshot_id"]
    with register_parquet_views(combined) as db:
        assert db.execute("SELECT trade_date, in_snapshot_window FROM trading_sessions ORDER BY 1").fetchall() == [
            (JAN, True), (FEB, True),
        ]
        assert db.execute("SELECT count(*) FROM instruments_all").fetchone() == (1,)
        assert db.execute("SELECT count(*) FROM daily_basic").fetchone() == (1,)


def test_verified_historical_alias_keeps_identical_event_with_contemporaneous_code(tmp_path):
    archive = Archive(tmp_path)
    roots, _ = quarterly_requests(archive, (PRIOR,))
    save(archive, roots[0])
    save(archive, roots[2])
    express = {"ts_code": "300114.SZ", "ann_date": "20160101", "end_date": "20151231",
               "revenue": 500.0, "n_income": 100.0}
    save(archive, roots[1], [{**express, "ts_code": "302132.SZ"}, express])
    _, leaves = quarterly_requests(archive, (PRIOR,))
    rows, issues, excluded = build_event_rows(archive, leaves, membership(JAN, "300114.SZ"), CALENDAR)
    assert not issues and excluded["duplicate_verified_code_change_event"] == 1
    admitted, = rows["events_express"]
    archived_old = next(row for row in archive.get(roots[1]).rows() if row["ts_code"] == "300114.SZ")
    assert admitted["ts_code"] == "300114.SZ" and admitted["raw_sha256"] == digest(archived_old)


def test_reviewed_suspension_conflict_matches_only_the_two_verified_raw_rows(monkeypatch):
    from alpha_lake import step1b_daily

    bar = {"ts_code": A, "trade_date": "20160104", "vol": 10}
    notice = {"ts_code": A, "trade_date": "20160104", "suspend_type": "S", "suspend_timing": None}
    reviewed = {"daily_sha256": digest(bar), "suspension_sha256": digest(notice)}
    monkeypatch.setitem(step1b_daily.SUSPENSION_CONFLICTS, (JAN.isoformat(), A), reviewed)
    assert suspension_conflict(JAN, A, bar, notice) == reviewed
    assert suspension_conflict(JAN, A, {**bar, "vol": 11}, notice) is None
    assert suspension_conflict(JAN, A, bar, {**notice, "suspend_timing": "10:55"}) is None
    assert suspension_conflict(FEB, A, bar, notice) is None


def test_timed_halt_can_coexist_with_a_resumption_record():
    fields = ("ts_code", "trade_date", "suspend_type", "suspend_timing")
    resumption = (A, "20160104", "R", None)
    timed_halt = (A, "20160104", "S", "09:30-10:00,10:01-14:57")
    for rows in ((resumption, timed_halt), (timed_halt, resumption)):
        receipt = Receipt("ok", "", False, "", fields, rows)
        assert _market_symbols([receipt], JAN, {A}, "suspend_d") == {A: dict(zip(fields, timed_halt, strict=True))}
    untimed_halt = (*timed_halt[:-1], None)
    receipt = Receipt("ok", "", False, "", fields, (resumption, untimed_halt))
    with pytest.raises(EvidenceError, match="Conflicting suspend_d"):
        _market_symbols([receipt], JAN, {A}, "suspend_d")


def test_permanent_gateway_error_stops_instead_of_returning_resume_code(tmp_path, monkeypatch):
    invoke, transport = _runner(tmp_path, monkeypatch, 3)
    transport.post.side_effect = [_response(), _response(401)]
    code, state = invoke(10)
    assert code == 2 and state["status"] == "blocked"
    assert state["stop_reason"] == "invalid_credentials"
    assert transport.post.call_count == 2


def test_verified_later_ticker_suspension_is_joined_to_the_effective_historical_code():
    day = date(2016, 7, 7)
    raw = {"ts_code": "001914.SZ", "trade_date": "20160707", "suspend_type": "S", "suspend_timing": None}
    notices = {"001914.SZ": raw}
    audit, = _canonicalize_suspension_codes(day, notices)
    assert notices == {"000043.SZ": {**raw, "ts_code": "000043.SZ"}}
    assert audit["reported_as"] == "001914.SZ" and audit["suspension_sha256"] == digest(raw)
    with pytest.raises(EvidenceError, match="conflicting suspension notices"):
        _canonicalize_suspension_codes(day, {"001914.SZ": raw, "000043.SZ": {
            **raw, "ts_code": "000043.SZ", "suspend_type": "R",
        }})

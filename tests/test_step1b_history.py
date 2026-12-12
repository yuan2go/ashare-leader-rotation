from datetime import date
from pathlib import Path
import stat

import pytest

from alpha_lake.catalog import combine_snapshots, register_parquet_views
from alpha_lake.config import Settings
from alpha_lake.step1b import _publish_lake
from alpha_lake.step1b_daily import _board_prices, _name_history
from alpha_lake.step1b_non_equity import NON_EQUITY_NAMES
from alpha_lake.step1b_rule_boards import INCIDENTS, reviewed_rule_boards
from alpha_lake.step1b_source import Archive, EvidenceError, chunk, compact, daily_chunk, digest


def test_one_command_seals_separate_ranges_without_optional_express_refresh(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import audit_step1b_history as history

    settings = Settings(tmp_path)
    calendar = tuple(date(year, 1, 5) for year in range(2016, 2027))
    calls = []

    def summary(settings, year, blocked, dates, refreshed):
        assert not refreshed
        return {"year": year, "catalog": {"year": year}}

    def seal(settings, first, last, refs):
        calls.append((first, last, tuple(ref["year"] for ref in refs)))
        return {"snapshot": str(first)}

    monkeypatch.setattr(history, "load_settings", lambda: settings)
    monkeypatch.setattr(history, "_calendar", lambda archive: calendar)
    monkeypatch.setattr(history, "_year_summary", summary)
    monkeypatch.setattr(history, "_seal_catalog", seal)
    monkeypatch.setattr(history, "_catalog_stats", lambda settings, ref, dates, through: ref)
    monkeypatch.setattr(history, "_markdown", lambda *args: "")
    assert history.main(["--build-is-oos"]) == 0
    assert calls == [
        (date(2016, 1, 1), date(2022, 12, 31), tuple(range(2016, 2023))),
        (date(2023, 1, 1), date(2026, 11, 30), tuple(range(2023, 2027))),
    ]


def test_isolation_drops_future_listing_and_delisting_reference_fields(tmp_path):
    settings = Settings(tmp_path)
    cutoff = date(2022, 12, 31)
    early, late = date(2020, 1, 2), date(2023, 6, 1)
    old = {"ts_code": "000001.SZ", "symbol": "000001", "name": "Sample", "exchange": "SZSE",
           "list_status": "D", "list_date": early, "delist_date": late, "code_valid_through": late,
           "code_change_source_ref": "https://example.org/notice"}
    future = {**old, "ts_code": "000002.SZ", "symbol": "000002", "list_status": "L", "list_date": late,
              "delist_date": None, "code_valid_through": None, "code_change_source_ref": None}
    source, _ = _publish_lake(settings, early, cutoff, {
        "instruments_all": [old, future],
        "trading_sessions": [{"trade_date": early, "in_snapshot_window": True}],
    }, ())
    original = settings.root / source
    sealed = tmp_path / "sealed"
    combine_snapshots(sealed, [original], physical_copy=True, instrument_as_of=cutoff)
    with register_parquet_views(sealed) as db:
        assert db.execute("""
            SELECT ts_code, list_status, delist_date, code_valid_through, code_change_source_ref
            FROM instruments_all
        """).fetchall() == [("000001.SZ", "L", None, None, None)]
    with register_parquet_views(original) as db:
        assert db.execute("SELECT count(*) FROM instruments_all").fetchone() == (2,)
    source_file, = (original / "trading_sessions").rglob("*.parquet")
    isolated_file = sealed / source_file.relative_to(original)
    assert not isolated_file.samefile(source_file)
    assert not isolated_file.stat().st_mode & stat.S_IWUSR
    assert not (sealed / "snapshot_manifest.json").stat().st_mode & stat.S_IWUSR
    assert source_file.stat().st_mode & stat.S_IWUSR


def test_early_refresh_keeps_keys_and_already_observed_fields(monkeypatch):
    from pathlib import Path
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from reproject_step1b_early_express import _updated_rows

    period, session = date(2016, 3, 31), date(2016, 4, 12)
    previous = {"event_id": "express:sample", "revision_seq": 1, "fiscal_period": period, "revenue": 5,
                "net_profit": 3, "net_profit_yoy_pct": None, "yoy_net_profit": None, "raw_sha256": "old"}
    new = {**previous, "yoy_net_profit": 2, "raw_sha256": "new"}
    assert _updated_rows([previous], [new], session) == [new]
    with pytest.raises(EvidenceError, match="common field"):
        _updated_rows([previous], [{**new, "revenue": 6}], session)
    with pytest.raises(EvidenceError, match="changes an observed net_profit"):
        _updated_rows([previous], [{**new, "net_profit": 4}], session)
    with pytest.raises(EvidenceError, match="changes previously accepted express keys"):
        _updated_rows([previous], [{**new, "revision_seq": 2}], session)


def test_early_refresh_preserves_prior_month_announcement_partition(tmp_path, monkeypatch):
    from pathlib import Path

    from alpha_lake.catalog import verify_snapshot_manifest
    from alpha_lake.step1b_events import QuarterEvent, build_event_rows

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from audit_step1b_history import _verify_catalog_window
    from reproject_step1b_early_express import _reproject_month

    settings = Settings(tmp_path)
    archive = Archive(settings.raw_root / "step1b" / "v1")
    period, announced, session = date(2015, 12, 31), date(2016, 2, 29), date(2016, 3, 1)
    request = chunk("express_vip", period=compact(period))
    fields = request.fields.split(",")
    row = dict.fromkeys(fields)
    row.update(ts_code="600001.SH", ann_date=compact(announced), end_date=compact(period),
               n_income=200, yoy_net_profit=100)
    archive.save(request, status="ok", fields=fields, items=[list(row.values())])
    leaves = [QuarterEvent("express", period, request, verified_page=True)]
    universe = {session: {"000905.SH": (None, {"600001.SH": 1.0})}}
    calendar = (announced, session)
    projected, issues, _ = build_event_rows(archive, leaves, universe, calendar)
    assert not issues
    event, = projected["events_express"]
    rows = {
        "events_express": [{**event, "yoy_net_profit": None}],
        "instruments_all": [{"ts_code": "600001.SH", "symbol": "600001", "name": "Sample",
                             "exchange": "SSE", "list_status": "L", "list_date": date(2010, 1, 4)}],
        "trading_sessions": [{"trade_date": announced, "in_snapshot_window": False},
                             {"trade_date": session, "in_snapshot_window": True}],
        "pit_index_members": [{"index_code": "000905.SH", "trade_date": session, "con_code": "600001.SH",
                               "weight": 1.0, "source_asof": None, "source_snapshot_date": announced,
                               "membership_tier": "monthly_lagged_proxy", "snapshot_sha256": "a" * 64,
                               "provenance_mode": "historical_reconstruction"}],
    }
    before, snapshot_id = _publish_lake(settings, session, session, rows, ())
    result = _reproject_month(settings, archive, leaves, {"early": "a" * 64}, calendar,
                              {"snapshot": before, "snapshot_id": snapshot_id}, session, session)
    manifest = verify_snapshot_manifest(settings.root / result["snapshot"])
    refreshed, = (part for part in manifest["files"] if part["dataset"] == "events_express")
    assert refreshed["path"] == "events_express/year=2016/month=02/part-000.parquet"
    assert result["before"]["derived"] == 0 and result["after"]["derived"] == 1
    with register_parquet_views(settings.root / result["snapshot"]) as db:
        _verify_catalog_window(db, manifest, session, session)
        db.execute("CREATE OR REPLACE VIEW trading_sessions AS "
                   "SELECT DATE '2016-03-01' AS trade_date, FALSE AS in_snapshot_window")
        with pytest.raises(EvidenceError, match="events admitted outside"):
            _verify_catalog_window(db, manifest, session, session)


def test_bulk_names_quarantine_only_the_verified_non_equity_row(tmp_path, monkeypatch):
    request = chunk("namechange", start_date="20190101", end_date="20191231")
    fields = request.fields.split(",")
    reference = dict(zip(fields, ("X12345.SH", "非上市机构", "20190102", None, "20190102", "其他"), strict=True))
    traded = {**reference, "ts_code": "600001.SH", "name": "样本"}
    archive = Archive(tmp_path / "primary")
    receipt = archive.save(request, status="ok", fields=fields,
                           items=[[row[field] for field in fields] for row in (reference, traded)])
    entry = {"ts_code": reference["ts_code"], "name": reference["name"], "source_ref": "https://example.org/notice",
             "raw_sha256": digest(reference), "response_sha256": receipt.response_sha256}
    monkeypatch.setitem(NON_EQUITY_NAMES, reference["ts_code"], entry)
    reviewed = []
    history = _name_history(archive, {traded["ts_code"]}, [request], reviewed_exclusions=reviewed)
    assert set(history) == {traded["ts_code"]} and reviewed == [entry]
    other = Archive(tmp_path / "different_receipt")
    other.save(request, status="ok", fields=fields, items=[[reference[field] for field in fields]])
    with pytest.raises(EvidenceError, match="Malformed A-share security code"):
        _name_history(other, {traded["ts_code"]}, [request])


def test_exact_provider_no_board_pair_is_not_a_bounded_market_receipt():
    for placeholder in (10_000.0, 99_999.999, 100_000.0, 999_999.999, 1_000_000.0):
        assert _board_prices({"up_limit": placeholder, "down_limit": 0.01}) == (None, None)
    assert _board_prices({"up_limit": 100_001.0, "down_limit": 0.01}) == (100_001.0, 0.01)
    assert _board_prices({"up_limit": 60.79, "down_limit": 40.53}) == (60.79, 40.53)
    assert _board_prices({"up_limit": 10.0, "down_limit": 0.01}) == (10.0, 0.01)


def test_star_rule_recovery_requires_exact_receipts_and_mature_listing(tmp_path, monkeypatch):
    archive = Archive(tmp_path)
    code = "688001.SH"
    previous, current = date(2019, 10, 25), date(2019, 10, 28)
    previous_key = {"ts_code": code, "trade_date": compact(previous)}
    current_key = {"ts_code": code, "trade_date": compact(current)}
    daily = {**current_key, "open": 11.12, "high": 11.24, "low": 10.91, "close": 11.2, "pre_close": 11.03, "vol": 50}
    sentinel = {**current_key, "up_limit": 100_000, "down_limit": 0.01}
    data = {"daily": [daily], "stk_limit": [sentinel], "stock_st": [], "suspend_d": [],
            "adj_factor": [{**current_key, "adj_factor": 1}],
            "previous_daily": [{**previous_key, "pre_close": 10.05, "close": 11.03}],
            "previous_stk_limit": [{**previous_key, "up_limit": 12.06, "down_limit": 8.04}],
            "previous_adj_factor": [{**previous_key, "adj_factor": 1}]}
    receipts = {}
    for key, rows in data.items():
        day = previous if key.startswith("previous_") else current
        part = daily_chunk(key.removeprefix("previous_"), day)
        fields = part.fields.split(",")
        reply = archive.save(part, status="ok" if rows else "empty", fields=fields,
                             items=[[row.get(field) for field in fields] for row in rows])
        receipts[key] = reply.response_sha256
    inputs = {"daily": {code: next(archive.get(daily_chunk("daily", current)).rows())},
              "stk_limit": {code: sentinel}}
    incident = {"previous_session": previous.isoformat(), "symbols": [code], "receipts": receipts,
                "source_refs": ["https://example.org/rule"]}
    monkeypatch.setitem(INCIDENTS, current, incident)
    assert reviewed_rule_boards(archive, previous, None, {}, {}) == {}
    boards = reviewed_rule_boards(archive, current, previous, inputs, {code: (date(2019, 7, 22),)})
    assert (boards[code]["up_limit"], boards[code]["down_limit"]) == (13.24, 8.82)
    assert boards[code]["limit_sha256"] == digest(sentinel)
    with pytest.raises(EvidenceError, match="inside the IPO"):
        reviewed_rule_boards(archive, current, previous, inputs, {code: (current,)})
    receipts["stk_limit"] = "a" * 64
    with pytest.raises(EvidenceError, match="differs from its archived version"):
        reviewed_rule_boards(archive, current, previous, inputs, {code: (date(2019, 7, 22),)})



@pytest.mark.parametrize("changed_amount", [False, True])
def test_forecast_alias_replay_requires_the_reviewed_rows_and_receipt(tmp_path, monkeypatch, changed_amount):
    from alpha_lake import step1b_events

    old_code, new_code = "300114.SZ", "302132.SZ"
    period, announced, session = date(2021, 6, 30), date(2021, 7, 7), date(2021, 7, 8)
    request = chunk("forecast_vip", period=compact(period))
    columns = request.fields.split(",")
    original = dict.fromkeys(columns)
    original.update(ts_code=old_code, ann_date=compact(announced), end_date=compact(period),
                    net_profit_min=18_608.0, net_profit_max=20_040.0, summary="official symbol copy")
    alias = {**original, "ts_code": new_code, "summary": "formatted vendor copy"}
    variants = [original, alias]
    exact = Archive(tmp_path / "exact")
    receipt = exact.save(request, status="ok", fields=columns, items=[row.values() for row in variants])
    event_id = f"forecast:{old_code}:{period}"
    reviewed = {
        "keep_sha256": digest(original), "source_ref": "https://example.org/announcement",
        "variants": [
            {"ts_code": row["ts_code"], "raw_sha256": digest(row), "response_sha256": receipt.response_sha256}
            for row in variants
        ],
    }
    monkeypatch.setitem(step1b_events.REVIEWED_EVENT_ALIASES, ("forecast", event_id, announced.toordinal()), reviewed)
    archive = exact
    if changed_amount:
        archive = Archive(tmp_path / "changed")
        alias["net_profit_min"] = 18_609.0
        archive.save(request, status="ok", fields=columns, items=[row.values() for row in variants])
    detail = {}
    leaves = [step1b_events.QuarterEvent("forecast", period, request, verified_page=True)]
    membership = {session: {"000905.SH": (None, {old_code: 1.0})}}
    result, blocked, excluded = step1b_events.build_event_rows(
        archive, leaves, membership, (announced, session), audit=detail,
    )
    if changed_amount:
        assert not result["events_forecast"] and blocked == {"conflicting_same_day_event_versions": 1}
        assert len(detail["blocked_event_variants"][0]["variants"]) == 2
    else:
        admitted, = result["events_forecast"]
        assert not blocked and excluded == {"reviewed_duplicate_event_alias": 1}
        assert admitted["raw_sha256"] == digest(original) and admitted["ts_code"] == old_code
        assert detail["reviewed_event_aliases"] == [reviewed]



def test_legacy_price_placeholder_requires_exact_evidence_and_repairs_copy(tmp_path, monkeypatch):
    from pathlib import Path

    from alpha_lake.catalog import verify_snapshot_manifest

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import step1b_legacy_boards as legacy_boards

    settings = Settings(tmp_path)
    archive = Archive(settings.raw_root / "step1b" / "v1")
    day, code = date(2016, 7, 6), "601966.SH"
    key = {"trade_date": day, "ts_code": code}
    raw_key = {**key, "trade_date": compact(day)}
    prices = {"open": 10.0, "high": 11.0, "low": 9.0, "close": 10.5, "pre_close": 9.5}
    limits = {"up_limit": 100_000.0, "down_limit": 0.01}
    evidence = {**raw_key, "trade_date": day.isoformat(), "legacy_catalog_placeholder": True, "suspended_at_open": True}
    for api, field, raw in [
        ("daily", "daily_sha256", {**raw_key, **prices, "vol": 10.0}),
        ("stk_limit", "limit_sha256", {**raw_key, **limits}),
        ("suspend_d", "suspension_sha256", {**raw_key, "suspend_type": "S", "suspend_timing": "09:30-10:00"}),
    ]:
        part = daily_chunk(api, day)
        fields = part.fields.split(",")
        reply = archive.save(part, status="ok", fields=fields, items=[[raw.get(name) for name in fields]])
        evidence[field] = digest(next(reply.rows()))
    source, _ = _publish_lake(settings, day, day, {
        "raw_daily_bars": [{**key, **prices, "vol": 10.0, "amount": 105.0,
                            "is_suspended": False, "adj_factor": 1.0}],
        "daily_stk_limit": [{**key, **limits, "limit_status": "bounded", "limit_source": "official"}],
        "pit_st_status": [{**key, "is_st": False, "status_source": "stock_st", "is_suspended_at_open": False}],
    }, ())
    original = settings.root / source
    initial = verify_snapshot_manifest(original)
    with register_parquet_views(original) as db:
        with pytest.raises(EvidenceError, match="Unreviewed board-price placeholder"):
            monkeypatch.delitem(legacy_boards.UNBOUNDED_SESSIONS, (day, code), raising=False)
            legacy_boards.verify_legacy_limit_placeholders(settings, db)
        monkeypatch.setitem(legacy_boards.UNBOUNDED_SESSIONS, (day, code), evidence)
        assert legacy_boards.verify_legacy_limit_placeholders(settings, db) == [evidence]
    projected = legacy_boards.project_legacy_limit_rows(original, initial, tmp_path / "seal-input", [evidence])
    with register_parquet_views(projected) as db:
        assert legacy_boards.verify_legacy_limit_placeholders(settings, db) == []
        assert db.execute("""
            SELECT limit_status, limit_source, up_limit, down_limit, is_suspended_at_open
            FROM daily_stk_limit JOIN pit_st_status USING (ts_code, trade_date)
        """).fetchone() == ("unbounded", "exchange_notice", None, None, True)
    assert verify_snapshot_manifest(original) == initial



@pytest.mark.parametrize("resumption_first", [True, False])
def test_untimed_halt_and_resumption_require_both_reviewed_rows_and_traded_bar(monkeypatch, resumption_first):
    from alpha_lake.step1b_daily import SUSPENSION_CONFLICTS, _market_symbols

    class SuspensionReceipt:
        def rows(self, *keys, allow_truncated):
            return notices

    day = date(2025, 6, 10)
    symbol = "603003.SH"
    halt = {"ts_code": symbol, "trade_date": "20250610", "suspend_type": "S", "suspend_timing": None}
    resumption = {**halt, "suspend_type": "R"}
    daily = {"open": 2.3, "high": 2.72, "low": 2.08, "close": 2.49, "vol": 100}
    reviewed = {
        "daily_sha256": digest(daily),
        "suspension_sha256": digest(halt),
        "resumption_sha256": digest(resumption),
        "resolution": "retain_observed_daily_bar_block_opening_eligibility",
    }
    monkeypatch.setitem(SUSPENSION_CONFLICTS, (day.isoformat(), symbol), reviewed)
    notices = [resumption, halt] if resumption_first else [halt, resumption]
    assert _market_symbols([SuspensionReceipt()], day, None, "suspend_d", daily_rows={symbol: daily}) == {
        symbol: halt,
    }
    with pytest.raises(EvidenceError, match="Conflicting suspend_d rows"):
        _market_symbols([SuspensionReceipt()], day, None, "suspend_d", daily_rows={symbol: {**daily, "vol": 0}})
    notices[0] = {**notices[0], "suspend_timing": ""}
    with pytest.raises(EvidenceError, match="Conflicting suspend_d rows"):
        _market_symbols([SuspensionReceipt()], day, None, "suspend_d", daily_rows={symbol: daily})


def test_reviewed_full_day_halt_needs_the_complete_matching_daily_receipt(monkeypatch):
    from alpha_lake.step1b_daily import SUSPENSION_CONFLICTS, VERIFIED_FULL_DAY_HALT, _market_symbols

    day = date(2025, 11, 4)
    symbol = "603897.SH"
    halt = {"ts_code": symbol, "trade_date": "20251104", "suspend_type": "S", "suspend_timing": None}
    resumption = {**halt, "suspend_type": "R"}

    class SuspensionReceipt:
        def rows(self, *keys, allow_truncated):
            return [halt, resumption]

    reply_sha = "a" * 64
    reviewed = {
        "daily_sha256": digest({}),
        "daily_receipt_sha256": [reply_sha],
        "suspension_sha256": digest(halt),
        "resumption_sha256": digest(resumption),
        "resolution": VERIFIED_FULL_DAY_HALT,
    }
    monkeypatch.setitem(SUSPENSION_CONFLICTS, (day.isoformat(), symbol), reviewed)
    audited = []
    assert _market_symbols(
        [SuspensionReceipt()], day, None, "suspend_d", daily_rows={}, daily_receipts=(reply_sha,), resolved=audited,
    ) == {symbol: halt}
    assert audited == [reviewed]
    for daily_rows, receipts in (
        (None, (reply_sha,)),
        ({}, ("b" * 64,)),
        ({symbol: {"vol": 10}}, (reply_sha,)),
    ):
        with pytest.raises(EvidenceError, match="Conflicting suspend_d rows"):
            _market_symbols([SuspensionReceipt()], day, None, "suspend_d",
                            daily_rows=daily_rows, daily_receipts=receipts)


def test_bulk_planner_keeps_collecting_daily_feeds_after_a_conflicting_session(monkeypatch, tmp_path):
    from alpha_lake import step1b_daily
    from alpha_lake.step1b_source import DAILY_APIS

    archive = Archive(tmp_path)
    first, second = date(2026, 1, 12), date(2026, 1, 13)
    original = step1b_daily._market_day

    def conflict_on_first(archive, day, symbols, *, full_market):
        if day == first:
            raise EvidenceError("Conflicting suspend_d rows")
        return original(archive, day, symbols, full_market=full_market)

    monkeypatch.setattr(step1b_daily, "_market_day", conflict_on_first)
    members = {first: {}, second: {}}
    planned = step1b_daily.daily_requests(archive, members, full_market=True, shared_names=True)
    assert planned == [daily_chunk(api, day) for day in members for api in (*DAILY_APIS, "stock_st")]
    with pytest.raises(EvidenceError, match="Conflicting suspend_d rows"):
        step1b_daily.daily_requests(archive, members)


def test_malformed_quarterly_event_is_deferred_and_only_exact_review_bypasses_code_gate(tmp_path, monkeypatch):
    from alpha_lake import step1b_events

    period = date(2026, 6, 30)
    earlier, announced, next_session = date(2026, 8, 21), date(2026, 8, 24), date(2026, 8, 25)
    request = chunk("forecast_vip", period=compact(period))
    fields = request.fields.split(",")
    row = dict.fromkeys(fields)
    row.update(ts_code="A12345.SH", ann_date=compact(announced), end_date=compact(period), net_profit_min=-100)
    archive = Archive(tmp_path)
    receipt = archive.save(request, status="ok", fields=fields, items=[list(row.values())])
    leaves = [step1b_events.QuarterEvent("forecast", period, request, verified_page=True)]
    universe = {"000905.SH": (None, {"600001.SH": 1.0})}
    calendar = (earlier, announced, next_session)
    _, issues, excluded = step1b_events.build_event_rows(archive, leaves, {announced: universe}, calendar)
    assert not issues and excluded == {"malformed_code_outside_announcement_window": 1}

    membership = {next_session: universe}
    verified = {"listed_code": "00001.HK"}
    key = "forecast", row["ts_code"], digest(row), receipt.response_sha256
    monkeypatch.setitem(step1b_events.OUTSIDE_MARKET_EVENTS, (*key[:3], "b" * 64), verified)
    with pytest.raises(EvidenceError, match="Malformed A-share security code"):
        step1b_events.build_event_rows(archive, leaves, membership, calendar)

    monkeypatch.setitem(step1b_events.OUTSIDE_MARKET_EVENTS, key, verified)
    audit = {}
    admitted, issues, excluded = step1b_events.build_event_rows(archive, leaves, membership, calendar, audit=audit)
    assert not issues and not admitted["events_forecast"]
    assert excluded == {"reviewed_outside_market_events": 1}
    assert audit == {"reviewed_outside_market_events": [verified]}

from datetime import date

import pytest

from alpha_lake.catalog import combine_snapshots, register_parquet_views
from alpha_lake.config import Settings
from alpha_lake.step1b import _publish_lake
from alpha_lake.step1b_daily import _board_prices, _name_history
from alpha_lake.step1b_non_equity import NON_EQUITY_NAMES
from alpha_lake.step1b_source import Archive, EvidenceError, chunk, digest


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
    assert not (sealed / source_file.relative_to(original)).samefile(source_file)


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
    assert _board_prices({"up_limit": 100_000.0, "down_limit": 0.01}) == (None, None)
    assert _board_prices({"up_limit": 60.79, "down_limit": 40.53}) == (60.79, 40.53)
    assert _board_prices({"up_limit": 10.0, "down_limit": 0.01}) == (10.0, 0.01)

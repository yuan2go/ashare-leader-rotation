"""Offline provider, physical sidecar and immutable real-IS federation checks."""

from datetime import date, datetime
import json
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import requests

from alpha_lake import catalog_bundle as bundle
from alpha_lake.backtest import protocol
from alpha_lake.catalog import create_snapshot_manifest, write_partition
from alpha_lake.config import SHANGHAI
from alpha_lake.providers import base, ths_financial as ths
from alpha_lake.schemas import DATASETS
from alpha_lake.sidecars import builder

DAYS = tuple(map(date.fromisoformat, ("2022-12-29", "2022-12-30", "2023-01-03", "2023-01-04", "2026-11-30")))
ENDPOINT = "/api/a-share/prices/snapshot"
PARAMS = {"thscodes": "600519.SH"}


def test_receipt_replay_content_address_and_tamper(tmp_path):
    fields = dict(provider="example", endpoint="example", params={"page": 1, "token": "remove"},
                  fetched_at_utc="2026-01-01T00:00:00+00:00", http_status=200, business_code=0,
                  row_count=1, payload={"data": [{"price": 12}], "headers": {"X-api-key": "remove"}})
    receipt = base.RawEnvelope.capture(**fields)
    path = receipt.archive("sample", tmp_path)
    assert path == base.RawEnvelope.capture(**fields).archive("sample", tmp_path)
    assert b"remove" not in path.read_bytes()
    assert base.RawEnvelope.replay(path) == receipt
    body = json.loads(path.read_bytes())
    body["row_count"] = 2
    path.write_bytes(base.canonical(body) + b"\n")
    with pytest.raises(ValueError, match="Envelope SHA"):
        base.RawEnvelope.replay(path)
    body["payload"]["data"][0]["price"] = 17
    path.write_bytes(base.canonical(body) + b"\n")
    with pytest.raises(ValueError, match="Response SHA"):
        base.RawEnvelope.replay(path)
    with pytest.raises(ValueError):
        receipt.archive("../escape", tmp_path)


class FakeSession:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.now = 0
        self.starts = []

    def sleep(self, seconds):
        self.now += seconds

    def get(self, url, *, params, headers, allow_redirects, timeout):
        assert url.startswith(ths.HOST + "/api/") and not allow_redirects
        assert set(headers) == {"X-api-key"} and timeout
        self.starts.append(self.now)
        reply = next(self.replies)
        if isinstance(reply, Exception):
            raise reply
        status, body = reply
        response = requests.Response()
        response.status_code = status
        response._content = json.dumps(body).encode()
        return response


def client(tmp_path, monkeypatch, replies, limit=35):
    monkeypatch.setenv(ths.KEY_NAME, "synthetic-credential")
    monkeypatch.setenv("TUSHARE_TOKEN", "synthetic-secondary")
    session = FakeSession(replies)
    limiter = base.RateLimiter(limit, clock=lambda: session.now, sleep=session.sleep)
    return ths.THSFinancial(root=tmp_path, session=session, limiter=limiter, archive_root=tmp_path)


def test_business_failure_is_not_an_empty_table_and_secrets_never_replayed(tmp_path, monkeypatch):
    bad = {"code": 9001, "msg": "denied synthetic-credential and synthetic-secondary", "data": []}
    good = {"code": 0, "data": {"rows": [{"name": "synthetic-credential"}]}}
    api = client(tmp_path, monkeypatch, [(200, bad), (200, good)])
    with pytest.raises(base.GatewayPayloadError, match="9001") as caught:
        api.get(ENDPOINT, PARAMS)
    result = api.get(ENDPOINT, PARAMS)
    assert result.row_count == 1 and api.session.starts == [0, .5]
    files = list((tmp_path / "ths_financial/probe").glob("*.json"))
    assert len(files) == 2
    assert {base.RawEnvelope.replay(f).business_code for f in files} == {0, 9001}
    assert "synthetic-" not in str(caught.value) + repr(api) + repr(result)
    assert all(b"synthetic-" not in path.read_bytes() for path in files)
    for endpoint, params in (("https://example.invalid/", {}), (ENDPOINT, {"token": "fake"})):
        with pytest.raises(ValueError):
            api.get(endpoint, params)
    assert api.limiter.count == 2


@pytest.mark.parametrize("status,body,error", [
    (200, {"code": False, "data": []}, base.GatewayPayloadError),
    (200, {"code": 0, "data": None}, base.GatewayPayloadError),
    (200, {}, base.GatewayPayloadError),
    (401, {"code": 0, "data": []}, base.AuthError),
    (302, {"code": 0, "data": []}, base.EndpointUnavailableError),
    (503, {"code": 0, "data": []}, base.EndpointUnavailableError),
])
def test_two_success_conditions(tmp_path, monkeypatch, status, body, error):
    api = client(tmp_path, monkeypatch, [(status, body)])
    with pytest.raises(error):
        api.get(ENDPOINT, PARAMS)
    assert api.limiter.count == 1


def test_backoff_and_retry_attempts_are_charged_to_both_caps(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch, [(429, {}), requests.Timeout(), (200, {"code": 0, "data": []})], 3)
    assert api.get(ENDPOINT, PARAMS, group="A").row_count == 0
    assert api.session.starts == [0, 1, 3] and api.counts["A"] == 3
    with pytest.raises(base.RateLimitError):
        api.get(ENDPOINT, PARAMS)
    api = client(tmp_path, monkeypatch, [requests.Timeout()] * 4)
    with pytest.raises(base.EndpointUnavailableError):
        api.get(ENDPOINT, PARAMS, group="D")
    assert api.limiter.count == 3
    with pytest.raises(base.EndpointUnavailableError):
        api.get(ENDPOINT, PARAMS, group="D")
    with pytest.raises(base.RateLimitError):
        api.get(ENDPOINT, PARAMS, group="D")
    assert api.limiter.count == 4
    for args in ((36, .5), (35, .49)):
        with pytest.raises(ValueError):
            ths.THSFinancial(root=tmp_path, limiter=base.RateLimiter(*args))


def test_stock_codes():
    for raw in ("sz000001", "000001.SZ", "000001"):
        assert ths.normalize_code(raw) == ths.Security("000001.SZ", False)
    assert ths.normalize_code("600519.sh") == ths.Security("600519.SH", False)
    for bj in ("920001", "BJ.830001", "430001.BJ"):
        assert ths.normalize_code(bj).is_bj
    for bad in ("600519.SZ", "000001.SH", "00001", 1, "SH600519.SH"):
        with pytest.raises(ValueError):
            ths.normalize_code(bad)


def test_post_close_next_open_two_releases_and_immutable_seals(tmp_path):
    writer = builder.SidecarBuilder(tmp_path, "board", DAYS)
    source = pa.table({"trade_date": DAYS[:2], "value": [1, 2]})
    with pytest.raises(ValueError, match="Explicit admission"):
        writer.build(source)
    table = writer.prepare_post_close(source)
    assert table["first_tradable_session"].to_pylist() == list(DAYS[1:3])
    assert table["first_tradable_at"][1].as_py() == datetime(2023, 1, 3, 9, 30, tzinfo=SHANGHAI)
    signed = writer.build(table)
    assert writer.build(table) == signed and signed["is"]["snapshot_id"] != signed["oos"]["snapshot_id"]
    for scope, n in (("is", 1), ("oos", 2)):
        assert builder.verify(writer.path(scope), scope) == signed[scope]
        assert pq.read_table(writer.path(scope) / builder.PART)["value"].to_pylist() == [n]
    with pytest.raises(ValueError, match="identity"):
        writer.build(table.set_column(1, "value", pa.array([1, 9])))
    assert builder.verify(writer.path("oos"), "oos") == signed["oos"]
    with pytest.raises(ValueError, match="Calendar"):
        writer.prepare_post_close(pa.table({"trade_date": [DAYS[-1]]}))
    with pytest.raises(ValueError):
        writer.build(table.set_column(2, builder.SESSION, pa.array(DAYS[:2])))


def test_time_guard_and_renamed_future_files(tmp_path):
    writer = builder.SidecarBuilder(tmp_path, "aux", DAYS)
    table = writer.prepare_post_close(pa.table({"trade_date": DAYS[:2]}))
    for leaked in ([DAYS[2], DAYS[2]], ["2023-01-01", "2023-01-03"], [20230103, 20230103]):
        with pytest.raises(ValueError, match="Future date"):
            writer.build(table.append_column("vendor_date", pa.array(leaked)))
    writer.build(table)
    with pytest.raises(ValueError, match="forbidden"):
        bundle.CatalogBundle(sidecars={"aux": tmp_path / "OoS" / "does-not-exist"})
    neutral = tmp_path / "neutral"
    writer.path("oos").rename(neutral)
    with pytest.raises(ValueError, match="scope"):
        bundle.CatalogBundle(sidecars={"aux": neutral}).open()
    # Even a resealed manifest lying about its physical scope must fail.
    manifest = neutral / builder.MANIFEST
    head = json.loads(manifest.read_bytes())
    head.pop("snapshot_id")
    head["scope"] = "is"
    manifest.write_bytes(base.canonical({**head, "snapshot_id": base.digest(head)}))
    with pytest.raises(ValueError, match="Future date"):
        bundle.CatalogBundle(sidecars={"aux": neutral}).open()
    with pytest.raises(ValueError):
        bundle.CatalogBundle(mode="full")


def test_local_federation_two_auxiliaries_and_read_only_views(tmp_path):
    market = tmp_path / "market"
    calendar = pa.Table.from_pylist([{"trade_date": DAYS[1], "in_snapshot_window": True}],
                                    schema=DATASETS["trading_sessions"].schema)
    write_partition(market, "trading_sessions", {"year": "2022", "month": "12"}, calendar)
    create_snapshot_manifest(market)
    reader = bundle.CatalogBundle(market)
    for name in ("board", "actions"):
        writer = builder.SidecarBuilder(tmp_path, name, DAYS)
        seals = writer.build(writer.prepare_post_close(pa.table({"trade_date": [DAYS[0]]})))
        reader.register(name, writer.path("is"), seals["is"]["snapshot_id"])
    with reader as db:
        assert db.execute("""SELECT count(*) FROM trading_sessions s
            JOIN board b ON b.first_tradable_session=s.trade_date
            JOIN actions a ON a.first_tradable_session=s.trade_date""").fetchone() == (1,)
        with pytest.raises(duckdb.Error):
            db.execute("DELETE FROM board")
        with pytest.raises(duckdb.Error):
            db.execute("SET enable_external_access=true")
        with pytest.raises(duckdb.Error):
            db.execute("SELECT * FROM read_parquet(?)", [str(tmp_path / "not-admitted.parquet")])


def test_signed_real_is_catalog_and_step5a_calendar_join():
    reader = bundle.CatalogBundle(sidecars={"quarterly": bundle.FINANCE})
    with reader as db:
        assert reader.manifests["market"]["snapshot_id"] == bundle.MARKET_ID
        assert reader.manifests["quarterly"]["snapshot_id"] == bundle.FINANCE_ID
        assert db.execute("SELECT count(*) FROM trading_sessions WHERE in_snapshot_window").fetchone() == (1703,)
        assert db.execute("SELECT count(*), max(first_tradable_session) FROM quarterly").fetchone() == (
            269858, date(2022, 12, 30))
        assert db.execute("""SELECT count(*) FROM quarterly q JOIN trading_sessions s
            ON q.first_tradable_session=s.trade_date WHERE s.in_snapshot_window""").fetchone() == (252015,)


def test_unchanged_frozen_identity():
    assert protocol.research_identity() == "2e08f0b5fb963e6deb9df3a1cc978901f2d8752796084fd580f9053fda758083"


def test_missing_key_exits_before_any_documents_or_data(tmp_path, monkeypatch, capsys):
    import runpy
    from alpha_lake.providers import ths_probe
    monkeypatch.delenv(ths.KEY_NAME, raising=False)
    monkeypatch.setattr(ths_probe, "documents", lambda: pytest.fail("Unexpected documentation fetch"))
    script = Path(__file__).parents[1] / "scripts/probe_ths_alpha.py"
    assert runpy.run_path(str(script))["main"]([], root=tmp_path) == 2
    assert ths.KEY_NAME in capsys.readouterr().out
    assert not (tmp_path / "data").exists() and not (tmp_path / "reports").exists()


def test_offline_contract_rehearsal_never_guesses_unknown_paths(tmp_path, monkeypatch):
    from alpha_lake.providers import ths_probe as probe
    docs = "\n".join([probe.SNAPSHOT + " thscodes", probe.BOARD + " date board_type all org hot_money",
                      probe.UP + " trade_date", "/api/fixture/limit-down-pool date",
                      "/api/fixture/broken-limit-up-pool date", probe.INDEX + " index_type industry concept",
                      "/api/fixture/ths-components thscode date", "/api/fixture/dividend thscodes"])
    monkeypatch.setattr(probe, "documents", lambda: {"llms.txt": docs})
    body = {"code": 0, "data": [{"thscode": "600519.SH", "date": "2016-01-15", "note": "synthetic-credential"},
                                 {"thscode": "000748.SZ", "date": "2016-01-15", "note": ""}]}
    api = client(tmp_path, monkeypatch, [(200, body)] * 35)
    data = probe.probe(api, tmp_path)
    # Returned dates mismatch every other anchor, so only one date qualifies for two sub-boards.
    # The fixture returns the same index for both tags. Both membership requests are reused.
    assert api.counts == {"auth": 1, "A": 8, "B": 10, "C": 4, "D": 3}
    assert data["requests"] == 26 and all(step >= .5 for step in (
        b - a for a, b in zip(api.session.starts, api.session.starts[1:])))
    assert data["domains"]["A"]["earliest_verified_year"] == 2016
    assert data["domains"]["A"]["samples"][0]["fields"]["note"] == .5
    assert data["domains"]["A"]["samples"][0]["known_delisted_seen"]
    assert "NO-GO for historical PIT industry" in (tmp_path / "reports/probe_ths_alpha.md").read_text("utf-8")
    assert "synthetic-" not in json.dumps(data)
    monkeypatch.setattr(probe, "documents", lambda: {"llms.txt": "no verified snapshot endpoint"})
    with pytest.raises(base.EndpointUnavailableError):
        probe.probe(api, tmp_path)
    assert api.limiter.count == 26


def test_hard_total_limit_no_request_36(tmp_path, monkeypatch):
    fake = client(tmp_path, monkeypatch, [(200, {"code": 0, "data": []})] * 36)
    for i in range(35):
        fake.get(ENDPOINT, {"page": str(i)})
    with pytest.raises(base.RateLimitError):
        fake.get(ENDPOINT, PARAMS)
    assert fake.session.starts == [i / 2 for i in range(35)]


def test_generic_session_only_table_and_pinned_identity(tmp_path):
    writer = builder.SidecarBuilder(tmp_path, "facts", DAYS)
    table = pa.table({builder.SESSION: [DAYS[1], DAYS[-1]], builder.PRECISION: ["date_only_conservative"] * 2,
                      "amount": [20260101, 0]})
    seals = writer.build(table)
    assert all(seal["files"][0]["rows"] == 1 for seal in seals.values())
    with pytest.raises(ValueError, match="identity"):
        builder.verify(writer.path("is"), "is", "0" * 64)
    path = writer.path("is") / builder.PART
    part = pq.ParquetFile(path).read()
    pq.write_table(part.set_column(2, "amount", pa.array([0])), path)
    with pytest.raises(ValueError, match="evidence"):
        builder.verify(writer.path("is"))


def test_rest_contract_sections_and_admission_clocks():
    from alpha_lake.providers import ths_probe as t
    text = ("GET " + t.UP + "\n## 请求参数\n| `date_ms` | query | long |\n"
            "| `size` | query | integer |\n| `page` | query | integer |\n"
            "## 请求示例\n| `date` | query | string |\nGET " + t.MEMBERS +
            "\n## 请求参数\n| `thscode` | query | string |\n## 请求示例\n| `date` | query | string |")
    spec = t.contracts({"llms-full.txt": text})
    assert t.historical(spec[t.UP], "2016-01-15") == {"date_ms": 1452787200000, "page": 1, "size": 200}
    assert t.historical(spec[t.MEMBERS], "2016-06-30") is None
    assert t._date(1452787200000) == "2016-01-15"


def test_real_containers_and_journal_replay_even_on_gateway_rejection(tmp_path, monkeypatch):
    from alpha_lake.providers import ths_probe as t
    rows = [{"thscode": "600519.SH", "net_value": 0}]
    data = {"stock_items": [], "hot_money_items": [{"buying": 0, "rows": rows}],
            "trade_date": "2016-01-15", "board_type": "hot_money"}
    assert ths.rows_of({"data": data}) == rows
    assert ths.rows_of({"data": {"stock_items": rows, "hot_money_items": []}}) == rows
    assert ths.rows_of({"data": {"item": rows}}) == rows
    api = client(tmp_path, monkeypatch, [(200, {"code": 1003}), (200, {"code": 0, "data": data})])
    for session in (api, client(tmp_path, monkeypatch, [])):
        survey = t.Survey(session, {t.BOARD: "board_type date"})
        assert not survey.ask("A", t.BOARD, {"date": "2016-01-14"})
        assert survey.samples["A"][0]["code"] == 1003
        assert survey.ask("A", t.BOARD, {"date": "2016-01-15", "board_type": "hot_money"}, "2016-01-15") == rows
        assert survey.samples["A"][1]["anchor_match"] and survey.samples["A"][1]["fields"]["net_value"] == 1
        assert session.limiter.count == session.counts["A"] == 2
    assert session.session.starts == []


def test_cooldown_after_slow_response_and_early_wakeup(tmp_path, monkeypatch):
    api = client(tmp_path, monkeypatch, [(200, {"code": 0, "data": []})] * 2)
    send = api.session.get
    waits = []

    def slow(*args, **kwargs):
        reply = send(*args, **kwargs)
        api.session.now += .25
        return reply

    def wake(seconds):
        waits.append(seconds)
        api.session.now += seconds / 2 if len(waits) == 1 else seconds

    api.session.get = slow
    api.limiter.sleep = wake
    for _ in range(2):
        api.get(ENDPOINT, PARAMS)
    assert api.session.starts == [0, .75] and waits == [.5, .25]


def test_timestamp_is_not_a_trade_date_and_empty_is_not_a_business_error(tmp_path, monkeypatch):
    from alpha_lake.providers import ths_probe as t
    from alpha_lake.providers.ths_assessment import timing
    body = {"code": 0, "data": {"timestamp": 1797088176482, "item": [],
                                "pagination": {"page": 1, "pages": 0, "total": 0, "size": 200}}}
    api = client(tmp_path, monkeypatch, [(200, body), (200, {"code": 1002, "message": "Invalid parameter format"})])
    survey = t.Survey(api, {t.UP: "date_ms page size"})
    for day in t.DATES[:2]:
        survey.ask("B", t.UP, t.historical(survey.spec[t.UP], day), day)
    data = survey.assessment("B")
    assert data["first_verified"] is None and data["evidence"]["successful_empty"] == 1
    row, err = data["samples"]
    assert row["timestamp_day"] == "2026-12-12" and row["anchor_match"] is None
    assert row["pagination"]["size"] == 200 and row["rows"] == 0
    assert err["code"] == 1002 and "rows" not in err
    audit = timing([{"utc": "2026-12-12T00:00:00+00:00"}, {"utc": "2026-12-12T00:00:00.490000+00:00"}])
    assert audit["below_threshold"] == 1 and not audit["wire_compliance_verified"]


def test_action_clock_reports_post_fetch_dates_separately():
    from alpha_lake.providers import ths_probe as t
    rows = [{"ex_date_ms": 1452787200000, "dividend_per_share": 0, "per_share_bonus": .2},
            {"ex_date_ms": 1797523200000, "dividend_per_share": 1, "per_share_bonus": 0}]
    receipt = base.RawEnvelope.capture(provider="ths_financial", endpoint=t.ACTION, params={"thscode": "600519.SH"},
              fetched_at_utc="2026-12-12T12:00:00+00:00", http_status=200, business_code=0,
              row_count=2, payload={"code": 0, "data": {"item": rows}})
    summary = t.describe(receipt, rows, None)
    assert summary["window_events"] == summary["window_bonus_positive"] == 1
    assert summary["window_cash_positive"] == 0 and summary["fields"]["dividend_per_share"] == 1
    assert summary["post_fetch_ex_dates"] == ["2026-12-18"]

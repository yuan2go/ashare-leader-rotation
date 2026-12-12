"""Synthetic receipts and calendars only. No configured gateway or live catalogs."""

from datetime import date, datetime, time
from unittest.mock import MagicMock

import pyarrow as pa
import pytest

from alpha_lake import step5_fundamentals as f
from alpha_lake.config import Settings, SHANGHAI
from alpha_lake.step1b_source import Archive, EvidenceError


DAYS = tuple(map(date.fromisoformat, ("2022-10-28", "2022-10-31", "2022-11-01",
                                     "2022-12-30", "2023-01-03", "2023-01-04")))


def raw(ann, code="000001.SZ", flag="0", value=1.0):
    return [code, ann, "20220930", 2, value, 3, 4, 5, flag]


def project(tmp, rows):
    item = f.page("20220930")
    receipt = Archive(tmp).save(item, status="ok", fields=f.FIELDS, items=rows)
    return f.project("20220930", [(item, receipt)], DAYS)


def table(rows):
    return pa.Table.from_pylist(rows, schema=f.schema())


def test_next_open_visibility_and_revision_prefix(tmp_path):
    original = raw("20221028")
    update = raw("20221031", flag="1", value=99)
    before, _ = project(tmp_path / "old", [original])
    after, _ = project(tmp_path / "new", [original, update])
    base, extended = table(before["is"]), table(after["is"])
    assert extended.num_rows == 2
    assert f.as_of(extended, datetime(2022, 10, 31, 9, 29, tzinfo=SHANGHAI)).empty
    at = datetime(2022, 10, 31, 9, 30, tzinfo=SHANGHAI)
    assert f.as_of(base, at).equals(f.as_of(extended, at))
    assert f.as_of(extended, at).q_roe.tolist() == [1.]
    assert f.as_of(extended, date(2022, 11, 1)).q_roe.tolist() == [99.]
    with pytest.raises(EvidenceError, match="boundary"):
        f.as_of(extended, DAYS[-1])
    with pytest.raises(EvidenceError, match="Timezone"):
        f.as_of(extended, at.replace(tzinfo=None))


def test_bad_dates_bj_dedup_and_ambiguous_same_day(tmp_path):
    first = raw("20221029")
    rows = [first, first, raw("20221029", flag="1", value=4), raw("20221029", code="830000.BJ"),
            raw("20220229"), raw(None), raw("20220901"), raw("20261130")]
    groups, counts = project(tmp_path, rows)
    assert counts == {"raw": 8, "is": 2, "bj": 1, "duplicate": 1, "invalid_ann": 2,
                      "early_ann": 1, "after_window": 1}
    result = f.as_of(table(groups["is"]), DAYS[1])
    assert result.same_day_conflict.all() and result.q_roe.isna().all()
    assert result.q_profit_yoy.tolist() == [3] and result.source_versions.tolist() == [2]
    with pytest.raises(EvidenceError, match="Conflicting duplicate"):
        project(tmp_path / "conflict", [first, raw("20221029", value=4)])


def test_rename_follows_query_session_and_preserves_vendor_code(tmp_path):
    item = f.page("20180930")
    values = raw("20181030", code="001872.SZ")
    values[2] = "20180930"
    rec = Archive(tmp_path).save(item, status="ok", fields=f.FIELDS, items=[values])
    groups, _ = f.project("20180930", [(item, rec)], (date(2018, 10, 30), date(2018, 10, 31)))
    rows = table(groups["is"])
    assert rows["raw_ts_code"].to_pylist() == ["001872.SZ"]
    assert rows["ts_code"].to_pylist() == ["000022.SZ"]
    assert f.as_of(rows, date(2018, 12, 25)).ts_code.tolist() == ["000022.SZ"]
    assert f.as_of(rows, date(2018, 12, 26)).ts_code.tolist() == ["001872.SZ"]


def test_physical_isolation_and_seal(tmp_path):
    groups, _ = project(tmp_path / "raw", [raw("20221031"), raw("20221230", flag="1", value=999)])
    assert groups["oos"][0]["first_tradable_session"] == DAYS[4]
    roots = {scope: tmp_path / scope for scope in groups}
    ids = {}
    for scope, root in roots.items():
        data = {"20220930": table(groups[scope])}
        m = f.publish(root, scope, data)
        assert f.publish(root, scope, data) == m
        ids[scope] = m["snapshot_id"]
        assert m["files"][0]["rows"] == 1
        with pytest.raises(EvidenceError, match="boundary"):
            f.publish(tmp_path / "invalid", scope, {"20220930": table(groups["is"] + groups["oos"])})
    assert ids["is"] != ids["oos"]
    with pytest.raises(EvidenceError, match="identity"):
        f.read_is(ids["oos"], roots["oos"])
    # Breaking the synthetic external partition must not affect the IS reader.
    (roots["oos"] / "20220930.parquet").write_bytes(b"damaged")
    with pytest.raises(EvidenceError, match="hash"):
        f.verify(roots["oos"], "oos")
    assert f.read_is(ids["is"], roots["is"])["q_roe"].to_pylist() == [1.]
    (roots["is"] / "extra.parquet").write_bytes(b"extra")
    with pytest.raises(EvidenceError, match="Unexpected"):
        f.verify(roots["is"], "is")


def test_batch_budget_offline_resume_no_duplicate_attempts(tmp_path, monkeypatch):
    assert len(f.PERIODS) == 47 and f.PERIODS[0] == "20150331" and f.PERIODS[-1] == "20260930"
    settings = Settings(tmp_path, "test-only-credential")
    session = MagicMock()
    response = session.post.return_value.__enter__.return_value
    response.status_code = 200
    response.json.return_value = {"code": 0, "data": {"fields": list(f.FIELDS), "items": [raw("20221029")]}}
    for limit, interval in ((36, .35), (0, .35), (1, .34), (1, float("nan"))):
        with pytest.raises(EvidenceError):
            f.Batch(tmp_path, settings, limit, interval, session=session)
    b = f.Batch(tmp_path, settings, 1, session=session)
    item = f.page("20220930")
    first = b.get(item)
    with pytest.raises(f.BudgetStop, match="batch"):
        b.get(f.page("20220331"))
    resumed = f.Batch(tmp_path, settings, session=session)
    assert resumed.get(item) == first
    assert session.post.call_count == 1 and session.post.call_args.kwargs["allow_redirects"] is False
    assert all(settings.tushare_token.encode() not in p.read_bytes() for p in tmp_path.rglob("*.json"))
    monkeypatch.setattr(f, "MAX_TOTAL", 1)
    with pytest.raises(f.BudgetStop, match="total"):
        resumed.get(f.page("20220331"))
    assert session.post.call_count == 1


def test_offset_pagination_and_wrong_period_fail_closed(tmp_path):
    a = Archive(tmp_path)
    q = "20220930"
    a.save(f.page(q), status="ok", fields=f.FIELDS, items=[raw("20221029")], provider_has_more=True)
    with pytest.raises(EvidenceError, match="offset 1"):
        list(f.pages(q, a.get))
    a.save(f.page(q, 1), status="ok", fields=f.FIELDS, items=[raw("20221029")])
    with pytest.raises(EvidenceError, match="Repeated page"):
        list(f.pages(q, a.get))
    a.save(f.page("20220331"), status="ok", fields=f.FIELDS, items=[raw("20221029")])
    with pytest.raises(EvidenceError, match="Mismatched"):
        list(f.pages("20220331", a.get))


def test_split_version_at_page_boundary_uses_a_single_window(tmp_path):
    a = Archive(tmp_path)
    q = "20220930"
    first = raw("20221028", flag="0")
    second = raw("20221028", flag="1", value=8)
    a.save(f.page(q), status="ok", fields=f.FIELDS, items=[raw("20221028", code="000002.SZ"), first],
           provider_has_more=True)
    a.save(f.page(q, 2), status="ok", fields=f.FIELDS, items=[first, raw("20221028", code="000003.SZ")])
    parts = list(f.pages(q, a.get))
    with pytest.raises(EvidenceError, match="Unverified"):
        list(f.seam_receipts(q, parts, a.get))

    def capture(item):
        assert dict(item.args) == dict(period=q, offset="1", limit="2")
        return a.save(item, status="ok", fields=f.FIELDS, items=[second, first], provider_has_more=True)

    seams = list(f.seam_receipts(q, parts, capture))
    groups, counts = f.project(q, parts + seams, DAYS)
    assert counts == {"raw": 6, "is": 4, "duplicate": 2}
    assert {v["update_flag"] for v in groups["is"] if v["ts_code"] == "000001.SZ"} == {"0", "1"}


def test_nonstandard_codes_are_quarantined_without_guessing(tmp_path):
    rows = [raw("20221028", code=x) for x in ("833243!1.BJ", "A04018.SZ", "000001.SZ")]
    groups, counts = project(tmp_path, rows)
    assert counts == {"raw": 3, "bj": 1, "invalid_code": 1, "is": 1}
    assert groups["is"][0]["ts_code"] == "000001.SZ"


def test_probe_cells_align_with_header_even_when_periods_loaded_chronologically():
    sample = {"20161231": (10, True, {"q_roe": 6}), "20220331": (10, True, {"q_roe": 9})}
    assert f.probe_row(sample, "q_roe") == "|q_roe|9 (90.00%)|6 (60.00%)|"

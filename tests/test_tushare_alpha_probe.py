"""No live gateway, credentials or market tables in these tests."""

from collections import Counter
from types import SimpleNamespace

import pytest
import requests

from alpha_lake.providers import tushare_alpha_probe as p


class Clock:
    now = 1.0

    def read(self):
        return self.now

    def sleep(self, delay):
        self.now += delay * .8 if delay > .01 else delay


class Fake:
    def __init__(self, clock, body=None):
        self.body = body or {"code": 0, "data": {"fields": ["trade_date"], "items": [["20160115"]]}}
        self.clock, self.sends, self.ends, self.status_code = clock, [], [], 200

    def post(self, url, **kwargs):
        assert not kwargs["allow_redirects"]
        self.sends.append(self.clock.now)
        self.clock.now += 2.7
        if self.body == "timeout":
            raise requests.Timeout("not for logging")
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.clock.now += 1.1
        self.ends.append(self.clock.now)

    def json(self):
        return self.body


SETTINGS = SimpleNamespace(tushare_token="fixture-private", tushare_http_url="https://invalid.example")


def test_budget_plan_and_hard_limits(tmp_path):
    plan = list(p.plan())
    assert Counter(g for g, _, _ in plan) == p.LIMITS
    assert len(plan) == 32 and len({p.digest(task) for task in plan}) == 32
    assert [q["period"] for _, a, q in plan if a == "balancesheet_vip"] == ["20161231", "20260930"]
    j = p.Journal(tmp_path)
    j.counts["C"] = 8
    with pytest.raises(p.RateLimitError):
        j.check_budget("C")
    j.records = [None] * 35
    with pytest.raises(p.RateLimitError):
        j.check_budget("A")


def test_close_then_cooldown_prebook_and_replay(tmp_path):
    clock = Clock()
    fake = Fake(clock)
    j = p.Journal(tmp_path, clock=clock.read, sleep=clock.sleep)
    original = fake.post

    def checked(*args, **kwargs):
        assert len(list(j.log.glob("*.json"))) == len(fake.sends) + 1
        return original(*args, **kwargs)

    fake.post = checked
    for day in p.DATES[:2]:
        j.fetch("B", "top_list", {"trade_date": day}, fake, SETTINGS)
    assert fake.sends[1] - fake.ends[0] >= .6
    fresh = p.Journal(tmp_path, clock=clock.read, sleep=clock.sleep)
    fresh.fetch("B", "top_list", {"trade_date": p.DATES[0]}, None, None)
    assert fresh.audit()["send_ge_0.5"] == 1
    fresh.times[-1]["start"] = fresh.times[0]["end"] + .59
    with pytest.raises(ValueError, match="Timing"):
        fresh.audit()
    path = next(j.folder.glob("*.json"))
    path.write_bytes(path.read_bytes().replace(b"20160115", b"20160116"))
    with pytest.raises(ValueError):
        p.Journal(tmp_path)


def test_failed_attempt_counts_no_echo_or_retries(tmp_path):
    clock = Clock()
    j = p.Journal(tmp_path, clock=clock.read, sleep=clock.sleep)
    fake = Fake(clock, "timeout")
    assert j.fetch("B", "top_inst", {}, fake, SETTINGS) is None
    failure = clock.now
    fake.body = {"code": -2001, "msg": "权限 " + SETTINGS.tushare_token}
    receipt = j.fetch("B", "top_list", {}, fake, SETTINGS)
    assert receipt.business_code == -2001 and receipt.payload["status"] == "permission_denied"
    assert fake.sends[1] - failure >= .6
    fresh = p.Journal(tmp_path)
    assert fresh.fetch("B", "top_inst", {}, None, None) is None
    assert fresh.audit()["attempts"] == 2
    for path in j.folder.rglob("*"):
        if path.is_file():
            assert SETTINGS.tushare_token.encode() not in path.read_bytes()


def sample(api, params, *rows):
    fields = p.FIELDS[api].split()
    fake = Fake(Clock(), {"code": 0, "data": {"fields": fields, "items": [
        [row.get(k) for k in fields] for row in rows], "has_more": False}})
    receipt = p.decode(fake, api, p.arguments(api, params), SETTINGS.tushare_token)
    return p.describe(receipt, ({"000748.SZ": "2017-01-18"}, {"000022.SZ": "2018-12-26"}))


def test_industry_dates_are_not_disclosure_and_open_delisting():
    c = sample("index_classify", {"src": "SW2021"},
               dict(src="SW2021", level="L1", industry_code="110000", index_code="801010.SI"))
    assert c["invalid_codes"] == 0 and c["levels"] == {"L1": 1}
    s = sample("index_member_all", {"is_new": "Y"},
               dict(ts_code="000748.SZ", is_new="Y", in_date="19990318", out_date=""),
               dict(ts_code="000022.SZ", is_new="N", in_date="20160101", out_date="20150229"))
    assert s["pre_delisting"] == s["open_delisted"] == ["000748.SZ"]
    assert s["former_codes"] == ["000022.SZ"]
    assert s["query_mismatches"] == s["invalid_intervals"] == 1


@pytest.mark.parametrize("api,key", [("top_list", "l_sell"), ("top_inst", "side"),
                                     ("moneyflow", "net_mf_amount"), ("margin_detail", "rqye")])
def test_daily_anchor_and_coverage(api, key):
    row = {"ts_code": "000748.SZ", "trade_date": "20160115", key: 0}
    s = sample(api, {"trade_date": "20160115"}, row, {**row, key: None})
    assert s["coverage"][key] == .5 and s["first"] == "2016-01-15" and s["seen_000748"]
    assert s["unique_stocks"] == 1 and s["rows"] == 2 and not s["at_limit"]
    wrong = sample(api, {"trade_date": "20180615"}, row)
    assert wrong["anchor_mismatches"] == 1 and wrong["first"] is None


@pytest.mark.parametrize("api", ["cashflow_vip", "balancesheet_vip"])
def test_statement_clocks_page_boundary_and_revisions(api):
    row = {"ts_code": "000748.SZ", "ann_date": "20261025", "f_ann_date": "20261202",
           "end_date": "20260930", "comp_type": "1", "update_flag": "0"}
    s = sample(api, {"period": "20260930", "limit": "2"}, row, {**row, "ann_date": "20260230"})
    assert s["at_limit"] and s["invalid_clocks"] == 1 and s["after_window"] == 1
    assert s["after_delisting_rows"] == 2 and not s["pre_delisting"]
    assert s["disclosure_disagreements"] == 2 and s["repeated_stock_period_rows"] == 1
    assert p.summarize("D", [s])["verdict"] == "PARTIAL"


def test_interrupted_reservation_cannot_be_resent(tmp_path):
    j = p.Journal(tmp_path)
    j.log.mkdir(parents=True)
    j.reserve("A", "index_classify", {})
    with pytest.raises(FileNotFoundError):
        p.Journal(tmp_path)

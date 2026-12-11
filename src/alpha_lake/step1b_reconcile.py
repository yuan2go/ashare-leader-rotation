"""Compare January 2016 through the quarter reader using existing archived rows only."""

from collections import defaultdict
from datetime import date
import json

from .catalog import register_parquet_views
from .schemas import MONTHLY_PROXY
from .step1b import _local_path, acceptance, lake_plan
from .step1b_events import DATASET
from .step1b_source import Archive, EvidenceError, Receipt, chunk, compact, digest, vendor_day


class _ArchivedQuarterProjection(Archive):
    """An offline projection for reconciliation, never a receipt source for backfill."""

    def __init__(self, original: Archive, leaves):
        super().__init__(original.directory, original.token)
        grouped = defaultdict(dict)
        periods = set()
        for leaf in leaves:
            receipt = original.get(leaf.request)
            if receipt is None or not receipt.usable:
                raise EvidenceError("January reconciliation is missing an original event receipt")
            for row in receipt.rows("end_date"):
                period = vendor_day(row["end_date"])
                if period < date(2015, 12, 31) or (period.month, period.day) not in {(3, 31), (6, 30), (9, 30), (12, 31)}:
                    continue
                periods.add(period)
                grouped[leaf.api, period][digest(row)] = row
        self.periods = tuple(sorted(periods))
        self.projected = {}
        for period in self.periods:
            for api in DATASET:
                part = (chunk(api, end_date=compact(period)) if api == "disclosure_date"
                        else chunk(f"{api}_vip", period=compact(period)))
                rows = grouped[api, period].values()
                observed = {name for row in rows for name in row}
                fields = tuple(name for name in part.fields.split(",") if name in observed)
                items = tuple(tuple(row.get(key) for key in fields) for row in rows)
                self.projected[part.key] = Receipt(
                    "ok" if items else "empty", "offline_projection", False, digest(items), fields, items,
                )

    def get(self, item):
        return self.projected.get(item.key)


def compare_january(settings, archive: Archive) -> dict:
    first, last = date(2016, 1, 1), date(2016, 1, 31)
    baseline_path = _local_path(settings, settings.reports_dir / f"step1b_acceptance_{first}_{last}.json")
    baseline = json.loads(baseline_path.read_bytes())
    if baseline.get("status") != "accepted":
        raise EvidenceError("January baseline acceptance is unavailable")
    original_plan = lake_plan(archive, first, last, (), MONTHLY_PROXY)
    projection = _ArchivedQuarterProjection(archive, original_plan.event_leaves)
    plan = lake_plan(archive, first, last, (), MONTHLY_PROXY, periods=projection.periods, event_archive=projection)
    replay = acceptance(archive, plan, settings, first, last, (), event_archive=projection)
    if replay["status"] != "accepted":
        return {"passed": False, "blocking_issues": replay["blocking_issues"], "market_http_requests": 0}
    old_root = _local_path(settings, settings.root / baseline["snapshot"])
    new_root = _local_path(settings, settings.root / replay["snapshot"])
    events = {}
    with register_parquet_views(old_root) as old, register_parquet_views(new_root) as new:
        for name in DATASET.values():
            sql = f"SELECT * FROM {name} ORDER BY event_id, revision_seq"
            left, right = old.execute(sql).fetchall(), new.execute(sql).fetchall()
            old_rows = {(row[0], row[4]): row for row in left}
            new_rows = {(row[0], row[4]): row for row in right}
            events[name] = {"before": len(left), "after": len(right), "equal_rows": left == right,
                            "baseline_rows_unchanged": all(new_rows.get(key) == row for key, row in old_rows.items()),
                            "added_events": sorted(new_rows.keys() - old_rows.keys()),
                            "removed_events": sorted(old_rows.keys() - new_rows.keys())}
        correction = new.execute("""
            SELECT actual_disclosure_date, first_tradable_session, raw_sha256
            FROM events_disclosure WHERE event_id = 'financial:002099.SZ:2015-12-31'
        """).fetchone()
    before = baseline["duckdb_verification"]
    after = replay["duckdb_verification"]
    coverage = (before["sh_sz_active_bars"], before["sh_sz_bounded_bars"])
    expected_key = ("financial:002099.SZ:2015-12-31", date(2016, 1, 22).toordinal())
    revision_correction = (
        correction is not None and correction[:2] == (date(2016, 1, 22), date(2016, 1, 25))
        and events["events_disclosure"]["added_events"] == [expected_key]
    )
    equal = (coverage == (after["sh_sz_active_bars"], after["sh_sz_bounded_bars"])
             and all(event["equal_rows"] for event in events.values()))
    passed = (coverage == (51_078, 51_078) == (after["sh_sz_active_bars"], after["sh_sz_bounded_bars"])
              and all(events[name]["equal_rows"] for name in ("events_forecast", "events_express"))
              and events["events_disclosure"]["baseline_rows_unchanged"]
              and (events["events_disclosure"]["equal_rows"] or revision_correction))
    return {"passed": passed, "equal": equal, "market_http_requests": 0,
            "event_evidence": "quarter projection of original January date-window receipts",
            "periods": [day.isoformat() for day in projection.periods],
            "sh_sz_active_bars": after["sh_sz_active_bars"], "sh_sz_bounded_bars": after["sh_sz_bounded_bars"],
            "board_match_rate": replay["sh_sz_board_match_rate"], "events": events,
            "confirmed_disclosure_recovery": {"ts_code": "002099.SZ", "actual_date": "2016-01-22",
                                               "first_tradable_session": "2016-01-25", "raw_sha256": correction[2],
                                               "issuer_document": "https://static.cninfo.com.cn/finalpage/2016-01-22/1201932045.PDF"}
                                             if revision_correction else None,
            "baseline_snapshot_id": baseline["snapshot_id"], "replay_snapshot_id": replay["snapshot_id"],
            "unverified_code_change_candidates": sum(
                len(day.get("unverified_code_changes", [])) for day in replay["session_issues"]
            )}

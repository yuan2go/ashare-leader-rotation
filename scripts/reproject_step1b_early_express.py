"""Refresh older express columns offline without changing published non-express tables."""

from collections import defaultdict
from dataclasses import replace
from datetime import date
from pathlib import Path
import os
import shutil
from tempfile import TemporaryDirectory

import duckdb
import pyarrow as pa

from alpha_lake.catalog import create_snapshot_manifest, open_snapshot_views, verify_snapshot_manifest, write_partition
from alpha_lake.config import load_settings
from alpha_lake.schemas import DATASETS
from alpha_lake.step1b import _local_path, _write_report
from alpha_lake.step1b_backfill import EARLY_EXPRESS_PERIODS, _accepted_months, _calendar, _published
from alpha_lake.step1b_events import QuarterEvent, build_event_rows
from alpha_lake.step1b_source import Archive, EvidenceError, chunk, compact, digest, month_windows, vendor_day

from audit_step1b_history import DUCKDB_CONFIG, _express_stats


TABLE = "events_express"
FIELDS = {"n_income", "yoy_net_profit", "yoy_dedu_np"}
REFRESHED_COLUMNS = {"net_profit", "net_profit_yoy_pct", "yoy_net_profit", "raw_sha256"}


def _early_leaves(archive):
    leaves, sources = [], {}
    for period in EARLY_EXPRESS_PERIODS:
        root = chunk("express_vip", period=compact(period))
        explicit = replace(root, fields_override=root.fields)
        stored = archive.get(explicit)
        if (stored is None or not stored.usable or not stored.items or not FIELDS.issubset(stored.fields)
                or any(vendor_day(row["end_date"]) != period for row in stored.rows("end_date"))):
            raise EvidenceError(f"{period} lacks a complete full-field express receipt")
        sources[period.isoformat()] = stored.response_sha256
        leaves.append(QuarterEvent("express", period, explicit, verified_page=True))
    return leaves, sources


def _updated_rows(previous, replayed, lower):
    keys = DATASETS[TABLE].primary_key

    def by_key(rows):
        return {tuple(row[key] for key in keys): row for row in rows}

    early = by_key(row for row in previous if row["fiscal_period"] in EARLY_EXPRESS_PERIODS)
    new = by_key(replayed)
    if early.keys() != new.keys() or len(new) != len(replayed):
        raise EvidenceError(f"{lower:%Y-%m} refresh changes previously accepted express keys")
    for key, old in early.items():
        row = new[key]
        if any(value != row[col] for col, value in old.items() if col not in REFRESHED_COLUMNS):
            raise EvidenceError(f"{lower:%Y-%m} refresh changes a common field for {old['event_id']}")
        for col in ("net_profit", "net_profit_yoy_pct", "yoy_net_profit"):
            if old[col] is not None and row[col] != old[col]:
                raise EvidenceError(f"{lower:%Y-%m} refresh changes an observed {col} for {old['event_id']}")
    return sorted([*(row for row in previous if row["fiscal_period"] not in EARLY_EXPRESS_PERIODS),
                   *new.values()], key=lambda row: tuple(row[col] for col in keys))


def _reproject_month(settings, archive, leaves, sources, calendar, reference, lower, upper):
    original = _local_path(settings, settings.root / reference["snapshot"])
    with duckdb.connect(":memory:", config=DUCKDB_CONFIG) as db:
        _, manifest = open_snapshot_views(original, db)
        if manifest["snapshot_id"] != reference["snapshot_id"]:
            raise EvidenceError("Original monthly snapshot differs from its accepted manifest")
        members = defaultdict(dict)
        for day, index, code, weight in db.execute("""
            SELECT trade_date, index_code, con_code, weight FROM pit_index_members ORDER BY 1, 2, 3
        """).fetchall():
            members[day].setdefault(index, (None, {}))[1][code] = weight
        before = _express_stats(db)
        order = ", ".join(DATASETS[TABLE].primary_key)
        previous = (db.execute(f"SELECT * FROM {TABLE} ORDER BY {order}").to_arrow_table().to_pylist()
                    if before["rows"] else [])
    projected, issues, _ = build_event_rows(archive, leaves, members, calendar)
    if issues:
        raise EvidenceError(f"Early express reprojection blocked for {lower:%Y-%m}: {dict(issues)}")
    rows = _updated_rows(previous, projected[TABLE], lower)
    if previous == rows:
        return {**reference, "before": before, "after": before}
    identity = digest({"snapshot": manifest["snapshot_id"], "receipts": sources})
    root = original.parent / f"{lower}-{upper}-express-{identity[:16]}"
    if not root.exists():
        with TemporaryDirectory(prefix=".reproject-", dir=original.parent) as temp:
            candidate = Path(temp) / "snapshot"
            for entry in manifest["files"]:
                if entry["dataset"] == TABLE:
                    continue
                dest = candidate / entry["path"]
                dest.parent.mkdir(parents=True, exist_ok=True)
                try:
                    os.link(original / entry["path"], dest)
                except OSError:
                    shutil.copyfile(original / entry["path"], dest)
            contract = DATASETS[TABLE]
            partitions = defaultdict(list)
            for row in rows:
                announced = row[contract.date_field]
                partitions[(announced.year, announced.month)].append(row)
            for (year, month), partition_rows in sorted(partitions.items()):
                table = pa.Table.from_pylist(partition_rows, schema=contract.schema)
                write_partition(candidate, TABLE, {"year": f"{year:04d}", "month": f"{month:02d}"}, table)
            create_snapshot_manifest(candidate)
            candidate.rename(root)
    updated = verify_snapshot_manifest(root)
    others = lambda doc: [entry for entry in doc["files"] if entry["dataset"] != TABLE]
    if others(manifest) != others(updated):
        raise EvidenceError(f"{lower:%Y-%m} non-express Parquet files differ")
    with duckdb.connect(":memory:", config=DUCKDB_CONFIG) as db:
        open_snapshot_views(root, db)
        after = _express_stats(db)
    return {"snapshot": root.relative_to(settings.root).as_posix(), "snapshot_id": updated["snapshot_id"],
            "before": before, "after": after}


def main():
    settings = load_settings()
    # Reject partial history before changing any research projection.
    _accepted_months(settings, date(2019, 1, 1), date(2026, 11, 30))
    archive = Archive(_local_path(settings, settings.raw_root / "step1b" / "v1"))
    calendar = _calendar(archive)
    if not calendar:
        raise EvidenceError("No verified exchange calendar for early express reprojection")
    leaves, sources = _early_leaves(archive)
    years, months = {}, {}
    for year in (2016, 2017):
        first, last = date(year, 1, 1), date(year, 12, 31)
        references = _accepted_months(settings, first, last)
        results = []
        for reference, (lower, upper) in zip(references, month_windows(first, last), strict=True):
            reprojected = _reproject_month(settings, archive, leaves, sources, calendar, reference, lower, upper)
            results.append(reprojected)
            months[f"{lower:%Y-%m}"] = reprojected
        before = sum(result["before"]["derived"] for result in results)
        after = sum(result["after"]["derived"] for result in results)
        if after <= before:
            raise EvidenceError(f"{year} early express refresh did not increase valid derived growth coverage")
        years[str(year)] = _published(settings, f"{year}-express-refreshed", results) | {
            "before_derived_rows": before, "after_derived_rows": after,
        }
    _write_report(settings, "step1b_early_express_reprojection", {
        "source_sha256": sources, "months": months, "years": years, "offline_market_http_requests": 0,
    })
    print("2016 and 2017 express fields reprojected and non-express files verified, 0 market HTTP requests", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

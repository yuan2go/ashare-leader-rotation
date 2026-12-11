"""Keep legacy annual bases immutable while sealing verified trading limits."""

from datetime import date
import math
import os
from pathlib import Path
import shutil

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from alpha_lake.catalog import create_snapshot_manifest, write_partition
from alpha_lake.step1b import _local_path
from alpha_lake.step1b_daily import UNBOUNDED_SESSIONS
from alpha_lake.step1b_rule_boards import NO_BOARD_PAIRS
from alpha_lake.step1b_source import Archive, EvidenceError, daily_chunk, digest


PRICE_FIELDS = ("open", "high", "low", "close", "pre_close")
LIMIT_COLUMNS = {"up_limit": None, "down_limit": None, "limit_status": "unbounded", "limit_source": "exchange_notice"}
STATUS_COLUMNS = {"is_suspended_at_open": True}


def verify_legacy_limit_placeholders(settings, db):
    pairs = sorted(NO_BOARD_PAIRS)
    parameters = ", ".join(["(?, ?)"] * len(pairs))
    rows = db.execute(f"""
        SELECT l.trade_date, l.ts_code, l.limit_status, l.limit_source, b.is_suspended,
               b.open, b.high, b.low, b.close, b.pre_close
        FROM daily_stk_limit l LEFT JOIN raw_daily_bars b USING (trade_date, ts_code)
        WHERE (l.up_limit, l.down_limit) IN ({parameters})
        ORDER BY l.trade_date, l.ts_code
    """, [price for pair in pairs for price in pair]).fetchall()
    if not rows:
        return []
    archive = Archive(_local_path(settings, settings.raw_root / "step1b" / "v1"))
    proofs = []
    for day, code, status, source, suspended, *prices in rows:
        evidence = UNBOUNDED_SESSIONS.get((day, code), {})
        if (not evidence.get("legacy_catalog_placeholder") or not evidence["suspended_at_open"]
                or status != "bounded" or source != "official" or suspended is not False):
            raise EvidenceError(f"Unreviewed board-price placeholder for {code} on {day}")
        original = {}
        for api, field in (("daily", "daily_sha256"), ("stk_limit", "limit_sha256"), ("suspend_d", "suspension_sha256")):
            receipt = archive.get(daily_chunk(api, day))
            matches = [row for row in receipt.rows("ts_code") if row["ts_code"] == code] if receipt else []
            if len(matches) != 1 or digest(matches[0]) != evidence[field]:
                raise EvidenceError(f"Archived {api} evidence changed for {code} on {day}")
            original[api] = matches[0]
        if any(value is None or not math.isfinite(value) or value != original["daily"][field]
               for field, value in zip(PRICE_FIELDS, prices, strict=True)):
            raise EvidenceError(f"Legacy daily bar differs from its reviewed raw row for {code} on {day}")
        proofs.append(evidence)
    return proofs


def project_legacy_limit_rows(original: Path, manifest: dict, candidate: Path, evidence: list[dict]) -> Path:
    """Write a sealing input with exact limit and opening rows repaired."""
    keys_by_month = {}
    for proof in evidence:
        session = date.fromisoformat(proof["trade_date"])
        keys_by_month.setdefault((session.year, session.month), []).append((session, proof["ts_code"]))
    found = set()
    columns_by_table = {"daily_stk_limit": LIMIT_COLUMNS, "pit_st_status": STATUS_COLUMNS}
    for entry in manifest["files"]:
        dataset, relative = entry["dataset"], Path(entry["path"])
        source, target = original / relative, candidate / relative
        month = date.fromisoformat(entry["first_date"])
        keys = keys_by_month.get((month.year, month.month), [])
        if dataset not in columns_by_table or not keys:
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(source, target)
            except OSError:
                shutil.copyfile(source, target)
            continue
        table = pq.ParquetFile(source).read()
        matches = pa.array([False] * table.num_rows)
        for session, code in keys:
            mask = pc.and_(pc.equal(table["trade_date"], session), pc.equal(table["ts_code"], code))
            if pc.sum(mask.cast(pa.int64())).as_py() != 1:
                raise EvidenceError(f"Expected one {dataset} row for {code} on {session}")
            found.add((dataset, session, code))
            matches = pc.or_(matches, mask)
        for column, value in columns_by_table[dataset].items():
            field = table.schema.field(column)
            table = table.set_column(table.schema.get_field_index(column), field,
                                     pc.if_else(matches, pa.scalar(value, type=field.type), table[column]))
        write_partition(candidate, dataset, {"year": f"{month.year:04}", "month": f"{month.month:02}"},
                        table, filename=relative.name)
    if len(found) != len(evidence) * len(columns_by_table):
        raise EvidenceError("Legacy board and opening projections do not cover the same keys")
    create_snapshot_manifest(candidate)
    return candidate

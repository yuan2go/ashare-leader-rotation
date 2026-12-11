"""Parquet partitions and verified, in-memory DuckDB views."""

import hashlib
import json
import os
import re
import shutil
import stat
from datetime import UTC, date, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

import duckdb
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from .schemas import DATASETS, EXPRESS_NEW_FIELDS, validate_schema, validate_table

MANIFEST_NAME = "snapshot_manifest.json"
MANIFEST_VERSION = 1
PART_FILE = re.compile(r"[A-Za-z0-9_-]+\.parquet")


class SnapshotError(ValueError):
    """Snapshot files or manifest do not match the storage contract."""


def _linked(path: Path) -> bool:
    mount_point = getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", -1)
    return path.is_symlink() or getattr(path.lstat(), "st_reparse_tag", None) == mount_point


def _partition_path(dataset: str, partition: dict[str, str]) -> Path:
    contract = DATASETS[dataset]
    if set(partition) != set(contract.partition_keys):
        raise SnapshotError(f"Invalid partition keys for {dataset}")
    if contract.partition_keys == ("year", "month"):
        year, month = partition["year"], partition["month"]
        if not re.fullmatch(r"[0-9]{4}", year) or not re.fullmatch(r"0[1-9]|1[0-2]", month) or year == "0000":
            raise SnapshotError(f"Invalid year/month partition for {dataset}")
    elif not re.fullmatch(r"[A-Z]{2,12}", partition["exchange"]):
        raise SnapshotError(f"Invalid exchange partition for {dataset}")
    return Path(dataset, *(f"{key}={partition[key]}" for key in contract.partition_keys))


def _split_partition(relative: Path) -> tuple[str, dict[str, str]]:
    dataset, *directories, name = relative.parts
    if dataset not in DATASETS or not PART_FILE.fullmatch(name):
        raise SnapshotError(f"Unexpected lake path: {relative.as_posix()}")
    partition = dict(item.split("=", 1) for item in directories if "=" in item)
    if _partition_path(dataset, partition) != relative.parent:
        raise SnapshotError(f"Unexpected lake partition: {relative.as_posix()}")
    return dataset, partition


def _validate_partition(
    dataset: str, partition: dict[str, str], start: date | None, end: date | None, exchanges: set[str],
) -> None:
    if start is None or end is None:
        raise SnapshotError("An empty Parquet partition is not a usable snapshot input")
    if "year" in partition:
        expected = (int(partition["year"]), int(partition["month"]))
        if any((day.year, day.month) != expected for day in (start, end)):
            raise SnapshotError(f"Dates escape their partition in {dataset}")
    elif exchanges != {partition["exchange"]}:
        raise SnapshotError(f"Exchange data escapes its partition in {dataset}")


def _publish_new(destination: Path, writer) -> None:
    """Publish an already flushed file atomically without replacing an existing file."""
    with NamedTemporaryFile(dir=destination.parent, prefix=".pending-", delete=False) as temp:
        pending = Path(temp.name)
    try:
        writer(pending)
        with pending.open("r+b") as handle:
            os.fsync(handle.fileno())
        os.link(pending, destination)
    finally:
        pending.unlink(missing_ok=True)


def write_partition(
    root: Path, dataset: str, partition: dict[str, str], table: pa.Table, *, filename: str = "part-000.parquet",
) -> Path:
    """Write a new validated partition file. Parquet data contains no virtual keys."""
    validate_table(dataset, table)
    if not PART_FILE.fullmatch(filename):
        raise SnapshotError("Invalid Parquet part filename")
    relative = _partition_path(dataset, partition) / filename
    date_column = table[DATASETS[dataset].date_field]
    span = pc.min_max(date_column).as_py()
    exchanges = set(table["exchange"].unique().to_pylist()) if "exchange" in partition else set()
    _validate_partition(dataset, partition, span["min"], span["max"], exchanges)
    directory = Path(root)
    directory.mkdir(parents=True, exist_ok=True)
    for part in ("", *relative.parts[:-1]):
        directory /= part
        directory.mkdir(exist_ok=True)
        if _linked(directory):
            raise SnapshotError("Linked lake directories are forbidden")
    path = directory / filename
    _publish_new(path, lambda pending: pq.write_table(table, pending, compression="zstd"))
    return path


def _inventory(root: Path, through: date | None = None) -> dict[str, Path]:
    if not root.is_dir() or _linked(root):
        raise SnapshotError("The lake root must be a normal directory")
    found = {}
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            relative = path.relative_to(root)
            if through is not None and _is_later_partition(relative, through):
                continue
            if _linked(path):
                raise SnapshotError(f"Linked path in lake: {path.relative_to(root).as_posix()}")
            if path.is_dir():
                pending.append(path)
                continue
            if relative == Path(MANIFEST_NAME):
                continue
            if not path.is_file():
                raise SnapshotError(f"Non-regular lake file: {relative.as_posix()}")
            _split_partition(relative)
            found[relative.as_posix()] = path
    return found


def _describe(relative: str, path: Path, digest: str) -> dict:
    dataset, partition = _split_partition(Path(relative))
    info = pq.ParquetFile(path)
    validate_schema(dataset, info.schema_arrow, allow_legacy=True)
    date_field = DATASETS[dataset].date_field
    date_field_index = info.schema_arrow.get_field_index(date_field)
    min_dates, max_dates, exchanges = [], [], set()
    exchange_index = info.schema_arrow.get_field_index("exchange") if "exchange" in partition else None
    for group in range(info.metadata.num_row_groups):
        row_group = info.metadata.row_group(group)
        for index, lower, upper in ((date_field_index, min_dates, max_dates), (exchange_index, None, None)):
            if index is None or not row_group.num_rows:
                continue
            stats = row_group.column(index).statistics
            if stats is not None and stats.has_min_max and stats.null_count == 0:
                low, high = stats.min, stats.max
            else:
                column = info.read_row_group(group, columns=[info.schema_arrow.names[index]]).column(0)
                if column.null_count:
                    raise SnapshotError(f"Null partition evidence in {relative}")
                span = pc.min_max(column).as_py()
                low, high = span["min"], span["max"]
            if index == date_field_index:
                lower.append(low)
                upper.append(high)
            else:
                exchanges.update((low, high))
    earliest = min(min_dates, default=None)
    latest = max(max_dates, default=None)
    _validate_partition(dataset, partition, earliest, latest, exchanges)
    return {"path": relative, "dataset": dataset, "rows": info.metadata.num_rows,
            "first_date": earliest.isoformat(), "last_date": latest.isoformat(), "sha256": digest}


def _digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _manifest_id(payload: dict) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _sources(root: Path, files: list[dict]) -> dict[str, list[str]]:
    sources: dict[str, list[str]] = {}
    for entry in files:
        sources.setdefault(entry["dataset"], []).append(str((root / entry["path"]).resolve()))
    return sources


def _read_dataset(connection, dataset: str, paths: list[str]):
    is_express = dataset == "events_express"
    rows = connection.read_parquet(paths, hive_partitioning=False, union_by_name=is_express)
    if is_express:
        missing = set(EXPRESS_NEW_FIELDS) - set(rows.columns)
        projection = [
            f"CAST(NULL AS DOUBLE) AS {name}" if name in missing else name
            for name in DATASETS[dataset].schema.names
        ]
        rows = rows.project(", ".join(projection))
    return rows


def _validate_snapshot_keys(root: Path, files: list[dict]) -> None:
    with duckdb.connect(":memory:") as query:
        for dataset, paths in _sources(root, files).items():
            fields = DATASETS[dataset].schema
            required = " OR ".join(f'"{field.name}" IS NULL' for field in fields if not field.nullable)
            keys = ", ".join(f'"{name}"' for name in DATASETS[dataset].primary_key)
            _read_dataset(query, dataset, paths).create_view("parts", replace=True)
            if query.execute(f"SELECT 1 FROM parts WHERE {required} LIMIT 1").fetchone():
                raise SnapshotError(f"Null in a required field in {dataset}")
            if query.execute(f"SELECT 1 FROM parts GROUP BY {keys} HAVING COUNT(*) > 1 LIMIT 1").fetchone():
                raise SnapshotError(f"Duplicate primary key across Parquet files in {dataset}")


def create_snapshot_manifest(root: Path) -> dict:
    root = Path(root)
    inventory = _inventory(root)
    if not inventory:
        raise SnapshotError("No Parquet files to snapshot")
    files = [_describe(name, path, _digest(path)) for name, path in sorted(inventory.items())]
    _validate_snapshot_keys(root, files)
    payload = {"format_version": MANIFEST_VERSION, "created_at": datetime.now(UTC).isoformat(), "files": files}
    manifest = {"snapshot_id": _manifest_id(payload), **payload}
    _validate_manifest(root, manifest)
    _publish_new(root / MANIFEST_NAME, lambda pending: pending.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n",
    ))
    return manifest


def _validate_manifest(root: Path, manifest: dict, through: date | None = None) -> None:
    if not isinstance(manifest, dict) or set(manifest) != {"snapshot_id", "format_version", "created_at", "files"}:
        raise SnapshotError("Malformed snapshot manifest")
    head = {key: value for key, value in manifest.items() if key != "snapshot_id"}
    if manifest["format_version"] != MANIFEST_VERSION or manifest["snapshot_id"] != _manifest_id(head):
        raise SnapshotError("Snapshot manifest identity mismatch")
    try:
        created = datetime.fromisoformat(manifest["created_at"])
    except (TypeError, ValueError) as exc:
        raise SnapshotError("Invalid snapshot creation clock") from exc
    if created.tzinfo is None or created.utcoffset() != UTC.utcoffset(created):
        raise SnapshotError("Snapshot creation clock must be UTC")
    entries = manifest["files"]
    if not isinstance(entries, list) or not entries or any(not isinstance(row, dict) for row in entries):
        raise SnapshotError("Snapshot file list is malformed")
    names = [row.get("path") for row in entries]
    if any(not isinstance(name, str) for name in names) or names != sorted(set(names)):
        raise SnapshotError("Snapshot paths must be unique and sorted")
    if through is not None:
        entries = [row for row in entries if _partition_in_scope(row["path"], through)]
        names = [row["path"] for row in entries]
    inventory = _inventory(root, through)
    if set(names) != inventory.keys():
        missing = sorted(set(names) - inventory.keys())
        extra = sorted(inventory.keys() - set(names))
        raise SnapshotError(f"Snapshot file set differs (missing={missing}; extra={extra})")
    for row in entries:
        name = row["path"]
        path = inventory[name]
        digest = _digest(path)
        if digest != row.get("sha256"):
            raise SnapshotError(f"Snapshot SHA-256 mismatch: {name}")
        if _describe(name, path, digest) != row:
            raise SnapshotError(f"Snapshot metadata mismatch: {name}")


def verify_snapshot_manifest(root: Path, *, through: date | None = None) -> dict:
    root = Path(root)
    path = root / MANIFEST_NAME
    try:
        if _linked(path):
            raise SnapshotError("Snapshot manifest cannot be a linked file")
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SnapshotError("Snapshot manifest cannot be read") from exc
    _validate_manifest(root, manifest, through)
    if through is not None:
        manifest["files"] = [
            row for row in manifest["files"] if _partition_in_scope(row["path"], through)
        ]
    return manifest


def _partition_in_scope(relative: str, through: date) -> bool:
    path = Path(relative)
    _split_partition(path)
    return not _is_later_partition(path, through)


def _is_later_partition(relative: Path, through: date) -> bool:
    parts = relative.parts
    if len(parts) < 2 or not re.fullmatch(r"year=[0-9]{4}", parts[1]):
        return False
    year = int(parts[1][5:])
    if year != through.year:
        return year > through.year
    return len(parts) >= 3 and bool(re.fullmatch(r"month=[0-9]{2}", parts[2])) and int(parts[2][6:]) > through.month


def register_parquet_views(root: Path, connection: duckdb.DuckDBPyConnection | None = None) -> duckdb.DuckDBPyConnection:
    """Expose each verified dataset as a non-updatable DuckDB view, without copying rows."""
    return open_snapshot_views(root, connection)[0]


def open_snapshot_views(
    root: Path, connection: duckdb.DuckDBPyConnection | None = None, *, through: date | None = None,
) -> tuple[duckdb.DuckDBPyConnection, dict]:
    """Return the connection and verified files. Later partitions are never opened when bounded."""
    root = Path(root)
    manifest = verify_snapshot_manifest(root, through=through)
    sources = _sources(root, manifest["files"])
    owned = connection is None
    connection = duckdb.connect(":memory:") if owned else connection
    try:
        connection.execute("SET TimeZone = 'Asia/Shanghai'")
        connection.execute("BEGIN TRANSACTION")
        try:
            for dataset, paths in sources.items():
                view = _read_dataset(connection, dataset, paths)
                if through is not None:
                    view = view.filter(f"{DATASETS[dataset].date_field} <= DATE '{through.isoformat()}'")
                view.create_view(dataset, replace=False)
            if {"trading_sessions", "instruments_all", "daily_basic", "pit_st_status"} <= sources.keys():
                connection.execute("""
                    CREATE VIEW v_rule_mid_small_universe AS
                    WITH calendar AS (
                        SELECT trade_date, in_snapshot_window,
                               lag(trade_date, 120) OVER (ORDER BY trade_date) AS listing_cutoff
                        FROM trading_sessions
                    ), previous_month AS (
                        SELECT date_trunc('month', trade_date) + INTERVAL '1 month' AS use_month,
                               max(trade_date) AS market_cap_date
                        FROM trading_sessions GROUP BY 1
                    ), ranked AS (
                        SELECT b.trade_date AS market_cap_date, b.ts_code, b.total_mv,
                               row_number() OVER (
                                   PARTITION BY b.trade_date ORDER BY b.total_mv DESC, b.ts_code
                               ) AS market_cap_rank
                        FROM daily_basic b JOIN previous_month p ON p.market_cap_date = b.trade_date
                        WHERE b.total_mv > 0 AND right(b.ts_code, 3) IN ('.SH', '.SZ')
                    )
                    SELECT c.trade_date, r.ts_code, r.market_cap_date, r.total_mv, r.market_cap_rank
                    FROM calendar c
                    JOIN previous_month p ON p.use_month = date_trunc('month', c.trade_date)
                    JOIN ranked r ON r.market_cap_date = p.market_cap_date
                    JOIN instruments_all i ON i.ts_code = r.ts_code AND i.list_date <= c.listing_cutoff
                        AND (i.delist_date IS NULL OR c.trade_date < i.delist_date)
                        AND (i.code_valid_from IS NULL OR i.code_valid_from <= c.trade_date)
                        AND (i.code_valid_through IS NULL OR c.trade_date <= i.code_valid_through)
                    JOIN pit_st_status s ON s.ts_code = r.ts_code AND s.trade_date = c.trade_date
                        AND NOT s.is_st AND NOT s.is_suspended_at_open
                    WHERE c.in_snapshot_window AND r.market_cap_rank BETWEEN 301 AND 1800
                """)
            connection.execute("COMMIT")
        except Exception:
            connection.execute("ROLLBACK")
            raise
    except Exception:
        if owned:
            connection.close()
        raise
    return connection, manifest


def _protect_physical_snapshot(root: Path, manifest: dict) -> None:
    write_bits = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
    for relative in [MANIFEST_NAME, *(entry["path"] for entry in manifest["files"])]:
        path = root / relative
        metadata = path.stat()
        if metadata.st_nlink != 1:
            raise SnapshotError("A physically isolated snapshot file shares storage with another catalog")
        path.chmod(stat.S_IMODE(metadata.st_mode) & ~write_bits)


def combine_snapshots(destination: Path, roots: list[Path], *, physical_copy: bool = False,
                      instrument_as_of: date | None = None) -> dict:
    """Build a verified catalog from immutable month or year snapshots."""
    if not roots:
        raise SnapshotError("A combined snapshot needs at least one verified input")
    groups = {}
    for root in roots:
        manifest = verify_snapshot_manifest(root)
        for entry in manifest["files"]:
            relative = Path(entry["path"])
            group = groups.setdefault(relative.parent, {})
            group.setdefault(entry["sha256"], root / relative)
    if destination.exists():
        manifest = verify_snapshot_manifest(destination)
        if physical_copy:
            _protect_physical_snapshot(destination, manifest)
        return manifest
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".combined-", dir=destination.parent) as temporary:
        candidate = Path(temporary) / "snapshot"
        with duckdb.connect(":memory:") as db:
            for partition, sources in sorted(groups.items()):
                paths = list(sources.values())
                dataset, keys = _split_partition(partition / "part-000.parquet")
                dated_instruments = dataset == "instruments_all" and instrument_as_of is not None
                if len(paths) == 1 and not dated_instruments:
                    output = candidate / partition / "part-000.parquet"
                    output.parent.mkdir(parents=True, exist_ok=True)
                    if physical_copy:
                        shutil.copyfile(paths[0], output)
                    else:
                        try:
                            os.link(paths[0], output)
                        except OSError:
                            shutil.copyfile(paths[0], output)
                    continue
                _read_dataset(db, dataset, [str(path) for path in paths]).create_view("parts", replace=True)
                if dated_instruments:
                    table = db.execute("""
                        WITH scope AS (SELECT ?::DATE AS cutoff)
                        SELECT DISTINCT parts.* REPLACE (
                            CASE WHEN list_status = 'D' AND delist_date > cutoff THEN 'L' ELSE list_status END AS list_status,
                            CASE WHEN delist_date <= cutoff THEN delist_date END AS delist_date,
                            CASE WHEN code_valid_through <= cutoff THEN code_valid_through END AS code_valid_through,
                            CASE WHEN code_valid_through > cutoff THEN NULL ELSE code_change_source_ref END
                                AS code_change_source_ref
                        )
                        FROM parts CROSS JOIN scope
                        WHERE list_date <= cutoff AND coalesce(code_valid_from, list_date) <= cutoff
                        ORDER BY ts_code
                    """, (instrument_as_of,)).to_arrow_table()
                else:
                    sql = ("SELECT trade_date, bool_or(in_snapshot_window) AS in_snapshot_window FROM parts "
                           "GROUP BY trade_date ORDER BY trade_date" if dataset == "trading_sessions" else
                           "SELECT DISTINCT * FROM parts ORDER BY " + ", ".join(DATASETS[dataset].primary_key))
                    table = db.execute(sql).to_arrow_table()
                if table.num_rows:
                    write_partition(candidate, dataset, keys, table.cast(DATASETS[dataset].schema))
        create_snapshot_manifest(candidate)
        manifest = verify_snapshot_manifest(candidate)
        candidate.rename(destination)
        if physical_copy:
            _protect_physical_snapshot(destination, manifest)
    return manifest

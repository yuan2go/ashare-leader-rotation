"""Publish auxiliary Arrow tables by their first admissible Shanghai session."""

from bisect import bisect_right
from datetime import date, datetime, time
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from ..config import PROJECT_ROOT, SHANGHAI
from ..providers.base import NAME, canonical, digest

CUTOFF = date(2022, 12, 31)
END = date(2026, 11, 30)
MANIFEST = "snapshot_manifest.json"
PART = "part-000.parquet"
FORMAT = "alpha_lake.sidecar.v1"
SESSION = "first_tradable_session"
PRECISION = "ts_precision"
STAMP = "first_tradable_at"
POST_CLOSE = "post_close_1730"


def check(valid, detail):
    if not valid:
        raise ValueError(detail)


def plain_path(path):
    path = Path(path).absolute()
    check(path == path.resolve() and not path.is_symlink(), "Linked or redirected sidecar path")
    return path


def post_close_1730(day, sessions):
    """Input is the dated 17:30 release. Never guess the next session from weekdays."""
    check(type(day) is date, "Expected a local publication date")
    index = bisect_right(sessions, day)
    check(index < len(sessions), "Calendar lacks the next trading session")
    return datetime.combine(sessions[index], time(9, 30), SHANGHAI)


def _clock_columns(table):
    check(len({n.lower() for n in table.column_names}) == table.num_columns, "Ambiguous column names")
    check({SESSION, PRECISION} <= set(table.column_names), "Explicit admission clocks required")
    days, precision = table[SESSION], table[PRECISION]
    check(pa.types.is_date(days.type) and not days.null_count, "Expected non-null session dates")
    check((pa.types.is_string(precision.type) or pa.types.is_large_string(precision.type))
          and not precision.null_count and all(x and x.strip() == x for x in pc.unique(precision).to_pylist()),
          "Expected nonblank ts_precision")
    return days.to_pylist(), precision.to_pylist()


def _validate_clock(table, sessions=None):
    days, precision = _clock_columns(table)
    if sessions is not None:
        check(set(days).issubset(sessions), "Not an exchange session")
    if STAMP in table.column_names:
        stamp = table[STAMP]
        check(pa.types.is_timestamp(stamp.type) and stamp.type.tz == "Asia/Shanghai" and not stamp.null_count,
              "Expected explicit Shanghai admission timestamps")
        stamps = stamp.to_pylist()
        check(all(dt.date() == d for d, dt in zip(days, stamps)), "Admission day mismatch")
    if POST_CLOSE in precision:
        check("trade_date" in table.column_names and STAMP in table.column_names, "Missing post-close evidence")
        for source, day, at, kind in zip(table["trade_date"].to_pylist(), days, stamps, precision, strict=True):
            if kind == POST_CLOSE:
                check(type(source) is date and source < day and at.time() == time(9, 30), "Post-close leakage")
                if sessions is not None:
                    check(at == post_close_1730(source, sessions), "Incorrect next-open clock")


def validate_dates(table, scope):
    """Inspect physical columns, independently of filenames and claimed manifest extrema."""
    check(scope in ("is", "oos"), "Unknown scope")
    _validate_clock(table)
    cap = CUTOFF if scope == "is" else END
    for field in table.schema:
        kind = field.type
        values = table[field.name]
        if pa.types.is_dictionary(kind):
            kind = kind.value_type
            values = pc.cast(values, kind)
        if pa.types.is_date(kind):
            last = pc.max(values).as_py()
        elif pa.types.is_timestamp(kind):
            latest = pc.max(values).as_py()
            if latest and latest.tzinfo:
                latest = latest.astimezone(SHANGHAI)
            last = latest.date() if latest else None
        elif pa.types.is_nested(kind):
            raise ValueError("Flatten nested fields before admission")
        elif pa.types.is_string(kind) or pa.types.is_large_string(kind) or pa.types.is_integer(kind):
            # Numeric amounts can resemble YYYYMMDD, so use date semantics for integers.
            if pa.types.is_integer(kind) and not re.search(r"date|day|session|time|日期|时间|日$", field.name, re.I):
                continue
            text = pc.cast(values, pa.string())
            matches = pc.match_substring_regex(text, r"^\s*(?:19|20)\d\d[-/]?\d\d[-/]?\d\d(?:[ T]|$)")
            last = None
            for item in pc.unique(pc.filter(text, matches)).to_pylist():
                raw = re.split("[ T]", item.strip())[0].replace("/", "-")
                try:
                    candidate = date.fromisoformat(raw)
                except ValueError:
                    if re.search(r"date|day|session|time|日期|时间|日$", field.name, re.I):
                        raise ValueError("Malformed vendor date") from None
                    continue
                check(candidate <= cap, "Future date in sidecar")
        else:
            last = None
        check(last is None or last <= cap, "Future date in sidecar")
    if scope == "oos" and table.num_rows:
        check(pc.min(table[SESSION]).as_py() > CUTOFF, "IS admission in later sidecar")


def metadata(path, table, scope):
    validate_dates(table, scope)
    limits = pc.min_max(table[SESSION]).as_py()
    with path.open("rb") as stream:
        checksum = sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return {"path": PART, "rows": table.num_rows, "sha256": checksum.hexdigest(),
            "first_session": str(limits["min"]) if limits["min"] else None,
            "last_session": str(limits["max"]) if limits["max"] else None}


def verify(root, scope="is", expected_id=None):
    root = plain_path(root)
    check({p.name for p in root.iterdir()} == {PART, MANIFEST}, "Unexpected sidecar inventory")
    manifest, part = plain_path(root / MANIFEST), plain_path(root / PART)
    check(all(p.is_file() and p.stat().st_nlink == 1 for p in (manifest, part)), "Shared sidecar storage")
    payload = json.loads(manifest.read_bytes())
    seal = payload.pop("snapshot_id", None)
    check(seal == digest(payload) and (expected_id is None or expected_id == seal), "Sidecar identity mismatch")
    check(payload.get("format") == FORMAT and payload.get("scope") == scope
          and payload.get("timezone") == "Asia/Shanghai" and NAME.fullmatch(payload["dataset"]),
          "Wrong sidecar type or scope")
    table = pq.ParquetFile(part).read()
    check(payload["files"] == [metadata(part, table, scope)], "Sidecar evidence mismatch")
    return {**payload, "snapshot_id": seal}


class SidecarBuilder:
    """One table per named sidecar. Build both physically separate releases without overwrites."""

    def __init__(self, root, dataset, trading_calendar):
        check(NAME.fullmatch(dataset) and not dataset.startswith(("step1b_catalogs", "step5_fundamentals")),
              "Invalid or reserved dataset")
        self.root = plain_path(root)
        lake = PROJECT_ROOT / "data/lake"
        if self.root.is_relative_to(lake):
            parts = self.root.relative_to(lake).parts
            check(not parts or not parts[0].startswith(("step1b_catalogs", "step5_fundamentals")),
                  "Reserved catalog")
        self.dataset = dataset
        self.sessions = tuple(trading_calendar)
        check(self.sessions and all(type(d) is date for d in self.sessions)
              and tuple(sorted(set(self.sessions))) == self.sessions, "Sorted exchange sessions required")

    def prepare_post_close(self, table):
        check(not {SESSION, STAMP, PRECISION}.intersection(table.column_names), "Refusing to overwrite clocks")
        check("trade_date" in table.column_names, "Missing trade_date")
        opening = [post_close_1730(d, self.sessions) for d in table["trade_date"].to_pylist()]
        table = table.append_column(SESSION, pa.array([v.date() for v in opening], type=pa.date32()))
        table = table.append_column(STAMP, pa.array(opening, type=pa.timestamp("us", tz="Asia/Shanghai")))
        return table.append_column(PRECISION, pa.array([POST_CLOSE] * len(opening), type=pa.string()))

    def path(self, scope):
        check(scope in ("is", "oos"), "Unknown scope")
        return self.root / f"{self.dataset}_{scope}"

    def build(self, table):
        _validate_clock(table, self.sessions)
        check(table.num_rows and pc.max(table[SESSION]).as_py() <= END, "Empty or out-of-range sidecar")
        earlier = pc.less_equal(table[SESSION], CUTOFF)
        self.root.mkdir(parents=True, exist_ok=True)
        seals = {}
        with TemporaryDirectory(dir=self.root, prefix=".sidecar-") as staging:
            for scope, mask in (("is", earlier), ("oos", pc.invert(earlier))):
                directory = Path(staging) / scope
                directory.mkdir()
                split = table.filter(mask).combine_chunks().replace_schema_metadata(None)
                path = directory / PART
                pq.write_table(split, path, compression="zstd")
                head = {"format": FORMAT, "dataset": self.dataset, "scope": scope,
                        "timezone": "Asia/Shanghai", "files": [metadata(path, split, scope)]}
                seal = digest(head)
                (directory / MANIFEST).write_bytes(canonical({**head, "snapshot_id": seal}) + b"\n")
                seals[scope] = verify(directory, scope, seal)
                dest = plain_path(self.path(scope))
                if dest.exists():
                    verify(dest, scope, seal)
            for scope, receipt in seals.items():
                dest = self.path(scope)
                if not dest.exists():
                    (Path(staging) / scope).rename(dest)
                verify(dest, scope, receipt["snapshot_id"])
        return seals

"""Verified local IS views, including the original Step 5A financial sidecar."""

from datetime import date
import json
from pathlib import Path
import re

import duckdb

from . import step5_fundamentals as financial
from .catalog import MANIFEST_NAME, open_snapshot_views
from .config import PROJECT_ROOT
from .sidecars import builder

MARKET = PROJECT_ROOT / "data/lake/step1b_catalogs/2016-01-01-2022-12-31-0c4932fcbede084b"
MARKET_ID = "c9f3b0450a302500d2fa3b5507ebc5e72525df89d0b7b9925cbc79761f3d589c"
FINANCE = PROJECT_ROOT / "data/lake/step5_fundamentals_is"
FINANCE_ID = "43b5c5dd6673da470d915f900be30227aa48a3024ae2080a560388881e1a7f16"


def _admit(path):
    # Lexical rejection precedes stat, resolve, listing or opening the target.
    target = Path(path).absolute()
    text = str(target).casefold()
    if ("oos" in text or "2023-01-01-2026-11-30-" in text or ".." in target.parts
            or any(c in text for c in "*?[]")):
        raise ValueError("Path forbidden in is-only mode")
    return builder.plain_path(target)


def _sidecar(root, expected_id):
    manifest = _admit(root / MANIFEST_NAME)
    head = json.loads(manifest.read_bytes())
    if head.get("scope") != "is":
        raise ValueError("Non-IS sidecar scope")
    if root == FINANCE:
        if expected_id is not None and expected_id != FINANCE_ID:
            raise ValueError("Wrong financial identity")
        expected_id = FINANCE_ID
    if head.get("format") == builder.FORMAT:
        return builder.verify(root, "is", expected_id)
    if head.get("source") == financial.API:
        return financial.verify(root, "is", expected_id)
    raise ValueError("Unrecognized sidecar contract")


class CatalogBundle:
    """One short-lived in-memory database with non-updatable views and a file allowlist."""

    def __init__(self, market_root=MARKET, sidecars=None, *, mode="is-only", market_id=None, sidecar_ids=None):
        if mode != "is-only":
            raise ValueError("This reader is restricted to is-only")
        self.mode = mode
        self.market_root = _admit(market_root)
        if self.market_root == MARKET and market_id not in (None, MARKET_ID):
            raise ValueError("Wrong market identity")
        self.market_id = MARKET_ID if self.market_root == MARKET else market_id
        self.sidecars = {}
        self.expected = dict(sidecar_ids or {})
        self.manifests = {}
        self._db = None
        for name, path in (sidecars or {}).items():
            self.register(name, path)

    def register(self, name, path, expected_id=None):
        if (self._db is not None or not re.fullmatch(r"[a-z][a-z0-9_]*", name)
                or name in self.sidecars or name == "market"):
            raise ValueError("Cannot register sidecar name")
        self.sidecars[name] = _admit(path)
        if expected_id is not None:
            self.expected[name] = expected_id
        return self

    def open(self):
        if self.mode != "is-only" or self._db is not None or self.expected.keys() - self.sidecars.keys():
            raise ValueError("Invalid bundle state")
        market = _admit(self.market_root)
        selected = {name: _admit(path) for name, path in self.sidecars.items()}
        manifests = {name: _sidecar(path, self.expected.get(name)) for name, path in selected.items()}
        head = json.loads(_admit(market / MANIFEST_NAME).read_bytes())
        if (self.market_id and head.get("snapshot_id") != self.market_id) or any(
                date.fromisoformat(f["last_date"]) > builder.CUTOFF for f in head["files"]):
            raise ValueError("Market identity or scope mismatch")
        db = duckdb.connect(":memory:", config={"threads": 2, "autoinstall_known_extensions": False,
                                               "autoload_known_extensions": False})
        try:
            _, verified = open_snapshot_views(market, db, through=builder.CUTOFF)
            if verified != head:
                raise ValueError("Market partition set changed")
            allowed = [str(market / f["path"]) for f in verified["files"]]
            for name, path in selected.items():
                paths = [str(path / f["path"]) for f in manifests[name]["files"]]
                db.read_parquet(paths, hive_partitioning=False).create_view(name, replace=False)
                allowed.extend(paths)
            db.execute("SET allowed_paths = ?", [allowed])
            db.execute("SET enable_external_access = false")
            db.execute("SET lock_configuration = true")
        except Exception:
            db.close()
            raise
        self.manifests = {"market": verified, **manifests}
        self._db = db
        return db

    def close(self):
        if self._db is not None:
            self._db.close()
            self._db = None

    def __enter__(self):
        return self.open()

    def __exit__(self, *exc):
        self.close()

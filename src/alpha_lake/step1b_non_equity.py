"""Allow only independently identified non-equity references in bulk name history."""

import json
from pathlib import Path
import re

from .step1b_source import CODE, EvidenceError, digest


def _load() -> dict[str, dict]:
    path = Path(__file__).with_name("verified_non_equity_names.json")
    entries = {}
    for row in json.loads(path.read_bytes()):
        code = row["ts_code"]
        if (code in entries or CODE.fullmatch(code) or not row["name"].strip()
                or not all(re.fullmatch(r"[0-9a-f]{64}", row[key]) for key in ("raw_sha256", "response_sha256"))
                or not row["source_ref"].startswith("https://")):
            raise EvidenceError("Invalid verified non-equity name reference")
        entries[code] = row
    return entries


NON_EQUITY_NAMES = _load()


def verified_non_equity_name(row, response_sha256):
    entry = NON_EQUITY_NAMES.get(row["ts_code"]) if isinstance(row["ts_code"], str) else None
    if entry and entry["raw_sha256"] == digest(row) and entry["response_sha256"] == response_sha256:
        return entry
    return None

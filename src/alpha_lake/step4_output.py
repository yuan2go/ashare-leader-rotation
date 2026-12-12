"""Preserve the first run and compare subsequent runs byte for byte."""

from hashlib import sha256

from .backtest import protocol as p
from .step3b import require


def write_json(path, data):
    return publish(path, p.json_bytes(data))


def publish(path, raw):
    """Fresh output or an identical reproduction. Never overwrite prior evidence."""
    require(path.resolve() == path, "Redirected output")
    if path.exists():
        require(path.read_bytes() == raw, f"Reproduction differs from {path.name}")
    else:
        with path.open("xb") as out:
            out.write(raw)
    return sha256(raw).hexdigest()

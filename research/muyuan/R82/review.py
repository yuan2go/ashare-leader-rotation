"""Produce a local, self-contained viewer from the derived summaries."""

import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parent


def rows(name):
    with (root / "report" / (name + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


data = {
    "scores": rows("summary"),
    "cash": rows("attribution"),
    "episodes": [x for x in rows("events") if x["code"] == "002714"],
}
page = (
    (root / "review.html.in")
    .read_text(encoding="utf8")
    .replace(
        "/*DATA*/",
        json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace(
            "<", r"\u003c"
        ),
    )
)
(root / "review.html").write_text(page, encoding="utf8", newline="\n")

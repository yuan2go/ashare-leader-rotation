"""Embed only derived audit rows. Open review.html directly, without a server."""

import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parent


def rows(table):
    with (root / "report" / f"{table}.csv").open(encoding="utf8") as f:
        return list(csv.DictReader(f))


data = {
    "dd": rows("drawdowns"),
    "book": [
        x
        for x in rows("accounts")
        if x["period"] == "main" and x["capital"] == "450000"
    ],
    "match": [
        x
        for x in rows("matched")
        if x["period"] == "main" and x["section"] == "all" and x["projection"] == "hv"
    ],
    "nominal": rows("nominal"),
}
page = (root / "review.html.in").read_text(encoding="utf8")
(root / "review.html").write_text(
    page.replace(
        "/*DATA*/",
        json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
            "<", r"\u003c"
        ),
    ),
    encoding="utf8",
    newline="\n",
)

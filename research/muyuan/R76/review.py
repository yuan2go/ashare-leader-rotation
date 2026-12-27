"""Portable review, generated from the derived R76 CSV tables."""

import csv
import json
from pathlib import Path

here = Path(__file__).resolve().parent


def read(name):
    with (here / "report" / f"{name}.csv").open() as stream:
        return list(csv.DictReader(stream))


def build():
    cases = read("decisions_extended")
    days = read("days")
    for z in cases:
        z["days"] = [x for x in days if x["origin"] == z["origin"]]
    choices = [z for z in read("matched_count") if z["scope"] == "T"]
    data = json.dumps([cases, choices], ensure_ascii=False, separators=(",", ":"))
    assert "</" not in data
    (here / "review.html").write_text(
        (here / "review.html.in").read_text().replace("/*DATA*/", data)
    )


if __name__ == "__main__":
    build()

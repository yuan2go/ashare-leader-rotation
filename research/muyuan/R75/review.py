"""Render portable R75 review from derived tables. No raw provider data needed."""

import csv
import json
from pathlib import Path

here = Path(__file__).resolve().parent


def read(name):
    with (here / "report" / f"{name}.csv").open() as f:
        return list(csv.DictReader(f))


def build():
    trades = read("decisions_extended")
    days = read("influence")
    for z in trades:
        z["days"] = [d for d in days if d["origin"] == z["origin"]]
    states = [
        s for s in read("states") if s["scope"] == "T" and s["field"] == "state_E"
    ]
    html = (here / "review.html.in").read_text()
    data = json.dumps([trades, states], ensure_ascii=False, separators=(",", ":"))
    assert "</" not in data
    (here / "review.html").write_text(html.replace("/*TABLES*/", data))


if __name__ == "__main__":
    build()

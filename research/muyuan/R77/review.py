"""Standalone viewer built from derived results only."""

from pathlib import Path
import csv
import json

here = Path(__file__).resolve().parent


def read(name):
    with (here / "report" / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def build():
    facts = {x["date"]: x for x in read("features")}
    paths = read("balances")
    ceilings = {(x["origin"], x["scene"]): x for x in read("ceilings")}
    data = {}
    for q in read("decisions_extended"):
        d = q["origin"]
        if d not in data:
            data[d] = dict(
                f=facts[d], days=[x for x in paths if x["origin"] == d], scenes={}
            )
        data[d]["scenes"][q["scene"]] = {**q, **ceilings[d, q["scene"]]}
    for z in read("wallet_room"):
        if z["arm"] == "U":
            data[z["origin"]]["scenes"][z["scene"]]["wallet"] = z
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    assert "</" not in payload
    (here / "review.html").write_text(
        (here / "review.html.in").read_text().replace("/*DATA*/", payload)
    )


if __name__ == "__main__":
    build()

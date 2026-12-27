"""Compile the portable R78 viewer from report tables only."""

import csv
import json
from pathlib import Path
from collections import defaultdict

HERE = Path(__file__).resolve().parent


def read(k):
    with (HERE / "report" / (k + ".csv")).open() as f:
        return list(csv.DictReader(f))


def build():
    groups = defaultdict(list)

    def ident(z):
        return "/".join([z.get("window", "wallet"), z["origin"], z["scene"]])

    for t in read("trace") + read("fixed_trace"):
        groups[ident(t)].append(t)
    outcomes = {}
    for z in read("fixed") + read("cycles"):
        if z.get("kind") == "reset" or z["arm"] not in ("U", "S"):
            continue
        if z.get("window") == "extended" and z["start"] != "2026-07-01":
            continue
        if z.get("window") == "year" and z["start"][:4] != "2025":
            continue
        k = ident(z)
        if k in groups:
            outcomes.setdefault(k, {})[z["arm"]] = int(z["change"])
    assert all(set(outcomes[k]) == {"U", "S"} for k in groups)
    data = {k: dict(rows=v, **outcomes[k]) for k, v in groups.items()}
    payload = json.dumps(data, separators=(",", ":"))
    assert "</" not in payload
    (HERE / "review.html").write_text(
        (HERE / "review.html.in").read_text().replace("/*DATA*/", payload)
    )
    print(len(data), sum(map(len, groups.values())))


if __name__ == "__main__":
    build()

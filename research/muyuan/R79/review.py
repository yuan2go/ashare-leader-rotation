"""Offline wave viewer from derived tables, no price or fund-flow series."""

import csv
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else here


def data(name):
    with (folder / "report" / (name + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def build():
    waves = [
        {
            k: z[k]
            for k in ("wave", "trough", "confirmed", "peak_asof", "turned", "R", "G")
        }
        for z in data("waves")
        if z["asof"] == "2026-12-25"
    ]
    assert len(waves) == 136
    for row in waves:
        row["events"] = []
    for z in data("opportunities"):
        if z["scene"] not in ("base", "T2") or (
            z["kind"] == "turn" and not int(z["B"]) and not int(z["AB"])
        ):
            continue
        v = [
            z[k]
            for k in [
                "scene",
                "origin",
                "kind",
                "label",
                "G",
                "persistent",
                "U",
                "A",
                "B",
                "decision",
                "sale",
                "cover",
                "change",
                "net20",
            ]
        ]
        waves[int(z["wave"]) - 1]["events"].append(v)
    template = (here / "review.html.in").read_text(encoding="utf8")
    assert template.count("@DATA@") == 1
    encoded = json.dumps(waves, separators=(",", ":")).replace("</", "<\\/")
    (folder / "review.html").write_text(
        template.replace("@DATA@", encoded), encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    build()

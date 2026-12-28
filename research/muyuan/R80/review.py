"""Make a self-contained, local viewer using committed derived results only."""

import csv
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent


def build(out):
    def read(name, keys):
        with (out / "report" / (name + ".csv")).open(encoding="utf8") as f:
            return [{k: r[k] for k in keys.split()} for r in csv.DictReader(f)]

    data = {
        "w": read("waves", "wave confirmed turned role D R"),
        "e": read(
            "events",
            "wave scene sale cover full deep fast B_shares Q_shares B_nav Q_nav B_max_short Q_max_short M N up5 down20 days",
        ),
        "a": read("exposure", "scene arm shares nav severe tail"),
    }
    assert len(data["w"]) == 136 and len(data["e"]) == 430
    content = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    text = (
        (here / "review.html.in").read_text(encoding="utf8").replace("@DATA@", content)
    )
    (out / "review.html").write_text(text, encoding="utf8", newline="\n")


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else here)

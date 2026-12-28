"""R80 offline replay, starting with R79's immutable turn opportunities."""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from book80 import accounts, independent
from input80 import CUT, SCENES, prepare
from stats80 import analyze


def run(old, peers, out):
    assert __debug__ and sys.version_info[:2] == (3, 11)
    packs, fixed, scores, waves, meta = prepare(old, peers)
    tables = defaultdict(list)
    events = independent(packs[CUT].h, fixed, scores)
    for scene in SCENES:
        analyze([z for z in events if z["scene"] == scene], scene, tables)
    tables["events"] = [{k: v for k, v in z.items() if k != "basis"} for z in events]
    main = {z["wave"]: z for z in events if z["scene"] == "base"}
    for v in waves:
        item = {
            k: v[k]
            for k in (
                "wave",
                "trough",
                "confirmed",
                "peak_asof",
                "turned",
                "R",
                "G",
                "B_second",
            )
        }
        t = v["turned"]
        item.update(
            fixed=int(v["wave"] in main),
            role="main"
            if v["wave"] in main
            else "case"
            if t in scores
            else "no_R"
            if not int(v["R"])
            else "not_selected",
        )
        if t in scores:
            item.update(scores[t])
        if v["wave"] in main:
            z = main[v["wave"]]
            assert t == z["origin"]
            item.update(
                B_shares=z["B_shares"],
                D_shares=z["B_shares" if z["full"] else "Q_shares"],
                fast=z["fast"],
                deep=z["deep"],
            )
        tables["waves"].append(item)
    meta["checks"] = accounts(packs, scores, tables)
    out.mkdir(parents=True, exist_ok=True)
    for name, records in tables.items():
        with (out / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
            cols = list(dict.fromkeys(k for rec in records for k in rec))
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            for z in records:
                w.writerow(
                    {
                        k: round(float(v), 10) if isinstance(v, float) else v
                        for k, v in z.items()
                    }
                )
    (out / "audit.json").write_text(
        json.dumps(meta, sort_keys=True, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(meta["checks"], len(events), "events", len(waves), "waves")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

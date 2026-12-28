"""Run after sealing protocol.md. Only derived reports are written to out."""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from accounts79 import accounts
from inputs79 import CUT, END, JUL, load, read
from rules79 import STOPS, anchors, compile_rules, opportunities, windows
from stats79 import holm, shape, summarize


def emit(out, tables, audit):
    out.mkdir(parents=True, exist_ok=True)
    for name, records in tables.items():
        cols = list(dict.fromkeys(k for r in records for k in r))
        with (out / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            for r in records:
                w.writerow(
                    {
                        k: round(float(v), 8) if isinstance(v, float) else v
                        for k, v in r.items()
                    }
                )
    (out / "audit.json").write_text(
        json.dumps(audit, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf8",
        newline="\n",
    )


def run(folder, out):
    assert __debug__ and sys.version_info[:2] == (3, 11)
    rows, cal, bars, bad, audit = load(folder)
    f = windows(cal, bars, bad)
    packs = {day: compile_rules(rows, f, day) for day in STOPS}
    tables = defaultdict(list)
    for day, tag in zip(STOPS, ("pre", "freeze", "extended", "case")):
        pack = packs[day]
        if day != END:
            audit[tag] = anchors(pack, tag)
        for v in pack.waves:
            tables["waves"].append(dict(asof=day, **v))
        for v in pack.events.values():
            tables["signals"].append(dict(asof=day, **v))
        if day in (CUT, END):
            obs = opportunities(pack)
            if day == CUT:
                tables["shape"] = list(shape(pack.events.values()))
                tables["paired"] = list(summarize(obs))
                tables["holm"] = list(
                    holm(
                        [
                            v
                            for v in tables["paired"]
                            if v["scope"] == "all"
                            and v["scene"] == "base"
                            and v["arm"] in ("A", "B")
                            and v["ref"] == "U"
                        ]
                    )
                )
                # Independent checks against the previous one-lot opportunity panel.
                anchor = {
                    (v["origin"], v["scene"]): v for v in read(77, "decisions_pre")
                }
                checked = 0
                for v in obs:
                    key = v["origin"], v["scene"]
                    if key in anchor:
                        q = anchor[key]
                        assert all(
                            str(v[k]) == q[k]
                            for k in (
                                "sale",
                                "mature",
                                "cover",
                                "change",
                                "best",
                                "net20",
                                "trigger",
                                "lot_days",
                            )
                        )
                        checked += 1
                assert checked == len(anchor)
                audit["opportunities"] = checked
            for v in obs:
                if day == CUT or v["origin"] >= JUL:
                    tables["opportunities"].append(dict(asof=day, **v))
    audit["accounts"] = accounts(packs, tables)
    emit(out, tables, audit)
    print(audit["accounts"], audit["opportunities"], audit["extended"])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

"""Compile only research diagnostics. Private panel rows stay outside Git."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd
from book82 import books
from fit82 import audit, save, sha
from freeze82 import check_power, verify
from report82 import diagnostics, evaluate


def run(ev, alr, folder, out):
    assert __debug__ and sys.version_info[:2] == (3, 11)
    inputs, pack, scores, sig = audit(ev, alr)
    assert inputs == json.loads((folder / "inputs.json").read_bytes())
    check_power(folder)
    frames = {}
    tables = defaultdict(list)
    for tag in ["dev", "eval"]:
        verify(folder, tag)
        frames[tag] = pd.read_parquet(folder / (tag + ".parquet"))
        evaluate(frames[tag], tag, tables)
        tables["folds"].extend(pd.read_csv(folder / (tag + ".csv")).to_dict("records"))
        print("scored", tag, flush=True)
    p = pd.read_csv(folder / "power.csv", dtype={"metric": str})
    diagnostics(tables, p.set_index(["layer", "event", "metric"]))
    tables["power"] = p.to_dict("records")
    books(pack, scores, sig, frames, tables)
    inputs["private"] = {
        q.name: sha(q)
        for q in sorted(folder.iterdir())
        if q.is_file() and q.suffix in [".csv", ".json", ".parquet", ".lock"]
    }
    out.mkdir(exist_ok=False, parents=True)
    for k, rows in tables.items():
        pd.DataFrame(rows).to_csv(
            out / (k + ".csv"), index=False, float_format="%.11g", lineterminator="\n"
        )
    save(out / "audit.json", inputs)
    print("reports", len(tables) + 1)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

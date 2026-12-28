"""Seal private predictions and their inputs in independent phases."""

import json
import sys
from pathlib import Path

import pandas as pd
from fit82 import LAYERS, audit, fit, pig, save, sha


def seal(ev, alr, folder, tag):
    assert __debug__ and tag in ("dev", "eval")
    inputs = audit(ev, alr)[0]
    if tag == "dev":
        folder.mkdir(parents=True, exist_ok=False)
        save(folder / "inputs.json", inputs)
    else:
        assert inputs == json.loads((folder / "inputs.json").read_bytes())
        verify(folder, "dev")
        check_power(folder)
    assert not (folder / (tag + ".parquet")).exists()
    panels = []
    folds = []
    hog = pig(ev)
    for layer in LAYERS:
        g, meta = fit(ev, layer, tag, hog)
        panels.append(g)
        folds.extend(meta)
        print(layer, len(g), len(meta), sum(x["ok"] for x in meta), flush=True)
    pd.concat(panels, ignore_index=True).to_parquet(
        folder / (tag + ".parquet"), index=False
    )
    pd.DataFrame(folds).to_csv(
        folder / (tag + ".csv"), index=False, lineterminator="\n"
    )
    keys = ["inputs.json", tag + ".csv", tag + ".parquet"] + (
        ["power.lock"] if tag == "eval" else []
    )
    save(folder / (tag + ".lock"), {k: sha(folder / k) for k in keys})


def verify(folder, tag):
    for k, v in json.loads((folder / (tag + ".lock")).read_bytes()).items():
        assert sha(folder / k) == v, k


def check_power(folder):
    assert json.loads((folder / "power.lock").read_bytes()) == [
        sha(folder / i) for i in ("dev.lock", "power.csv")
    ]


if __name__ == "__main__":
    seal(*map(Path, sys.argv[1:4]), sys.argv[4])

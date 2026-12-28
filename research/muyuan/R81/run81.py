"""Run from ALR root using the private evidence tree and the ALR data root."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from book81 import CAP, SCENES, execute, suite
from source81 import CUT, END, cycle, read, restore
from stats81 import adjust, classify, match


def keep(h, sig, hist, active, tables):
    events = [z for z in read(80, "events") if z["scene"] == "base"]
    pos = np.array(hist["L"])
    rows = []
    for z in read(80, "waves"):
        rec = {
            k: z[k]
            for k in ("wave", "peak_asof", "turned", "role", "fixed", "R", "B_second")
        }
        if z["turned"]:
            i = h.idx[z["turned"]]
            rec.update(
                score=sig["X"][i],
                held_gap=int(active["L"][i]),
                turn_stock_pct=100 * (1 - pos[i, 1] / pos[i, 2]),
            )
        rows.append(rec)
    for event in events:
        v = rows[int(event["wave"]) - 1]
        assert v["fixed"] == "1" and v["turned"] == event["origin"]
        i = h.idx[event["sale"]]
        j = h.idx[event["mature"]]
        assert j == i + 20
        v.update(sale=event["sale"], deep=int(event["deep"]), fast=int(event["fast"]))
        for arm in ["L", "I", "S", "D", "U"]:
            arr = np.array(hist[arm])
            v.update(
                {
                    arm + "_open": int(active[arm][i]),
                    arm + "_avg": 100 * (1 - arr[i:j, 1] / arr[i:j, 2]).mean(),
                    arm + "_nav20_pct": 100 * (arr[j, 2] / arr[i - 1, 2] - 1),
                }
            )
    assert len(rows) == 136 and len(events) == 86
    tables["waves"] = rows


def run(ev, alr, out):
    assert __debug__ and sys.version_info[:2] == (3, 11)
    pack, scores, sig, panel, cal, meta = restore(ev)
    h = pack.h
    b = h.idx[CUT]
    tables = defaultdict(list)
    meta["industry"], tables["coverage"] = cycle(ev, alr, h.dates[: b + 1])
    classify(panel, cal, tables)
    print("classified", flush=True)
    for scene in SCENES:
        books, history = suite(pack, sig, scores, 0, b, scene, CAP, "main", tables)
        match(h.rows[: b + 1], books, "main", scene, tables)
        print(scene, flush=True)
        if scene in ("base", "T2", "slip7"):
            for year in range(2015, 2027):
                idx = [
                    i for i, d in enumerate(h.dates[: b + 1]) if d.startswith(str(year))
                ]
                suite(pack, sig, scores, idx[0], idx[-1], scene, CAP, str(year), tables)
            for cap in (CAP // 2, 2 * CAP):
                suite(pack, sig, scores, 0, b, scene, cap, "main", tables)
            suite(pack, sig, scores, b + 1, h.idx[END], scene, CAP, "recent", tables)
            i = h.idx["2020-01-02"]
            c, _ = suite(pack, sig, scores, i, b, scene, CAP, "common", tables, True)
            match(h.rows[i : b + 1], c, "common", scene, tables)
        if scene == "base":
            # Monthly extrema, not daily quotes. Peak carries across all months.
            for arm in ("U", "D", "H", "I", "S", "L"):
                path_nav = np.array(history[arm], dtype=float)[:, 2] / 100
                dd = 100 * (
                    1 - path_nav / np.maximum.accumulate(np.maximum(path_nav, CAP))
                )
                months = np.array([day[:7] for day in h.dates[: b + 1]])
                for month in np.unique(months):
                    tables["drawdowns"].append(
                        {
                            "arm": arm,
                            "month": month,
                            "dd": round(float(dd[months == month].max()), 4),
                        }
                    )
            hist = {}
            active = {}

            def flags(legs):
                f = np.zeros(len(h.rows), dtype=bool)
                for v in legs:
                    f[
                        h.idx[v["sale"]] : h.idx[v["cover"]] if v["cover"] else len(f)
                    ] = True
                return f

            for name in ["L", "S", "I"]:
                path, legs, _ = execute(h, sig, 0, h.idx[END], name)
                assert path[: b + 1] == history[name]
                hist[name] = path
                active[name] = flags(legs)
            for name in ["U", "D"]:
                hist[name] = history[name]
                active[name] = flags(
                    [
                        v
                        for v in read(80, "cycles")
                        if v["window"] == "main"
                        and v["arm"] == name
                        and v["scene"] == "base"
                        and v["capital"] == "450000"
                    ]
                )
            keep(h, sig, hist, active, tables)
            for i, day in enumerate(h.dates):
                if "2026-12-16" <= day:
                    tables["case"].append(
                        {
                            "date": day,
                            "X": sig["X"][i],
                            "repaired": int(sig["repaired"][i]),
                            "L": int(active["L"][i]),
                            "I": int(active["I"][i]),
                            "S": int(active["S"][i]),
                        }
                    )
    adjust(tables)
    out.mkdir(parents=True, exist_ok=False)
    for k, v in tables.items():
        pd.DataFrame(v).to_csv(
            out / (k + ".csv"), index=False, float_format="%.10g", lineterminator="\n"
        )
    (out / "audit.json").write_text(
        json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf8",
        newline="\n",
    )
    print("done", len(tables), flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

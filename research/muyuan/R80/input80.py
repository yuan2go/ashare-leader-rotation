"""Reconstruct the R79 opportunity set and score only close-time inputs."""

import json
import math
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "R79"
sys.path.insert(0, str(OLD))
from collect80 import PEERS
from inputs79 import CUT, END, load, read, sha
from rules79 import SCENES, STOPS, compile_rules, windows

HASHES = {
    "opportunities": "5305b00e442fb7305da6013d994a4958a4f9231119b57f7b9639385d60045ff2",
    "waves": "1a962f96b0cb900caf7d3ae4d6a767340ee8b36a2b0936ec19d8d6e076ab3971",
    "accounts": "f596627510984f535299fb6008a8f2dc8939cb57cd4c21a8401b91a612d0569d",
}


def peers(folder, cal, meta):
    lake = json.loads((folder / "lake.json").read_bytes())
    audit = json.loads((OLD / "report/audit.json").read_bytes())
    for k, v in lake["specs"].items():
        assert audit["lake"][k]["manifest"] == v
    meta["manifests"] = lake["specs"]
    meta["peers"] = {}
    meta["raw"] = {p.name: sha(p) for p in sorted(folder.glob("*.json"))}
    values = []
    for code in PEERS:
        daily = {}
        for tag in ("early", "late"):
            for r in json.loads((folder / f"{code}_{tag}.json").read_bytes())["rows"]:
                t = date.fromisoformat(r["trade_date"]).isoformat()
                assert r["ts_code"] == code and t not in daily and float(r["vol"]) > 0
                daily[t] = [float(r["close"]), float(r["pre_close"])]
        frozen = lake["data"][code]
        assert set(frozen) == {t for t in daily if "2016-01-04" <= t <= "2026-11-30"}, (
            code
        )
        assert all(daily[t] == v for t, v in frozen.items()), code
        assert daily.keys() <= set(cal)
        data = daily | frozen
        first = min(data)
        values.append(
            {
                t: c / p
                for t, (c, p) in data.items()
                if p > 0 and (t != first or t == cal[0])
            }
        )
        meta["peers"][code] = {
            "first": first,
            "matched": len(frozen),
            "outside": len(data) - len(frozen),
        }
    return values


def score(i, cal, own, group, bars, bad):
    period = cal[max(0, i - 4) : i + 1]

    def five(series):
        if len(period) == 5 and all(t in series for t in period):
            return math.prod(series[t] for t in period) - 1

    def flow(j, clean=False):
        days = cal[max(j - 9, 0) : j + 1]
        if len(days) < 10 or any(t not in bars or (clean and t in bad) for t in days):
            return None
        return int(all(sum(bars[t][k] for t in days[-5:]) < 0 for k in ("C", "E")))

    vals = [v for p in group if (v := five(p)) is not None]
    ret = five(own)
    counts = sum(x < 0 for x in vals)
    known = ret is not None and len(vals) >= 3
    breadth = int(2 * counts > len(vals)) if known else None
    weak = int(ret < sum(vals) / len(vals)) if known else None

    def total(v):
        return breadth + weak + v if known and v is not None else 1.5

    f = flow(i)
    return {
        "peers": len(vals),
        "negative": counts,
        "breadth": breadth,
        "weak": weak,
        "flow": f,
        "D": total(f),
        "clean": total(flow(i, True)),
        "late": total(flow(i - 1)),
        "price": (breadth + weak if known else 1.5),
        "fund": (2 * f if f is not None else 1.5),
    }


def prepare(old, folder):
    for k, v in HASHES.items():
        assert sha(OLD / "report" / (k + ".csv")) == v
    rows, cal, bars, bad, audit = load(old)
    ref = json.loads((OLD / "report/audit.json").read_bytes())
    for k in ("extract", "raw", "locks", "counts", "lake"):
        assert audit[k] == ref[k], k
    meta = {
        "protocol": sha(HERE / "protocol.md"),
        "R79": sha(OLD / "report/audit.json"),
        "locks": HASHES,
        "calendar": len(cal),
        "actions": audit["actions"],
        "quarantine": len(bad),
    }
    group = peers(folder, cal, meta)
    series = {r["date"]: r["close"] / float(r["reference"]) for r in rows}
    panel = windows(cal, bars, bad)
    packs = {t: compile_rules(rows, panel, t) for t in STOPS}
    fixed = [
        z
        for z in read(79, "opportunities")
        if z["kind"] == "turn" and z["B"] == "1" and z["asof"] == CUT
    ]
    events = {z["origin"]: z for z in fixed if z["scene"] == "base"}
    assert len(events) == 86 == len({z["wave"] for z in events.values()})
    assert len(fixed) == 86 * len(SCENES) and all(z["eligible"] == "1" for z in fixed)
    assert all(
        {(z["origin"], z["wave"]) for z in fixed if z["scene"] == k}
        == {(t, v["wave"]) for t, v in events.items()}
        for k in SCENES
    )
    turns = {
        z["origin"]: z["wave"]
        for z in packs[END].events.values()
        if z["kind"] == "turn" and z["B"]
    }
    assert {t: w for t, w in turns.items() if t <= CUT} == {
        t: int(z["wave"]) for t, z in events.items()
    }
    scores = {t: score(cal.index(t), cal, series, group, bars, bad) for t in turns}
    waves = [z for z in read(79, "waves") if z["asof"] == "2026-12-25"]
    assert len(waves) == 136 and sum(z["R"] == "0" for z in waves) == 23
    for z, v in zip(waves, packs["2026-12-25"].waves, strict=True):
        assert all(
            str(v[k]) == z[k]
            for k in ("wave", "trough", "turned", "R", "G", "B_second")
        )
    meta.update(
        waves=len(waves),
        fixed=len(events),
        missing=sum(scores[t]["D"] == 1.5 for t in events),
    )
    return packs, fixed, scores, waves, meta

"""Immutable parent panel, observation clocks and causal R84 triggers."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "R83"
sys.path.insert(0, str(PARENT))
from data83 import (
    CAL,
    END,
    LAYERS,
    MY,
    R62,
    SPLIT,
    START,
    D,
    F,
    M,
    S,
    W,
    load,
    save,
    sha,
)

RULES = ["I", "W1", "W3", "V", "D", "R", "H", "P"]
SHAPES = RULES[3:7]
FEATURES = W + D + S + ["first_age", "first_bounce", "rel", "span", "broke", "rose"]
RICH = M + ["A"] + F
COLS = ["tag_" + s for s in SHAPES]


def identify(c, low, s):
    """Decision offsets, never order executions. Works on every truncated prefix."""
    L = c[low]
    assert low < s and 1.02 - 1e-12 <= c[s] / L < 1.07 + 1e-12
    triggers = {"I": 0}
    dip = breach = crest = None
    stop = "open"
    exit_day = None
    fast = low >= 5 and L <= 0.95 * c[low - 5]
    for j in range(s, min(s + 6, len(c))):
        age = j - s
        if c[j] >= 1.07 * L:
            if stop == "open":
                exit_day = age
                stop = "rose"
            break
        if c[j] < L and breach is None:
            stop = "broke"
            exit_day = age
            breach = j
        if breach is not None:
            if j - breach > 3 or c[j] < 0.97 * L:
                break
            if c[j] >= L:
                triggers["R"] = age
                break
            continue
        if age in [1, 3]:
            triggers["W" + str(age)] = age
        if (
            fast
            and j - low <= 3
            and c[j] >= 1.04 * L
            and np.all(np.diff(c[low : j + 1]) >= 0)
        ):
            triggers.setdefault("V", age)
        if j > s and c[j] < 1.02 * L and dip is None:
            dip = j
        if dip is not None and c[j] >= 1.02 * L and c[j] > c[j - 1]:
            triggers.setdefault("D", age)
        if age >= 3:
            last = c[j - 3 : j]
            if max(last) <= 1.02 * min(last) and c[j] > max(last):
                triggers.setdefault("H", age)
        if j > s and crest is None and c[j] < c[j - 1]:
            crest = max(c[s:j])
        if crest is not None and c[j] > crest:
            triggers.setdefault("P", age)
    return triggers, stop, exit_day, None if dip is None else dip - s


def read_inputs(ev):
    loc = ev / "R83/build/panel.parquet"
    locked = json.loads((PARENT / "report/audit.json").read_bytes())["inputs"]
    assert (
        sha(loc)
        == locked["panel"]
        == "fbe90138d8a3652f3d6afe835198686d996de7061ed0738d00d177f398c7f40f"
    )
    assert (
        sha(PARENT / "report/cases.csv")
        == "027560243d6555f2ec5c89005a99cf5755141d75a8cf9519eae6d6b090084246"
    )
    assert (
        sha(HERE / "protocol.md")
        == "2e3ea347c97af29349cfc8d2fdeec099b3390b5a49acc0e42bd892c32540f8d9"
    )
    assert sha(ev / "R34-verified/assets.csv.gz") == locked["assets.csv.gz"]
    assert sha(ev / "R54/v1/governed.parquet") == locked["governed"]
    for file in ["lake.parquet", *[k + ".parquet" for k in LAYERS]]:
        assert sha(ev / "R62/v3" / file) == R62["files_private"][file]
    rows, cal, _, _, hist = load(ev / "R79/v1")
    previous = json.loads((HERE.parent / "R79/report/audit.json").read_bytes())
    for key in ["raw", "locks", "extract", "counts"]:
        assert hist[key] == previous[key]
    assert 0 < START < SPLIT < END <= len(CAL) and cal[: len(CAL)] == list(CAL)
    panel = pd.read_parquet(loc)
    alr = pd.read_csv(ev / "R34-verified/assets.csv.gz", dtype={"code": str})
    lake = pd.read_parquet(ev / "R62/v3/lake.parquet")
    lake["dt"] = lake.trade_date.dt.strftime("%Y-%m-%d")
    assert panel.code.nunique() == 21
    panels = {}
    for code, data in panel.groupby("code"):
        g = data.sort_values("i").reset_index(drop=True)
        assert np.array_equal(g.dt, np.asarray(cal)[g.i])
        if code == MY:
            assert list(g.dt) == [r["date"] for r in rows]
            g["open"] = [r["op"] for r in rows]
            g["close"] = [r["px"] for r in rows]
            g["blocked"] = [r["open"] >= r["upper"] for r in rows]
        else:
            prices = (
                alr[alr.code == code].set_index("dt", verify_integrity=True).loc[g.dt]
            )
            g["open"] = (prices.o * prices.f).to_numpy()
            g["close"] = (prices.c * prices.f).to_numpy()
            days = g[g.i.between(SPLIT, END - 1)].dt
            bars = (
                lake[lake.code == code].set_index("dt", verify_integrity=True).loc[days]
            )
            assert np.allclose(bars.open, prices.loc[days, "o"]) and np.allclose(
                bars.close, prices.loc[days, "c"]
            )
            assert bars[["up_limit", "is_suspended_at_open"]].notna().all().all()
            g["blocked"] = g.dt.map(
                (bars.open >= bars.up_limit) | bars.is_suspended_at_open
            ).astype("boolean")
        panels[code] = g
    return panels, rows


def compile_events(panels):
    out = []
    for code, g in panels.items():
        c = g.close.to_numpy()
        o = g.open.to_numpy()
        for s in g.index[g.attempt.eq(1)]:
            a = int(g.loc[s, "at"])
            raw = g.loc[s]
            assert abs(c[s] / c[a] - 1 - raw.bounce) < 1e-10
            triggers, stop, ended, dip = identify(c, a, s)
            rec = dict(
                code=code,
                serial=raw.serial,
                watch=raw["dt"],
                anchor=g.loc[a, "dt"],
                s=s,
                watch_i=raw.i,
                low=a,
                confirm=raw.confirm,
                y=raw.y,
                persist=raw.persist,
                ready=raw.y_end,
                stop=stop,
                ended=ended,
                dip=dip,
                first_age=s - a,
                first_bounce=raw.bounce,
                **{k: triggers.get(k, np.nan) for k in RULES},
            )
            if s + 5 < len(c):
                u = s + 5
                segment = c[s + 1 : u + 1]
                rec.update(
                    i=g.loc[u, "i"],
                    dt=g.loc[u, "dt"],
                    rel=c[u] / c[a] - 1,
                    span=max(segment) / min(segment) - 1,
                    broke=int(min(segment) < c[a]),
                    rose=int(max(segment) >= 1.07 * c[a]),
                    **{"tag_" + k: int(k in triggers) for k in SHAPES},
                )
                for k in FEATURES + RICH:
                    if k in g and k not in rec:
                        rec[k] = g.loc[u, k]
            if s + 20 < len(c):
                assert abs(c[s + 20] / o[s + 1] - 1 - raw.r20_open) < 1e-10
                rec["stand"] = int(
                    min(c[s + 6 : s + 21]) >= c[a]
                    and min(c[s + 10], c[s + 20]) > o[s + 6]
                )
            out.append(rec)
    events = pd.DataFrame(out)
    original = pd.read_csv(PARENT / "report/cases.csv")
    my = events[events.code == MY]
    assert len(my) == 140 and my.confirm.sum() == 72
    for k in ["serial", "anchor", "watch", "confirm", "persist"]:
        pd.testing.assert_series_equal(
            my[k].reset_index(drop=True), original[k], check_dtype=False
        )
    assert np.array_equal(
        my.y.dropna(), original[original.after != "censored"].after.eq("hit")
    )
    return events


def build(ev, dest):
    dest.mkdir(exist_ok=False, parents=True)
    panels, _ = read_inputs(ev)
    e = compile_events(panels)
    e.to_parquet(dest / "events.parquet", index=False)
    source = {
        "R83": sha(PARENT / "report/audit.json"),
        "panel": sha(ev / "R83/build/panel.parquet"),
        "cases": sha(PARENT / "report/cases.csv"),
        "protocol": sha(HERE / "protocol.md"),
        "events": sha(dest / "events.parquet"),
        "lake": sha(ev / "R62/v3/lake.parquet"),
    }
    save(dest / "inputs.json", source)
    print(len(panels), "stocks, 140 original cases reconciled")


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))

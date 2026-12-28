"""Independent accounts and sealed historical comparisons."""

from collections import defaultdict

from inputs79 import END, JUL, read, s
from rules79 import ARMS, STOPS


def identity(t):
    return tuple(t[k] for k in s.KEY)


def verify(ref, current):
    assert all(str(current[k]) == v for k, v in ref.items()), [
        (k, current.get(k), v) for k, v in ref.items() if str(current.get(k)) != v
    ]


def accounts(packs, tables):
    ref = {identity(z): z for z in read(78, "accounts") if z["arm"] == "U"}
    previous = defaultdict(list)
    for z in read(78, "cycles"):
        if z["arm"] == "U":
            previous[identity(z)].append(z)
    checks = defaultdict(int)
    plans = packs[END].plans
    h = packs[END].h
    for window, start, end, scene, _ in list(ref) + [
        ("case", JUL, END, k, "U") for k in s.SCENES
    ]:
        a, b = h.idx[start], h.idx[end]
        stress = window == "main" or (window == "extended" and start == JUL)
        benchmark = scene if scene in s.e.SCENARIOS else "base"
        for cap in (225000, 450000, 900000) if stress else (450000,):
            hold = s.base.replay(h, a, b, "H", benchmark, capital=cap)[0]
            for arm in ARMS:
                if arm not in ("U", "A", "B", "AB") and (
                    cap != 450000 or scene != "base"
                ):
                    continue
                plan = plans[arm]
                keys = {
                    "window": window,
                    "start": start,
                    "end": end,
                    "scene": scene,
                    "arm": arm,
                    "capital": cap,
                }
                record, legs, path, _ = s.replay(plan, a, b, "U", scene, capital=cap)
                row = keys | s.base.relative(record, hold)
                tables["accounts"].append(row)
                if cap != 450000:
                    continue
                if arm == "U" and window != "case":
                    key = identity(keys)
                    verify(ref[key], row)
                    for old, leg in zip(previous[key], legs, strict=True):
                        verify(old, keys | leg)
                        checks["cycles"] += 1
                    checks["accounts"] += 1
                    assert s.replay(h, a, b, "U", scene)[2] == path
                    checks["original_days"] += len(path)
                for leg in legs:
                    event = packs[END].events[h.idx[leg["origin"]]]
                    tables["cycles"].append(
                        keys
                        | {
                            "wave": event["wave"],
                            "kind": event["kind"],
                            "origin": leg["origin"],
                            "decision": leg["decision"],
                            "sale": leg["sale"],
                            "sold": leg["sold"],
                            "start_qty": leg["start_qty"],
                            "signal": leg["buy_signal"],
                            "cover": leg["cover"],
                            "bought": leg["final"],
                            "change": leg["change"],
                            "why": leg["why"],
                            "fees": leg["fees"],
                        }
                    )
                    if stress and scene == "base":
                        rec = s.replay(
                            plan, a, b, "U", scene, omit=h.idx[leg["origin"]]
                        )[0]
                        tables["omit"].append(
                            keys
                            | {"removed": leg["origin"]}
                            | s.base.relative(rec, hold)
                        )
                if window == "extended":
                    for stop in STOPS[:-1]:
                        j = h.idx[stop]
                        if a <= j <= b:
                            assert (
                                s.replay(packs[stop].plans[arm], a, j, "U", scene)[2]
                                == path[: j - a + 1]
                            )
                            checks["prefixes"] += 1
                if window == "case" and scene == "base":
                    for i, z in enumerate(path, a):
                        if h.dates[i] >= "2026-12-16":
                            tables["case"].append(
                                {
                                    "arm": arm,
                                    "date": h.dates[i],
                                    "qty": z[0],
                                    "nav": z[2] / 100,
                                    "gap": int(z[5] is not None),
                                    "pending": ("sell" if z[4][1] else "buy")
                                    if z[4]
                                    else "",
                                }
                            )
    assert checks["accounts"] == len(ref)
    return dict(checks)

"""One record per wave and arm. Window P&L and entry-cohort P&L are distinct partitions."""

import json
import sys
from pathlib import Path

import core99 as c
import numpy as np
import pandas as pd
from core99 import d


def tables(root, kind, keys):
    frame = pd.read_parquet(root / (kind + ".parquet"))
    if "scene" in frame:
        frame = frame[frame.scene == "normal"]
    return {key: t.to_dict("records") for key, t in frame.groupby(keys, sort=False)}


def opportunity(base, seg, events, dt):
    a, k, b, _, _ = seg
    for clock in ["K", "E"]:
        candidates = [
            z
            for z in events
            if z["clock"] == clock
            and (z["t"] == k if clock == "K" else a <= z["t"] < b)
        ]
        first = candidates[0] if candidates else {}
        base[clock + "_gate"] = (
            "none"
            if not first
            else "late"
            if first["t"] >= b
            else "blocked_or_end"
            if not first["available"]
            else "pending"
            if pd.isna(first["Body"])
            else "mature"
        )
        for name in [
            "stamp",
            "truth",
            "T",
            "Touch",
            "Body",
            "third",
            "entry",
            "Fixed20",
            "Trail7",
            "E",
        ]:
            if clock == "K" and name in ["truth", "T", "E"]:
                continue
            base[clock + "_" + name] = first.get(name)
        base[clock + "_in_wave"] = bool(
            first and first["available"] and first["entry"] <= dt[b]
        )
    return base


def run(o, dev):
    c.verify(o)
    root = d.split(o, dev)
    src = d.split(o.parents[1] / "R98/v2", dev)
    cal = np.array(json.loads((src / "calendar.json").read_bytes()))
    members = pd.read_parquet(root / "members.parquet")
    panel = pd.read_parquet(src / "panel.parquet")
    keys = ["pool", "code"]
    labels = tables(root, "labels", keys)
    orders = tables(root, "signals", keys + ["arm"])
    trades = tables(root, "trades", keys + ["arm"])
    books = {
        pool: dict(np.load(root / (pool + ".npz"))) for pool in members.pool.unique()
    }
    out = []
    attr = []
    split = []
    opps = []
    for key, g in panel.groupby(keys, sort=False):
        pool, code = key
        g = g.reset_index(drop=True)
        names = members.loc[members.pool == pool, "code"].tolist()
        idx = names.index(code)
        book = books[pool]
        a0, _ = d.window(pool, cal, dev)
        lo = int(g.i.searchsorted(a0))
        m = g.i.to_numpy()[lo:] - a0
        dt = g.dt.to_numpy()
        full, turns = c.segments(g.close.to_numpy(), lo)
        assert [(a, b, "auto") for a, k, b, e, z in full] == d.ledger.waves(
            g, lo, len(g)
        )
        segments = [(s, "auto") for s in full]
        if pool.startswith("JUL"):
            for j, (l, r) in enumerate([("08-04", "09-04"), ("10-15", "11-16")], 1):
                a, b = map(int, np.searchsorted(dt, ["2026-" + l, "2026-" + r]))
                k = next(
                    (i for x, i, z in turns if z == "low" and x == a and i <= b), None
                )
                segments.append(((a, k, b, None, None), "wave" + str(j)))
        base = {"pool": pool, "code": code, "sector": g.sector.iat[0]}
        unit = [
            opportunity(
                dict(**base, **c.describe(g, s, kind, j)), s, labels.get(key, []), dt
            )
            for j, (s, kind) in enumerate(segments, 1)
        ]
        opps += unit
        for arm in c.ARMS:
            col = arm + "_normal"
            if col not in book:
                continue
            name = key + (arm,)
            nav, w, after = book[col][idx]
            path = [
                np.r_[np.full(lo, float(j == 2)), x[m]]
                for j, x in enumerate([w, after, nav])
            ]
            w, after, v = path
            mask = np.zeros(len(g), bool)
            for row in orders.get(name, []):
                mask[row["t"]] = True
            data = d.ledger.score(
                g, [(a, b, z) for (a, k, b, e, n), z in segments], mask, path
            )
            total = rise = fall = initial = 0.0
            bear = len(g) - 1
            if full:
                initial = v[full[0][0]] - 1
            else:
                initial = nav[-1] - 1
            tx = trades.get(name, [])
            for s, u, events in zip(segments, unit, data, strict=True):
                (a, k, b, _e, n), kind = s
                end = n if n is not None else bear
                pre = np.flatnonzero(mask[a:b]) + a
                bought = [z for z in tx if dt[a] < z["entry"] <= dt[b]]
                early = [z for z in tx if z["exit"] and dt[a] < z["exit"] <= dt[b]]
                exit_ = next(
                    (
                        z
                        for z in tx
                        if z["entry"] <= dt[b]
                        and z["exit"]
                        and dt[b] < z["exit"] <= dt[end]
                    ),
                    None,
                )
                assert events["hit"] == bool(events["carried"] or bought)
                entry = bought[0] if bought else {}
                j = (
                    a
                    if events["carried"]
                    else int(np.searchsorted(dt, entry["entry"]))
                    if bought
                    else None
                )
                delta = v[end] - v[b] if kind == "auto" else np.nan
                if kind == "auto":
                    rise += events["account"]
                    fall += delta
                rec = dict(u, **events)
                rec.update(
                    arm=arm,
                    scene="normal",
                    signal=dt[pre[0]] if len(pre) else None,
                    joined=dt[j] if j is not None else None,
                    delay=j - a if j is not None else None,
                    first_fill=entry.get("entry"),
                    lag=entry.get("lag"),
                    buys=len(bought),
                    reentry=max(len(bought) + events["carried"] - 1, 0),
                    early=len(early),
                    first_sale=early[0]["exit"] if early else None,
                    at_peak=int(w[b] > 0),
                    after_exit=exit_["exit"] if exit_ else None,
                    after_peak=delta,
                    tail_unconfirmed=n is None,
                    peak_to_exit=v[int(np.searchsorted(dt, exit_["exit"]))] / v[b] - 1
                    if exit_
                    else np.nan,
                )
                out.append(rec)
            for z in tx:
                hit = [
                    j
                    for j, (a, _, b, _, _) in enumerate(full, 1)
                    if dt[a] < z["entry"] <= dt[b]
                ]
                assert len(hit) <= 1
                split.append(
                    dict(z, sector=base["sector"], serial=hit[0] if hit else 0)
                )
                total += z["pnl"]
            tail = v[-1] - v[full[-1][-1]] if full and full[-1][-1] is not None else 0.0
            assert (
                abs(total - initial - rise - fall - tail) < 1e-9
                and abs(total - nav[-1] + 1) < 1e-9
            ), (key, arm, total, initial, rise, fall, tail)
            attr.append(
                dict(
                    **base,
                    arm=arm,
                    initial=initial,
                    rise=rise,
                    post=fall,
                    open_tail=tail,
                    total=total,
                )
            )
    dest = o / ("planning" if dev else "library")
    dest.mkdir(exist_ok=True)
    for k, f in [
        ("waves", out),
        ("attribution", attr),
        ("matched", split),
        ("opportunities", opps),
    ]:
        frame = pd.DataFrame(f)
        frame.to_parquet(dest / (k + ".parquet"), index=False)
    print(dest.name, len(opps), len(out), len(split), flush=True)


if __name__ == "__main__":
    assert __debug__
    for dev in [True, False]:
        run(Path(sys.argv[1]), dev)

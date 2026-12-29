"""Full entry and full exit only. Trading never reads a label or a maturity date."""

import json
import sys
from pathlib import Path

import data98 as d
import numpy as np
import pandas as pd


def calls(frame, model, mode="Offset"):
    source = "Price" if model in "BZ" else "Lake"
    cols = [
        "pool",
        "code",
        "i",
        "j",
        "clock",
        "task",
        "p" + mode + model,
        "q50" + mode + model,
    ]
    a = frame.loc[frame.study == source, cols]
    prob, cut = cols[-2:]
    key = cols[:5]
    scores = a.pivot(index=key, columns="task", values=prob)
    med = a[a.task == "C5"].set_index(key)[cut]
    scores["Start"] = (
        (scores["T"] > scores["F"])
        .astype(float)
        .where(scores["T"].notna() & scores["F"].notna())
    )
    scores["Stay"] = (
        (scores.C5 >= med.reindex(scores.index)).astype(float).where(scores.C5.notna())
    )
    scores["End"] = (
        (scores.D >= scores.P).astype(float).where(scores.D.notna() & scores.P.notna())
    )
    return scores.reset_index()


def policy(seq, hi, x5, x10, act, entry, stay, end):
    orders = {}
    for k, (t, filled, u) in enumerate(seq):
        last = seq[k + 1][0] if k + 1 < len(seq) else hi
        if not entry or act.get(t, 1):
            orders[t] = (1.0, "enter")
        j = t + 5
        if filled and stay and j < last and (u is None or u > j) and not act.get(j, 1):
            orders[j] = (0.0, "weak")
        # When a new shadow cycle starts, its X5 rule takes over for any prior position.
        if u is None:
            # A blocked shadow purchase does not remove the X5 safety exit for a
            # real position carried from the previous cycle (including lag stress).
            if not filled:
                for z in range(t + 1, last):
                    if x5[z]:
                        orders[z] = (0.0, "break")
            continue
        keep = end and not act.get(u, 1) and not x10[u]
        for z in range(u, last):
            if x10[z] if keep else x5[z]:
                orders[z] = (0.0, "late" if keep else "break")
    assert all(v[0] in (0.0, 1.0) for v in orders.values())
    return orders


def decisions(frame):
    answer = {}
    for model in ["B", "Z", "I"]:
        f = calls(frame, model)
        for (pool, code), q in f.groupby(["pool", "code"]):
            v = q[["Start", "Stay", "End"]].sum(axis=1, min_count=1)
            assert q.j.is_unique
            answer[model, pool, code] = dict(zip(q.j[v.notna()], v[v.notna()]))
    return answer


def run(ev, o, dev):
    if not dev:
        d.verify(o)
    root = d.split(o, dev)
    actions = decisions(pd.read_parquet(root / "forecast.parquet"))
    panel = pd.read_parquet(root / "panel.parquet")
    days, cal, *_ = d.old.load(ev / "R79/v1")
    if not dev:
        d.old.extend(ev, days, cal)
    cal = np.array(json.loads((root / "calendar.json").read_bytes()))
    books = {}
    names = []
    stats = []
    waves = []
    deals = []
    fills = []
    for serial, ((pool, code), g) in enumerate(
        panel.groupby(["pool", "code"], sort=False)
    ):
        if serial % 80 == 0:
            print(root.name, "ledger", serial, flush=True)
        g = g.reset_index(drop=True)
        my = code == d.L.MY
        if my:
            assert list(g.dt) == [x["date"] for x in days[: len(g)]]
        a, b = d.window(pool, cal, dev)
        lo = int(g.i.searchsorted(a))
        hi = len(g)
        n = b - a
        ix = g.i.to_numpy()[lo:] - a
        assert (np.diff(ix) > 0).all() and np.array_equal(g.dt, cal[g.i])
        key = {
            "pool": pool,
            "code": code,
            "sector": g.sector.iat[0],
            "valid": len(ix),
            "ended": bool(len(ix) > 0 and ix[-1] < n - 1),
        }
        names.append(key)
        seq, baseline, buys, x5, x10 = d.shadow(g, lo, hi)
        gap = np.zeros(n)
        day = np.zeros(n)
        if len(ix):
            op = g.open.to_numpy()[lo:]
            cp = g.close.to_numpy()[lo:]
            gap[ix[1:]] = np.log(op[1:] / cp[:-1])
            day[ix] = np.log(cp / op)
        book = books.setdefault(pool, {})
        book.setdefault("prices", []).append([gap, day])
        segments = d.ledger.waves(g, lo, hi) if len(ix) and not dev else []
        if pool.startswith("JUL"):
            for z, (l, r) in enumerate([("08-04", "09-04"), ("10-15", "11-16")], 1):
                segments.append(
                    (
                        int(g.dt.searchsorted("2026-" + l)),
                        int(g.dt.searchsorted("2026-" + r)),
                        f"wave{z}",
                    )
                )
        for arm in d.ARMS:
            if arm == "Industry" and pool.startswith("JUL"):
                continue
            if arm in ["E", "Wide", "Hold"]:
                orders = (
                    baseline
                    if arm == "E"
                    else d.ledger.plans(g, lo, hi, arm, buys[arm], x5, x10)
                )
                if not dev and arm == "E" and (my or pool == "ORIG"):
                    c = g.close.to_numpy()
                    orders = d.L.schedule(
                        c,
                        g.open.to_numpy(),
                        d.L.baseline(g, lo, hi),
                        d.L.rules(c)[1],
                        hi,
                        "E",
                    )
            else:
                model = {"Industry": "I", "Base": "B"}.get(arm, "Z")
                all_nodes = arm in ["Base", "Path", "Industry"]
                orders = policy(
                    seq,
                    hi,
                    x5,
                    x10,
                    actions.get((model, pool, code), {}),
                    arm == "Start" or all_nodes,
                    arm == "Stay" or all_nodes,
                    arm == "End" or all_nodes,
                )
            mask = np.zeros(len(g), bool)
            for j, (target, _) in orders.items():
                if target == 1 and j >= lo:
                    mask[j] = True
            signals = int(mask.sum()) if arm != "Hold" else 0
            for scene in ["normal"] if dev else d.L.SCENES:
                identity = {"pool": pool, "code": code, "arm": arm, "scene": scene}
                if len(ix):
                    st, e, t, path, cost = d.ledger.trace(
                        g, days if my else None, lo, hi, orders, scene
                    )
                    w, after, nav = [
                        d.align(x[lo:hi], ix, n, float(j == 2))
                        for j, x in enumerate(path)
                    ]
                    if not my:
                        assert np.allclose(w, np.round(w)) and np.allclose(
                            after, np.round(after)
                        )
                    assert all(x["target"] in (0.0, 1.0) for x in e)
                    if not dev:
                        deals.extend(dict(**identity, **x) for x in t)
                        fills.extend(dict(**identity, **x) for x in e)
                        if scene == "normal":
                            waves.extend(
                                dict(**identity, **x)
                                for x in d.ledger.score(g, segments, mask, path)
                            )
                else:
                    nav = np.ones(n)
                    w = after = np.zeros(n)
                    st = {"gross": 0, "blocks": 0, "fees": 0, "trades": 0}
                    cost = 0
                book.setdefault(arm + "_" + scene, []).append([nav, w, after])
                stats.append(
                    dict(
                        **identity,
                        signals=signals,
                        blocked=st["blocks"],
                        fills=st["trades"],
                        fees=st["fees"],
                        gross=st["gross"],
                        net=nav[-1] - 1,
                        cost=cost,
                        stale=key["ended"] * w[-1] * nav[-1],
                    )
                )
    for pool, book in books.items():
        a, b = d.window(pool, cal, dev)
        arr = {k: np.array(v) for k, v in book.items()}
        with np.load(ev / "R97/v1" / root.name / (pool + ".npz")) as old:
            for k, x in arr.items():
                if k.split("_")[0] in ["E", "Wide", "Hold", "prices"]:
                    np.testing.assert_allclose(
                        x, old[k], rtol=0, atol=1e-12, err_msg=pool + k
                    )
        np.savez(root / (pool + ".npz"), dates=cal[a:b], **arr)
    for k, v in [
        ("members", names),
        ("accounts", stats),
        ("waves", waves),
        ("trades", deals),
        ("fills", fills),
    ]:
        if v:
            pd.DataFrame(v).to_parquet(root / (k + ".parquet"), index=False)
    print(root.name, "account anchors passed", len(stats), flush=True)


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ["dev", "eval"]
    run(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

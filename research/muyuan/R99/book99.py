"""R99 full-position replays, with R98 NAV anchors and separate label clocks."""

import json
import sys
from pathlib import Path

import core99 as c99
import numpy as np
import pandas as pd
from core99 import book98, d


def run(ev, sec, o, dev):
    if not dev:
        c99.verify(o)
    audit = c99.check(ev, sec, dev)
    root = d.split(o, dev)
    src = d.split(ev / "R98/v2", dev)
    root.mkdir(parents=True, exist_ok=True)
    (o / "report").mkdir(exist_ok=True)
    assert not dev or not (o / "report/lock.json").exists()
    d.save(root / "identity.json", audit)
    labels = []
    signals_log = []
    history = []
    bounds = []
    actions = book98.decisions(pd.read_parquet(src / "forecast.parquet"))
    panel = pd.read_parquet(src / "panel.parquet")
    days, cal, *_ = d.old.load(ev / "R79/v1")
    if not dev:
        d.old.extend(ev, days, cal)
    cal = np.array(json.loads((src / "calendar.json").read_bytes()))
    books = {}
    names = []
    stats = []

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
        if not dev and pool not in ["MY", "JUL31"]:
            catalog, edge = c99.archive(
                g, {"pool": "MY" if my else pool, "code": code, "sector": key["sector"]}
            )
            history.extend(catalog)
            bounds.append(edge)
        kin = np.zeros(hi, bool)
        for _, k, kind in c99.segments(g.close.to_numpy())[1]:
            if kind == "low" and k >= lo and g.eligible.iat[k]:
                kin[k] = True
        for arm in c99.ARMS:
            if arm == "Industry" and pool.startswith("JUL"):
                continue
            if arm in c99.NEW:
                orders = c99.orders(g, lo, arm, buys["E"] if arm == "B7" else kin, x5)
            elif arm in ["E", "Wide", "Hold"]:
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
                model = "I" if arm == "Industry" else "Z"
                orders = book98.policy(
                    seq,
                    hi,
                    x5,
                    x10,
                    actions.get((model, pool, code), {}),
                    True,
                    True,
                    True,
                )
            mask = np.zeros(len(g), bool)
            for j, (target, _) in orders.items():
                if target == 1 and j >= lo:
                    mask[j] = True
                    if arm != "Hold":
                        signals_log.append(
                            {
                                "pool": pool,
                                "code": code,
                                "arm": arm,
                                "t": j,
                                "stamp": g.dt.iat[j],
                            }
                        )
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
                    deals.extend(dict(**identity, **x) for x in t)
                    fills.extend(dict(**identity, **x) for x in e)
                    if scene == "normal" and arm == "E":
                        by = {z["signal"]: z for z in t}
                        loc = dict(zip(g.dt, g.i))
                        assert set(np.flatnonzero(mask)) == {j for j, _, _ in seq}
                        for clock, indices in [
                            ("E", np.flatnonzero(mask)),
                            ("K", np.flatnonzero(kin)),
                        ]:
                            for j in indices:
                                start = path[2][j] if clock == "E" else 1.0
                                z = c99.episode(g, j, days if my else None, start)
                                trade = by.get(g.dt.iat[j]) if clock == "E" else None
                                if clock == "E":
                                    assert z["available"] == bool(trade)
                                    if trade:
                                        assert z["entry"] == trade["entry"]
                                closed = trade and trade["exit"]
                                labels.append(
                                    dict(
                                        pool=pool,
                                        code=code,
                                        sector=key["sector"],
                                        i=g.i.iat[j],
                                        stamp=g.dt.iat[j],
                                        year=int(g.dt.iat[j][:4]),
                                        t=j,
                                        clock=clock,
                                        E=trade["pnl"] / start if closed else np.nan,
                                        readyE=loc[trade["exit"]] if closed else np.nan,
                                        **z,
                                    )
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
        with np.load(src / (pool + ".npz")) as old:
            for k, x in arr.items():
                if k.split("_")[0] not in c99.NEW:
                    np.testing.assert_allclose(
                        x, old[k], rtol=0, atol=1e-12, err_msg=pool + k
                    )
        np.savez(root / (pool + ".npz"), dates=cal[a:b], **arr)
    for k, v in [
        ("members", names),
        ("accounts", stats),
        ("signals", signals_log),
        ("history", history),
        ("boundary", bounds),
        ("trades", deals),
        ("fills", fills),
    ]:
        if v:
            pd.DataFrame(v).to_parquet(root / (k + ".parquet"), index=False)
    old = pd.read_parquet(src / "events.parquet").query('clock=="T" and pool!="HIST"')
    f = pd.DataFrame(labels)
    cols = ["pool", "code", "i", "t", "stamp"]
    assert len(old) == sum(f.clock == "E")
    f = f.merge(
        old[cols + ["truth", "ready"]]
        .rename(columns={"ready": "readyT"})
        .assign(clock="E"),
        on=cols + ["clock"],
        how="left",
        validate="1:1",
    )
    assert f.truth.notna().equals(f.clock == "E")
    f["T"] = (f.truth == "sustained").astype(float).where(f.readyT.notna())
    assert (f.Body.dropna() <= f.Touch.dropna()).all()
    if not dev:
        leg = pd.read_parquet(src / "legacy.parquet").query('clock=="T"')
        f = f.merge(
            leg[cols + ["clock", "case", "held"]].assign(clock="E"),
            on=cols + ["clock"],
            how="left",
            validate="1:1",
        )
        assert f.case.count() == 745 and sum(f.held >= 21) == 33
    f.to_parquet(root / "labels.parquet", index=False)
    print(root.name, "account anchors passed", len(stats), flush=True)


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ["dev", "eval"]
    run(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

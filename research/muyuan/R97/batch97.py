"""Build closed, daily, fill and swing ledgers outside Git, with development lock."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from inputs97 import START, L, collect, export, save, sha
from ledger97 import ARMS, POOLS, masks, plans, score, trace, waves


def window(pool, cal, dev):
    if dev:
        return START, L.SPLIT
    if pool in POOLS:
        return L.SPLIT, L.END
    if pool == "LONG":
        return 0, len(cal)
    return int(np.searchsorted(cal, "2026-07-" + pool[-2:])), len(cal)


def align(path, indices, n, base):
    if not len(indices):
        return np.full(n, base, dtype=float)
    key = np.searchsorted(indices, np.arange(n), side="right")
    return np.r_[base, path][key]


def reconcile(stats, ref, my):
    for k in [
        "gross",
        "gross_dd",
        "proxy",
        "trades",
        "blocks",
        "turnover",
        "end_weight",
        "exposure",
    ] + (["equity", "fees", "net", "dd"] if my else []):
        np.testing.assert_allclose(stats[k], ref[k], rtol=1e-8, atol=1e-9, err_msg=k)


def run(ev, sec, o, dev):
    if dev:
        (o / "report").mkdir(parents=True, exist_ok=False)
    else:
        check(o)
    root = o / ("dev" if dev else "eval")
    root.mkdir(exist_ok=True)
    assert not any(root.iterdir())
    tickers, days, cal, audit, original, peers, fl = collect(ev, sec, not dev)
    if not dev:
        my = next(x for x in tickers if x[0] == "MY")
        tickers += [(k, *my[1:]) for k in ["LONG", "JUL01", "JUL31"]]
    stocks = []
    trades = []
    swings = []
    fills = []
    coverage = []
    keys = []
    entries = []
    books = {}
    for order, (pool, code, sector, g) in enumerate(tickers):
        if order % 50 == 0:
            print(root.name, order, flush=True)
        first, last = window(pool, cal, dev)
        n = last - first
        lo, hi = g.i.searchsorted([first, last])
        ix = g.i.to_numpy()[lo:hi] - first
        assert (np.diff(ix) > 0).all()
        my = code == L.MY
        key = {"pool": pool, "code": code, "sector": sector}
        keys.append(key)
        a = g.iloc[lo:hi]
        assert not a[["blocked", "can_sell"]].isna().any().any()
        coverage.append(
            dict(
                **key,
                valid=len(ix),
                empty=int(not len(ix)),
                tail=int(len(ix) > 0 and g.i.iat[-1] < last - 1),
                absent=n - len(ix),
                eligible=int(a.eligible.sum()),
                peer=int(a.industry.notna().sum()),
            )
        )
        signals, x5, x10 = masks(g, lo, hi)
        segments = waves(g, lo, hi) if len(ix) and not dev else []
        if pool.startswith("JUL"):
            for num, (l, r) in enumerate([("08-04", "09-04"), ("10-15", "11-16")], 1):
                segments.append(
                    (
                        int(g.dt.searchsorted("2026-" + l)),
                        int(g.dt.searchsorted("2026-" + r)),
                        f"wave{num}",
                    )
                )
        gap = np.zeros(n)
        day = np.zeros(n)
        if len(ix):
            op = a.open.to_numpy()
            cp = a.close.to_numpy()
            gap[ix[1:]] = np.log(op[1:] / cp[:-1])
            day[ix] = np.log(cp / op)
        books.setdefault(pool, {}).setdefault("prices", []).append([gap, day])
        for arm in ARMS:
            if arm == "Peer" and pool not in POOLS:
                continue
            orders = plans(g, lo, hi, arm, signals[arm], x5, x10)
            if (
                arm == "E"
                and not dev
                and pool in ["ORIG", "MY", "LONG", "JUL01", "JUL31"]
            ):
                c = g.close.to_numpy()
                standard = L.schedule(
                    c, g.open.to_numpy(), L.baseline(g, lo, hi), L.rules(c)[1], hi, "E"
                )
                # Stress retains the historical repeated stop calendar.
                assert [k for k, v in standard.items() if v[0] == 1] == [
                    k for k, v in orders.items() if v[0] == 1
                ]
                orders = standard
            for scene in ["normal"] if dev else L.SCENES:
                label = dict(**key, arm=arm, scene=scene)
                if len(ix):
                    stats, events, deals, path, cost = trace(
                        g, days if my else None, lo, hi, orders, scene
                    )
                    w, after, nav = [
                        align(x[lo:hi], ix, n, 1.0 if j == 2 else 0.0)
                        for j, x in enumerate(path)
                    ]
                    if not dev and arm == "E" and pool in ["ORIG", "MY", "LONG"]:
                        old = {"ORIG": "peers", "MY": "MY_eval", "LONG": "MY_all"}[pool]
                        if pool == "LONG":
                            # R89 ends one session earlier. Check its exact prefix before
                            # comparing the extended ledger; the last day is flat.
                            prev = L.replay(g, days, lo, hi - 1, orders, scene)[0]
                            reconcile(prev, original.loc[old, code, scene], True)
                            assert (
                                prev["equity"] == stats["equity"]
                                and stats["end_weight"] == 0.0
                            )
                        else:
                            reconcile(stats, original.loc[old, code, scene], my)
                    if not dev and arm == "E" and pool == "JUL31" and scene == "normal":
                        assert round(stats["equity"], 2) == 382748.92
                    if not dev and scene == "normal":
                        swings.extend(
                            dict(**key, arm=arm, **z)
                            for z in score(g, segments, signals[arm], path)
                        )
                    if not dev:
                        fills.extend(dict(**label, **z) for z in events)
                        trades.extend(dict(**label, **z) for z in deals)
                        entries.extend(
                            dict(**label, stamp=g.dt.iat[j], action=v[1])
                            for j, v in orders.items()
                            if j >= lo
                            and arm != "Hold"
                            and v[0] == 1
                            and scene == "normal"
                        )
                else:
                    stats = {"blocks": 0, "trades": 0, "gross": 0, "fees": 0}
                    cost = 0.0
                    nav = np.ones(n)
                    after = w = np.zeros(n)
                stocks.append(
                    dict(
                        **label,
                        cost=cost,
                        blocks=stats["blocks"],
                        fills=stats["trades"],
                        fees=stats["fees"],
                        gross=stats["gross"],
                        net=nav[-1] - 1,
                        end_weight=w[-1],
                        stale=coverage[-1]["tail"] * w[-1] * nav[-1],
                    )
                )
                books[pool].setdefault(arm + "_" + scene, []).append([nav, w, after])
    for pool, book in books.items():
        first, last = window(pool, cal, dev)
        np.savez(
            root / (pool + ".npz"),
            dates=cal[first:last],
            **{k: np.array(v) for k, v in book.items()},
        )
    export(
        root.parent,
        "dev_coverage" if dev else "coverage",
        pd.DataFrame(coverage)
        .drop(columns=["code", "sector"])
        .groupby("pool")
        .agg(
            names=("valid", "size"),
            active_days=("valid", "sum"),
            no_sessions=("empty", "sum"),
            ended=("tail", "sum"),
            without_bar=("absent", "sum"),
            eligible=("eligible", "sum"),
            industry=("peer", "sum"),
        )
        .reset_index(),
    )
    if not dev:
        q = pd.DataFrame(trades)
        z = q.query("pool=='ORIG' and arm=='E' and scene=='normal'").dropna(
            subset=["exit"]
        )
        cols = ["code", "signal", "entry", "exit", "held"]
        assert len(z) == 745 and z[cols].reset_index(drop=True).equals(
            peers[cols].reset_index(drop=True)
        )
        for name, s in fl.items():
            z = z.assign(**{name: peers.case.isin(s).to_numpy()})
        z.to_parquet(root / "original.parquet", index=False)
        assert (
            len(
                [
                    v
                    for v in swings
                    if v["pool"] == "ORIG"
                    and v["arm"] == "E"
                    and v["move"] >= 0.2 - 1e-12
                ]
            )
            == 114
        )
        for label, records in zip(
            ["trades", "fills", "waves", "decisions"], [trades, fills, swings, entries]
        ):
            pd.DataFrame(records).to_parquet(root / (label + ".parquet"), index=False)
    for label, records in [
        ("members", keys),
        ("stocks", stocks),
        ("coverage", coverage),
    ]:
        pd.DataFrame(records).to_parquet(root / (label + ".parquet"), index=False)
    save(root / "audit.json", audit)


def lock(o):
    return {
        x.relative_to(o).as_posix(): sha(x)
        for x in sorted((o / "dev").iterdir())
        + [o / "report/power.csv", o / "report/dev_coverage.csv"]
    }


def check(o):
    assert lock(o) == json.loads((o / "report/lock.json").read_bytes())
    assert pd.read_csv(o / "report/power.csv").shape[0] == 84


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ("dev", "eval")
    run(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

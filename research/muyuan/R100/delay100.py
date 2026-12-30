"""Post-registration sensitivity only. Retain the R99 delayed K7 shadow's accepted buy orders."""

import sys
from pathlib import Path

import data100 as c
import numpy as np
import pandas as pd
from book100 import policy
from data100 import d


def admitted(g, lo, shadow):
    active = False
    pending = None
    allowed = set()
    # Same order-of-events as R87. Admission of a buy uses state before its next opening.
    for j in range(lo, len(g)):
        if pending is None and j - 1 in shadow:
            buy = shadow[j - 1][0] == 1.0
            if buy != active:
                pending = (j + d.L.SCENES["delay"][1], buy)
                if buy:
                    allowed.add(j - 1)
        if pending and j >= pending[0]:
            if pending[1]:
                active = not g.blocked.iat[j]
            elif not g.can_sell.iat[j]:
                continue
            else:
                active = False
            pending = None
    return allowed


def sensitivity(ev, o):
    c.verify(o)
    root = o / "eval"
    data = pd.read_parquet(root / "choices.parquet")
    choices = {
        key: dict(zip(q.j, q.wait)) for key, q in data.groupby(["pool", "code", "arm"])
    }
    ref = pd.read_parquet(root / "trades.parquet").query('scene=="delay" and arm=="K7"')
    keys = {
        key: list(zip(q.signal, q.entry)) for key, q in ref.groupby(["pool", "code"])
    }
    curves = {}
    fills = {}
    sales = {}
    for g, rows, lo, cal, start in c.source(ev, False):
        pool, code = g.pool.iat[0], g.code.iat[0]
        ix = g.i.to_numpy()[lo:] - start
        _, x, shadow = c.clocks(g, lo)
        allowed = admitted(g, lo, shadow)
        for arm in c.NEW:
            if pool.startswith("JUL") and arm == "Peer":
                continue
            early = policy(g, lo, shadow, x, arm, choices.get((pool, code, arm), {}))
            # If a new exit is lost while the delayed buy is pending, preserve the original D order.
            plan = {j: z for j, z in shadow.items() if z[0] == 0 or j in allowed}
            plan.update({j: z for j, z in early.items() if z[0] == 0})
            if len(ix):
                _, _, tx, (_, _, v), _ = d.ledger.trace(
                    g, rows, lo, len(g), plan, "delay"
                )
                nav = d.align(v[lo:], ix, len(cal), 1.0)
            else:
                tx = []
                nav = np.ones(len(cal))
            assert [(z["signal"], z["entry"]) for z in tx] == keys.get(
                (pool, code), []
            ), (pool, code, arm)
            curves.setdefault((pool, arm), []).append(nav)
            fills.setdefault((pool, arm), []).append(len(tx))
            sales.setdefault((pool, arm), []).append(
                sum(z["exit"] is not None for z in tx)
            )
    records = []
    for (pool, arm), v in curves.items():
        path = np.mean(v, axis=0)
        with np.load(root / (pool + ".npz")) as book:
            anchor = book["K7_delay"][:, 0, :].mean(axis=0)
            pre = book[arm + "_delay"][:, 0, :].mean(axis=0)
        records.append(
            {
                "pool": pool,
                "arm": arm,
                "buys": sum(fills[pool, arm]),
                "closed": sum(sales[pool, arm]),
                "fixed_net": path[-1] - 1,
                "dd": d.dd(path),
                "K7": anchor[-1] - 1,
                "vs_K7": path[-1] - anchor[-1],
                "registered": pre[-1] - 1,
            }
        )
    d.export(o, "fixed_delay", records)
    print("Post-hoc matched delay verified", len(records), flush=True)


if __name__ == "__main__":
    assert __debug__
    sensitivity(*map(Path, sys.argv[1:]))

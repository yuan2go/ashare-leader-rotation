"""Compare exits under frozen, online K7 buying decisions. No episode label is read by policy."""

import sys
from pathlib import Path

import data101 as c
import numpy as np
import pandas as pd
from data101 import d


def estimates(root):
    f = pd.read_parquet(root / "forecast.parquet")
    rows = []
    for arm in ["Dynamic", "Direct", "Refresh", "Lake"]:
        z = f[f.study == ("Lake" if arm == "Lake" else "Price")]
        if arm in ("Direct", "Dynamic"):
            z = z[z.step == 0]
        q = z[
            [
                "pool",
                "code",
                "j",
                "watch",
                "x_date",
                "stamp",
                "step",
                "full",
                "gain",
                "loss",
                "fixed",
            ]
        ].copy()
        q["arm"] = arm
        q["p"] = z["pOffsetI" if arm == "Lake" else "pOffsetZ"]
        q["estimated"] = z["direct" if arm == "Direct" else "ev"]
        q["wait"] = q.estimated.isna() | (q.estimated > 0)
        rows.append(q)
    scores = pd.concat(rows, ignore_index=True)
    assert not scores.duplicated(["pool", "code", "arm", "j"]).any()
    scores.to_parquet(root / "choices.parquet", index=False)
    return {
        key: dict(zip(g.j, g.wait))
        for key, g in scores.groupby(["pool", "code", "arm"])
    }


def policy(g, lo, shadow, x, arm, choices):
    """Shadow position and real position may differ after U, never create a fresh buy."""
    plan = {}
    pending = live = False
    u = None
    close = g.close.to_numpy()
    for j in range(lo, len(g)):
        if pending:
            live = not g.blocked.iat[j]
            pending = False
        order = shadow.get(j)
        if order and order[0] == 1:
            plan[j] = order
            pending = True
            live = False
            u = None
        elif order:
            if live:
                plan[j] = order
            live = False
        elif live:
            if u is None and x[j]:
                u = j
                line = close[j - 5 : j].min()
                recovered = False
            if u is None:
                continue
            h = j - u
            if h > 3:
                continue
            if arm in ["R1", "R2", "R3"]:
                recovered = recovered or close[j] >= line
                exit_now = h == int(arm[1]) and not recovered
            elif h == 0 or arm in ("Refresh", "Lake"):
                exit_now = not choices.get(j, True)
            else:
                exit_now = False
            if exit_now:
                plan[j] = (0.0, "exit_" + arm + "_" + str(h))
                live = False
    assert [j for j, x in shadow.items() if x[0] == 1] == [
        j for j, x in plan.items() if x[0] == 1
    ]
    return plan


def run(ev, o, dev):
    if not dev:
        c.verify(o)
    root = d.split(o, dev)
    src = d.split(ev / "R100/v1", dev)
    actions = estimates(root)
    stats = []
    deals = []
    fills = []
    waves = []
    books = {}
    members = pd.read_parquet(src / "members.parquet")
    members.to_parquet(root / "members.parquet", index=False)
    for number, (g, rows, lo, cal, a) in enumerate(c.source(ev, dev)):
        if number % 100 == 0:
            print(root.name, "accounts", number, flush=True)
        pool = g.pool.iat[0]
        code = g.code.iat[0]
        member = members.iloc[number]
        assert (pool, code) == (member.pool, member.code)
        _, x, shadow = c.clocks(g, lo)
        ix = g.i.to_numpy()[lo:] - a
        n = len(cal)
        seg = d.ledger.waves(g, lo, len(g)) if not dev and len(ix) else []
        if pool.startswith("JUL"):
            for j, (l, r) in enumerate([("08-04", "09-04"), ("10-15", "11-16")], 1):
                seg.append(
                    (
                        int(g.dt.searchsorted("2026-" + l)),
                        int(g.dt.searchsorted("2026-" + r)),
                        f"wave{j}",
                    )
                )
        book = books.setdefault(pool, {})
        mask = np.zeros(len(g), bool)
        for j, (v, _) in shadow.items():
            mask[j] = v == 1
        for arm in c.NEW:
            if pool.startswith("JUL") and arm == "Lake":
                continue
            plan = policy(g, lo, shadow, x, arm, actions.get((pool, code, arm), {}))
            for scene in ["normal"] if dev else d.L.SCENES:
                key = {"pool": pool, "code": code, "arm": arm, "scene": scene}
                if len(ix):
                    st, e, t, path, cost = d.ledger.trace(
                        g, rows, lo, len(g), plan, scene
                    )
                    w, after, nav = [
                        d.align(v[lo:], ix, n, float(j == 2))
                        for j, v in enumerate(path)
                    ]
                    assert all(x["target"] in [0.0, 1.0] for x in e)
                    if not rows:
                        assert np.allclose(w, np.round(w)) and np.allclose(
                            after, np.round(after)
                        )
                    deals.extend(dict(**key, **z) for z in t)
                    fills.extend(dict(**key, **z) for z in e)
                    if not dev and scene == "normal":
                        waves.extend(
                            dict(**key, **z) for z in d.ledger.score(g, seg, mask, path)
                        )
                else:
                    nav = np.ones(n)
                    w = after = np.zeros(n)
                    cost = 0.0
                    st = {"blocks": 0, "trades": 0, "fees": 0, "gross": 0}
                book.setdefault(arm + "_" + scene, []).append([nav, w, after])
                stats.append(
                    dict(
                        **key,
                        signals=int(mask.sum()),
                        blocked=st["blocks"],
                        fills=st["trades"],
                        fees=st["fees"],
                        gross=st["gross"],
                        net=nav[-1] - 1,
                        cost=cost,
                        stale=member.ended * w[-1] * nav[-1],
                    )
                )
    names = c.ANCHORS
    for pool, book in books.items():
        with np.load(src / (pool + ".npz")) as old:
            base = {
                k: old[k]
                for k in old.files
                if k.split("_")[0] in names + ["prices", "dates"]
            }
        np.savez(root / (pool + ".npz"), **base, **book)
    for k, t in [
        ("accounts", stats),
        ("trades", deals),
        ("fills", fills),
        ("waves", waves),
    ]:
        if k == "waves" and dev:
            continue
        pri = pd.read_parquet(src / (k + ".parquet"))
        new = pd.DataFrame(t)
        prior = pri[pri.arm.isin(names)][new.columns]
        out = pd.concat([prior, new], ignore_index=True)
        if k == "trades":
            compare = []
            cols = ["pool", "code", "scene", "signal", "entry"]
            for arm in c.NEW:
                ref = prior[prior.arm == "K7"]
                if arm == "Lake":
                    ref = ref[~ref.pool.str.startswith("JUL")]
                z = ref.merge(
                    new[new.arm == arm],
                    on=cols,
                    how="outer",
                    indicator=True,
                    validate="1:1",
                )
                compare.extend(
                    {
                        "pool": p,
                        "scene": s,
                        "arm": arm,
                        "n": len(g),
                        "same": sum(g._merge == "both"),
                        "prior_only": sum(g._merge == "left_only"),
                        "new_only": sum(g._merge == "right_only"),
                    }
                    for (p, s), g in z.groupby(["pool", "scene"])
                )
                assert z.loc[z.scene != "delay", "_merge"].eq("both").all()
            pd.DataFrame(compare).to_csv(
                root / "keys.csv", index=False, lineterminator="\n"
            )
        out.to_parquet(root / (k + ".parquet"), index=False)
    print("exit replays", len(stats), "new account scenarios", flush=True)


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ("dev", "eval")
    run(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

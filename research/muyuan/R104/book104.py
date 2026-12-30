"""Only original K clocks may start an order. All actual fills use the K7 exit."""

import sys
from pathlib import Path

import data104 as c
import numpy as np
import pandas as pd
from data100 import old
from data104 import d


def vote(arm, s):
    if s.status != "OK":
        return s.status
    if arm.startswith("Rise") and not s.rise:
        return "no_advance"
    if arm.startswith("Quality") or (arm.startswith("Streak") and s.loss_count >= 2):
        if not s.rise:
            return "no_advance"
        if s.eff_v <= 0:
            return "inefficient"
        if not s.repair:
            return "unrecovered"
    return "order"


def reprice(g, rows, actions):
    updated = g.copy()
    days = rows.copy() if rows else None
    for rec in actions:
        if rec["reason"] != "order":
            continue
        j = rec["t"] + 1
        assert updated.dt.iat[j] == rec["day"] and not g.blocked.iat[j]
        updated.iat[j, updated.columns.get_loc("open")] = rec["price"]
        if days:
            days[j] = dict(rows[j], open=rec["raw_buy"], op=rec["price"])
    return updated, days


def choose(g, rows, lo, shadow, x, arm, choices):
    requests = []
    mask = np.zeros(len(g), bool)
    for t, (action, _) in shadow.items():
        if action != 1:
            continue
        s = choices[t]
        assert s.watch == g.dt.iat[t] and arm.endswith(s.horizon)
        reason = vote(arm, s)
        if reason == "order" and not s.tradable:
            reason = "price_limit"
        mask[t] = reason == "order"
        requests.append(
            {
                "t": t,
                "watch": s.watch,
                "reason": reason,
                "day": s.day,
                "confirm": s.confirm,
                "execution": s.execution,
                "price": s.price,
                "raw_buy": s.raw_buy,
                "premium": s.premium,
            }
        )
    px, _ = reprice(g, rows, requests)
    plan = old.orders(px, lo, "K7", mask, x)
    for z in requests:
        j = z["t"]
        if z["reason"] == "order" and plan.get(j, (0,))[0] != 1:
            z["reason"] = "busy"
        z["signal"] = g.dt.iat[j] if z["reason"] == "order" else None
    assert sum(z["signal"] is not None for z in requests) == sum(
        v[0] == 1 for v in plan.values()
    )
    return plan, requests


def run(ev, o, dev):
    if not dev:
        c.verify(o)
    root = d.split(o, dev)
    src = d.split(ev / "R103/v1", dev)
    events = pd.read_parquet(root / "events.parquet")
    actions = {
        k: {s.t: s for s in v.itertuples()}
        for k, v in events.groupby(["pool", "code", "horizon"])
    }
    requests = []
    stats = []
    deals = []
    fills = []
    waves = []
    segments = []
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
        seg = d.ledger.waves(g, lo, len(g)) if len(ix) else []
        confirms = {j: y for j, y, k in d.L.swings(g.close.to_numpy()) if k == "high"}
        for l, b, _ in seg:
            assert l < b < confirms[b]
            segments.append(
                {
                    "pool": pool,
                    "code": code,
                    "sector": member.sector,
                    "start": int(g.i.iat[l]) - a,
                    "end": int(g.i.iat[b]) - a,
                    "known": int(g.i.iat[confirms[b]]) - a,
                    "width": np.log(g.close.iat[b] / g.close.iat[l]),
                }
            )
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
            if pool.startswith("EXT"):
                continue
            plan, decisions = choose(
                g, rows, lo, shadow, x, arm, actions.get((pool, code, arm[-2:]), {})
            )
            px, days = reprice(g, rows, decisions)
            requests.extend(dict(pool=pool, code=code, arm=arm, **z) for z in decisions)
            mask[:] = False
            for j, (v, _) in plan.items():
                mask[j] = v == 1
            for scene in ["normal"] if dev else d.L.SCENES:
                key = {"pool": pool, "code": code, "arm": arm, "scene": scene}
                if len(ix):
                    st, e, t, path, cost = d.ledger.trace(
                        g if scene == "delay" else px,
                        rows if scene == "delay" else days,
                        lo,
                        len(g),
                        plan,
                        scene,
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
                            dict(**key, **z)
                            for z in d.ledger.score(px, seg, mask, path)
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
    pd.DataFrame(segments).to_parquet(root / "segments.parquet", index=False)
    q = pd.DataFrame(requests)
    q.to_parquet(root / "actions.parquet", index=False)
    opportunities = pd.read_parquet(root / "events.parquet").query("pool!='HIST'")
    pair = ["pool", "code", "watch", "t"]
    for arm in c.NEW:
        expected = opportunities[
            (~opportunities.pool.str.startswith("EXT"))
            & (opportunities.horizon == arm[-2:])
        ]
        got = q[q.arm == arm]
        assert (
            len(got)
            == len(expected)
            == len(got.merge(expected[pair], on=pair, validate="1:1"))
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
                ref = prior[(prior.arm == "K7") & ~prior.pool.str.startswith("EXT")]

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
                if not arm.startswith("Wait"):
                    assert not ((z.scene != "delay") & z._merge.eq("right_only")).any()

            pd.DataFrame(compare).to_csv(
                root / "keys.csv", index=False, lineterminator="\n"
            )
        out.to_parquet(root / (k + ".parquet"), index=False)
    print("entry replays", len(stats), "new account scenarios", flush=True)


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ("dev", "eval")
    run(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

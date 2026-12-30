"""Only original K clocks may start an order. All actual fills use the K7 exit."""

import sys
from pathlib import Path

import data103 as c
import numpy as np
import pandas as pd
from data100 import CAP, old, r78
from data103 import d


def estimates(root):
    f = pd.read_parquet(root / "forecast.parquet")
    keys = ["pool", "code", "watch", "j"]
    scores = []
    for study, col in [("Price", "OffsetZ"), ("Lake", "OffsetI")]:
        sel = f[f.study == study]

        def sub(task, tag, sel=sel, col=col):
            a = sel[sel.task == task][keys + ["p" + col, "q90" + col]]
            return a.rename(columns={"p" + col: tag, "q90" + col: tag + "_cut"})

        z = sub("KLoss", "loss").merge(sub("K20", "win"), on=keys, validate="1:1")
        z["arm"] = study
        z["available"] = z[["loss", "loss_cut", "win", "win_cut"]].notna().all(axis=1)
        z["vote"] = z.available & (z.loss > z.loss_cut) & (z.win <= z.win_cut)
        scores.append(z)
    z = pd.concat(scores, ignore_index=True)
    z.to_parquet(root / "choices.parquet", index=False)
    return {k: dict(zip(g.j, g.vote)) for k, g in z.groupby(["pool", "code", "arm"])}


def realized(g, rows, a, b, capital):
    """Normal fills only. Called on an actual sale, before the next close decision."""
    assert a < b
    if not rows:
        tax = 10 if g.dt.iat[b] < "2023-08-28" else 5
        return (
            capital
            * (g.open.iat[b] / g.open.iat[a])
            * (1 - 4.5e-4)
            * (1 - (4.5 + tax) * 1e-4)
        )
    e = r78.e
    qty = e.can_buy(e.open_price(rows[a], False, 2), capital, rows[a]["date"])
    assert qty > 0
    cash = capital + r78.fill(rows[a], qty, False, 2)[0]
    for j in range(a + 1, b + 1):
        cash += e.rounded(qty * rows[j]["div"] * 100)
        qty = r78.increase(qty, rows[j]["bonus"])
    return cash + r78.fill(rows[b], qty, True, 2)[0]


def skip_once(g, rows, lo, shadow):
    """Subset of K7. Consume one and only one signal after a realized loss."""
    skip = False
    buy = None
    sale = False
    capital = CAP if rows else 1.0
    veto = {}
    for j in range(lo, len(g)):
        if sale and g.can_sell.iat[j]:
            end = realized(g, rows, buy, j, capital)
            skip = end < capital
            capital = end
            sale = False
            buy = None
        if j in shadow:
            if shadow[j][0] == 1:
                assert buy is None
                veto[j] = skip
                skip = False
            elif buy is not None:
                sale = True
        if j - 1 in veto and not veto[j - 1] and not g.blocked.iat[j]:
            buy = j
            if j in shadow and shadow[j][0] == 0:
                sale = True
    return veto


def choose(g, rows, lo, shadow, x, arm, choices):
    lag = {"Wait1": 1, "Wait3": 3}.get(arm, 0)
    requests = []
    mask = np.zeros(len(g), bool)
    veto = skip_once(g, rows, lo, shadow) if arm == "Skip" else {}
    restore = False
    for t, (action, _) in shadow.items():
        if action != 1:
            continue
        j = t + lag
        why = "order"
        if lag:
            if j >= len(g):
                why = "censored"
            elif g.blocked.iat[t + 1]:
                why = "original_block"
            elif any(k in shadow for k in range(t + 1, j + 1)):
                why = "expired"
            elif not g.eligible.iat[j]:
                why = "ineligible"
            elif g.close.iat[j] <= g.close.iat[t]:
                why = "no_advance"
        elif arm == "Skip":
            if veto[t]:
                why = "skip_loss"
        elif arm in ("Price", "Lake"):
            if restore:
                restore = False
            elif choices.get(t, False):
                why = "skip_score"
                restore = True
        if why == "order":
            assert not mask[j]
            mask[j] = True
        requests.append({"t": t, "watch": g.dt.iat[t], "check": j, "reason": why})
    # K7 uses the real entry open, ignores pre-entry highs and never stacks orders.
    plan = old.orders(g, lo, "K7", mask, x)
    for z in requests:
        j = z["check"]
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
    src = d.split(ev / "R102/v1", dev)
    actions = estimates(root)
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
            if pool.startswith("JUL") and arm == "Lake":
                continue
            plan, decisions = choose(
                g, rows, lo, shadow, x, arm, actions.get((pool, code, arm), {})
            )
            requests.extend(dict(pool=pool, code=code, arm=arm, **z) for z in decisions)
            mask[:] = False
            for j, (v, _) in plan.items():
                mask[j] = v == 1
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
    pd.DataFrame(segments).to_parquet(root / "segments.parquet", index=False)
    q = pd.DataFrame(requests)
    q.to_parquet(root / "actions.parquet", index=False)
    opportunities = pd.read_parquet(root / "events.parquet").query("pool!='HIST'")
    pair = ["pool", "code", "watch", "t"]
    for arm in c.NEW:
        expected = (
            opportunities[~opportunities.pool.str.startswith("JUL")]
            if arm == "Lake"
            else opportunities
        )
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

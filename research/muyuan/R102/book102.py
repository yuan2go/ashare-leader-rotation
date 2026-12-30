"""Causal single-security decisions. No future wave labels or aggregate capital."""

import sys
from pathlib import Path

import data102 as c
import numpy as np
import pandas as pd
from data102 import d


def estimates(root):
    f = pd.read_parquet(root / "forecast.parquet")
    scores = []
    for arm, study, col in [
        ("Shield", "Price", "OffsetZ"),
        ("Lake", "Lake", "OffsetI"),
    ]:
        z = f[(f.study == study) & f.task.isin(["K20", "U10"])].copy()
        z["arm"] = arm
        z["p"] = z["p" + col]
        z["cut"] = z["q90" + col]
        z["vote"] = (z.p > z.cut).astype(float).where(z.p.notna() & z.cut.notna())
        scores.append(
            z[
                [
                    "pool",
                    "code",
                    "watch",
                    "arm",
                    "stamp",
                    "j",
                    "task",
                    "p",
                    "cut",
                    "vote",
                ]
            ]
        )
    z = pd.concat(scores, ignore_index=True)
    z.to_parquet(root / "choices.parquet", index=False)
    return {k: dict(zip(g.j, g.vote)) for k, g in z.groupby(["pool", "code", "arm"])}


def after(g, lo, shadow):
    # Once per normal liquidation. A new primary buy takes precedence.
    out = {}
    live = False
    pending = None
    deadline = -1
    extra = False
    peak = hurdle = np.nan
    close, op, block, sell, eligible = [
        g[k].to_numpy() for k in ["close", "open", "blocked", "can_sell", "eligible"]
    ]
    for j in range(lo, len(g)):
        primary = shadow.get(j, (None,))[0] == 1
        if primary:
            deadline = -1
        if pending is not None:
            if pending == "sell":
                if not sell[j]:
                    continue
                live = False
                if not extra and not primary:
                    hurdle = peak
                    deadline = j + 19
            elif not block[j]:
                live = True
                extra = pending == "rebuy"
                peak = op[j]
            pending = None
        if live:
            peak = max(peak, close[j])
            if close[j] <= 0.93 * peak:
                out[j] = (0.0, "drawdown")
                pending = "sell"
        elif primary:
            out[j] = shadow[j]
            pending = "buy"
        elif j <= deadline and eligible[j] and close[j] > hurdle:
            deadline = -1
            out[j] = (1.0, "reenter_After")
            pending = "rebuy"
    return out


def policy(g, lo, shadow, x, arm, choices):
    if arm == "After":
        return after(g, lo, shadow)
    close, op, block, sell, eligible = [
        g[k].to_numpy() for k in ["close", "open", "blocked", "can_sell", "eligible"]
    ]
    out = {}
    live = inside = broken = retry = False
    pending = None
    for j in range(lo, len(g)):
        if pending == "sell" and sell[j]:
            live = False
            pending = None
        if pending == "buy":
            live = not block[j]
            pending = None
            if live:
                peak = op[j]
        if j in shadow:
            target, _ = shadow[j]
            if target == 1:
                assert not live and pending is None
                out[j] = shadow[j]
                t = j
                inside = True
                broken = retry = False
                pending = "buy"
            else:
                inside = retry = False
                if live and not pending:
                    out[j] = shadow[j]
                    pending = "sell"
            continue
        if pending or not inside:
            continue
        if live and not broken:
            peak = max(peak, close[j])
            if x[j]:
                broken = True
                if arm in ("Shield", "Lake"):
                    votes = np.array([choices.get(k, np.nan) for k in (t, j)])
                    if np.isnan(votes).all() or (votes == 1).any():
                        continue
                line = close[j - 5 : j].min()
                retry = True
                pending = "sell"
                out[j] = (0.0, "first_break")
        elif (
            retry
            and not live
            and eligible[j]
            and (close[j] > peak if arm == "High" else close[j] >= line)
        ):
            retry = False
            pending = "buy"
            out[j] = (1.0, "reenter_" + arm)
    return out


def run(ev, o, dev):
    if not dev:
        c.verify(o)
    root = d.split(o, dev)
    src = d.split(ev / "R101/v1", dev)
    actions = estimates(root)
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
            plan = policy(g, lo, shadow, x, arm, actions.get((pool, code, arm), {}))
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
                if arm != "After":
                    assert not ((z.scene != "delay") & z._merge.eq("left_only")).any()

            pd.DataFrame(compare).to_csv(
                root / "keys.csv", index=False, lineterminator="\n"
            )
        out.to_parquet(root / (k + ".parquet"), index=False)
    print("exit replays", len(stats), "new account scenarios", flush=True)


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ("dev", "eval")
    run(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

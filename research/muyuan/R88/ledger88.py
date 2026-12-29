"""Signal calendars, continuous accounts and an additive bridge to original entry cycles."""

import itertools
import sys
from pathlib import Path

import data88
import numpy as np
import pandas as pd
from cash84 import SCENES
from data85 import END, MY, SPLIT, baseline, bounds, rules
from fit84 import verify
from score83 import table
from timing87 import replay, wave_score
from trend84 import swings

ARMS = ["E", "First"] + [
    op + str(k)
    for k in data88.CLOCKS
    for op in ["Exit", "Trim", "Back", "Extend", "All"]
]


def clock(c, o, t, d):
    line = max(c[t - 10 : t])
    p = o[t + 1]
    return c[d] < min(line, p), c[d] > max(line, p) and np.mean(
        c[t + 1 : d + 1] > line
    ) >= 0.5


def schedule(c, o, seq, stops, end, arm):
    orders = {}
    for j, b in enumerate(seq):
        t, u = b["t"], b["u"]
        limit = seq[j + 1]["t"] if j + 1 < len(seq) else end
        orders[t] = (1.0, "enter")
        extend = False
        for k in data88.CLOCKS:
            d = t + k
            if d >= limit or (u is not None and d >= u):
                break
            if arm != "First" and not arm.endswith(str(k)):
                continue
            weak, strong = clock(c, o, t, d)
            if arm.startswith("Extend"):
                extend = strong
            elif weak or arm.startswith("All"):
                orders[d] = (0.5 if arm.startswith("Trim") else 0.0, "early")
                if arm.startswith("Back"):
                    for x in range(d + 1, limit if u is None else u):
                        if c[x] > max(o[t + 1], max(c[t - 10 : t])):
                            orders[x] = (1.0, "restore")
                            break
                break
        if u is None:
            continue
        # Repeat active stops after a missed order as in the original delayed replay.
        for x in range(u, limit):
            if extend:
                if x in stops["X10"] or x >= u + 5:
                    orders[x] = (0.0, "extended")
            elif x in stops["X5"]:
                orders[x] = (0.0, "break")
    return orders


def bridge(g, seq, path, end, orders, meta):
    c, o = g.close.to_numpy(), g.open.to_numpy()
    w, _, nav = path

    def before(i):
        if i >= end:
            return nav[end - 1]
        return nav[i - 1] * (1 + w[i - 1] * (o[i] / c[i - 1] - 1))

    for j, b in enumerate(seq):
        t, u, buy, sell = (b[x] for x in ("t", "u", "entry", "exit"))
        if sell is None:
            continue
        limit = seq[j + 1]["t"] if j + 1 < len(seq) else end
        r = before(limit + 1) / before(buy) - 1
        base = o[sell] / o[buy] - 1
        if meta["arm"] == "E":
            assert abs(r - base) < 1e-9
        early = next(
            (d - t for d in range(buy, u) if d in orders and orders[d][1] == "early"), 0
        )
        yield {
            **meta,
            "signal": g.dt.iat[t],
            "entry": g.dt.iat[buy],
            "exit": g.dt.iat[sell],
            "held": sell - buy,
            "short": int(sell - buy <= 5),
            "base": base,
            "gross": r,
            "delta": r - base,
            "early": early,
            "extended": int(orders[u][1] == "extended" if u in orders else True),
            "restore": int(
                any(x in orders and orders[x][1] == "restore" for x in range(buy, u))
            ),
        }


def account(ev, dest):
    verify(dest, "eval")
    panels, days, _ = data88.inputs(ev)
    out = dest / "report"
    ref = (
        pd.read_csv(data88.PREV / "report/books.csv", dtype={"code": str})
        .query("arm=='E'")
        .set_index(["sample", "code", "scene"])
    )
    group = (
        pd.read_csv(data88.HERE.parent / "R50/report/coverage.csv", dtype={"code": str})
        .set_index("code")
        .group
    )
    accounts = []
    fills = []
    paired = []
    offsets = {}
    for code, g in panels.items():
        my = code == MY
        c, o = g.close.to_numpy(), g.open.to_numpy()
        stops = rules(c)[1]
        for sample in ["MY_eval", "MY_all"] if my else ["peers"]:
            lo, hi = (0, len(c)) if sample == "MY_all" else bounds(g)
            seq = baseline(g, lo, hi)
            waves = [
                (a, b)
                for (a, _, kind), (b, _, _) in itertools.pairwise(swings(c[:hi]))
                if kind == "low" and a >= lo and c[b] / c[a] - 1 >= 0.2 - 1e-12
            ]
            for arm in ARMS:
                orders = schedule(c, o, seq, stops, hi, arm)
                for scene in SCENES:
                    stats, trades, path = replay(
                        g, days if my else None, lo, hi, orders, scene
                    )
                    meta = {"sample": sample, "code": code, "arm": arm, "scene": scene}
                    if arm == "E" and (my or scene != "delay"):
                        old = ref.loc[sample, code, scene]
                        for name in [
                            "gross",
                            "gross_dd",
                            "exposure",
                            "equity",
                            "dd",
                            "fees",
                            "proxy",
                        ]:
                            if stats[name] is not None:
                                assert np.isclose(stats[name], old[name], atol=1e-8), (
                                    meta,
                                    name,
                                )
                    if my:
                        fills.extend(dict(**meta, **t) for t in trades)
                    if scene == "normal":
                        paired.extend(
                            bridge(
                                g,
                                seq,
                                path,
                                hi,
                                orders,
                                {
                                    "sample": sample,
                                    "code": code,
                                    "arm": arm,
                                    "sector": "MY" if my else group[code],
                                },
                            )
                        )
                        cov, ret, count = wave_score(c, o, lo, hi, waves, path)
                        signed = sum(
                            np.log(path[-1][b] / path[-1][a]) for a, b in waves
                        )
                        width = sum(np.log(c[b] / c[a]) for a, b in waves)
                        stats.update(
                            big=count,
                            captured=cov[0],
                            signed=signed,
                            width=width,
                            period=hi - lo,
                        )
                        n = hi - lo if my else END - SPLIT
                        case = offsets.setdefault((sample, arm), np.zeros((n, 2)))
                        ix = np.arange(n) % len(ret)
                        case[:, 0] += cov[ix]
                        case[:, 1] += ret[ix]
                    accounts.append(dict(**meta, **stats))
        print("replayed", code, flush=True)
    a = pd.DataFrame(accounts)
    table(out / "accounts.csv", a)
    table(out / "fills.csv", fills)
    pairs = pd.DataFrame(paired)
    old = pd.read_csv(
        data88.PREV.parent / "R85/report/trades.csv", dtype={"code": str}
    ).query("arm=='I_X5' and scene=='normal'")
    audit = pairs.query("arm=='E'").merge(
        old, on=["sample", "code", "entry", "exit", "held"], validate="1:1"
    )
    assert len(audit) == len(old) == len(pairs[pairs.arm == "E"])
    np.testing.assert_allclose(audit.base, audit.gross_y, atol=1e-9)
    assert all(
        len(d) == 745 and d.short.sum() == 276
        for _, d in pairs.query("sample=='peers'").groupby("arm")
    )
    table(out / "pairs.csv", pairs)
    summary = []
    for (sample, arm, scene), d in a.groupby(["sample", "arm", "scene"]):
        row = {"sample": sample, "arm": arm, "scene": scene}
        for key in [
            "exposure",
            "gross",
            "proxy",
            "gross_dd",
            "turnover",
            "net",
            "dd",
            "equity",
            "fees",
            "restores",
            "blocks",
        ]:
            row[key] = d[key].mean()
        if scene == "normal":
            row["retained"] = d.signed.sum() / d.width.sum()
            for x, key in zip(offsets[sample, arm].T, ["cover", "log"]):
                v = x / (d.big.sum() if key == "cover" else len(d))
                row[key] = v[0]
                row[key + "_shift"] = v[1:].mean()
                row[key + "_rank"] = (v >= v[0] - 1e-10).mean()
        summary.append(row)
    table(out / "summary.csv", summary)


if __name__ == "__main__":
    account(*map(Path, sys.argv[1:]))

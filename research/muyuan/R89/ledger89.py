"""Signal calendars, continuous accounts and an additive bridge to original entry cycles."""

import itertools
import sys
from pathlib import Path

import data89
import numpy as np
import pandas as pd
from cash84 import SCENES
from data85 import END, MY, SPLIT, baseline, bounds, rules
from fit84 import verify
from ledger88 import bridge, clock
from ledger88 import schedule as base_schedule
from score83 import table
from timing87 import replay, wave_score
from trend84 import swings

ARMS = [
    "E",
    "All5",
    "Half",
    "Profit",
    "Trail",
    "Hybrid",
    "Extend5",
    "Split",
    "AllExtend",
]
REFERENCES = {"E", "All5", "Extend5"}


def schedule(c, o, seq, stops, end, arm):
    # Start from the same signal stream, including stops after a delayed order.
    base = base_schedule(c, o, seq, stops, end, "E")
    if arm == "E":
        return base
    extend = (
        base_schedule(c, o, seq, stops, end, "Extend5")
        if arm in ("Split", "Extend5")
        else {}
    )
    if arm == "Extend5":
        return extend
    for j, b in enumerate(seq):
        t, u = b["t"], b["u"]
        d = t + 5
        limit = seq[j + 1]["t"] if j + 1 < len(seq) else end
        if d >= limit or (u is not None and u <= d):
            continue
        p = o[t + 1]
        if arm == "AllExtend" or (arm == "Split" and clock(c, o, t, d)[1]):
            if u is not None:
                for i in range(u, limit):
                    base.pop(i, None)
                    if arm == "Split":
                        if i in extend:
                            base[i] = extend[i]
                    elif i in stops["X10"] or i >= u + 5:
                        base[i] = (0.0, "extended")
            continue
        if arm == "All5":
            base[d] = (0.0, "early")
        if arm in ("Half", "Split") or (arm in ("Profit", "Hybrid") and c[d] > p):
            base[d] = (0.5, "early")
        if arm in ("Trail", "Hybrid"):
            peak = max(p, max(c[t + 1 : d + 1]))
            for i in range(d, u if u is not None else limit):
                peak = max(peak, c[i])
                if peak > p and c[i] <= (p + peak) / 2:
                    base[i] = (0.0, "trail")
                    break
    return base


def cycles(g, seq, path, end, orders, meta):
    # The R88 bridge marks cash and shares at the next ordinary entry open.
    old = bridge(g, seq, path, end, orders, meta)
    for rec, b in zip(old, (r for r in seq if r["exit"] is not None), strict=True):
        t, u = b["t"], b["u"]
        d = t + 5
        active = u > d
        protect = next(
            (i - t for i in range(d, u) if i in orders and orders[i][1] == "trail"), 0
        )
        rec.pop("restore")
        rec.update(
            active=int(active),
            protect=protect,
            profit=int(g.close.iat[d] > g.open.iat[t + 1]) if active else None,
            strong=int(clock(g.close.to_numpy(), g.open.to_numpy(), t, d)[1])
            if active
            else None,
        )
        yield rec


def account(ev, dest):
    verify(dest, "eval")
    panels, days, _ = data89.inputs(ev)
    out = dest / "report"
    ref = pd.read_csv(
        data89.PREV / "report/accounts.csv", dtype={"code": str}
    ).set_index(["sample", "code", "scene", "arm"])
    group = (
        pd.read_csv(data89.HERE.parent / "R50/report/coverage.csv", dtype={"code": str})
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
                    if arm in REFERENCES:
                        old = ref.loc[sample, code, scene, arm]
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
                            cycles(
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
        data89.PREV.parent / "R85/report/trades.csv", dtype={"code": str}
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
    prior = pd.read_csv(data89.PREV / "report/pairs.csv", dtype={"code": str})
    keys = ["sample", "code", "entry", "exit", "arm", "held"]
    a0 = pairs[pairs.arm.isin(REFERENCES)]
    old = prior[prior.arm.isin(REFERENCES)]
    z = a0.merge(old, on=keys, validate="1:1")
    assert len(z) == len(a0) == len(old)
    np.testing.assert_allclose(z.gross_x, z.gross_y, atol=1e-9)
    assert pairs.query("sample=='peers' and arm=='E'").active.sum() == 469
    assert pairs.query("active==0").delta.abs().max() < 1e-8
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

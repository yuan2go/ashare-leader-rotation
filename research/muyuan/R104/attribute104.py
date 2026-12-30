"""Replay bridge and P&L reconciliation using the unchanged R102 decompositions."""

import sys
from pathlib import Path

import data104 as c
import numpy as np
import pandas as pd
from attribute102 import KEY, analyze_wave, bridge, drawdown, read, records, wave_stats
from data104 import d
from score104 import match


def run(o):
    c.verify(o)
    root = o / "eval"
    m = read(root, "members")
    f = read(root, "fills").query('scene=="normal"')
    t = read(root, "trades").query('scene=="normal"').copy()
    f = f.sort_values(KEY + ["date"])
    t = t.merge(
        f[f.target == 1][KEY + ["date", "reason"]].rename(columns={"date": "entry"}),
        on=KEY + ["entry"],
        validate="1:1",
        how="left",
    )
    assert t.reason.notna().all()
    t = t.sort_values(KEY + ["entry"])
    t["capital"] = 1 + t.groupby(KEY).pnl.cumsum() - t.pnl
    t["ret"] = t.pnl / t.capital
    assert not t.reason.str.startswith("reenter").any()
    t.to_parquet(root / "deals.parquet", index=False)
    tx = records(t)
    waves = records(read(root, "waves"))
    fills = records(f)
    adjustment = read(root, "actions").query("reason=='order'")
    premium = {
        (s.pool, s.code, s.arm, s.day): np.log1p(s.premium)
        for s in adjustment.itertuples()
    }
    ac = read(root, "accounts")
    costs = ac[ac.scene == "normal"].set_index(KEY)
    accounts = []
    flows = []
    risk = []
    annual = []
    phase = []
    for pool, names in m.groupby("pool", sort=False):
        with np.load(root / (pool + ".npz")) as arch:
            book = dict(arch)
        dates = book["dates"]
        year = np.array([k[:4] for k in dates])
        arms = [k for k in c.ARMS if k + "_normal" in book]
        for arm in arms:
            block = book[arm + "_normal"]
            price = book["prices"].copy()
            if arm in c.NEW:
                for j, member in enumerate(names.itertuples()):
                    for t in tx.get((pool, member.code, arm), []):
                        b = dates.searchsorted(t["entry"])
                        gap = premium[pool, member.code, arm, t["entry"]]
                        price[j, 0, b] += gap
                        price[j, 1, b] -= gap
                np.testing.assert_allclose(
                    price.sum(1), book["prices"].sum(1), atol=1e-13
                )
            phase_values = d.shifts(block, price)
            phase.append(
                {
                    "pool": pool,
                    "arm": arm,
                    "rolls": len(dates) - 1,
                    "actual": phase_values[0],
                    "q95": np.quantile(phase_values[1:], 0.95),
                    "rank_p": np.mean(phase_values >= phase_values[0] - 1e-12),
                }
            )
            for scenario in d.L.SCENES:
                state = book[arm + "_" + scenario]
                hold = book["Hold_" + scenario]
                nav = state[:, 0]
                exposure = state[:, 1].mean(1)
                eq, scale = match(hold[:, 0], hold[:, 0] * hold[:, 1], exposure)
                err = (hold[:, 0] * hold[:, 1] * scale[:, None] / eq).mean(1) - exposure
                for j, member in enumerate(names.itertuples()):
                    code = member.code
                    key = (pool, code, arm)
                    who = dict(zip(KEY, key))
                    v = nav[j]
                    k7 = book["K7_" + scenario][j, 0]
                    z = dict(
                        **who,
                        sector=member.sector,
                        scene=scenario,
                        valid=member.valid,
                        ended=member.ended,
                        net=v[-1] - 1,
                        dd=d.dd(v),
                        equal=eq[j, -1] - 1,
                        match_error=err[j],
                        exposure=exposure[j],
                        hold=hold[j, 0, -1] - 1,
                        k7=k7[-1] - 1,
                        vs_hold=v[-1] - hold[j, 0, -1],
                        vs_equal=v[-1] - eq[j, -1],
                        vs_k7=v[-1] - k7[-1],
                        zero_terminal=v[-1] * (1 - member.ended * state[j, 1, -1]) - 1,
                    )
                    accounts.append(z)
                    if scenario != "normal":
                        continue
                    tr = tx.get(key, [])
                    assert abs(sum(r["pnl"] for r in tr) - z["net"]) < 1e-9
                    assert abs(z["net"] - costs.loc[key, "net"]) < 1e-9
                    fees = None
                    if code == d.L.MY:
                        fees = np.zeros(len(v))
                        for row in fills.get(key, []):
                            fees[np.searchsorted(dates, row["date"])] = (
                                row["fee"] + row["slippage"]
                            ) / 400000
                    legs, held, inv, net, fee, basis = bridge(price[j], state[j], fees)
                    stats, pieces = drawdown(v, dates, inv, net, fee, basis, tr)
                    assert abs(stats["dd"] - z["dd"]) < 1e-9
                    z.update(stats)
                    risk.extend(dict(**who, **p) for p in pieces)
                    seg = [
                        analyze_wave(row, dates, legs, held, net, fee, basis, tr)
                        for row in waves.get(key, [])
                    ]
                    flows += seg
                    auto = [s for s in seg if s["kind"] == "auto"]
                    for tag, sub in [
                        ("all", auto),
                        ("major", [s for s in auto if s["move"] >= 0.2 - 1e-12]),
                    ]:
                        z.update({tag + "_" + k: u for k, u in wave_stats(sub).items()})
                    cls = [x for x in tr if pd.notna(x["exit"])]

                    peak = sum(x["peak"] for x in cls)
                    gain = sum(max(x["pnl"], 0) for x in cls)
                    loss = sum(min(x["pnl"], 0) for x in cls)
                    swing = sum(y["account"] for y in auto)
                    z.update(
                        closed=len(cls),
                        open_n=len(tr) - len(cls),
                        wins=sum(x["pnl"] > 0 for x in cls),
                        realized=gain / peak if peak > 0 else np.nan,
                        gain=gain,
                        loss=loss,
                        open_gain=z["net"] - gain - loss,
                        cost=costs.loc[key, "cost"],
                        lag=np.mean([x["lag"] for x in tr]) if tr else np.nan,
                        wave_gain=swing,
                        outside=z["net"] - swing,
                    )
                    for y in np.unique(year):
                        mask = year == y

                        def change(x, mask=mask):
                            return np.expm1(np.diff(np.log(x), prepend=0.0)[mask].sum())

                        annual.append(
                            dict(
                                **who,
                                year=y,
                                net=change(v),
                                hold=change(hold[j, 0]),
                                equal=change(eq[j]),
                                k7=change(k7),
                            )
                        )
        print("isolated", pool, len(names), flush=True)
    for name, rows in [
        ("single", accounts),
        ("legs", flows),
        ("risk", risk),
        ("annual", annual),
    ]:
        pd.DataFrame(rows).to_parquet(root / (name + ".parquet"), index=False)
    d.export(o, "phase", phase)


if __name__ == "__main__":
    assert __debug__
    run(Path(sys.argv[1]))

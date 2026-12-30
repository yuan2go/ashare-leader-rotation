"""Daily bridge from price opportunities to actual single-stock wealth and drawdown."""

import sys
from pathlib import Path

import data102 as c
import numpy as np
import pandas as pd
from data102 import d
from score102 import match

KEY = ["pool", "code", "arm"]
PARTS = ["before", "held", "flat_between", "after", "absent"]


def bridge(px, state, fees):
    # First/opening leg owns the overnight move, second the open-to-close move.
    nav, w, post = state
    legs = px.T
    held = np.c_[np.r_[0.0, w[:-1]], post] > 0
    invested = legs * held
    net = np.diff(np.log(nav), prepend=0.0)
    drag = net - invested.sum(1)
    fee = drag if fees is None else np.log(nav / (nav + fees))
    basis = drag - fee
    return legs, held, invested, net, fee, basis


def drawdown(nav, dates, inv, net, fee, basis, trades):
    wealth = np.r_[1.0, nav]
    dr = wealth / np.maximum.accumulate(wealth) - 1
    b = int(dr.argmin())
    a = np.where(wealth[: b + 1] == wealth[: b + 1].max())[0][-1]
    later = np.flatnonzero(wealth[b + 1 :] >= wealth[a])
    recovery = int(b + 1 + later[0]) if len(later) and b else None
    pieces = []
    idx = slice(a, b)
    for t in trades:
        l = max(a, int(np.searchsorted(dates, t["entry"])))
        h = min(
            b, int(np.searchsorted(dates, t["exit"])) + 1 if pd.notna(t["exit"]) else b
        )
        if h <= l:
            continue
        pieces.append(
            {
                "entry": t["entry"],
                "exit": t["exit"],
                "reason": t["reason"],
                "start": dates[l],
                "end": dates[h - 1],
                "log": net[l:h].sum(),
            }
        )
    vals = np.array([t["log"] for t in pieces])
    total = net[idx].sum()
    assert abs(vals.sum() - total) < 1e-9
    assert abs(inv[idx].sum() + fee[idx].sum() + basis[idx].sum() - total) < 1e-9
    assert abs(np.expm1(total) - dr[b]) < 1e-9
    streak = longest = 0
    for v in vals:
        streak = streak + 1 if v < 0 else 0
        longest = max(streak, longest)
    loss = -vals.clip(max=0).sum()
    return {
        "dd": dr[b],
        "start": dates[a - 1] if a else "initial",
        "trough": dates[b - 1] if b else None,
        "back": dates[recovery - 1] if recovery else None,
        "sessions": (recovery or len(nav)) - a if b else 0,
        "to_bottom": b - a,
        "legs": len(vals),
        "losers": sum(vals < 0),
        "streak": longest,
        "worst": vals.min(initial=0),
        "worst_share": -vals.min(initial=0) / loss if loss > 0 else np.nan,
        "drop": total,
        "gap": inv[idx, 0].sum(),
        "intraday": inv[idx, 1].sum(),
        "fee_log": fee[idx].sum(),
        "basis": basis[idx].sum(),
        "worst_day": net[idx].min(initial=0),
        "reentry_drop": sum(
            t["log"] for t in pieces if t["reason"].startswith("reenter")
        ),
    }, pieces


def disassemble(legs, held):
    x = legs.ravel()
    active = held.ravel()
    i = np.flatnonzero(active)
    if not len(i):
        return np.array([0.0, 0.0, 0.0, 0.0, x.sum()])
    j = np.arange(len(x))
    return np.array(
        [
            x[: i[0]].sum(),
            x[active].sum(),
            x[(j > i[0]) & (j < i[-1]) & ~active].sum(),
            x[i[-1] + 1 :].sum(),
            0.0,
        ]
    )


def analyze_wave(record, dates, legs, held, net, fee, basis, tx):
    a, b = np.searchsorted(dates, [record["low"], record["high"]])
    part = slice(a + 1, b + 1)
    split = disassemble(legs[part], held[part])
    assert abs(split.sum() - record["width"]) < 1e-8
    delta = net[part].sum()
    assert abs(split[1] + fee[part].sum() + basis[part].sum() - delta) < 1e-9
    assert abs(delta - record["signed"] * record["width"]) < 1e-9
    sold = [
        t
        for t in tx
        if pd.notna(t["exit"]) and record["low"] < t["exit"] <= record["high"]
    ]
    adds = [
        t
        for t in tx
        if record["low"] < t["entry"] <= record["high"]
        and t["reason"].startswith("reenter")
    ]
    return dict(
        **record,
        **dict(zip(PARTS, split)),
        fee_log=fee[part].sum(),
        basis=basis[part].sum(),
        netlog=delta,
        early_exit=len(sold),
        rebuys=len(adds),
        back_in=int(
            any(
                t["entry"] > s["exit"] and t["entry"] <= record["high"]
                for t in tx
                for s in sold
            )
        ),
    )


def wave_stats(rows):
    if not rows:
        return {"count": 0, "capture": np.nan}
    width = sum(x["width"] for x in rows)
    return dict(
        count=len(rows),
        participated=sum(x["hit"] for x in rows),
        recognized=sum(x["known"] for x in rows),
        width=width,
        capture=sum(x["netlog"] for x in rows) / width,
        middle=np.mean([x["cover"] for x in rows]),
        **{k: sum(x[k] for x in rows) / width for k in PARTS + ["fee_log", "basis"]},
        exited=sum(x["early_exit"] > 0 for x in rows),
        back_in=sum(x["back_in"] for x in rows),
    )


def read(root, key):
    return pd.read_parquet(root / (key + ".parquet"))


def records(df):
    return {key: g.to_dict("records") for key, g in df.groupby(KEY, sort=False)}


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
    t["added"] = t.reason.str.startswith("reenter")
    t.to_parquet(root / "deals.parquet", index=False)
    tx = records(t)
    waves = records(read(root, "waves"))
    fills = records(f)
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
            phase_values = d.shifts(block, book["prices"])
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
                    legs, held, inv, net, fee, basis = bridge(
                        book["prices"][j], state[j], fees
                    )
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
                    re = [x for x in tr if x["added"]]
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
                        rebuys=len(re),
                        rebuy_gain=sum(x["pnl"] for x in re),
                        rebuy_wins=sum(
                            x["pnl"] > 0 and pd.notna(x["exit"]) for x in re
                        ),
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

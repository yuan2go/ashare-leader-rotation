"""Only score realized waves AFTER running the continuous, daily decision ledger."""

import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from cash84 import CAP, SCENES, r78
from data84 import END, MY, RULES, SPLIT, read_inputs
from score83 import table

ARMS = ["HOLD", "B10", "MA", "K", *RULES]


def swings(c):
    turns = []
    hi = lo = direction = 0
    for j, p in enumerate(c):
        if p > c[hi]:
            hi = j
        if p < c[lo]:
            lo = j
        if direction <= 0 and p >= 1.07 * c[lo]:
            turns.append((lo, j, "low"))
            direction = 1
        elif direction >= 0 and p <= 0.93 * c[hi]:
            turns.append((hi, j, "high"))
            direction = -1
        else:
            continue
        lo = hi = j
    return turns


def instructions(c, attempts):
    signals = {k: set() for k in ARMS}
    for t in attempts.to_dict("records"):
        for k in RULES:
            if np.isfinite(t[k]):
                signals[k].add(t["s"] + int(t[k]))
    # K is available only on the confirmation close, never on the date of the low.
    signals["K"] = {j for _, j, kind in swings(c) if kind == "low"}
    for k in ["HOLD", "B10", "MA"]:
        signals[k] = set()
    exit5 = set()
    exitma = set()
    for i in range(19, len(c)):
        if c[i] > max(c[i - 10 : i]):
            signals["B10"].add(i)
        if c[i] < min(c[i - 5 : i]):
            exit5.add(i)
        if np.mean(c[i - 9 : i + 1]) > np.mean(c[i - 19 : i + 1]):
            signals["MA"].add(i)
        else:
            exitma.add(i)
    return signals, exit5, exitma


def ledger(g, rows, start, end, arm, signals, stop, scene):
    c = g.close.to_numpy()
    o = g.open.to_numpy()
    e = r78.e
    slip, lag = SCENES[scene]
    closed = []
    cash = CAP
    peak = CAP
    drawdown = 0.0
    qty = fees = blocks = 0
    wealth = maximum = 1.0
    gross_dd = 0.0
    holding = np.zeros(len(c), bool)
    opened = None
    price0 = top = 0.0
    pending = (start + lag, False) if arm == "HOLD" else None
    for i in range(start, end):
        day = rows[i] if rows else None
        if qty:
            wealth *= o[i] / c[i - 1]
            if day:
                cash += e.rounded(qty * day["div"] * 100)
                qty = r78.increase(qty, day["bonus"])
        if pending and i >= pending[0]:
            sell = pending[1]
            assert bool(qty) == sell
            pending = None
            if not sell and g.blocked.iat[i] or sell and not g.can_sell.iat[i]:
                blocks += 1
                if sell:
                    pending = (i + 1, True)
            else:
                if not sell:
                    initial = cash
                    qty = (
                        e.can_buy(e.open_price(day, False, slip), cash, day["date"])
                        if day
                        else 1
                    )
                    assert qty > 0
                    opened = i
                    price0 = top = o[i]
                if day:
                    change, fee = r78.fill(day, qty, sell, slip)
                    cash += change
                    fees += fee
                    assert cash >= 0
                if sell:
                    closed.append(
                        {
                            "entry": g.dt.iat[opened],
                            "exit": g.dt.iat[i],
                            "held": i - opened,
                            "gross": o[i] / price0 - 1,
                            "giveback": max(0.0, 1 - o[i] / top),
                            "net": cash / initial - 1 if day else np.nan,
                        }
                    )
                    qty = 0
        if qty:
            top = max(top, c[i])
            holding[i] = True
            wealth *= c[i] / o[i]
        maximum = max(maximum, wealth)
        gross_dd = min(gross_dd, wealth / maximum - 1)
        if day:
            value = cash + qty * e.rounded(100 * day["close"])
            peak = max(peak, value)
            drawdown = min(drawdown, value / peak - 1)
        if i < 19 or pending or arm == "HOLD":
            continue
        if i in stop:
            if qty:
                pending = (i + 1 + lag, True)
        elif not qty and i in signals:
            pending = (i + 1 + lag, False)
    stats = {
        "closed": len(closed),
        "losses": sum(t["gross"] < 0 for t in closed),
        "giveback": np.mean([t["giveback"] for t in closed]) if closed else np.nan,
        "invested": holding[start:end].mean(),
        "gross": wealth - 1,
        "gross_dd": gross_dd,
        "open": int(bool(qty)),
        "blocked": blocks,
    }
    if rows:
        stats.update(
            equity=value / 100,
            net=value / CAP - 1,
            dd=drawdown,
            fees=fees / 100,
            net_losses=sum(t["net"] < 0 for t in closed),
        )
    return holding, stats, closed


def middle(c, o, held, a, b):
    width = np.log(c[b] / c[a])
    assert width > 0
    high = covered = signed = 0.0
    for i in range(a + 1, b + 1):
        h = np.log(c[i] / c[a])
        start = max(high, 0.2 * width)
        end = min(h, 0.8 * width)
        if end > start:
            gap = np.clip(np.log(o[i] / c[a]), start, end)
            covered += (gap - start) * held[i - 1] + (end - gap) * held[i]
        high = max(high, h)
        signed += np.log(o[i] / c[i - 1]) * held[i - 1] + np.log(c[i] / o[i]) * held[i]
    assert -0.000001 <= covered <= 0.6 * width + 1e-9
    return width, covered / (0.6 * width), signed / width


def aggregate(a, keys):
    result = []
    for labels, q in a.groupby(keys):
        for tag, g in [("all", q), ("big", q[q["rise"] >= 0.2 - 1e-12])]:
            if g.empty:
                continue
            w = g.width
            result.append(
                dict(
                    **dict(zip(keys, labels)),
                    group=tag,
                    waves=len(g),
                    original=g.serial.count(),
                    mean_cover=g.cover.mean(),
                    weighted=np.average(g.cover, weights=w),
                    half=(g.cover >= 0.5 - 1e-12).sum(),
                    empty=g.cover.lt(1e-10).sum(),
                    signed_share=np.average(g.signed, weights=w),
                )
            )
    return result


def run(ev, dest, out):
    from fit84 import verify

    verify(dest, "eval")
    panels, rows = read_inputs(ev)
    events = pd.read_parquet(dest / "events.parquet")
    lake = pd.read_parquet(ev / "R62/v3/lake.parquet")
    lake["dt"] = lake.trade_date.dt.strftime("%Y-%m-%d")
    industries = (
        pd.read_csv("research/muyuan/R50/report/coverage.csv", dtype={"code": str})
        .set_index("code")
        .group
    )
    paths = []
    accounts = []
    trades = []
    for code, g in panels.items():
        c = g.close.to_numpy()
        o = g.open.to_numpy()
        my = code == MY
        if my:
            g["can_sell"] = [r["open"] > r["lower"] for r in rows]
        else:
            f = lake[lake.code == code].set_index("dt")
            g["can_sell"] = g.dt.map((f.open > f.down_limit) & ~f.is_suspended_at_open)
        subset = events[events.code == code]
        instructions_by_arm, exit5, exitma = instructions(c, subset)
        turns = swings(c)
        assert [a for a, _, k in turns if k == "low"] == list(g.index[g.bottom.eq(1)])
        serials = dict(zip(subset.low, subset.serial))
        for sample in ["MY_all", "MY_eval"] if my else ["peers"]:
            begin, end = (
                (0, len(c))
                if sample == "MY_all"
                else (g.i.searchsorted(SPLIT), g.i.searchsorted(END))
            )
            assert not g.iloc[begin:end][["blocked", "can_sell"]].isna().any().any()
            for arm in ARMS:
                stop = exitma if arm == "MA" else exit5
                for scene in SCENES if my else ["normal"]:
                    held, stats, closed = ledger(
                        g,
                        rows if my else None,
                        begin,
                        end,
                        arm,
                        instructions_by_arm[arm],
                        stop,
                        scene,
                    )
                    meta = {
                        "sample": sample,
                        "code": code,
                        "industry": industries[code],
                        "arm": arm,
                        "scene": scene,
                    }
                    accounts.append(dict(**meta, **stats))
                    trades.extend(dict(**meta, **t) for t in closed)
                    if scene != "normal":
                        continue
                    for (a, confirmed, k), (b, final, _) in itertools.pairwise(turns):
                        if k != "low" or a < begin or final >= end:
                            continue
                        w, cover, signed = middle(c, o, held, a, b)
                        paths.append(
                            dict(
                                **meta,
                                serial=serials.get(a),
                                low=g.dt.iat[a],
                                confirmed=g.dt.iat[confirmed],
                                high=g.dt.iat[b],
                                settled=g.dt.iat[final],
                                rise=c[b] / c[a] - 1,
                                width=w,
                                cover=cover,
                                signed=signed,
                            )
                        )
    df = pd.DataFrame(paths)
    assert df.loc[df.arm.eq("HOLD"), "cover"].sub(1).abs().max() < 1e-9
    assert df.loc[df.arm.eq("HOLD"), "signed"].sub(1).abs().max() < 1e-9
    table(out / "middle.csv", aggregate(df, ["sample", "arm"]))
    table(out / "middle_industry.csv", aggregate(df, ["sample", "industry", "arm"]))
    table(out / "waves.csv", df[df["sample"].str.startswith("MY")])
    table(out / "trend_accounts.csv", accounts)
    table(out / "trend_trades.csv", trades)
    stock = pd.DataFrame(accounts).query("sample=='peers'")
    grouped = stock.groupby(["industry", "arm"])[
        ["gross", "gross_dd", "invested", "giveback"]
    ].mean()
    summary = stock.groupby("arm")[["gross", "gross_dd", "invested", "giveback"]].mean()
    table(
        out / "trend_peers.csv",
        pd.concat(
            [
                grouped.reset_index(),
                summary.reset_index().assign(industry="stock_equal"),
                grouped.groupby("arm")
                .mean()
                .reset_index()
                .assign(industry="sector_equal"),
            ],
            ignore_index=True,
        ),
    )
    print("completed", len(accounts), "ledgers", len(paths), "wave comparisons")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

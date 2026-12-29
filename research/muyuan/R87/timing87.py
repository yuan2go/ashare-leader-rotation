"""Gross phase controls and fee-aware staged re-entry; R86 pre-existing branches are reconciled."""

import itertools
import sys
from pathlib import Path

import data87
import numpy as np
import pandas as pd
from cash84 import CAP, SCENES, r78
from data85 import END, MY, SPLIT, baseline, bounds, rules
from fit84 import verify
from ledger86 import middle, schedule
from report83 import auc
from score83 import table
from trend84 import swings


def replay(g, rows, begin, end, orders, scene, half=False):
    """R86 replay, adding a half-cash restoration and indicative proportional drag."""
    drag = 0.0
    c, o = g.close.to_numpy(), g.open.to_numpy()
    e = r78.e
    slip, lag = SCENES[scene]
    qty = fees = 0
    cash = CAP
    best = CAP
    net_dd = 0.0
    units = 0.0
    free = 1.0
    gross_peak = 1.0
    gross_dd = 0.0
    pending = None
    events = []
    blocked = 0
    weights = np.zeros(len(c))
    after_open = np.zeros(len(c))
    nav = np.ones(len(c))
    last = 1.0
    turnover = 0.0
    for j in range(begin, end):
        day = rows[j] if rows else None
        if day and qty:
            cash += e.rounded(qty * day["div"] * 100)
            qty = r78.increase(qty, day["bonus"])
        if pending is None and j - 1 in orders:
            target, reason = orders[j - 1]
            if (target == 1 and free > 1e-12) or (target < 1 and units > 0):
                pending = (j + lag, j - 1, target, reason)
        pre = free + units * o[j]
        if pending and j >= pending[0]:
            _, dec, target, reason = pending
            sell = target < 1
            partial = half and reason == "restore"
            if (not sell and g.blocked.iat[j]) or (sell and not g.can_sell.iat[j]):
                blocked += 1
                if not sell:
                    pending = None
            else:
                pending = None
                n = fee = 0
                if day:
                    n = (
                        (qty if target == 0 else (qty // 200) * 100)
                        if sell
                        else e.can_buy(
                            e.open_price(day, False, slip),
                            cash // 2 if partial else cash,
                            day["date"],
                        )
                    )
                    if n:
                        change, fee = r78.fill(day, n, sell, slip)
                        cash += change
                        fees += fee
                        qty += -n if sell else n
                        assert cash >= 0 and qty >= 0
                # Separate fractional gross path, independent of the integer cash ledger.
                delta = (
                    -units * (1 - target)
                    if sell
                    else free * (0.5 if partial else 1.0) / o[j]
                )
                units += delta
                free = free - delta * o[j] if sell else free * 0.5 if partial else 0.0
                tax = (10 if g.dt.iat[j] < "2023-08-28" else 5) if sell else 0
                drag += np.log1p(-abs(delta) * o[j] / pre * (2.5 + slip + tax) / 10000)
                turnover += abs(delta) * o[j] / pre
                events.append(
                    {
                        "decision": g.dt.iat[dec] if dec >= begin else "initial",
                        "date": g.dt.iat[j],
                        "reason": reason,
                        "target": 0.5 if partial else target,
                        "qty": n if day else None,
                        "fee": fee / 100 if day else None,
                    }
                )
        after_open[j] = units * o[j] / pre
        last = nav[j] = free + units * c[j]
        weights[j] = units * c[j] / last
        gross_peak = max(gross_peak, last)
        gross_dd = min(gross_dd, last / gross_peak - 1)
        if day:
            value = cash + qty * e.rounded(100 * day["close"])
            best = max(best, value)
            net_dd = min(net_dd, value / best - 1)
    stats = {
        "trades": len(events),
        "proxy": last * np.exp(drag) - 1,
        "turnover": turnover,
        "blocks": blocked,
        "exposure": weights[begin:end].mean(),
        "gross": last - 1,
        "gross_dd": gross_dd,
        "equity": value / 100 if rows else None,
        "net": value / CAP - 1 if rows else None,
        "dd": net_dd if rows else None,
        "fees": fees / 100 if rows else None,
        "restores": sum(z["reason"] == "restore" for z in events),
        "end_weight": weights[end - 1],
    }
    return stats, events, (weights, after_open, nav)


def wave_score(c, o, lo, hi, waves, path):
    weights, after, nav = path
    gap = np.zeros(len(c))
    intraday = np.zeros(len(c))
    large = [(a, b) for a, b in waves if c[b] / c[a] - 1 >= 0.2 - 1e-12]
    for a, b in large:
        width = np.log(c[b] / c[a])
        high = 0.0
        for j in range(a + 1, b + 1):
            current = np.log(c[j] / c[a])
            left = max(high, width * 0.2)
            right = min(current, width * 0.8)
            if right > left:
                pivot = np.clip(np.log(o[j] / c[a]), left, right)
                gap[j - 1] += (pivot - left) / (0.6 * width)
                intraday[j] += (right - pivot) / (0.6 * width)
            high = max(high, current)
    n = hi - lo
    sl = slice(lo, hi)

    # Shift overnight and intraday weights together. Account return and coverage
    # use exactly the same phase and number of stock sessions for each offset.
    def corr(x, y):
        return np.fft.ifft(np.fft.fft(y) * np.conj(np.fft.fft(x))).real

    cov = corr(weights[sl], gap[sl]) + corr(after[sl], intraday[sl])
    overnight = np.r_[o[lo + 1 : hi] / c[lo : hi - 1] - 1, 0.0]
    day = c[sl] / o[sl] - 1

    def logs(w, r):
        if np.isclose(w, np.round(w), atol=1e-12, rtol=0).all():
            return corr(w, np.log1p(r))
        result = np.zeros(n)
        for k in range(0, n, 128):
            ix = (np.arange(n) - np.arange(k, min(k + 128, n))[:, None]) % n
            result[k : k + len(ix)] = np.log1p(w[ix] * r).sum(axis=1)
        return result

    returns = logs(weights[sl], overnight) + logs(after[sl], day)
    assert np.isclose(returns[0], np.log(nav[hi - 1]), atol=1e-10)
    assert np.isclose(cov[0], sum(middle(c, o, path, a, b)["cover"] for a, b in large))
    return cov, returns, len(large)


def compare_auc(dest):
    p = pd.read_parquet(dest / "eval.parquet").dropna(subset=["target", "B"])
    e = pd.read_parquet(dest / "events.parquet")
    joint = p.merge(
        e[["code", "i", "width", "up", "recovered"]], on=["code", "i"], validate="m:1"
    )
    summary = []
    for (task, layer, my), d in joint.groupby(["task", "layer", joint.code.eq(MY)]):
        row = {
            "task": task,
            "layer": layer,
            "sample": "MY" if my else "peers",
            "n": len(d),
        }
        for key in ["width", "up", "recovered", "B", "Z"]:
            row[key] = auc(d.target.to_numpy(), d[key].to_numpy())
        summary.append(row)
    return summary


def run(ev, dest):
    verify(dest, "eval")
    panels, calendar, _ = data87.inputs(ev)
    out = dest / "report"
    ref = pd.read_csv(
        data87.R86 / "report/accounts.csv", dtype={"code": str}
    ).set_index(["sample", "code", "arm", "scene"])
    records = []
    sources = []
    fills = []
    offsets = {}
    for code, g in panels.items():
        c, o = g.close.to_numpy(), g.open.to_numpy()
        stops = rules(c)[1]
        my = code == MY
        for sample in ["MY_all", "MY_eval"] if my else ["peers"]:
            begin, end = (0, len(c)) if sample == "MY_all" else bounds(g)
            events = baseline(g, begin, end)
            waves = [
                (a, b)
                for (a, _, kind), (b, _, _) in itertools.pairwise(swings(c[:end]))
                if kind == "low" and a >= begin
            ]
            for arm in ["E", "Half", "R1", "X10", "C", "PR3", "H", "HOLD"]:
                orders = schedule(
                    c, events, "R1" if arm == "Half" else arm, begin, end, stops
                )
                for scene in SCENES if my else ["normal", "slip7"]:
                    stats, trades, path = replay(
                        g,
                        calendar if my else None,
                        begin,
                        end,
                        orders,
                        scene,
                        arm == "Half",
                    )
                    if arm != "Half" and (my or scene == "normal"):
                        old = ref.loc[sample, code, arm, scene]
                        for key in [
                            "gross",
                            "gross_dd",
                            "equity",
                            "dd",
                            "fees",
                            "exposure",
                        ]:
                            if stats[key] is not None:
                                assert np.isclose(
                                    stats[key], old[key], atol=1e-9, rtol=1e-8
                                ), (sample, code, key, arm)
                    meta = {"sample": sample, "code": code, "arm": arm, "scene": scene}
                    if arm == "Half" and my:
                        fills.extend(dict(**meta, **x) for x in trades)
                    if scene == "normal":
                        cov, ret, count = wave_score(c, o, begin, end, waves, path)
                        nav = path[-1]
                        by_size = [[], []]
                        for a, b in waves:
                            big = int(c[b] / c[a] - 1 >= 0.2 - 1e-12)
                            by_size[big].append(np.log(nav[b] / nav[a]))
                        small, large = map(sum, by_size)
                        sources.append(
                            {
                                "sample": sample,
                                "arm": arm,
                                "code": code,
                                "small": small,
                                "large": large,
                                "rest": ret[0] - small - large,
                                "total": ret[0],
                                "small_n": len(by_size[0]),
                                "large_n": count,
                            }
                        )
                        stats.update(big=count, big_sum=cov[0], period=end - begin)
                        n = END - SPLIT if not my else end - begin
                        case = offsets.setdefault((sample, arm), np.zeros((n, 4)))
                        ix = np.arange(n) % len(ret)
                        case[:, 0] += cov[ix]
                        case[:, 1] += count
                        case[:, 2] += ret[ix]
                        case[:, 3] += 1
                    records.append(dict(**meta, **stats))
    a = pd.DataFrame(records)
    table(out / "sources.csv", sources)
    table(out / "books.csv", a)
    table(out / "half_fills.csv", fills)
    result = []
    for (sample, arm, scene), d in a.groupby(["sample", "arm", "scene"]):
        v = {"sample": sample, "arm": arm, "scene": scene, "stocks": len(d)}
        for key in [
            "exposure",
            "gross",
            "gross_dd",
            "turnover",
            "proxy",
            "equity",
            "net",
            "dd",
            "fees",
            "restores",
        ]:
            v[key] = d[key].mean()
        if scene == "normal":
            matrix = offsets[sample, arm]
            for k, key in [(0, "cover"), (2, "log")]:
                x = matrix[:, k] / matrix[:, k + 1]
                v[key] = x[0]
                v[key + "_mean"] = x[1:].mean()
                v[key + "_q025"], v[key + "_q975"] = np.quantile(x[1:], [0.025, 0.975])
                v[key + "_rank"] = (x >= x[0] - 1e-10).mean()
            v["short_days"] = (len(matrix) - d.period).sum()
        result.append(v)
    table(out / "timing.csv", result)
    table(out / "same_keys.csv", compare_auc(dest))
    print(len(a), "accounts", len(fills), "half-cash orders")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

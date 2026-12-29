"""Counterfactual paths on a common capital and date basis, never compounded."""

import numpy as np
import pandas as pd
from data86 import PRIOR, outcome, prev
from score83 import table

ARMS = ["E", "H", "P50", "W", "C", "R1", "R3", "R5", "PR3"]
WINDOW = {"R1": 1, "R3": 3, "R5": 5, "PR3": 3}


def plan(c, u, arm, end):
    """Yield only instructions whose conditions have occurred by their own close."""
    L = min(c[u - 5 : u])
    if arm in ["P50", "PR3"]:
        yield u, 0.5
    if arm == "E" or arm.startswith("R"):
        yield u, 0.0
    if u + 1 < end and (arm == "W" or (arm == "C" and c[u + 1] < L)):
        yield u + 1, 0.0
    if arm in WINDOW:
        for j in range(u + 1, min(u + WINDOW[arm] + 1, end)):
            if c[j] >= L:
                yield j, 1.0
                break
    if u + 20 < end:
        yield u + 20, 0.0


def simulate(c, o, u, orders, buyable, sellable):
    units = 1 / o[u + 1]
    cash = 0.0
    top = 1.0
    rebuy = None
    reduced = False
    pending = None
    for j in range(u + 1, u + 21):
        if pending is None:
            pending = orders.get(j - 1)
        if pending is not None:
            if pending == 1:
                if buyable[j] and cash > 0:
                    units += cash / o[j]
                    cash = 0.0
                    rebuy = j - u
                pending = None
            elif sellable[j]:
                cash += units * (1 - pending) * o[j]
                units *= pending
                reduced = True
                pending = None
        value = cash + units * c[j]
        top = max(top, value)
    return {
        "ret": value - 1,
        "back": 1 - value / top,
        "peak": top - 1,
        "rebuy": rebuy,
        "reduced": reduced,
    }


def observations(meta, g, events, end):
    result = []
    c, o = g.close.to_numpy(), g.open.to_numpy()
    buy = g.blocked.eq(False).fillna(False).to_numpy(bool)
    sell = g.can_sell.astype("boolean").to_numpy(dtype=bool, na_value=False)
    for r in events:
        t, u = r["t"], r["u"]
        if r["exit"] is None:
            continue
        assert r["exit"] == u + 1
        L = min(c[u - 5 : u])
        age = next((j - u for j in range(u + 1, min(u + 6, end)) if c[j] >= L), None)
        speed = (
            "day1"
            if age == 1
            else "days23"
            if age and age <= 3
            else "days45"
            if age
            else "none"
            if u + 5 < end
            else "unknown"
        )
        old = prev.label(c, o, t, u, "Y", end)
        state = outcome(c, o, t, u, end)
        common = dict(
            **meta,
            signal=g.dt.iat[t],
            day=g.dt.iat[u],
            year=g.dt.iat[u][:4],
            old=old,
            state=state,
            speed=speed,
            recovered=int(c[u + 1] >= L),
            wait=o[u + 2] / o[u + 1] - 1 if u + 2 < end else np.nan,
        )
        if state != "pending":
            common.update(
                after=c[u + 20] / o[u + 2] - 1,
                can_buy=buy[u + 2],
                below=int(min(c[u + 2 : u + 21]) < L),
                hold=c[u + 20] / o[u + 1] - 1,
            )
        for k in ARMS:
            item = dict(**common, arm=k)
            if state != "pending":
                item.update(simulate(c, o, u, dict(plan(c, u, k, end)), buy, sell))
                item.update(
                    miss=max(0, common["hold"] - item["ret"]),
                    save=max(0, item["ret"] - common["hold"]),
                )
            result.append(item)
    return result


def random_control(f):
    rng = np.random.default_rng(8601)
    v = np.zeros(10000)
    g = f[f.can_buy.eq(True)]
    for _, part in g.groupby(["code", "year"]):
        n = int(part.recovered.sum())
        if n:
            y = part.after.to_numpy()
            ids = np.argpartition(rng.random((len(v), len(y))), n - 1, axis=1)[:, :n]
            v += y[ids].sum(axis=1)
    v /= len(g)
    observed = g.ret.mean()
    return {
        "n": len(g),
        "buys": g.recovered.sum(),
        "observed": observed,
        "mean": v.mean(),
        "low": np.quantile(v, 0.025),
        "high": np.quantile(v, 0.975),
        "p": (1 + sum(v >= observed - 1e-12)) / 10001,
    }


def compare(events, out):
    a = pd.DataFrame(events)
    base = a[a.arm == "E"]
    ref = pd.read_csv(PRIOR / "report/opportunities.csv", dtype={"code": str}).query(
        "status=='closed'"
    )
    keys = ["sample", "code", "signal"]
    chk = base.merge(ref, on=keys, validate="1:1")
    assert (
        len(chk) == len(base) == len(ref)
        and (chk.day == chk.break_day).all()
        and (chk.old == chk.decline).all()
    )
    assert base[base["sample"] == "peers"].old.value_counts().to_dict() == {
        "damage": 249,
        "pullback": 203,
        "mixed": 277,
        "pending": 16,
    }
    a["rebuy_date_offset"] = a.pop("rebuy")
    table(out / "events.csv", a)
    mature = a[a.state != "pending"]
    summary = []
    random = []
    levels = []
    for sample, g in mature.groupby("sample"):
        random.append(dict(sample=sample, **random_control(g[g.arm == "R1"])))
        for arm, f in g.groupby("arm"):
            for field in [
                "all",
                "year",
                "industry",
                "state",
                "old",
                "recovered",
                "speed",
            ]:
                for v, d in [("all", f)] if field == "all" else f.groupby(field):
                    summary.append(
                        {
                            "sample": sample,
                            "arm": arm,
                            "field": field,
                            "value": v,
                            "n": len(d),
                            "rebuys": d.rebuy_date_offset.count(),
                            "ret": d.ret.mean(),
                            "median": d.ret.median(),
                            "positive": d.ret.gt(1e-10).sum(),
                            "top": d.peak.mean(),
                            "back": d.back.mean(),
                            "miss": d.miss.mean(),
                            "save": d.save.mean(),
                            "drop10": d.ret.sort_values().iloc[:-10].mean()
                            if len(d) > 10
                            else np.nan,
                        }
                    )
        for by in ["all", "year", "industry", "speed"]:
            for v, d in [("all", g)] if by == "all" else g.groupby(by):
                for rec, q in d[d.arm == "E"].groupby("recovered"):
                    levels.append(
                        {
                            "sample": sample,
                            "by": by,
                            "value": v,
                            "recovered": rec,
                            "n": len(q),
                            "original_pullback": q.old.eq("pullback").sum(),
                            "original_damage": q.old.eq("damage").sum(),
                            "pullback": q.state.eq("pullback").sum(),
                            "damage": q.state.eq("damage").sum(),
                            "mixed": q.state.eq("mixed").sum(),
                            "wait": q.wait.mean(),
                            "after": q.after.mean(),
                            "median": q.after.median(),
                            "below": q.below.mean(),
                            "positive": (q.after > 0).sum(),
                        }
                    )
    table(out / "effects.csv", summary)
    table(out / "groups.csv", levels)
    table(out / "random.csv", random)
    print(len(base), "total events, paired to R85", flush=True)

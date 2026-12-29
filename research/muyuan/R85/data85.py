"""Frozen R84 opportunities and decision-time R85 features."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "R84"
sys.path.insert(0, str(OLD))
import data84 as parent
from data84 import END, MY, SPLIT, START, read_inputs, save, sha
from trend84 import instructions


def inputs(ev):
    protocol = HERE / "protocol.md"
    assert (
        sha(protocol)
        == "d018a3c5895ad91155135ba23d55db56e8e06838a5200389328721ae180f3c74"
    )
    locked = {
        n: sha(OLD / "report" / (n + ".csv"))
        for n in ["trend_trades", "trend_accounts", "middle"]
    }
    assert all(v in protocol.read_text("utf8") for v in locked.values())
    assert (
        sha(OLD / "trend84.py")
        == "7b90755677a548da859a2806a112bbce615a1ebf9db2d25276e715cc5cff3e6c"
    )
    panels, rows = read_inputs(ev)
    lake = pd.read_parquet(ev / "R62/v3/lake.parquet")
    lake["dt"] = lake.trade_date.dt.strftime("%Y-%m-%d")
    assets = pd.read_csv(ev / "R34-verified/assets.csv.gz", dtype={"code": str})
    for code, g in panels.items():
        if code == MY:
            g["can_sell"] = [r["open"] > r["lower"] for r in rows]
            g["amount"] = [r["amount"] for r in rows]
        else:
            f = lake[lake.code == code].set_index("dt")
            g["can_sell"] = g.dt.map((f.open > f.down_limit) & ~f.is_suspended_at_open)
            g["amount"] = g.dt.map(assets[assets.code == code].set_index("dt").amount)
        z = g[g.i.between(SPLIT, END - 1)]
        assert not z[["blocked", "can_sell"]].isna().any().any()
    for name in [
        "R83/build/panel.parquet",
        "R62/v3/lake.parquet",
        "R54/v1/governed.parquet",
        "R34-verified/assets.csv.gz",
        *["R62/v3/" + layer + ".parquet" for layer in parent.LAYERS],
    ]:
        locked[name] = sha(ev / name)
    locked.update(
        protocol=sha(protocol),
        parent=sha(OLD / "report/audit.json"),
        cash_inputs=sha(OLD.parent / "R79/report/audit.json"),
    )
    return panels, rows, locked


def bounds(g):
    return int(g.i.searchsorted(SPLIT)), int(g.i.searchsorted(END))


def rules(c):
    buys, sells, _ = instructions(c, pd.DataFrame())
    x2 = {
        i for i in range(20, len(c)) if i - 1 in sells and c[i] < min(c[i - 6 : i - 1])
    }
    x10 = {i for i in range(19, len(c)) if c[i] < min(c[i - 10 : i])}
    return buys["B10"], {"X5": sells, "X2": x2, "X10": x10}


def baseline(g, begin, end, limits=True):
    # Capture t on signal, including a final signal with no next open.
    buy, stops = rules(g.close.to_numpy())
    current = None
    out = []
    for j in range(begin, end):
        if current is not None:
            if current["u"] is not None:
                if limits and not g.can_sell.iat[j]:
                    continue
                current["exit"] = j
                current = None
            elif j == current["t"] + 1:
                if limits and g.blocked.iat[j]:
                    current = None
                else:
                    current["entry"] = j
        if current is None and j in buy:
            current = {"t": j, "entry": None, "u": None, "exit": None}
            out.append(current)
        elif current is not None and current["u"] is None and j in stops["X5"]:
            current["u"] = j
    return out


def label(c, o, t, j, kind, end):
    if j is None or j + 20 >= end:
        return "pending"
    level = max(c[j - 10 : j]) if kind == "T" else min(c[j - 5 : j])
    up = min(c[j + 10], c[j + 20]) > max(o[j + 1], level)
    down = max(c[j + 10], c[j + 20]) < min(o[j + 1], level)
    if kind == "T":
        return "sustained" if up else "failed" if down else "mixed"
    recovered = max(c[j + 1 : j + 11]) >= max(c[t : j + 1]) and c[j + 20] > o[j + 1]
    return "damage" if down else "pullback" if recovered else "mixed"


def features(g):
    c = g.close
    r = np.log(c).diff()
    x = g[[k for k in parent.FEATURES[:-6] + parent.RICH if k in g]].copy()
    x["breadth"] = (r > 0).rolling(10).mean()
    x["width"] = c.shift().rolling(10).max() / c.shift().rolling(10).min() - 1
    x["gap"] = g.open / c.shift() - 1
    x["location"] = g.position
    x["up"] = (r > 0).astype(int)
    x["above"] = (c > c.rolling(20).mean()).astype(int)
    x["eff10"] = r.rolling(10).sum() / r.abs().rolling(10).sum().replace(0, np.nan)
    x["volume_sign"] = np.sign(r) * g.amount / g.amount.shift().rolling(20).mean()
    return x


def build(ev, dest):
    dest.mkdir(exist_ok=False, parents=True)
    panels, _, locked = inputs(ev)
    events = []
    for code, g in panels.items():
        c, o = g.close.to_numpy(), g.open.to_numpy()
        x = features(g)
        split, end = bounds(g)
        dev = g.i.searchsorted(START)
        for left, right in [(0, dev), (dev, split), (split, end)]:
            for rec in baseline(g, left, right, left == split):
                t = rec["t"]
                for kind, j in [("T", t), ("Y", rec["u"])]:
                    if j is None:
                        continue
                    line = max(c[j - 10 : j]) if kind == "T" else min(c[j - 5 : j])
                    state = label(c, o, t, j, kind, len(c))
                    events.append(
                        dict(
                            code=code,
                            watch=g.dt.iat[t],
                            watch_i=g.i.iat[t],
                            i=g.i.iat[j],
                            dt=g.dt.iat[j],
                            serial=t,
                            kind=kind,
                            ready=g.i.iat[j + 20] if j + 20 < len(c) else np.nan,
                            result=float(state in ("sustained", "damage"))
                            if state != "pending"
                            else np.nan,
                            distance=c[j] / line - 1,
                            **x.iloc[j].to_dict(),
                        )
                    )
    events = pd.DataFrame(events)
    assert not events.duplicated(["code", "i"]).any()
    use = events[(events.i >= SPLIT) & (events.code != MY)]
    print(use.groupby("kind").size())
    events.to_parquet(dest / "events.parquet", index=False)
    locked["events"] = sha(dest / "events.parquet")
    save(dest / "inputs.json", locked)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))

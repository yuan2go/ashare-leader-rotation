"""R83. Only a retrospective feature and event panel, no trading calls."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "R82"))
from fit82 import BASE, CAL, END, LAYERS, MY, R62, SPLIT, START, save, sha
from inputs79 import load

D = ["acc", "eff_change"]
S = ["fade", "impact"]
F = ["large", "extra"]
M = ["negative", "positive", "fall", "path", "mean_v", "reclaim"]
W = BASE[:-2] + ["ma", "lowgap", "highgap", "age", "bounce", "eff", "amount5"]
TRACK = (
    ["r_5", "r_10", "r_20"]
    + D
    + S
    + ["amount5", "position", "mean_v", "reclaim", "A"]
    + F
)
SCHEMA = [
    "attempt",
    "at",
    "bottom",
    "direct",
    "confirm",
    "resolved",
    "age",
    "bounce",
    "y",
    "near",
    "event",
    "y_end",
    "near_end",
    "r10_open",
    "r20_open",
    "worst",
    "persist",
    "pre_age",
]


def labels(c, o, i):
    """Rows correspond to traded sessions only. Future fields never used as inputs."""
    n = len(c)
    x = pd.DataFrame(np.nan, index=range(n), columns=SCHEMA)
    x[["attempt", "bottom", "direct"]] = 0.0
    hi = lo = 0
    direction = 0
    pending = None
    for j, p in enumerate(c):
        if p > c[hi]:
            hi = j
        if p < c[lo]:
            lo = j
            if pending is not None:
                x.loc[pending, ["resolved", "confirm"]] = j, 0
                pending = None
        a = lo if direction <= 0 else hi
        x.iat[j, SCHEMA.index("age")] = j - a
        x.iat[j, SCHEMA.index("bounce")] = p / c[a] - 1
        if direction == -1 and pending is None and p / c[lo] >= 1.02 - 1e-12:
            if p >= 1.07 * c[lo]:
                x.loc[j, "direct"] = 1
            else:
                pending = j
                x.loc[j, ["attempt", "at"]] = 1, lo
        if direction <= 0 and p >= 1.07 * c[lo]:
            x.loc[lo, ["bottom", "pre_age"]] = 1, j - lo
            if pending is not None:
                x.loc[pending, ["resolved", "confirm"]] = j, 1
                pending = None
            for t in range(max(0, lo - 3), min(j, lo + 4)):
                if j <= t + 60 and pd.isna(x.loc[t, "event"]):
                    x.loc[t, "event"] = i[lo]
            direction = 1
        elif direction >= 0 and p <= 0.93 * c[hi]:
            direction = -1
        else:
            continue
        lo = hi = j
    x["near_end"] = pd.Series(i).shift(-60)
    x["near"] = x.event.notna().astype(float).where(x.near_end.notna())
    for t in x.index[x.attempt.eq(1)]:
        if t + 10 < n:
            x.loc[t, "r10_open"] = c[t + 10] / o[t + 1] - 1
        if t + 20 >= n:
            continue
        low = c[t + 1 : t + 21].min()
        y = int(x.loc[t, "confirm"] == 1 and x.loc[t, "resolved"] <= t + 20)
        x.loc[t, ["y", "y_end", "r20_open", "worst", "persist"]] = (
            y,
            i[t + 20],
            c[t + 20] / o[t + 1] - 1,
            low / o[t + 1] - 1,
            int(
                y
                and low >= c[int(x.loc[t, "at"])]
                and c[t + 20] > o[t + 1]
                and c[t + 10] > o[t + 1]
            ),
        )
    return x


def minute(o, c, v):
    assert o.shape == c.shape == v.shape and v.shape[1] == 48
    base = pd.DataFrame(v).rolling(20).median().shift().to_numpy()
    slots = np.r_[0:21, 24:45]
    ok = (
        (base > 0).all(1)
        & np.isfinite(o + c + v).all(1)
        & (o > 0).all(1)
        & (c > 0).all(1)
        & (v >= 0).all(1)
    )
    red = c[:, slots] < o[:, slots]
    count = red.sum(1)
    y = np.maximum.reduce([c[:, slots + j] for j in [1, 2, 3]]) >= o[:, slots]
    rel = np.log(
        np.clip(
            v[:, slots] / np.where(base[:, slots] > 0, base[:, slots], np.nan), 0.1, 10
        )
    )
    avg = lambda z: np.where(red, z, 0.0).sum(1) / np.maximum(1, count)
    r = np.log(c / o)
    tab = pd.DataFrame(
        {
            "negative": count,
            "positive": (c[:, slots] > o[:, slots]).sum(1),
            "fall": avg(-r[:, slots]),
            "path": np.abs(r).sum(1),
            "mean_v": avg(rel),
            "reclaim": avg(y),
            "A": avg(rel * y) - avg(rel) * avg(y),
        }
    )
    return tab.where(ok[:, None].repeat(len(tab.columns), 1) & (count >= 2)[:, None])


def tape(path, code, a, bad):
    src = np.load(path / (code + ".npz"), allow_pickle=False)
    dt = src["dt"]
    assert len(dt) == len(set(dt)) and np.all(dt[1:] > dt[:-1])
    ix = ~np.isin(dt, bad)
    cols = [src[k][ix] for k in "ocv"]
    daily = a.reindex(dt[ix])
    # R44 intraday anchor removes the vendor-specific adjustment scale.
    assert (np.abs(cols[1][:, -1] * daily.o / cols[0][:, 0] - daily.c) <= 0.005).all()
    assert (np.abs(cols[2].sum(1) / daily.volume - 1) <= 0.0001).all()
    m = minute(*cols)
    m.index = dt[ix]
    return m


def prices(a):
    c = a.px
    r = np.log(c).diff()
    ret = r.rolling(5).sum()
    eff = ret / r.abs().rolling(5).sum().replace(0, np.nan)
    v = a.amount.where(a.amount > 0)
    red = (v * (r < 0)).rolling(5).sum() / v.rolling(5).sum()
    impact = (-r).clip(lower=0).rolling(5).sum() / (
        v / v.rolling(20).mean().shift()
    ).rolling(5).sum()
    t = pd.DataFrame(
        {
            "acc": ret - ret.shift(5),
            "eff_change": eff - eff.shift(5),
            "fade": red.shift(5) - red,
            "impact": impact.shift(5) - impact,
            "eff": eff,
            "ma": c.rolling(20).mean() / c.rolling(60).mean() - 1,
            "lowgap": c / c.rolling(20).min() - 1,
            "highgap": c / c.rolling(20).max() - 1,
            "amount5": v.rolling(5).mean() / v.rolling(20).mean().shift(5),
            "position": ((a.c - a.l) / (a.h - a.l).replace(0, np.nan))
            .rolling(5)
            .mean(),
        }
    )
    for n in (5, 10, 20):
        t["r_" + str(n)] = c / c.shift(n) - 1
    return t


def audit(ev, folder):
    p = ev / "R34-verified"
    locked = {}
    for line in (ROOT / "R42/inputs.sha256").read_text().splitlines():
        h, name = line.split(maxsplit=1)
        if name.startswith("r34/"):
            key = name[4:]
            assert sha(p / key) == h, key
            locked[key] = h
    assert len(locked) == 23
    for layer in LAYERS:
        name = layer + ".parquet"
        locked[name] = sha(ev / "R62/v3" / name)
        assert locked[name] == R62["files_private"][name]
    manifest = json.loads((ROOT / "R54/report/manifest.json").read_bytes())
    h = sha(ev / "R54/v1/governed.parquet")
    assert h == manifest["files"]["governed.parquet"]
    locked["governed"] = h
    for name, target in [
        (
            "protocol",
            "c16fb9137cad050400833195f203f10aa362131f38d650fa9063f0178f04e1ce",
        ),
        ("cases", "8411b4816cbceaee3893d9de8e081b932783ca86a209fde2c86f696b594649a0"),
    ]:
        f = folder if name == "cases" else HERE / "protocol.md"
        assert sha(f) == target
        locked[name] = target
    return locked


def flows(f):
    tot = f[
        [k for k in f if k.startswith(("buy_", "sell_")) and k.endswith("_amount")]
    ].sum(1, min_count=8)
    ok = f.eligible & (tot > 0)
    parts = []
    for k in ["lg", "elg"]:
        a, b = f["buy_" + k + "_amount"], f["sell_" + k + "_amount"]
        ok = ok & (a + b > 0)
        parts.append((a - b) / tot)
    return pd.DataFrame({"large": sum(parts), "extra": parts[1]}).where(ok, axis=0)


def cases(a, ref):
    tab = pd.read_csv(ref)
    tab = tab[(tab.iloc[:, 1] == "底") & (tab.iloc[:, 3] != tab.iloc[:, 6])]
    t = a[a.attempt == 1]
    assert len(t) == len(tab) == 140 and t.confirm.sum() == 72
    assert list(t.dt) == list(tab.iloc[:, 3])
    assert list(a.dt.iloc[t["at"].astype(int)]) == list(tab.iloc[:, 2])
    assert list(a.dt.iloc[t.resolved.astype(int)]) == list(tab.iloc[:, 6])
    assert np.array_equal(t.confirm.to_numpy(), tab.iloc[:, 5].eq("确认").to_numpy())
    assert np.allclose(100 * t.r10_open, tab.iloc[:, 9], atol=0.005)
    assert np.allclose(100 * t.bounce, tab.iloc[:, 4], atol=0.005)
    assert sum(a.bottom) == 91 and a.direct.sum() == 18
    a.loc[t.index, "serial"] = tab.iloc[:, 0].to_numpy()


def build(ev, ref, dest):
    dest.mkdir(parents=True, exist_ok=False)
    lock = audit(ev, ref)
    rows, cal, bars, bad, hist = load(ev / "R79/v1")
    assert 0 < START < SPLIT < END <= len(CAL)
    assert cal[: len(CAL)] == list(CAL)
    old = json.loads((ROOT / "R79/report/audit.json").read_bytes())
    for key in ["raw", "locks", "extract", "counts"]:
        assert hist[key] == old[key]
    lock["R79"] = sha(ROOT / "R79/report/audit.json")
    p = ev / "R34-verified"
    assets = pd.read_csv(p / "assets.csv.gz", dtype={"code": str})
    ban = pd.read_csv(ROOT / "R44/report/bar_review.csv", dtype={"code": str})
    assert len(ban) == 19
    lock["R44"] = sha(ROOT / "R44/report/bar_review.csv")
    f = pd.read_parquet(ev / "R54/v1/governed.parquet").reset_index()
    f["dt"] = f.dt.dt.strftime("%Y-%m-%d")
    panel = []
    for code, g in assets.groupby("code"):
        a = g.set_index("dt", verify_integrity=True).sort_index()
        a["px"] = a.c * a.f
        a["op"] = a.o * a.f
        m = tape(p, code, a, ban[ban.code == code].date)
        ff = flows(f[f.code == code].set_index("dt"))
        if code == MY:
            rr = pd.DataFrame(rows).set_index("date")
            assert np.allclose(rr.loc[a.index, "close"], a.c)
            a = a.reindex(rr.index)
            a[["op", "px", "amount"]] = rr[["op", "px", "amount"]]
            a["c"] = rr.close
            vals = {}
            for key in ["early", "later"]:
                for row in json.loads(
                    (ev / f"R79/v1/raw/moneyflow_{key}.json").read_bytes()
                )["rows"]:
                    t = pd.Timestamp(row["trade_date"]).date().isoformat()
                    if t in bad:
                        continue
                    total = sum(
                        float(x) for k, x in row.items() if k.endswith("_amount")
                    )
                    vals[t] = [float(bars[t][k]) / total for k in ["C", "E"]]
            extra = pd.DataFrame.from_dict(vals, orient="index", columns=F)
            common = ff.dropna().index.intersection(extra.index)
            assert len(common) > 2000 and np.allclose(ff.loc[common], extra.loc[common])
            ff = extra
        a.index.name = "dt"
        i = pd.Index(cal).get_indexer(a.index)
        assert (np.diff(i) > 0).all() and min(i) >= 0
        t = labels(a.px.to_numpy(), a.op.to_numpy(), i)
        feat = prices(a).join(m).join(ff.reindex(cal).shift().rolling(5).mean())
        z = pd.concat([a.reset_index()[["dt"]], t, feat.reset_index(drop=True)], axis=1)
        z["code"] = code
        z["i"] = i
        if code == MY:
            cases(z, ref)
        panel.append(z)
    allrows = pd.concat(panel, ignore_index=True)
    assert allrows.code.nunique() == 21 and not allrows.duplicated(["code", "i"]).any()
    allrows.to_parquet(dest / "panel.parquet", index=False)
    lock["panel"] = sha(dest / "panel.parquet")
    save(dest / "inputs.json", lock)
    print("sealed", len(allrows), "traded sessions")


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))

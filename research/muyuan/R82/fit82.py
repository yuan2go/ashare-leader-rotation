"""R82 annual leave-industry-out forecasts; no event or trade outcome selection."""

import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit, logit

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "R81"
sys.path.insert(0, str(OLD))
from source81 import CUT, MY, cycle, restore

R62 = json.loads((HERE.parent / "R62/report/manifest.json").read_bytes())
CAL = pd.read_csv("data/calendar.csv").date.to_numpy()
START = int(CAL.searchsorted("2020-01-01"))
SPLIT = int(CAL.searchsorted("2023-01-03"))
END = int(CAL.searchsorted(CUT)) + 1
LAYERS = ("FIXED_ONLY", "REVISED_PROXY")
TARGETS = ("fast", "slow")
FARM = set(
    pd.read_csv(HERE.parent / "R81/report/incidents.csv", dtype={"code": str})
    .query('sector=="养殖"')
    .code
)
BASE = [col for k in "BMI" for col in R62["columns"][k]] + ["off", "already"]
A = ["eff", "red", "stall", "weak"]
H = ["stretch", "density", "squeeze", "overhang"]
ZH = A + H + ["both"]
SETS = {
    "B": [],
    "A": A,
    "H": H,
    "Z": ZH,
    "delay": ["d_" + k for k in ZH],
    "fake": ["f_" + k for k in ZH],
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(path, x):
    path.write_text(
        json.dumps(x, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        + "\n",
        encoding="utf8",
        newline="\n",
    )


def phase(tag):
    return (START, SPLIT) if tag == "dev" else (SPLIT, END)


def audit(ev, alr):
    assert (
        sha(HERE / "protocol.md")
        == "018b0fdf813bef7577951e2a234afcb75bf9165ddae9f18cf8b27720ed7d123b"
    )
    assert (
        sha(OLD / "report/waves.csv")
        == "df30032eb072804e17f30e5718a6bd12e516fd0bd118ad7ff5070dda31d2d05f"
    )
    assert (
        sha(OLD / "report/audit.json")
        == "debd9e21685867f9a3041c81d5362c417f5e57a5c2d0d2567e00750a49fc5223"
    )
    assert len(FARM) == 6 and MY in FARM
    pack, scores, sig, _, cal, old = restore(ev)
    assert list(cal) == list(CAL[:END]) and old["event_rows"] == 430
    industry, _ = cycle(ev, alr, cal)
    assert industry == json.loads((OLD / "report/audit.json").read_bytes())["industry"]
    inputs = {
        "protocol": sha(HERE / "protocol.md"),
        "R81": sha(OLD / "report/audit.json"),
        "waves": sha(OLD / "report/waves.csv"),
        "R62": sha(HERE.parent / "R62/report/manifest.json"),
        "industry": industry,
        "R34": sha(ev / "R34-verified/assets.csv.gz"),
    }
    assert (
        inputs["R34"]
        == "b76d9e69caa3de83908d58b0e40a4029008ad48695f9d0830eed29b931467081"
    )
    for k in LAYERS:
        name = k + ".parquet"
        inputs[name] = sha(ev / "R62/v3" / name)
        assert inputs[name] == R62["files_private"][name]
    return inputs, pack, scores, sig


def pig(ev):
    with zipfile.ZipFile(ev / "ALR-20261222/attachments/Muyuan_R22.zip") as f:
        w, a, lh = [
            pd.read_csv(io.BytesIO(f.read(k + ".csv")))
            for k in ["weekly", "sow_releases", "lh"]
        ]
    near = lh.set_index("date")
    weekly = w.to_dict("records")
    sows = a.to_dict("records")
    known = []
    for i, t in enumerate(CAL[:END]):
        date = pd.Timestamp(t)
        v = {k: np.nan for k in ["hog", "ratio", "sow", "near"]}
        ix = [x for x in weekly if x["observation"] < t and x["release"] < t]
        if len(ix) >= 5 and (date - pd.Timestamp(ix[-1]["observation"])).days <= 35:
            for k in ["hog", "ratio"]:
                v[k] = int(ix[-1][k] < ix[-5][k])
        ready = [x for x in sows if x["observation_end"] < t and x["release"] < t]
        if ready and (date - pd.Timestamp(ready[-1]["observation_end"])).days <= 150:
            per = ready[-1]["period"]
            prior = str(int(per[:4]) - 1) + per[4:]
            for x in ready:
                if x["period"] == prior:
                    v["sow"] = int(ready[-1]["sow_10k"] > x["sow_10k"])
        if i > 20 and CAL[i - 1] in near.index:
            row = near.loc[CAL[i - 1]]
            if row.comparison_date == CAL[i - 21] and pd.notna(row.lh_near_past):
                v["near"] = int(row.lh_near < row.lh_near_past)
        known.append(v)
    return pd.DataFrame(known)


def labels(c):
    peak = c.rolling(21).max()
    fast = (c <= 0.95 * c.shift()) | (c <= 0.9 * c.rolling(6).max())
    trigger = (fast | (c <= 0.9 * peak)).astype(float).where(peak.notna())
    prior = trigger.shift().rolling(10).max()
    valid = prior.notna() & trigger.notna()
    first = trigger.eq(1) & prior.eq(0)
    out = pd.DataFrame({"off": 1 - c / peak, "already": trigger.rolling(10).max()})
    for k, where in [("fast", fast), ("slow", ~fast)]:
        event = (first & where).astype(float).where(valid)
        out[k] = event
        out["y_" + k] = event.rolling(10).max().shift(-10)
    return out


def features(g):
    g = g.reset_index(drop=True)
    assert np.array_equal(g.i, np.arange(len(g)))
    c = g.close
    v = g.amount.where(g.amount > 0)
    r = np.log(c).diff()
    sd = r.rolling(20).std().replace(0, np.nan)
    r5 = r.rolling(5).sum()
    efficiency = r5 / r.abs().rolling(5).sum().replace(0, np.nan)
    up = c > c.shift(20)
    high = (
        (c >= 0.95 * c.rolling(60).max())
        .astype(float)
        .where(c.rolling(60).count() == 60)
    )
    f = labels(c)
    f["up"] = up.astype(int)
    f["high"] = high.fillna(False).astype(int)
    f["eff"] = efficiency.shift(5) - efficiency
    f["red"] = (v * (r < 0)).rolling(5).sum() / v.rolling(5).sum()
    f["stall"] = np.log(v.rolling(5).mean() / v.rolling(20).mean()) - r5 / (
        sd * np.sqrt(5)
    )
    f["weak"] = 5 * (g.industry_mean5 + g.market_mean5) - r5
    f["stretch"] = np.log(c / c.rolling(60).mean()) / (sd * np.sqrt(60))
    f["density"] = high.astype(float).rolling(20).mean()
    f["squeeze"] = np.log(r.rolling(60).std() / r.rolling(5).std().replace(0, np.nan))
    f["overhang"] = (
        ((v > v.rolling(60).mean()) & (r <= 0))
        .astype(float)
        .where(v.rolling(60).count() == 60)
        .rolling(5)
        .mean()
    )
    f["both"] = f.up * f.high
    f[A] = f[A].mul(f.up, axis=0)
    f[H] = f[H].mul(f.high, axis=0)
    data = pd.concat(
        [g, f, f[ZH].shift().add_prefix("d_"), f[ZH].shift(37).add_prefix("f_")], axis=1
    )
    cols = BASE + ZH + SETS["delay"] + SETS["fake"]
    data["used"] = data.common & g.sector.notna() & np.isfinite(data[cols]).all(1)
    return data


def predict(tx, te, cols):
    a = tx[cols].to_numpy(float)
    b = te[cols].to_numpy(float)
    mu = a.mean(0)
    sd = a.std(0)
    sd[sd < 1e-12] = 1
    a = np.ascontiguousarray(np.c_[np.ones(len(a)), np.clip((a - mu) / sd, -5, 5)])
    b = np.c_[np.ones(len(b)), np.clip((b - mu) / sd, -5, 5)]
    ans = []
    for k in TARGETS:
        y = tx["y_" + k].to_numpy()

        def loss(coef, y=y):
            z = a @ coef
            reg = coef.copy()
            reg[0] = 0
            return np.mean(np.logaddexp(0, z) - z * y) + 0.005 * (reg @ reg), a.T @ (
                expit(z) - y
            ) / len(y) + 0.01 * reg

        fit = minimize(
            loss,
            np.zeros(a.shape[1]),
            method="L-BFGS-B",
            jac=True,
            options={"ftol": 1e-12, "gtol": 1e-8, "maxiter": 200},
        )
        assert fit.success and np.abs(fit.jac).max() < 1e-5
        ans.append(expit(b @ fit.x))
    return np.stack(ans, axis=1)


def fit(ev, layer, tag, cycle_panel):
    lo, hi = phase(tag)
    d = pd.read_parquet(ev / "R62/v3" / (layer + ".parquet"))
    d = d[d.i < hi].copy()
    amounts = pd.read_csv(
        ev / "R34-verified/assets.csv.gz",
        usecols=["code", "dt", "amount"],
        dtype={"code": str},
    ).set_index(["code", "dt"], verify_integrity=True)
    d["amount"] = amounts.amount.reindex(
        pd.MultiIndex.from_arrays([d.code, CAL[d.i]])
    ).values
    assert d.code.nunique() == 21
    f = pd.concat([features(g) for _, g in d.groupby("code")], ignore_index=True)
    assert set(f[f.code.isin(FARM)].code) == FARM
    forecast = []
    folds = []
    for yr in sorted(f.loc[f.i >= lo, "year"].unique()):
        cut = CAL.searchsorted(str(yr) + "-01-01")
        old = f[(f.i < cut) & (f.code != MY)]
        available = old[
            old.used & (old.i + 11 < cut) & old.y_fast.notna() & old.y_slow.notna()
        ]
        for sector, te in f[(f.year == yr) & f.used].groupby("sector"):
            banned = set(old.loc[old.sector == sector, "code"]) | set(te.code)
            tx = available[~available.code.isin(banned)]
            assert (
                not set(tx.code) & (set(te.code) | {MY})
                and not (tx.sector == sector).any()
                and (tx.i + 11 < cut).all()
            )
            counts = [int(tx["y_" + k].sum()) for k in TARGETS]
            enough = len(tx) >= 1000 and all(min(x, len(tx) - x) >= 50 for x in counts)
            folds.append(
                {
                    "layer": layer,
                    "phase": tag,
                    "year": yr,
                    "sector": sector,
                    "n": len(tx),
                    "fast": counts[0],
                    "slow": counts[1],
                    "test": len(te),
                    "ok": int(enough),
                }
            )
            if not enough:
                continue
            piece = te[["code", "i"]].copy()
            for arm, extra in SETS.items():
                piece[[arm + "_" + k for k in TARGETS]] = predict(tx, te, BASE + extra)
            forecast.append(piece)
    g = (
        f[f.i >= lo][
            [
                "code",
                "i",
                "sector",
                "year",
                "up",
                "high",
                "both",
                "off",
                "fast",
                "slow",
                "y_fast",
                "y_slow",
            ]
        ]
        .merge(pd.concat(forecast), how="left", on=["code", "i"], validate="1:1")
        .sort_values(["code", "i"])
        .reset_index(drop=True)
    )
    g["layer"] = layer
    g.loc[g.i + 11 >= hi, ["y_fast", "y_slow"]] = np.nan
    g[cycle_panel.columns] = cycle_panel.reindex(g.i).to_numpy()
    farm = g.code.isin(FARM)
    g.loc[~farm, cycle_panel.columns] = np.nan
    for lag, name in [(0, "P"), (5, "lateP")]:
        flags = cycle_panel.shift(lag).reindex(g.i).reset_index(drop=True)
        strength = flags.sum(axis=1).where(farm & g.up.eq(1) & flags.hog.notna(), 0)
        for k in TARGETS:
            z = g["Z_" + k]
            g[name + "_" + k] = z.where(
                strength.eq(0), expit(logit(z) + 0.1 * strength)
            )
    return g, folds

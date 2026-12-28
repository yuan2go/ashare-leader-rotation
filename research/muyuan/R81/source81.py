"""Sealed ALR and Alpha Lake inputs. No download, training or order interface."""

import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R80"))
from book80 import independent, roll, s
from input80 import CUT, END, prepare, read, sha

__all__ = ["CUT", "END", "MY", "cycle", "read", "restore", "roll", "s", "signals"]
MY = "002714"
LOCKS = {
    "waves": "65644a1ac599c0f4759c8e5043da6fdbaa7de72df55f4363d199fe22a81590ad",
    "events": "cfe15c5a1b1a47d9b32f21faafcdedd95b95a746af7bedc32db98b39591349cd",
    "accounts": "288ae1ccb26eeafae7b7539fd0be33c5b9427d1736816a9b991a012f23830d9d",
}


def signals(close):
    c = pd.Series(close, dtype=float)
    assert (c > 0).all()
    a, b = c.rolling(20).mean(), c.rolling(60).mean()
    below = (c < b).to_numpy()
    rising = (a >= b).to_numpy()
    x = below.astype(int) + (a < b).to_numpy() + (b < b.shift(20)).to_numpy()
    x[:79] = -1
    return {"X": x, "M": below & (x >= 0), "repaired": (~below) & rising & (x >= 0)}


def restore(ev):
    assert (
        sha(HERE / "protocol.md")
        == "a5fb9e22d5d45b8d794149d3f222153919857471906ade46d8b53a89a0dc9a52"
    )
    for k, v in LOCKS.items():
        assert sha(HERE.parent / f"R80/report/{k}.csv") == v, k
    packs, fixed, scores, _, meta = prepare(ev / "R79/v1", ev / "R80/v1/peers")
    h = packs[END].h
    events = independent(packs[CUT].h, fixed, scores)
    for x, y in zip(events, read(80, "events"), strict=True):
        for k in x.keys() & y.keys():
            if isinstance(x[k], str):
                assert x[k] == y[k], k
            else:
                assert abs(float(x[k]) - float(y[k])) < 1e-8, k
    meta.update(protocol=sha(HERE / "protocol.md"), r80=LOCKS, event_rows=len(events))

    def locked(n, name):
        ref = json.loads((HERE.parent / f"R{n}/report/manifest.json").read_bytes())
        path = ev / f"R{n}" / ("v3" if n == 62 else "v1") / name
        key = "files_private" if n == 62 else "private"
        assert sha(path) == ref[key][name]
        meta[f"R{n}/{name}"] = ref[key][name]
        return pd.read_parquet(path)

    cal = pd.read_csv("data/calendar.csv").date.to_numpy()
    panel = locked(62, "FIXED_ONLY.parquet").dropna(subset=["close"]).copy()
    panel["date"] = cal[panel.i]
    pool = pd.read_csv(ev / "R34-verified/universe.csv", header=None, dtype=str)
    assert len(pool) == 20 and set(pool[0]) == set(panel.code) - {MY}
    meta["universe"] = sha(ev / "R34-verified/universe.csv")
    assert len(panel.code.unique()) == 21 and panel.sector.nunique() == 4
    my = panel[panel.code == MY]
    assert list(my.date) == h.dates[: len(my)]
    err = abs(
        np.diff(
            np.log(
                my.close.values / np.array([float(x["px"]) for x in h.rows[: len(my)]])
            )
        )
    )
    assert err.max() < 1e-6
    meta["my_close_check"] = [len(my), float(err.max())]
    sig = signals([r["px"] for r in h.rows])
    for tag in ["dev", "eval"]:
        frame = locked(65, tag + ".parquet")
        g = frame[(frame.layer == "FIXED_ONLY") & (frame.code == MY)]
        start = int(frame.i.min())
        for k in ["P", "E"]:
            updates = {
                cal[i]: v < 0.8
                for i, v in zip(g.i, g[k])
                if (i - start) % 5 == 0 and np.isfinite(v)
            }
            sig.setdefault(k, np.zeros(len(h.rows), bool))
            risk = False
            for i, day in enumerate(h.dates):
                if cal[start] <= day <= cal[frame.i.max()]:
                    risk = updates.get(day, risk)
                    sig[k][i] = risk
            meta[tag + k] = len(updates)
    return packs[END], scores, sig, panel[panel.date <= CUT], cal[cal <= CUT], meta


def cycle(ev, alr, dates):
    path = ev / "ALR-20261222/attachments/Muyuan_R22.zip"
    assert (
        sha(path) == "e7e030f513ab28584eed2c8202eab1d1584fd0967a874db75b79e1243e515460"
    )
    data = {"R22": sha(path)}

    def file(name):
        raw = z.read(name + ".csv")
        data[name] = hashlib.sha256(raw).hexdigest()
        return pd.read_csv(io.BytesIO(raw))

    with zipfile.ZipFile(path) as z:
        w, a, f = map(file, ("weekly", "sow_releases", "lh"))
    assert (ev / "ALR-20261222/recovered-inputs/R22/sow_releases.csv").exists()
    assert (
        sha(ev / "ALR-20261222/recovered-inputs/R22/sow_releases.csv")
        == data["sow_releases"]
    )
    valid = []
    for df, key, link, fields, age in [
        (w, "observation", "url", ["ratio", "hog", "corn"], 35),
        (a, "observation_end", "source_url", ["sow_10k"], None),
    ]:
        assert df[key].is_monotonic_increasing and df[key].is_unique
        assert (df.release >= df[key]).all() and (df[fields] > 0).all().all()
        t = pd.to_datetime(df[key])
        lag = (pd.to_datetime(df.release) - t).dt.days
        data[key] = {
            "n": len(t),
            "links": int(df[link].nunique()),
            "first": df[key].iloc[0],
            "last": df[key].iloc[-1],
            "last_release": df.release.max(),
            "median_lag": float(lag.median()),
            "max_lag": int(lag.max()),
            "inversions": int((df.release < df.release.shift()).sum()),
            "same_day": int((lag == 0).sum()),
        }
        # Select by observation among rows released strictly before each decision.
        obs = df[key].to_numpy()
        pub = df.release.to_numpy()
        avail = []
        for day in dates:
            j = np.flatnonzero((obs < day) & (pub < day))
            ok = len(j) > 0 and (
                not age or (pd.Timestamp(day) - t.iloc[j[-1]]).days <= age
            )
            avail.append((ok, ok and len(j) >= 5))
        valid.append(np.array(avail, dtype=int))
    assert a.set_index("period").loc[
        ["2024Q4", "2025Q1", "2025Q4"], "sow_10k"
    ].tolist() == [4078, 4039, 3961]
    fs = []
    for y in [2025, 2026]:
        p = alr / f"data/lake/cn_futures/daily_bars/exchange=DCE/year={y}/part.parquet"
        data[str(y)] = sha(p)
        raw = pd.read_parquet(p)
        fs.append(raw[raw.underlying == "LH"])
    bars = pd.concat(fs)
    bars["date"] = pd.to_datetime(bars.trade_date).dt.strftime("%Y-%m-%d")
    bars["c1"] = bars.contract_code.str.split(".").str[0]
    j = f.merge(bars, on=["date", "c1"], validate="1:1")
    assert (f.comparison_date < f.date).all() and f.date.is_unique
    data["futures"] = {
        "n": len(f),
        "first": f.date.min(),
        "last": f.date.max(),
        "alr_rows": len(bars),
        "alr_contracts": int(bars.c1.nunique()),
        "alr_first": bars.date.min(),
        "alr_last": bars.date.max(),
        "near_overlap": len(j),
        "same": int(np.isclose(j.close, j.lh_near, atol=0.001, rtol=0).sum()),
        "missing20": int(f.lh_near_past.isna().sum()),
    }
    frame = pd.DataFrame(
        {
            "year": [d[:4] for d in dates],
            "days": 1,
            "weekly": valid[0][:, 0],
            "weekly4": valid[0][:, 1],
            "sow_released": valid[1][:, 0],
            "lh_same_date": np.isin(dates, f.date).astype(int),
        }
    )
    return data, frame.groupby("year").sum().reset_index().to_dict("records")

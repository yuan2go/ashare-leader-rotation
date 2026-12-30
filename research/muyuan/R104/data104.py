"""R104 frozen opportunity clock. Only completed prior shadow trades are visible at K."""

import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R103"))
import data103 as prev
from data103 import clocks, d, manifest, sha, source

__all__ = ["clocks", "d", "manifest", "sha", "source"]
BASE = prev.BASE + prev.MORE + ["open_gap", "advance", "travel"]
MORE = ["eff_v", "intensity", "red", "reclaim", "repair", "streak_eff", "streak_repair"]
TIMES = {"30": (6, 7, "10:00", "10:05"), "AM": (24, 24, "11:30", "13:00")}
NEW = [a + k for k in TIMES for a in ("Clock", "Rise", "Quality", "Streak")]
ANCHORS = prev.ANCHORS + ["Wait1", "Wait3"]
ARMS = ANCHORS + NEW
TASKS = {"KLoss": 0.0, "K20": 0.2, "K5": 0.05, "K10": 0.10, "K15": 0.15}
FAMILY = 644
CUM = 7529
DRAWS = 250000
PROTOCOL = "61d5dd427544300095c68f7431627caecc0edc4700efa7d0d98e88962b55c4ef"


def verify(o):
    assert __debug__
    assert manifest(o) == json.loads((o / "report/lock.json").read_bytes())
    assert len(pd.read_csv(o / "report/power.csv")) == FAMILY - 4


def check(ev, sector, dev):
    assert __debug__ and sha(HERE / "protocol.md") == PROTOCOL
    p = ev / "R103/v1"
    a = p / "report/audit.json"
    assert (
        sha(a)
        == sha(HERE.parent / "R103/report/audit.json")
        == "d38b740252a182cded83849b0377c945e02d82d562e1d64afb1d1e669a5af751"
    )
    assert (
        sha(p / "report/lock.json")
        == "b563ed65c6068bf7afc2477d228987ad043422454703cf5e939b307fddc6589a"
    )
    prev.verify(p)
    z = json.loads(a.read_bytes())
    if not dev:
        for f, v in z["private"].items():
            assert sha(p / "eval" / f) == v
        for f, v in z["aggregates"].items():
            assert sha(p / "report" / f) == sha(HERE.parent / "R103/report" / f) == v
    audit = prev.check(ev, sector, dev)
    for k in ("lake", "industry", "external", "sw", "frozen"):
        assert z[k] == audit[k]
    audit.update(
        protocol=sha(HERE / "protocol.md"),
        R103=sha(a),
        prior_dev=sha(p / "report/lock.json"),
    )
    return audit


def minutes(ev, audit):
    folder = ev / "R34-verified"
    pack = ev / "ALR-20261222/attachments/Muyuan_R34.zip"
    review = HERE.parent / "R44/report/bar_review.csv"
    limit = ev / "R63/v1/prices.parquet"
    assert (
        sha(pack) == "883adff207530b8475960ef4d0c669e5869c7b2cd6e15d702a5f46edec94969f"
    )
    assert (
        sha(review)
        == "7e66d47e7e3319bdf095883d8c754ea3616f48833b4f654916ad51a0310ed19d"
    )
    assert (
        sha(limit) == "9a314bd880cfc69802948f68bd8a275744797c003bfd09bfc209df7886f4d95e"
    )
    audit.update(R34=sha(pack), R44=sha(review), R63=sha(limit))
    bad = pd.read_csv(review, dtype={"code": str})
    assets = {}
    with zipfile.ZipFile(pack) as arc:
        for name in sorted(k for k in arc.namelist() if k.endswith(".npz")):
            code = Path(name).stem
            assert arc.read(name) == (folder / name).read_bytes()
            with np.load(folder / name, allow_pickle=False) as f:
                dt = f["dt"].astype(str)
                op, cl, v = (f[k].astype(float) for k in ["o", "c", "v"])
            assert (np.diff(dt.astype("datetime64[D]")).astype(int) > 0).all()
            assert op.shape == cl.shape == v.shape == (len(dt), 48)
            valid = np.isfinite(op + cl + v) & (op > 0) & (cl > 0) & (v > 0)
            clean = valid.all(1) & ~np.isin(dt, bad[bad.code == code].date)
            assets[code] = (dt, op, cl, v, clean, valid)
    assert len(assets) == 21
    limits = pd.read_parquet(limit)
    return assets, {
        (s.code, s.trade_date.strftime("%Y-%m-%d")): s for s in limits.itertuples()
    }


def features(o, x, v, base, gap, sd, streak):
    r = np.diff(np.log(np.r_[o[0], x]))
    w = np.log1p(v / base)
    den = w @ np.abs(r)
    eff = (w @ r) / den if den else 0.0
    red = np.flatnonzero(x < o)
    recovered = [bool(np.any(x[j + 1 :] >= o[j])) for j in red]
    repair = float(recovered[-1]) if recovered else 1.0
    return {
        "open_gap": gap / sd,
        "advance": r.sum() / sd,
        "travel": np.abs(r).sum() / sd,
        "eff_v": eff,
        "intensity": w.mean(),
        "red": float(bool(recovered)),
        "repair": repair,
        "reclaim": np.mean(recovered) if recovered else 1.0,
        "streak_eff": eff * (streak >= 2),
        "streak_repair": repair * (streak >= 2),
        "rise": bool(gap + np.log(x[-1] / o[0]) > 1e-12),
    }


def observe(k, g, rows, bar, limits):
    if not k.filled:
        return {"status": "NO_FILL"}
    if bar is None:
        return {"status": "NO_MINUTE"}
    dt, op, cl, _v, clean, _valid = bar
    a = dt.searchsorted(k.entry)
    if a == len(dt) or dt[a] != k.entry:
        return {"status": "NO_DATE"}
    j = k.t + 1
    assert g.dt.iat[j] == k.entry and g.dt.iat[k.t] == k.watch and not g.blocked.iat[j]
    opening = g.open.iat[j]
    check = abs((op[a, 0] / cl[a, -1]) / (opening / g.close.iat[j]) - 1)
    hist = np.flatnonzero(clean[:a])[-20:]
    info = {"day": k.entry, "idx": g.i.iat[j], "gap_check": check}
    if len(hist) < 20:
        return dict(**info, status="SHORT_HISTORY")
    if rows:
        u = rows[j]
        raw, low, high = u["open"], u["lower"], u["upper"]
    else:
        u = limits[k.code, k.entry]
        raw, low, high = u.open, u.down_limit, u.up_limit
    assert 0 < low < high and raw > 0 and k.sd > 0
    return dict(
        **info,
        status="OK",
        raw=raw,
        low=low,
        high=high,
        opening=opening,
        idx_bar=a,
        history=hist,
        gap=np.log(opening / g.close.iat[k.t]),
    )


def build(ev, sec, o, dev):
    if not dev:
        verify(o)
    audit = check(ev, sec, dev)
    assets, limits = minutes(ev, audit)
    r = d.split(o, dev)
    k = pd.read_parquet(d.split(ev / "R103/v1", dev) / "events.parquet")
    origin = {
        (g.pool.iat[0], g.code.iat[0]): (g, rows) for g, rows, *_ in source(ev, dev)
    }
    data = []
    cover = []
    for (pool, code), group in k.groupby(["pool", "code"], sort=False):
        bar = assets.get(code)
        g, rows = origin["ORIG" if pool == "HIST" else pool, code]
        for s in group.itertuples():
            z = observe(s, g, rows, bar, limits)
            for h, (n, b, time, enter) in TIMES.items():
                row = {
                    "key": s.Index,
                    "horizon": h,
                    "status": z["status"],
                    "day": z.get("day"),
                    "idx": z.get("idx"),
                    "gap_check": z.get("gap_check"),
                    "confirm": time,
                    "execution": enter,
                }
                if z["status"] == "OK":
                    _dt, op, cl, v, _clean, valid = bar
                    a = z["idx_bar"]
                    assert valid[a, :n].all()
                    feat = features(
                        op[a, :n],
                        cl[a, :n],
                        v[a, :n],
                        np.median(v[z["history"], :n], axis=0),
                        z["gap"],
                        s.sd,
                        s.loss_count,
                    )
                    raw = round(z["raw"] * op[a, b] / op[a, 0], 2)
                    price = z["opening"] * raw / z["raw"]
                    row.update(
                        **feat,
                        price=price,
                        raw_buy=raw,
                        premium=price / z["opening"] - 1,
                        tradable=bool(z["low"] < raw < z["high"] and np.isfinite(raw)),
                    )
                data.append(row)
    panel = pd.DataFrame(data).join(k, on="key", validate="m:1")
    for (pool, h), t in panel.groupby(["pool", "horizon"]):
        ok = t.status == "OK"
        all_days = 0
        present = 0
        names = 0
        for (p, code), (g, _) in origin.items():
            if p != ("ORIG" if pool == "HIST" else pool):
                continue
            if pool == "HIST":
                days = g.dt[(g.dt >= "2015-01-01") & (g.dt < "2020-01-01")]
            else:
                lo, hi = d.window(
                    pool,
                    np.array(
                        json.loads(
                            (d.split(ev / "R98/v2", dev) / "calendar.json").read_bytes()
                        )
                    ),
                    dev,
                )
                days = g.dt[(g.i >= lo) & (g.i < hi)]
            all_days += len(days)
            if code in assets:
                n = days.isin(assets[code][0]).sum()
                present += n
                names += int(n > 0)
        cover.append(
            {
                "pool": pool,
                "horizon": h,
                "names": names,
                "days": all_days,
                "present": present,
                "K": len(t),
                "fills": t.filled.sum(),
                "dated": t.day.notna().sum(),
                "short": (t.status == "SHORT_HISTORY").sum(),
                "usable": ok.sum(),
                "mature": t.late.notna().sum(),
                "mature_usable": t.late[ok].notna().sum(),
                "executable": t.tradable.eq(True).sum(),
                "max_ratio_error": t.gap_check.max(),
            }
        )
        if not dev and not pool.startswith("EXT"):
            assert ok.equals(t.filled) and t.gap_check.max() < 1e-5
    assert len(panel) == 2 * len(k)
    print(pd.DataFrame(cover).to_string(index=False), flush=True)
    r.mkdir(parents=True, exist_ok=False)
    (o / "report").mkdir(exist_ok=True)
    d.save(r / "identity.json", audit)
    pd.DataFrame(cover).to_csv(r / "coverage.csv", index=False, lineterminator="\n")
    panel.to_parquet(r / "events.parquet", index=False)


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ("dev", "eval")
    build(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

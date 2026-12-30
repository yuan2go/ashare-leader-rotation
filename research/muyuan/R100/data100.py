"""Frozen K opportunities. Separate observable snapshots and ex-post liquidation paths."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
M = HERE.parent
sys.path.insert(0, str(M / "R99"))
import core99 as old
from core99 import CAP, d, manifest, r78, sha

__all__ = ["d", "manifest"]
FAMILY = 304
CUM = 5841
DRAWS = 250000
NEW = ["Early", "Base", "Path", "Peer"]
ARMS = ["E", "K5", "K7", *NEW, "Hold"]
BASE = d.BASE + ["distance", "from_open"]
MORE = d.MORE + ["progress", "since", "depth"]
TASKS = {"W": "U", **{clock + str(k): clock for clock in "KU" for k in (5, 10, 15)}}


def check(ev, sec, dev):
    assert (
        __debug__
        and sha(HERE / "protocol.md")
        == "505f128f0e761273f3fc57b26271e97fe13cf253a738f4f14f8ad40bbc43fca5"
    )
    p = ev / "R99/v1"
    a = p / "report/audit.json"
    assert (
        sha(a)
        == sha(M / "R99/report/audit.json")
        == "878aa32f5997ebc19b0bf4d316d3dc23d892cddfe59c4bbba92bad839b7a1492"
    )
    assert (
        sha(p / "report/lock.json")
        == "a6b1b308a15f44cf9dd3149173617ad63af314bc1b6f4c225a845bec403835f1"
    )
    old.verify(p)
    locks = json.loads(a.read_bytes())
    for k, h in locks["aggregates"].items():
        assert sha(M / "R99/report" / k) == h
    if not dev:
        for field, sub in [("private", "eval"), ("library", "library")]:
            for k, h in locks[field].items():
                assert sha(p / sub / k) == h
    audit = old.check(ev, sec, dev)
    audit.update(
        protocol=sha(HERE / "protocol.md"),
        R99=sha(a),
        prior_dev=sha(p / "report/lock.json"),
        sw=sha(ev / "R62/v3/REVISED_PROXY.parquet"),
    )
    return audit


def verify(o):
    assert manifest(o) == json.loads((o / "report/lock.json").read_bytes())
    assert len(pd.read_csv(o / "report/power.csv")) == FAMILY - 4


def grid(g, rows, a, stop):
    """Terminal wealth at each feasible sale, starting with a single all-in purchase."""
    op, dt, sell = [g[k].to_numpy() for k in ["open", "dt", "can_sell"]]
    if rows:
        qty = r78.e.can_buy(r78.e.open_price(rows[a], False, 2), CAP, dt[a])
        assert qty > 0
        cash = CAP + r78.fill(rows[a], qty, False, 2)[0]
    values = {}
    for j in range(a + 1, stop):
        if rows:
            cash += r78.e.rounded(qty * rows[j]["div"] * 100)
            qty = r78.increase(qty, rows[j]["bonus"])
        if sell[j]:
            if rows:
                net = (cash + r78.fill(rows[j], qty, True, 2)[0]) / CAP - 1
            else:
                tax = 10 if dt[j] < "2023-08-28" else 5
                net = op[j] / op[a] * (1 - 4.5 / 1e4) * (1 - (4.5 + tax) / 1e4) - 1
            values[j] = net
    return values


def decision(g, features, t, j, clock):
    """All inputs are known at j close. K uses no information from the next open."""
    close = g.close.to_numpy()
    x = features.iloc[j].to_dict()
    vol = x["sd"]
    if not vol > 0:
        vol = np.nan
    entry = g.open.iat[t + 1] if j > t else close[t]
    span = np.r_[entry, close[t + 1 : j + 1]]
    peak = span.max()
    log = np.log(close[t : j + 1])
    width = np.abs(np.diff(log)).sum()
    ext = g.pool.iat[0].startswith("EXT")
    x.update(
        h=np.log(close[j] / close[t]) / vol,
        peak=np.log(close[j] / peak) / vol,
        age=np.log1p(j - t),
        distance=np.log(close[j] / (0.93 * peak)) / vol,
        from_open=np.log(close[j] / entry) / vol,
        progress=(log[-1] - log[0]) / width if width else 0.0,
        since=np.log1p(np.argmax(span[::-1])),
        depth=max(0.0, np.log(close[j - 5 : j].min() / close[j]) / vol)
        if j >= 5
        else np.nan,
        i=g.i.iat[j],
        j=j,
        stamp=g.dt.iat[j],
        year=int(g.dt.iat[j][:4]),
        sw=g.l1_code.iat[j] if ext else g.sw.iat[j],
        clock=clock,
    )
    return x


def space(values, j, n, basis):
    if j + 21 >= n or basis is None:
        return np.nan
    return max(
        [0.0]
        + [(r - basis) / (1 + basis) for k, r in values.items() if j < k <= j + 21]
    )


def clocks(g, lo):
    sig = np.zeros(len(g), bool)
    for _, k, kind in d.L.swings(g.close.to_numpy()):
        if kind == "low" and k >= lo and g.eligible.iat[k]:
            sig[k] = True
    x = (g.close < g.close.shift().rolling(5).min()).to_numpy()
    k7 = old.orders(g, lo, "K7", sig, x)
    return sig, x, k7


def assemble(g, rows, lo, pool):
    n = len(g)
    c, op, dt, idx, sell, block = [
        g[k].to_numpy() for k in ["close", "open", "dt", "i", "can_sell", "blocked"]
    ]
    sig, x, k7 = clocks(g, lo)
    features = d.features(g)
    out = []
    for t in np.flatnonzero(sig):
        key = {
            "pool": pool,
            "sector": g.sector.iat[0],
            "code": g.code.iat[0],
            "watch": dt[t],
            "t": t,
            "scheduled": t in k7 and k7[t][0] == 1,
        }
        a = t + 1
        filled = a < n and not block[a]
        row = dict(
            **key,
            **decision(g, features, t, t, "K"),
            filled=filled,
            entry=dt[a] if filled else None,
            order="no_fill",
            ready=np.nan,
            space=np.nan,
        )
        out.append(row)
        if not filled:
            continue
        top = op[a]
        u = v = None
        for j in range(a, n):
            top = max(top, c[j])
            if x[j] and u is None:
                u = j
            if c[j] <= 0.93 * top:
                v = j
                break

        def first(j):
            return (
                next((k for k in range(j + 1, n) if sell[k]), None)
                if j is not None
                else None
            )

        late = first(v)
        early = first(u if u is not None else v)
        values = grid(g, rows, a, late + 1 if late is not None else n)

        def date(j):
            return dt[j] if j is not None else None

        order = (
            "D_first"
            if u is None and v is not None
            else "unbroken"
            if u is None
            else "same"
            if u == v
            else "X_first"
        )
        row.update(
            order=order,
            u=u,
            v=v,
            x_date=date(u),
            d_date=date(v),
            sale5=date(early),
            sale7=date(late),
            early=values.get(early, np.nan),
            late=values.get(late, np.nan),
            space=space(values, t, n, 0.0),
            ready=idx[t + 21] if t + 21 < n else np.nan,
        )
        if late is not None:
            row.update(delta=values[late] - values[early], readyW=idx[late])
        if order != "X_first" or not key["scheduled"]:
            continue
        assert u is not None and (v is None or u < v)
        before = (
            max(0.0, max((r for j, r in values.items() if j <= early), default=0.0))
            if early is not None
            else np.nan
        )
        old_peak = max(op[a], c[a : u + 1].max())
        row.update(
            shared_peak=before,
            runup=old_peak / op[a] - 1,
            draw=c[u] / old_peak - 1,
            age_u=u - t,
            new_high=float(c[u + 1 : late].max() > old_peak)
            if late is not None and late > u + 1
            else np.nan,
        )
        point = dict(row)
        point.update(
            decision(g, features, t, u, "U"),
            ready=idx[u + 21]
            if u + 21 < n and early is not None and early <= u + 21
            else np.nan,
            space=space(values, u, n, values.get(early))
            if early is not None and early <= u + 21
            else np.nan,
        )
        out.append(point)
    return out


def source(ev, dev):
    src = d.split(ev / "R98/v2", dev)
    panel = pd.read_parquet(src / "panel.parquet")
    days, cal, *_ = d.old.load(ev / "R79/v1")
    if not dev:
        d.old.extend(ev, days, cal)
    cal = np.array(json.loads((src / "calendar.json").read_bytes()))
    for (pool, code), g in panel.groupby(["pool", "code"], sort=False):
        g = g.reset_index(drop=True)
        a, b = d.window(pool, cal, dev)
        lo = int(g.i.searchsorted(a))
        rows = days if code == d.L.MY else None
        if rows:
            assert list(g.dt) == [x["date"] for x in rows[: len(g)]]
        yield g, rows, lo, cal[a:b], a


def build(ev, sec, o, dev):
    if not dev:
        verify(o)
    root = d.split(o, dev)
    root.mkdir(parents=True, exist_ok=False)
    (o / "report").mkdir(exist_ok=True)
    audit = check(ev, sec, dev)
    d.save(root / "identity.json", audit)
    data = []
    for g, rows, lo, _, _ in source(ev, dev):
        pool = g.pool.iat[0]
        if dev and pool == "ORIG":
            data += assemble(g.iloc[:lo], None, 19, "HIST")
        data += assemble(g, rows, lo, pool)
    f = pd.DataFrame(data)
    assert not f.duplicated(["pool", "code", "clock", "i"]).any()
    assert f.space.notna().equals(f.ready.notna())
    src = d.split(ev / "R99/v1", dev)
    prior = pd.read_parquet(src / "labels.parquet").query('clock=="K"')
    k = f.query('clock=="K" and pool!="HIST"')
    y = k.merge(prior, on=["pool", "code", "stamp", "entry"], validate="1:1")
    assert len(y) == len(prior) == len(k) and (y.filled == y.available).all()
    np.testing.assert_allclose(y.late, y.Trail7, atol=1e-10, equal_nan=True)
    fixed = pd.read_parquet(src / "trades.parquet").query(
        'arm=="K7" and scene=="normal"'
    )
    keys = ["pool", "code", "entry"]
    actual = k[k.scheduled & k.filled]
    joined = actual.merge(fixed, on=keys, validate="1:1")
    assert len(joined) == len(actual) == len(fixed)
    assert joined.sale7.fillna("").equals(joined.exit.fillna(""))
    assert (joined.watch == joined.signal).all()
    f.to_parquet(root / "events.parquet", index=False)
    print(
        root.name,
        "K verified",
        len(k),
        "K7 buys",
        len(actual),
        "decisions",
        sum((f.clock == "U") & (f.pool != "HIST")),
        flush=True,
    )


if __name__ == "__main__":
    assert __debug__ and sys.argv[1] in ["dev", "eval"]
    build(*map(Path, sys.argv[2:]), sys.argv[1] == "dev")

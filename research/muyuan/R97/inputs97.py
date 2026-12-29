"""R97 locked market inputs. No network calls or production writes."""

import hashlib
import json
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
m = HERE.parent
sys.path.insert(0, str(m / "R89"))
import ledger89 as L
from cash84 import CAP, r78
from data84 import CAL, START
from inputs79 import load, raw_tables
from ledger86 import middle

__all__ = ["START", "middle", "r78"]


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def read(k):
    return pd.read_csv(m / "R89/report" / (k + ".csv"), dtype={"code": str})


def save(f, d):
    f.write_text(
        json.dumps(d, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        + "\n",
        encoding="utf8",
        newline="\n",
    )


def export(o, k, data):
    pd.DataFrame(data).to_csv(
        o / "report" / (k + ".csv"),
        index=False,
        float_format="%.12g",
        lineterminator="\n",
    )


def extend(ev, rows, cal):
    out = ev / "R96/MY_20260731_20261229"
    assert (
        sha(out / "audit.json")
        == "b2d56e870bfaec984870d694ad15ee21637192f8cdf3253b466dca072cc2b266"
    )
    base = ev / "R79/v1"
    tab = raw_tables(base / "raw", {"raw": {}})
    sources = {}
    fresh = {}
    for k in ["daily", "adj_factor", "trade_cal", "stk_limit", "suspend_d"]:
        f = out / "source" / (k + ".json")
        z = json.loads(f.read_bytes())
        assert k == z["api"]
        data = z["rows"]
        assert all(r.get("ts_code", "002714.SZ") == "002714.SZ" for r in data)
        fresh[k] = {
            date.fromisoformat(
                r["cal_date" if k == "trade_cal" else "trade_date"]
            ).isoformat(): r
            for r in data
        }
        assert len(fresh[k]) == len(data)
        sources[k] = {"sha256": sha(f), "count": len(data), "retrieved": z["retrieved"]}
    last = "2026-12-29"
    trade = sorted(t for t, r in fresh["trade_cal"].items() if int(r["is_open"]))
    assert trade == [t for t in cal if t >= "2026-07-01"] + [last]
    assert len(trade) == 124 and not fresh["suspend_d"]
    assert (
        len(fresh["trade_cal"])
        == (date.fromisoformat(last) - date(2026, 7, 1)).days + 1
    )
    for k, cols in [
        ("daily", ["open", "high", "low", "close", "pre_close", "vol"]),
        ("stk_limit", ["up_limit", "down_limit"]),
        ("adj_factor", ["adj_factor"]),
    ]:
        assert sorted(fresh[k]) == trade
        for t in trade[:-1]:
            for col in cols:
                assert Decimal(str(fresh[k][t][col])) == Decimal(str(tab[k][t][col])), (
                    k,
                    t,
                    col,
                )
    assert len({r["adj_factor"] for r in fresh["adj_factor"].values()}) == 1
    for t, t0 in zip(trade[1:], trade):
        bar = fresh["daily"][t]
        op, high, low, cl, ref, amount, vol = [
            float(bar[k])
            for k in ("open", "high", "low", "close", "pre_close", "amount", "vol")
        ]
        up, dn = [float(fresh["stk_limit"][t][k]) for k in ("up_limit", "down_limit")]
        assert (
            0 < dn <= low <= min(cl, op) <= max(cl, op) <= high <= up
            and vol > 0
            and amount > 0
            and ref == float(fresh["daily"][t0]["close"])
        )
    mult = rows[-1]["px"] / rows[-1]["close"]
    assert t == last and rows[-1]["close"] == ref
    rows.append(
        {
            "date": t,
            "open": op,
            "close": cl,
            "op": op * mult,
            "px": cl * mult,
            "upper": up,
            "lower": dn,
            "div": 0.0,
            "bonus": 0.0,
        }
    )
    assert sources == json.loads((out / "audit.json").read_bytes())["sources"]
    return sources


def collect(ev, sec, evaluate):
    assert __debug__ and CAP == 40000000
    assert (
        sha(HERE / "protocol.md")
        == "9ca4c025bac0c5c921385c56cc7301fed6f4f14c292f8a7ef914925c032a9454"
    )
    assert (
        sha(m / "R96/report/audit.json")
        == "75652cd92d75eb2c286bd5c581dd8611236ff20348f3d7ed406321e273e55208"
    )
    assert (
        sha(m / "R89/report/pairs.csv")
        == "fb99fc4a8b55177831a55c90e4676a8e008f1609906a9c4e5a530a16c5c88c52"
    )
    au = json.loads((m / "R89/report/audit.json").read_bytes())
    for filename, key in au["frozen"].items():
        assert sha(Path(filename)) == key
    L.verify(ev / "R89/v1", "eval")
    L.verify(ev / "R96/v1", "eval")
    src = json.loads((m / "R96/report/audit.json").read_bytes())
    assert src["inputs"]["events"] == sha(ev / "R96/v1/events.parquet")
    for n, x in src["private"].items():
        assert sha(ev / "R96/v1" / n) == x
    original = read("accounts").query("arm=='E'").set_index(["sample", "code", "scene"])
    ref = read("pairs").query("arm=='E'").copy()
    peers = ref[ref["sample"] == "peers"].copy()
    peers["case"] = np.arange(1, len(peers) + 1)
    first = pd.read_csv(m / "R88/report/pairs.csv", dtype={"code": str}).query(
        "sample=='peers' and arm=='E'"
    )
    assert (
        peers[["code", "signal", "entry", "exit", "held"]]
        .reset_index(drop=True)
        .equals(
            first[["code", "signal", "entry", "exit", "held"]].reset_index(drop=True)
        )
    )
    p, days, lk = L.data89.inputs(ev)
    assert all(au["inputs"][k] == v for k, v in lk.items())
    _, cal, _, _, _ = load(ev / "R79/v1")
    assert len(days) == 2888 and len(p) == 21
    sector = (
        pd.read_csv(m / "R50/report/coverage.csv", dtype={"code": str})
        .set_index("code")
        .group
    )
    assert set(sector.index) == set(p)
    tags = pd.read_parquet(
        ev / "R96/v1/events.parquet",
        filters=[("case", ">", 0), ("ordinary", "=", True)],
        columns=["case", "clock", "ready20", "code", "watch"],
    )
    fl = {}
    for k, n in [("D0", 170), ("D3", 98), ("D5", 68)]:
        y = tags[(tags.clock == k) & tags.ready20.notna()]
        assert len(y) == y.case.nunique() == n
        cp = peers.set_index("case").loc[y.case]
        assert np.array_equal(cp.signal, y.watch) and np.array_equal(cp.code, y.code)
        fl[k] = set(y.case)
        if k != "D5":
            assert (
                hashlib.sha256(",".join(map(str, sorted(fl[k]))).encode()).hexdigest()
                == src["inputs"]["samples"][k]
            )
    assert fl["D5"] <= fl["D3"] <= fl["D0"]
    assert len(set(peers.loc[peers.held >= 21, "case"]) & fl["D5"]) == 14
    peers.set_index(["code", "entry"])["case"].to_dict()
    srcdig = src["inputs"]["upstream"]["source"]["digests"]
    ext = ev / "R91/source"
    for name, key in srcdig.items():
        assert sha(ext / name) == key
    for name in ["industry.parquet", "lake.json"]:
        assert sha(sec / name) == sha(ev / "R96/industry" / name)
    assert (
        sha(sec / "industry.parquet")
        == "8529f49c499329807f9bdeb21ddb99aff8854a0071d6c9ee9e393537e5b56358"
    )
    ind = pd.read_parquet(sec / "industry.parquet")
    audit = {
        "frozen": au["frozen"],
        "protocol": sha(HERE / "protocol.md"),
        "inputs": lk,
        "source": srcdig,
        "industry": sha(sec / "industry.parquet"),
        "lake": sha(sec / "lake.json"),
        "events": src["inputs"]["events"],
        "samples": {k: len(v) for k, v in fl.items()},
        "long": int((peers.held >= 21).sum()),
    }
    if evaluate:
        audit["sources"] = extend(ev, days, cal)
        cal = list(cal) + [days[-1]["date"]]
        p[L.MY] = pd.DataFrame(
            [
                {
                    "dt": r["date"],
                    "open": r["op"],
                    "close": r["px"],
                    "blocked": r["open"] >= r["upper"],
                    "can_sell": r["open"] > r["lower"],
                }
                for r in days
            ]
        )
        p[L.MY]["i"] = np.searchsorted(cal, p[L.MY].dt)
    tickers = []
    for code, g in p.items():
        g = g[["dt", "i", "open", "close", "blocked", "can_sell"]].copy()
        if not evaluate and code != L.MY:
            # Planning only, R62 provides these constraints from 2023.
            g["blocked"] = False
            g["can_sell"] = True
        g["eligible"] = True
        tickers.append(("MY" if code == L.MY else "ORIG", code, sector.loc[code], g))
    bars = pd.read_parquet(ext / "bars.parquet")
    members = pd.read_parquet(ext / "sample.parquet").set_index(
        "code", verify_integrity=True
    )
    assert (
        len(members) == 260
        and set(members.index) == set(bars.code)
        and not set(p) & set(members.index)
    )
    assert set(ind.columns) == set(members.index) | set(p)
    banned = (
        pd.read_parquet(ev / "R62/v3/REVISED_PROXY.parquet", columns=["i", "sector"])
        .dropna()
        .groupby("i")
        .sector.agg(set)
        .to_dict()
    )
    for code, raw in bars.groupby("code"):
        assert (np.diff(raw.i) == 1).all() and set(raw.cohort) == {
            members.loc[code, "cohort"]
        }
        g = raw.loc[raw.is_suspended.eq(False)].reset_index(drop=True)
        assert np.array_equal(g.dt, CAL[g.i.to_numpy()])
        assert g[["adj_factor", "open", "close"]].gt(0).all().all()
        g["blocked"] = ~(
            g.is_st.eq(False)
            & g.is_suspended_at_open.eq(False)
            & (g.open < g.up_limit)
            & (g.open > g.down_limit)
        )
        g["can_sell"] = g.is_suspended_at_open.eq(False) & (g.open > g.down_limit)
        g["eligible"] = (
            np.array(
                [
                    pd.notna(s) and i in banned and s not in banned
                    for i, s in zip(g.i, g.l1_code)
                ]
            )
            & g.is_st.eq(False)
            & g.is_suspended_at_open.notna()
        )
        for field in ["open", "close"]:
            g[field] *= g.adj_factor
        tickers.append(
            (members.loc[code, "cohort"], code, members.loc[code, "l1_name"], g)
        )
    for _, code, _, g in tickers:
        g["industry"] = g.i.map(ind[code])
        assert np.array_equal(g.dt, np.asarray(cal)[g.i])
    return tickers, days, np.array(cal), audit, original, peers, fl

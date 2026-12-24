"""Locked ALR inputs, feature construction and outcome clock. Run from repository root."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("research/muyuan")
PREV = ROOT/"R55"
sys.path.insert(0, str(PREV.resolve()))
from panel import (B, BAD, CAL, DEV, END, FIXED, G, GROUP, LAYERS, LIMIT, MY, POOL,
                   REVISED, START, contrast, digest, logistic, save, verify_sources)
from forecast import fold_groups, outcomes as old_outcomes, ridge
from score import totals

INSIDE = ["g0","g1","g2","g6","g7","g8"]
OUTSIDE = ["g3","g4","g5","g9","g10","g11"]
RANGE = ["span10","top10","low10","span20","top20","low20"]
BASE = B+OUTSIDE+RANGE
COMP = ["short_ratio","width_ratio","pct","compressed"]+["inter_"+k for k in INSIDE]
KEY = ["i","code"]
TASKS = ["A","U","D"]
BINARY = ["T","up"]


def raw_prices(ev):
    x = pd.read_csv(ev/"R34-verified/assets.csv.gz",dtype={"code":str},parse_dates=["dt"])
    x[["h","l","c"]] = x[["h","l","c"]].mul(x.f,axis=0)
    assert (x.h>=x.c).all() and (x.l<=x.c).all() and (x.l>0).all()
    x = x.set_index(["dt","code"],verify_integrity=True).sort_index()
    for row in BAD[BAD.close_mismatch].itertuples():
        x.loc[(row.date,row.code),:] = np.nan
    return x


def locked(ev):
    lock = json.loads((PREV/"report/manifest.json").read_bytes())
    for filename,sha in lock["artifacts"].items():
        assert digest(ev/"R55/v1"/filename)==sha,filename
    for filename,sha in lock["public_lf"].items():
        assert digest(PREV/"report"/filename)==sha,filename
    return lock


def old_panel(ev):
    return pd.read_parquet(ev/"R55/v1/panel.parquet",columns=[
        "code","i","risk","sector","industry","close","layer",*B,*G,
        *["fake_"+k for k in G],*["delay_"+k for k in G]])


def compression(f):
    q = f.copy()
    logc = np.log(q.close)
    for k in (5,10,20):
        hi = np.log(q.high.rolling(k).max())
        lo = np.log(q.low.rolling(k).min())
        q[f"span{k}"] = hi-lo
        q[f"top{k}"] = hi-logc
        q[f"low{k}"] = logc-lo
    q["short_ratio"] = np.log(q.rv5.where(q.rv5>0)/q.rv60.where(q.rv60>0))
    q["width_ratio"] = q.span5/q.span20.where(q.span20>0)
    past = np.column_stack([q.rv5.shift(k) for k in range(1,121)])
    n = np.isfinite(past).sum(1)
    q["pct"] = (past<=q.rv5.to_numpy()[:,None]).sum(1)/np.maximum(1,n)
    q.loc[(n<100)|q.rv5.isna(),"pct"] = np.nan
    q["compressed"] = q.pct.le(.2).astype(float).where(q.pct.notna())
    for k in INSIDE:
        q["inter_"+k] = q[k]*q.compressed
    return q


def labels(frame,through):
    rows = []
    for code,part in frame[frame.i<=through].groupby("code"):
        last = through if code==MY else min(through,LIMIT)
        part = part.set_index("i").reindex(range(last+1))
        risk = part[part.risk]
        t = risk.index.to_numpy()
        ready = t+11<=last
        ix = np.flatnonzero(ready)
        path = t[ix,None]+np.arange(1,11)
        close = part.close.to_numpy()
        high = part.high.to_numpy()[path].max(1)
        low = part.low.to_numpy()[path].min(1)
        future = close[path]
        prev = close[t[ix]]
        x = np.log(future/prev[:,None])
        ok = np.isfinite(high+low)&np.isfinite(x).all(1)&(low>0)
        a = np.log(high/low)
        u = np.maximum(0,np.log(high/prev))
        d = np.maximum(0,np.log(prev/low))
        e = np.abs(x).max(1)>=1.5*np.sqrt(10)*risk.sigma.to_numpy()[ix]
        value = np.c_[a,u,d,e,np.maximum(u,d)>=.05,x[:,-1]>0]
        out = np.full((len(t),6),np.nan)
        out[ix[ok]] = value[ok]
        z = pd.DataFrame(out,columns=TASKS+["E"]+BINARY)
        z["i"],z["code"] = t,code
        z["status"] = np.where(~ready,"PENDING",np.where(z.A.isna(),"UNKNOWN","READY"))
        rows.append(z)
    return pd.concat(rows,ignore_index=True)


def prepare(ev,lake,alr,out):
    out.mkdir(parents=True,exist_ok=False)
    verify_sources(ev,lake,alr)
    lock = locked(ev)
    assert digest(ev/"R54/v1/extras.parquet")==lock["r54"]
    for k,v in lock["sources"].items():
        base = "step1b_catalogs" if k[0].isdigit() else "sidecars"
        assert digest(lake/base/k/"snapshot_manifest.json")==v
    old = old_panel(ev)
    x = raw_prices(ev)
    audit = dict(panel55=lock["panel"],eval55=lock["artifacts"]["eval.parquet"],sources=lock["sources"],
                 vintages=lock["vintages"],sw_clock=lock["sw_clock"],offsets={},protocol=digest(ROOT/"R56/protocol.md"))
    frames = []
    rng = np.random.default_rng(5601)
    for layer in LAYERS:
        for code in POOL:
            g = old[(old.layer==layer)&(old.code==code)].sort_values("i").reset_index(drop=True)
            assert np.array_equal(g.i,np.arange(len(g)))
            a = x.xs(code,level="code").reindex(CAL[:len(g)])
            np.testing.assert_allclose(g.close,a.c,equal_nan=True)
            g["high"],g["low"] = a.h.to_numpy(),a.l.to_numpy()
            g = compression(g)
            for name,cols in [("P",INSIDE),("C",COMP)]:
                lag = int(rng.integers(21,61))
                audit["offsets"][layer+"_"+code+"_"+name] = lag
                g[["lag_"+k for k in cols]] = g[cols].dropna().shift(lag).reindex(g.index)
                g[["late_"+k for k in cols]] = g[cols].shift()
            frames.append(g)
    frame = pd.concat(frames,ignore_index=True)
    frame.to_parquet(out/"features.parquet",index=False)
    audit["features"] = digest(out/"features.parquet")
    save(out/"inputs.lock",audit)
    print(len(frame),audit["features"])


def load(out,dev=False):
    lock = json.loads((out/"inputs.lock").read_bytes())
    assert digest(out/"features.parquet")==lock["features"]
    assert digest(ROOT/"R56/protocol.md")==lock["protocol"]
    a = pd.read_parquet(out/"features.parquet")
    return a[a.i<=DEV].copy() if dev else a


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    prepare(*map(Path,sys.argv[1:]))

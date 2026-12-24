"""Read sealed historical sources and construct an ex-pool market clock."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("research/muyuan")
sys.path.insert(0,str((ROOT/"R57").resolve()))
from inputs57 import CAL, LIMIT, POOL, audit, daily_inputs, digest, save

PROTOCOL = ROOT/"R58/protocol.md"


def market_point(eligible,history,r):
    if len(history)<20:
        return None
    sd = history[-20:].std(0,ddof=1)
    good = eligible & np.isfinite(r) & np.isfinite(sd) & (sd>0)
    n = int(good.sum())
    if n<max(100,.8*eligible.sum()):
        return None
    x = r[good]
    return [eligible.sum(),n,x.mean(),np.mean(x*x)]


def regimes(f):
    g = f.copy()
    for length in [1,5,20,60]:
        g["market"+str(length)] = g.sq.rolling(length).mean().pow(.5)
    hist = np.stack([g.market5.shift(k) for k in range(1,253)],axis=1)
    n = np.isfinite(hist).sum(1)
    rank = (hist<=g.market5.to_numpy()[:,None]).sum(1)/np.maximum(1,n)
    g["rankM"] = pd.Series(rank,index=g.index).where((n>=200)&g.market5.notna())
    g["stress"] = g.rankM.ge(.8).astype(float).where(g.rankM.notna())
    g["market_sum"] = g.market_ret.rolling(5).sum()
    return g


def prepare(ev,lake,alr,out):
    out.mkdir(parents=True,exist_ok=False)
    meta = audit(ev,lake,alr)
    prev = json.loads((ROOT/"R57/report/manifest.json").read_bytes())
    for k,v in prev["artifacts"].items():
        assert digest(ev/"R57/v2"/k)==v,k
    assert meta["sources"]==prev["sources"] and meta["protocol"]==prev["protocol"]
    meta.update(r57=prev["features"],prior_protocol=meta["protocol"],protocol=digest(PROTOCOL))
    mat = np.full((len(CAL),4),np.nan)
    for i,codes,pos,valid,sector,cap,hist,r in daily_inputs(lake,meta):
        ok = valid & ~codes.isin(POOL)
        assert not ok[pos].any()
        row = market_point(ok,hist,r)
        if row is not None:
            mat[i] = row
    for key in ["files","vintages","sw_clock"]:
        assert meta[key]==prev[key]
    a = regimes(pd.DataFrame(mat,columns=["eligible","usable","market_ret","sq"]))
    sample = a[a.stress.notna()]
    meta.update(valid=len(sample),first=str(CAL[sample.index.min()].date()),
                last=str(CAL[sample.index.max()].date()),min_members=int(sample.usable.min()),
                min_cover=float((sample.usable/sample.eligible).min()))
    a.to_parquet(out/"market.parquet",index=False)
    meta["market"] = digest(out/"market.parquet")
    save(out/"market.lock",meta)
    print(meta["files"],meta["first"],meta["last"],meta["min_members"],meta["min_cover"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    prepare(*map(Path,sys.argv[1:]))

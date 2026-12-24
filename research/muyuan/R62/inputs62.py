"""Locked R60 eligibility and R57 daily lake data. Peer vectors contain no future labels."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("research/muyuan")
sys.path.insert(0,str((ROOT/"R61").resolve()))
from source61 import (BEGIN,CAL,DEV,FIXED,GROUP,KEY,LAYERS,LIMIT,MY,POOL,REVISED,
                      TARGETS,audit,blocks,daily_inputs,digest,panel,raw_prices,read,
                      save,truth,validate)
from ledger61 import audit as journal_audit
from inputs60 import shift_group
from lake59 import files
from data56 import fold_groups

PROTOCOL = ROOT/"R62/protocol.md"
PRIOR = ROOT/"R61/report/manifest.json"
B = blocks(FIXED)[1]+blocks(FIXED)[2]
NAMES = "mean rms disp negative crash large".split()
M = ["market_"+k+w for w in ("","5") for k in NAMES]
I = ["industry_"+k+w for w in ("","5") for k in NAMES]
MASKS = [(GROUP.reindex(POOL).to_numpy()==GROUP[c])&~np.isin(POOL,[MY,c]) for c in POOL]


def upstream(ev,lake,alr):
    meta = audit(ev,lake,alr)
    validate(ev)
    old = ev/"R61/v1"
    chain,_ = journal_audit(old)
    for k,v in read(PRIOR)["private"].items():
        assert digest(old/k)==v,k
    assert chain[0]["kind"]=="INIT" and digest(PRIOR.parent/"results.json")==read(PRIOR)["public"]["results.json"]
    return meta


def vector(mask,r,sd,minimum):
    use = mask&np.isfinite(r)&np.isfinite(sd)&(sd>0)
    if use.sum()<max(minimum,.8*mask.sum()):
        return np.full(6,np.nan)
    x = r[use]
    return np.array([x.mean(),np.sqrt(np.mean(x*x)),x.std(),(x<0).mean(),
                     (x<=np.log(.95)).mean(),(abs(x)>=2*sd[use]).mean()])


def history(ev,lake,meta):
    close = raw_prices(ev).c.unstack().reindex(index=CAL,columns=POOL)
    logret = np.log(close).diff()
    sigma = logret.rolling(20).std().shift().to_numpy()
    ret = logret.to_numpy()
    market = np.full((len(CAL),6),np.nan)
    arr = {k:np.full((len(CAL),len(POOL),6),np.nan) for k in LAYERS}
    for i,codes,pos,valid,sector,cap,past,today in daily_inputs(lake,meta):
        if len(past)<20:
            continue
        keep = valid&~codes.isin(POOL)
        sd = past[-20:].std(axis=0,ddof=1)
        market[i] = vector(keep,today,sd,100)
        group = {s:vector(keep&(sector==s),today,sd,20) for s in np.unique(sector[pos]) if s>=0}
        for j,idx in enumerate(pos):
            arr[FIXED][i,j] = vector(MASKS[j],ret[i],sigma[i],3)-market[i]
            if sector[idx]>=0:
                arr[REVISED][i,j] = group[sector[idx]]-market[i]
    assert meta["files"]==408 and meta["sw_clock"]==["sw2021_backfilled_interval"]
    return market,arr


def multi(x,cols):
    a = pd.DataFrame(x)
    return pd.DataFrame(np.c_[x,a.rolling(5).mean()],columns=cols)


def execution(lake):
    _,fetch,_ = files(lake,"oos")
    rows = []
    for y in range(2023,2027):
        for m in range(1,13 if y<2026 else 12):
            parts = []
            for name,cols in [("raw_daily_bars","open high low close adj_factor is_suspended"),
                              ("daily_stk_limit","up_limit down_limit"),
                              ("pit_st_status","is_suspended_at_open is_st")]:
                path = f"{name}/year={y}/month={m:02d}/part-000.parquet"
                x = fetch(path,"trade_date ts_code "+cols)
                x = x[x.ts_code.str[:6].isin(POOL)]
                parts.append(x.set_index(["trade_date","ts_code"],verify_integrity=True))
            rows.append(pd.concat(parts,axis=1))
    bars = pd.concat(rows).reset_index()
    bars["code"] = bars.ts_code.str[:6]
    assert not bars.duplicated(["trade_date","code"]).any()
    return bars.sort_values(["trade_date","code"]).reset_index(drop=True)


def build(ev,lake,alr,out):
    out.mkdir(parents=True,exist_ok=False)
    meta = upstream(ev,lake,alr)
    market,groups = history(ev,lake,meta)
    bars = execution(lake)
    bars.to_parquet(out/"lake.parquet",index=False)
    rng = np.random.default_rng(6201)
    state = dict(protocol=digest(PROTOCOL),previous=digest(PRIOR),sources=meta["sources"],
                 files=meta["files"],vintages=meta["vintages"],sw_clock=meta["sw_clock"],
                 lake=digest(out/"lake.parquet"),last=str(bars.trade_date.max().date()),
                 columns=dict(B=B,M=M,I=I),layers={})
    for layer in LAYERS:
        old = panel(ev/"R60/v1",layer)
        rows,offsets = [],{}
        for code,g in old.groupby("code"):
            a = g.sort_values("i").reset_index(drop=True)
            assert np.array_equal(a.i,np.arange(len(a)))
            parts = [a[["code","i","layer","sector","year","ok","risk","rankM","close",*B]]]
            offsets[code] = rng.integers(21,61,size=2).tolist()
            j = list(POOL).index(code)
            for v,cols,lag in zip((market,groups[layer][:,j]),(M,I),offsets[code]):
                z = multi(v[:len(a)],cols)
                parts.extend([z,*shift_group(z,lag)])
            rows.append(pd.concat(parts,axis=1))
        f = pd.concat(rows,ignore_index=True)
        req = [p+k for p in ("","f_","d_") for k in M+I]
        f["common"] = f.ok&np.isfinite(f[req]).all(1)
        dest = out/(layer+".parquet")
        f.to_parquet(dest,index=False)
        state["layers"][layer] = dict(sha=digest(dest),offsets=offsets)
        print(layer,len(f),int(f.common.sum()),flush=True)
    save(out/"inputs.lock",state)


def load(out,layer,dev=False):
    m = read(out/"inputs.lock")
    assert digest(PROTOCOL)==m["protocol"] and digest(PRIOR)==m["previous"]
    path = out/(layer+".parquet")
    assert digest(path)==m["layers"][layer]["sha"]
    f = pd.read_parquet(path)
    return f[f.i<=DEV].copy() if dev else f


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path,sys.argv[1:]))

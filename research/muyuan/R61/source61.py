"""Audit ALR + Alpha Lake, label peer shocks independently of forecast inputs."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("research/muyuan")
sys.path.insert(0,str((ROOT/"R60").resolve()))
from inputs60 import (CAL,DEV,FIXED,KEY,LIMIT,MY,POOL,REVISED,START,TARGETS,
                      blocks,digest,panel,save,truth,verify)
from lake59 import verify as audit
from inputs57 import daily_inputs
from data56 import GROUP,raw_prices
from train56 import check_dev,seal

PROTOCOL = ROOT/"R61/protocol.md"
LAYERS = (FIXED,REVISED)
PREV = ROOT/"R60/report/manifest.json"
BEGIN = CAL.get_loc(START)


def read(path):
    return json.loads(path.read_bytes())


def validate(ev):
    old = ev/"R60/v1"
    m = read(PREV)
    for k,v in m["artifacts"].items():
        assert digest(old/k)==v,k
    for k,v in verify(ev,old).items():
        assert m[k]==v
    check_dev(old)
    for phase in ("dev","eval"):
        seal(old,phase)
        f = pd.read_csv(old/(phase+".csv"))
        f = f[f.layer.isin(LAYERS)]
        assert f.ok.all() and f.train.min()>=1000
        for c in ["E",*TARGETS]:
            assert min(f[c].min(),(f.train-f[c]).min())>=50
    return old


def coverage(choose,trigger,minimum):
    n = int(choose.sum())
    a = trigger[choose]
    ok = int(np.isfinite(a).sum())
    hits = int(np.nansum(a))
    return n,ok,hits,hits/ok if ok>=max(minimum,.8*n) else np.nan


def category(n,fraction):
    if not np.isfinite(fraction):
        return "unknown"
    if fraction>=.2 and n>=2:
        return "sync"
    return "isolated" if fraction<=.05 else "mixed"


def build(ev,lake,alr,out):
    out.mkdir(parents=True,exist_ok=False)
    meta = audit(ev,lake,alr)
    validate(ev)
    p = raw_prices(ev).c.unstack().reindex(index=CAL,columns=POOL)
    orig = {}
    for t,k in [("dd",10),("crash",1)]:
        v = p/(p.rolling(11).max() if k==10 else p.shift())
        orig[t] = (v<=(.90 if k==10 else .95)).astype(float).where(v.notna()).to_numpy()
    group = GROUP.reindex(POOL).to_numpy()
    masks = [(group==s)&(np.arange(len(POOL))!=j)&(np.array(POOL)!=MY) for j,s in enumerate(group)]
    rows = []
    for i,codes,pos,valid,sector,cap,past,today in daily_inputs(lake,meta):
        if i<BEGIN:
            continue
        market = valid&~codes.isin(POOL)
        assert not market[pos].any()
        window = np.vstack([today,past[-9:][::-1]])
        dd = np.cumsum(window,axis=0).min(0)
        for t,x,limit in [("dd",dd,.90),("crash",today,.95)]:
            event = np.where(np.isfinite(x),x<=np.log(limit),np.nan)
            broad = coverage(market,event,100)
            for j,code in enumerate(POOL):
                sec = sector[pos[j]]
                peers = market&(sector==sec)&(sec>=0)
                for layer,sample in [(FIXED,coverage(masks[j],orig[t][i],3)),
                                     (REVISED,coverage(peers,event,20))]:
                    rows.append([layer,i,code,t,*sample,*broad,category(*sample[-2:])])
    assert meta["files"]==408 and meta["sw_clock"]==["sw2021_backfilled_interval"]
    q = pd.DataFrame(rows,columns="layer i code target size valid hits share market usable shocks rate kind".split())
    assert len(q)==870*len(POOL)*4 and not q.duplicated(["layer","i","code","target"]).any()
    q.to_parquet(out/"peers.parquet",index=False)
    save(out/"inputs.lock",dict(protocol=digest(PROTOCOL),previous=digest(PREV),sources=meta["sources"],
         lake_files=meta["files"],sw_clock=meta["sw_clock"],vintages=meta["vintages"],
         peers=digest(out/"peers.parquet"),rows=len(q),market_min=int(q.usable.min())))
    print("sealed",len(q),flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path,sys.argv[1:]))

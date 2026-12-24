"""Fixed-budget incremental skill and synchronous date-block inference."""
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

from source61 import BEGIN,CAL,DEV,LIMIT,MY,TARGETS,digest,read,save
from alarm61 import data,timeline


def series(q,t,is_event,dev):
    lo,hi = (CAL.searchsorted("2020-01-01"),DEV) if dev else (BEGIN,LIMIT)
    assert q.i.between(lo,hi).all() and not q.code.eq(MY).any()
    a = np.zeros((hi-lo+1,3))
    pair = q[["M2_8","M4_8"]].gt(0).to_numpy(float) if is_event else np.column_stack(
        [(q[t]-q[k+"_"+t])**2 for k in ("M2","M4")])
    np.add.at(a,q.i.to_numpy()-lo,np.c_[np.ones(len(q)),pair])
    return a


def draw(d,w,n,seed):
    starts = np.random.default_rng(seed).integers(len(d),size=(10000,(n+w-1)//w))
    size = np.minimum(w,n-w*np.arange(starts.shape[1]))
    prefix = np.vstack([np.zeros(3),np.tile(d,(2,1)).cumsum(0)])
    return (prefix[starts+size]-prefix[starts]).sum(1).T


def value(triple,event):
    n,a,b = triple
    if np.any(n<=0) or (not event and np.any(a<=0)):
        raise ValueError("empty denominator")
    return ((b-a)/n,(b-a)/n-.01) if event else (1-b/a,(.99*a-b)/n)


def inference(d,event,w):
    try:
        s,v = value(d.sum(0),event)
        reps,test = value(draw(d,w,len(d),5301),event)
    except ValueError:
        return None
    return dict(interval=(2*s-np.quantile(reps,[.975,.025])).tolist(),
                diagnostic_p=(1+int(np.sum(test-v>=v)))/10001)


def power(d,event):
    r = dict(days=len(d),n=int(d[:,0].sum()),power=None)
    if len(d)<600:
        return r
    try:
        s,_ = value(d.sum(0),event)
        reps,_ = value(draw(d,60,870,5303),event)
    except ValueError:
        return r
    noise = reps-s
    se = float(noise.std(ddof=1))
    if not se>0:
        return r
    tail = 1-.05/24
    normal = NormalDist()
    p = normal.cdf(.02/se-normal.inv_cdf(tail))
    sim = float(np.mean(.03+noise>.01+np.quantile(noise,tail)))
    r.update(se=se,normal=p,sim=sim,power=min(p,sim))
    return r


def development(ev,out):
    result = {}
    for layer,frame,rows in data(ev,out,True):
        rows = rows[rows.code!=MY]
        q = rows[rows.status=="READY"]
        assert set(q.year)=={2020,2021,2022}
        a = {}
        for t in TARGETS:
            e,_,_ = timeline(frame,rows,t,True)
            for k,h,flag in [("Brier",q,False),("recall",e,True)]:
                a[k+"_"+t] = power(series(h,t,flag,True),flag)
        result[layer] = a
        print(layer,[(k,v["n"],v["power"]) for k,v in a.items()],flush=True)
    save(out/"power.json",result)
    save(out/"power.lock",[digest(out/"inputs.lock"),digest(out/"power.json")])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    development(*map(Path,sys.argv[1:]))

"""Re-use R61 first-passage timing and development noise. Eight new contrasts."""
from pathlib import Path
from statistics import NormalDist
import sys

import numpy as np
import pandas as pd

from inputs62 import CAL,MY,TARGETS,digest,save
from fit62 import ARMS,joined
from alarm61 import run_stock
from stats61 import series,draw,value

PAIRS = {"market":("B","M"),"industry":("M","I")}


def timeline(src,a,t,dev):
    e,l,days = [],[],0
    for code,group in a.groupby("code"):
        events,logs,n = run_stock(src[src.code==code],group,t,ARMS[:3] if dev else ARMS,
                                  [8] if dev else [4,8,12])
        e.append(events)
        l.append(logs)
        days += n
    frame = pd.concat(e,ignore_index=True)
    frame["year"] = CAL[frame.i].year
    return frame,pd.concat(l,ignore_index=True),days


def rename(q,pair,tag):
    return q.rename(columns={k+"_"+tag:s+"_"+tag for k,s in zip(pair,["M2","M4"])})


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
    tail = 1-.05/32
    normal = NormalDist()
    p = normal.cdf(.02/se-normal.inv_cdf(tail))
    sim = float(np.mean(.03+noise>.01+np.quantile(noise,tail)))
    r.update(se=se,normal=p,sim=sim,power=min(p,sim))
    return r


def development(out):
    result = {}
    for layer,src,rows,_ in joined(out,"dev"):
        a = rows[rows.code!=MY]
        q = a[a.status=="READY"]
        assert set(q.year)=={2020,2021,2022}
        table = {}
        for t in TARGETS:
            events,_,_ = timeline(src,a,t,True)
            for key,pair in PAIRS.items():
                for metric,frame,flag,tag in [("Brier",q,False,t),("recall",events,True,"8")]:
                    d = series(rename(frame,pair,tag),t,flag,True)
                    table[key+"_"+metric+"_"+t] = power(d,flag)
        assert len(table)==8
        result[layer] = table
        print(layer,len(q),[v["power"] for v in table.values()],flush=True)
    save(out/"power.json",result)
    save(out/"power.lock",[digest(out/"dev.lock"),digest(out/"power.json")])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    development(Path(sys.argv[1]))

"""Independent raw price, chronological budget replay, interval and label checks."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from source61 import (BEGIN,CAL,KEY,LAYERS,LIMIT,MY,POOL,TARGETS,digest,raw_prices,
                      read,save,validate)
from check59 import independent_labels,near,weights
from ledger61 import audit


def one_stock(a,price,t,log,e):
    ratio = price/(price.rolling(11).max() if t=="dd" else price.shift())
    flag = (ratio<=(.90 if t=="dd" else .95)).astype(float).where(ratio.notna())
    j = np.flatnonzero(flag.eq(1)&flag.rolling(11).sum().eq(1))
    times = a.i.to_numpy()
    ready = a.dd.notna().to_numpy()
    arms = ["M2","M3","M4","f4","d4"]
    p = a[[k+"_"+t for k in arms]].to_numpy()
    threshold = np.full_like(p,np.inf)
    for i in range(60,min(120,len(p))):
        threshold[i] = np.percentile(p[:i],80,axis=0)
    if len(p)>120:
        v = np.lib.stride_tricks.sliding_window_view(p[:-1],120,axis=0)
        threshold[120:] = np.percentile(v,80,axis=2)
    lookup = {}
    for i in np.flatnonzero(ready&(np.arange(len(a))>=60)):
        k = times[i]
        for h in j[(j>k)&(j<=k+10)]:
            if t=="crash" or price.iloc[h]/price.iloc[k:h+1].max()<=.9:
                lookup[k] = h
    assert set(lookup.values())==set(e.i)
    seq = {(k,b):g.sort_values("i") for (k,b),g in log.groupby(["arm","budget"])}
    maximum = 0
    for col,arm in enumerate(arms):
        for b in (4,8,12):
            # Each alarm initially occupies all 242 dates. At maturity a successful
            # alarm cancels only its remaining scheduled occupancy.
            busy = np.zeros(len(CAL)+243,int)
            issued,hits = [],{}
            for idx in np.flatnonzero(p[:,col]>threshold[:,col]):
                k = times[idx]
                if busy[k]>=b or (issued and k-issued[-1]<10):
                    continue
                issued.append(k)
                busy[k:k+242] += 1
                if k in lookup:
                    busy[k+11:k+242] -= 1
                    assert lookup[k] not in hits
                    hits[lookup[k]] = lookup[k]-k
            assert busy.max()<=b
            maximum = max(maximum,int(busy.max()))
            recorded = seq.get((arm,b),log.iloc[:0])
            assert recorded.i.tolist()==issued
            assert recorded.event.tolist()==[lookup.get(k,0) for k in issued]
            assert recorded.ready.tolist()==ready[np.searchsorted(times,issued)].tolist()
            assert e[arm+"_"+str(b)].tolist()==[hits.get(k,0) for k in e.i]
    return maximum


def check(ev,out):
    root = validate(ev)
    audit(out)
    for k,v in read(out/"eval.lock").items():
        assert digest(out/k)==v
    r = read(out/"results.json")
    p = pd.read_parquet(root/"eval.parquet")
    records = pd.read_parquet(out/"alarms.parquet")
    events = pd.read_parquet(out/"events.parquet")
    x = raw_prices(ev).c.unstack().reindex(CAL)
    x.index = np.arange(len(x))
    labels = independent_labels(x)
    bank = {w:weights(w) for w in [20,60,120]}
    summary = dict(sequences=0,first=0,intervals=0,alarms=len(records),max_busy=0)
    for layer in LAYERS:
        a = p[p.layer==layer].merge(labels,on=KEY,how="left",validate="one_to_one")
        q = a[(a.code!=MY)&a.dd.notna()]
        for t in TARGETS:
            l = records[(records.layer==layer)&(records.target==t)]
            e = events[(events.layer==layer)&(events.target==t)]
            for code,g in a.groupby("code"):
                peak = one_stock(g.sort_values("i"),x[code],t,l[l.code==code],e[e.code==code])
                summary["max_busy"] = max(summary["max_busy"],peak)
                summary["sequences"] += 15
            summary["first"] += len(e)
            h = e[e.code!=MY]
            for name,s in [("Brier",q),("recall",h)]:
                ref = r[layer]["tests"][name+"_"+t]
                mat = pd.DataFrame(index=s.index)
                mat["n"] = 1.
                for k in ["M2","M4"]:
                    mat[k] = ((s[k+"_"+t]-s[t])**2 if name=="Brier" else (s[k+"_8"]>0).astype(float))
                d = mat.groupby(s.i).sum().reindex(range(BEGIN,LIMIT+1),fill_value=0).to_numpy()
                n,b,c = d.sum(0)
                for w,counts in bank.items():
                    size,u,v = (counts@d).T
                    if name=="Brier":
                        skill,dist = 1-c/b,1-v/u
                        base,draw = (.99*b-c)/n,(.99*u-v)/size
                    else:
                        skill,dist = (c-b)/n,(v-u)/size
                        base,draw = skill-.01,dist-.01
                    near(skill,ref["effect"])
                    near(2*skill-np.percentile(dist,[97.5,2.5]),ref[str(w)]["interval"])
                    near((1+np.sum(draw>=2*base))/10001,ref[str(w)]["diagnostic_p"])
                    summary["intervals"] += 1
        print(layer,summary,flush=True)
    assert summary["sequences"]==1260
    save(out/"crosscheck.json",summary)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check(*map(Path,sys.argv[1:]))

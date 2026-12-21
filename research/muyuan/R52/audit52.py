"""Recheck fitted equations, next-open outcomes and candidate construction from private data."""
import json
import numpy as np
import pandas as pd
from factors52 import (H,MODELS,TASKS,START,CAL,TMP,OUT,MY,COLS,read,save,guard,
                       panels,sha,expit)


def audit():
    guard()
    tapes = {code:(a,m) for code,a,m,_,_ in panels()}
    params = json.loads((OUT/"models.json").read_text())
    traces,checks = [],[]
    for r in read(OUT/"private_index.csv").itertuples():
        assert sha(TMP/r.name)==r.sha256
    for h in H:
        t = read(TMP/f"private{h}.csv")
        ev = read(OUT/f"events{h}.csv.xz")
        for code,g in t[t.status=="OK"].groupby("code"):
            a,m = tapes[code]
            o,c,vol = m.transpose(2,0,1)
            nxt = a.o.to_numpy()
            raw = a.c.to_numpy()
            money = a.amount.to_numpy()
            counts = 0
            for row in g.itertuples():
                i = row.i
                if h==10:
                    u = vol[i]/np.maximum(1,np.nanmedian(vol[i-20:i],axis=0))
                    flag = u>=2
                    up = (c[i]>o[i])&flag
                    down = (c[i]<o[i])&flag
                    pressure = (sum(vol[i,up])-sum(vol[i,down]))/sum(vol[i])
                    assert abs(pressure-row.I)<1e-9
                    location = (a.h[i]>a.l[i]) and (raw[i]-a.l[i])/(a.h[i]-a.l[i])>=2/3
                    test = money[i]>=1.5*np.median(money[i-20:i]) and location and (
                        np.dot(c[i,-1]-c[i],vol[i])>=0) and pressure>=.1
                    assert test==row.candidate,(code,i,pressure,location,test,row.candidate,np.dot(c[i,-1]-c[i],vol[i]),row.money,row.center)
                if i+h+1>=len(a):
                    assert row.label=="PENDING"
                    continue
                if not np.isfinite(raw[i+1:i+h+1]).all():
                    assert row.label=="UNKNOWN"
                    continue
                assert row.maturity==i+h+1 and row.U==(raw[i+h]>nxt[i+1])
                assert abs(row.out-np.log(raw[i+h]/nxt[i+1]))<1e-9
                counts += 1
            traces.append([h,code,len(g),counts])
        for p in params:
            if p["h"]!=h:
                continue
            y,g,m = p["year"],p["group"],p["model"]
            assert p["columns"]==COLS[m]
            tr = t[(t.code!=MY)&(t.group!=("养殖" if g=="MY" else g))&(t.label=="READY")&
                   (t.i+h+1<CAL.searchsorted(y))]
            te = t[t.date.str.startswith(y)&(t.group==g)&(t.status=="OK")]
            pred = ev[ev.date.str.startswith(y)&(ev.group==g)&(ev.status=="OK")]
            assert list(zip(te.code,te.i))==list(zip(pred.code,pred.i))
            x = tr[COLS[m]].values
            sd = x.std(0)
            sd[sd<1e-14] = 1
            assert np.allclose(x.mean(0),p["mean"],atol=1e-8,rtol=0)
            assert np.allclose(sd,p["sd"],atol=1e-8,rtol=0)
            def matrix(a):
                return np.c_[np.ones(len(a)),np.clip((a-p["mean"])/p["sd"],-5,5)]
            z,u = matrix(x),matrix(te[COLS[m]].values)
            for k in TASKS:
                w = np.array(p[k])
                grad = z.T@(expit(z@w)-tr[k].values)/len(z)
                grad[1:] += .1*w[1:]
                err = abs(expit(u@w)-pred[k+"_"+m].values)
                assert max(abs(grad))<1e-6 and max(err)<5.2e-9
                checks.append([h,y,g,m,k,len(tr),len(te),max(abs(grad)),max(err)])
        print("verified",h,flush=True)
    assert len(checks)==1200
    save(pd.DataFrame(checks,columns="h year group model task train test grad err".split()),"equations.csv")
    save(pd.DataFrame(traces,columns="h code eligible ready".split()),"traces.csv")


if __name__=="__main__":
    audit()

"""Independent scalar outcome checks and replay of all standardized model equations."""
import json
import numpy as np
import pandas as pd
from scipy.special import expit
from paths51 import prior, D, CAL, MY, GROUP, OUT, TMP, guard, read, save, sha, COLS, TASKS


def audit():
    guard()
    prices = {code:np.log(a.c.to_numpy()) for code,a,_,_ in prior.inputs()}
    models = json.loads((OUT/"models.json").read_text())
    eq,labels = [],[]
    for entry in read(OUT/"private_index.csv").itertuples():
        file = TMP/entry.file
        assert sha(file)==entry.sha256
        t = read(file)
        h = int(t.h.iloc[0])
        e = read(OUT/f"events{h}.csv.xz")
        for k,sub in t[t.status=="OK"].groupby("code"):
            x = prices[k]
            n = 0
            for r in sub.itertuples():
                i,d = r.i,r.d
                assert d==np.sign(x[i]-x[i-20])
                if h==10:
                    hist = x[i-59:i+1]*d
                    hits = [j for j in range(20,60) if hist[j]>max(hist[j-20:j])]
                    assert r.new==(59 in hits) and r.since==(59-hits[-1] if hits else 40)
                    assert r.spacing==(hits[-1]-2*hits[-2]+hits[-3] if len(hits)>=3 else 0)
                    y = hist[-11:]
                    draw = [max(y[:j+1])-v for j,v in enumerate(y)]
                    size = max(draw)
                    rec = min(1,(y[-1]-y[draw.index(size)])/size) if size else 1
                    assert abs(r.recovery10-rec)<1e-8
                    def efficiency(z):
                        den = sum(abs(b-a) for a,b in zip(z,z[1:]))
                        return (z[-1]-z[0])/den if den else 0.
                    assert abs(efficiency(y[5:])-efficiency(y[:6])-r.push)<1e-8
                if i+h+1>=len(x):
                    assert r.label=="PENDING"
                    continue
                path = [d*(v-x[i]) for v in x[i+1:i+h+1]]
                if not np.isfinite(path).all():
                    assert r.label=="UNKNOWN"
                    continue
                assert r.label=="READY" and r.maturity==i+h+1
                assert r.F==(path[-1]>0) and r.P==(r.F and sum(v>0 for v in path)*10>=7*h)
                for cutoff,key in [(.75*np.std(np.diff(x[i-20:i+1]),ddof=1)*np.sqrt(h),"R"),(.05,"K")]:
                    day = next((j+1 for j in range(1,h) if max(path[j-1:j+1])<=-cutoff),h+1)
                    assert getattr(r,key)==(day<=h and path[-1]<=-cutoff/2)
                    if key=="R":
                        assert day-1==r.safe_days
                n += 1
            labels.append([h,k,n])
        for m in models:
            if m["h"]!=h:
                continue
            year,g = m["year"],m["group"]
            assert m["columns"]==COLS[m["model"]]
            tr = t[(t.code!=MY)&(t.group!=("养殖" if g=="MY" else g))&
                   (t.label=="READY")&(t.i+h+1<CAL.searchsorted(year))]
            te = t[t.date.str.startswith(year)&(t.group==g)&(t.status=="OK")]
            pred = e[e.date.str.startswith(year)&(e.group==g)&(e.status=="OK")]
            assert list(zip(te.code,te.i))==list(zip(pred.code,pred.i))
            x = tr[m["columns"]].values
            sd = x.std(0)
            sd[sd<1e-14] = 1
            assert np.allclose(x.mean(0),m["mean"],atol=1e-8,rtol=0)
            assert np.allclose(sd,m["sd"],atol=1e-8,rtol=0)
            def matrix(a):
                return np.c_[np.ones(len(a)),np.clip((a-m["mean"])/m["sd"],-5,5)]
            z,u = matrix(x),matrix(te[m["columns"]].values)
            for task in TASKS:
                w = np.array(m[task])
                grad = z.T@(expit(z@w)-tr[task].values)/len(z)
                grad[1:] += D["penalty"]*w[1:]
                error = abs(expit(u@w)-pred[task+"_"+m["model"]].values)
                assert max(abs(grad))<1e-6 and max(error)<5.1e-9
                eq.append([h,year,g,m["model"],task,len(z),len(u),max(abs(grad)),max(error)])
        print("audited",h,flush=True)
    assert len(eq)==1200
    save(pd.DataFrame(eq,columns="h year group model task train test gradient error".split()),"equations.csv")
    save(pd.DataFrame(labels,columns="h code ready".split()),"labels.csv")


if __name__=="__main__":
    audit()

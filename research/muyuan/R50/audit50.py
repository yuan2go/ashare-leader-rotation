"""Private second pass. Check outcomes in scalar loops and all model score equations."""
import json
from math import sqrt
import numpy as np
import pandas as pd
from scipy.special import expit
from trend50 import H,TASKS,TMP,OUT,CAL,START,inputs,sha,save
from evaluate50 import load


def audit():
    raw = {k:(np.log(a.c.to_numpy()),np.log(a.o.to_numpy())) for k,a,_,_ in inputs()}
    models = json.loads((OUT/"models.json").read_text())
    rows = []
    for file in pd.read_csv(OUT/"private_index.csv").itertuples():
        assert file.sha256==sha(TMP/file.name)
    for h in H:
        t = pd.read_csv(TMP/f"panel{h}.csv",dtype={"code":str},keep_default_na=False,na_values=[""])
        e = load(h)
        assert t.loc[t.i>=START,["code","i","label","status"]].reset_index(drop=True).equals(
            e[["code","i","label","status"]])
        count = 0
        for k,sub in t[t.status=="OK"].groupby("code"):
            p,o = raw[k]
            for r in sub.itertuples():
                i = r.i
                assert i>=60 and np.isfinite(p[i-60:i+1]).all()
                side = 1 if p[i]>p[i-20] else -1
                assert r.d==side and p[i]!=p[i-20]
                if i+h+1>=len(p):
                    assert r.label=="PENDING"
                    continue
                z = [(v-p[i])*side for v in p[i+1:i+h+1]]
                if not np.isfinite(z).all():
                    assert r.label=="UNKNOWN"
                    continue
                assert r.maturity==i+h+1
                barrier = .75*sqrt(h)*np.std(np.diff(p[i-20:i+1]),ddof=1)
                hits = sum(v>0 for v in z)
                run = any(max(a,b)<=-barrier for a,b in zip(z,z[1:]))
                assert r.F==(z[-1]>0) and r.P==(r.F and hits*10>=h*7)
                assert r.R==(run and z[-1]<=-barrier/2)
                assert r.recovery==(min(z)<=-barrier and r.F)
                assert r.nextOpen==(side*(p[i+h]-o[i+1])>0)
                count += 1
        for m in models:
            if m["h"]!=h:
                continue
            yr,g = m["year"],m["group"]
            yr0 = np.searchsorted(CAL,yr)
            eligible = (t.group!="MY")&(t.group!=("养殖" if g=="MY" else g))
            train = t[eligible&(t.label=="READY")&(t.i+h+1<yr0)]
            test = t[t.date.str.startswith(yr)&(t.group==g)&(t.status=="OK")]
            selected = e[e.date.str.startswith(yr)&(e.group==g)&(e.status=="OK")]
            x = train[m["columns"]].to_numpy()
            assert np.allclose(x.mean(0),m["mean"],rtol=0,atol=1e-8)
            assert np.allclose(x.std(0),m["sd"],rtol=0,atol=1e-8)
            def matrix(a):
                return np.c_[np.ones(len(a)),np.clip((a-m["mean"])/m["sd"],-5,5)]
            z = matrix(x)
            u = matrix(test[m["columns"]].to_numpy())
            for task in TASKS:
                w = np.array(m[task])
                grad = z.T@(expit(z@w)-train[task].to_numpy())/len(z)
                grad[1:] += .1*w[1:]
                diff = abs(expit(u@w)-selected[task+"_"+m["model"]].to_numpy())
                assert max(abs(grad))<1e-6 and max(diff)<5.1e-9
                rows.append([h,yr,g,m["model"],task,len(z),len(u),max(abs(grad)),max(diff)])
        print(h,count,"training and evaluation labels checked",flush=True)
    assert len(rows)==540
    save(pd.DataFrame(rows,columns="h year group model task train test max_gradient max_error".split()),"audit.csv")


if __name__=="__main__":
    audit()

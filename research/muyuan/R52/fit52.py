"""All forecasts fixed at close. Only unseen sectors, including the MY restriction."""
import json
import numpy as np
import pandas as pd
from factors52 import (H, TASKS, MODELS, COLS, PRED, START, OUT, SRC, TMP, CAL, guard, read, save,
                       sha, features, panels, labels, fit, groups, standard, expit)
FLAGS = "d S stable breakout stall control candidate persistent push absorb held".split()
ID = "code group i date status label maturity".split()
EXTRA = "recovery safe_days".split()


def dataset():
    table,cuts,obs = [],[],[]
    for code,a,mat,days,bad in panels():
        f = features(a,mat)
        f["stable"] = f.d.rolling(11).sum().abs().eq(11).astype(int)
        f["code"],f["i"],f["date"] = code,f.index,CAL[:len(a)]
        from factors52 import GROUP
        f["group"] = GROUP[code]
        ok = (f.index>=START)&(f.status=="OK")
        ix = f.index[ok].to_numpy()
        candidates = f.index[ok&f.candidate.eq(1)]
        obs.append([code,len(a),days,bad,len(ix),len(candidates)])
        # Audit every first entry in each run and 60-day checkpoints.
        first = candidates[~np.isin(candidates-1,candidates)]
        for i in np.unique(np.r_[ix[::60],ix[-1],first]):
            p = features(a.iloc[:i+1],mat[:i+1]).iloc[-1]
            cols = COLS["X"]
            err = abs(p[cols].astype(float)-f.loc[i,cols].astype(float)).max()
            assert err<1e-8 and p.status=="OK"
            cuts.append([code,i,err,*p[cols]])
        for h in H:
            y = labels(a,f,h)
            t = pd.concat([f,y],axis=1)
            t["h"] = h
            table.append(t[t.date>="2016-12-09"])
        print("prepared",code,len(ix),flush=True)
    cut = pd.DataFrame(cuts,columns=["code","i","error",*cols]).set_index(["code","i"])
    save(cut[["error"]].reset_index(),"cuts.csv")
    save(pd.DataFrame(obs,columns="code calendar bars_days excluded eligible candidates".split()),"coverage.csv")
    return pd.concat(table,ignore_index=True),cut


def run():
    guard()
    OUT.mkdir(exist_ok=True)
    TMP.mkdir(exist_ok=True)
    table,cut = dataset()
    folds,params,logs,magnitude = [],[],[],[]
    for h in H:
        t = table[table.h==h].copy()
        t[PRED] = np.nan
        for year,g,tr,te in groups(t):
            assert len(tr)>=1000 and len(te)
            folds.append([h,year,g,len(tr),len(te),CAL[int(tr.maturity.max())],
                          " ".join(sorted(set(tr.code))),*tr[TASKS].sum()])
            idx = te.set_index(["code","i"]).index
            chk = cut.loc[cut.index.intersection(idx)]
            for m,cols in COLS.items():
                x = tr[cols].to_numpy(float)
                mu,sd = x.mean(0),x.std(0)
                sd[sd<1e-14] = 1
                z = standard(x,mu,sd)
                u = standard(te[cols].to_numpy(float),mu,sd)
                short = standard(chk[cols].to_numpy(float),mu,sd)
                record = dict(year=year,group=g,h=h,model=m,columns=cols,mean=mu.tolist(),sd=sd.tolist())
                for task in TASKS:
                    y = tr[task].values
                    assert min(y.sum(),len(y)-y.sum())>=50
                    w = fit(z,y)
                    record[task] = w.tolist()
                    p = expit(u@w)
                    t.loc[te.index,task+"_"+m] = p
                    diff = abs(pd.Series(p,index=idx).loc[chk.index].values-expit(short@w))
                    assert np.all(diff<1e-9)
                    logs.append([h,year,g,m,task,len(chk),max(diff,default=0)])
                params.append(record)
        target = t.loc[t.i>=START].sort_values(["code","i"]).reset_index(drop=True)
        valid = target.status=="OK"
        assert target.loc[valid,PRED].notna().all().all()
        q = target[target.label=="READY"]
        ref = read(SRC/"R51/report"/f"events{h}.csv.xz").set_index(["code","i"])
        for k in ["F","P","R","K","maturity"]:
            np.testing.assert_array_equal(q[k],ref.loc[list(zip(q.code,q.i)),k])
        pub = target[ID+FLAGS+TASKS+EXTRA+PRED].copy()
        pub.loc[~valid,FLAGS] = np.nan
        pub[PRED] = pub[PRED].round(8)
        save(pub,f"events{h}.csv.xz")
        save(t,f"private{h}.csv",TMP)
        for panel,sub in [("MY",q[q.group=="MY"]),("peers",q[q.group!="MY"])]:
            for name,r in [("all",sub),("candidate",sub[sub.candidate==1]),("rest",sub[(sub.control==1)&(sub.candidate==0)]),
                           ("persistent",sub[sub.persistent==1]),("absorb",sub[sub.absorb==1]),
                           ("pushUp",sub[sub.push==1]),("pushDown",sub[sub.push==-1])]:
                magnitude.append([h,panel,name,len(r),r.out.mean(),r.out.median(),r.mae.mean(),r.mae.median()])
        print("forecasts",h,len(q),flush=True)
    save(pd.DataFrame(folds,columns="h year group train test last_mature codes".split()+TASKS),"folds.csv")
    save(pd.DataFrame(logs,columns="h year group model task n error".split()),"prefix.csv")
    save(pd.DataFrame(magnitude,columns="h panel state n mean median adverse median_adverse".split()),"magnitude.csv")
    (OUT/"models.json").write_text(json.dumps(params,ensure_ascii=False,allow_nan=False)+"\n")
    save(pd.DataFrame([[p.name,sha(p)] for p in sorted(TMP.glob("private*.csv"))],
                      columns=["name","sha256"]),"private_index.csv")


if __name__=="__main__":
    run()

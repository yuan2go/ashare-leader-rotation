"""R51 training, annual frozen forecasts, prefix and identity checks."""
import json
import numpy as np
import pandas as pd
from scipy.special import expit
from paths51 import (CAL,START,D,H,TASKS,MODELS,COLS,IDENT,PRED,OUT,OLD,TMP,prior,
                     match,features,labels,save,read,guard,sha)
from fit50 import groups,standard,fit

FLAGS = "stable incomplete v acc new divergence few spacing since age exhaust first".split()


def panel():
    rows,cuts = [],[]
    for code,a,_,_ in prior.inputs():
        f = features(a)
        ix = f.index[(f.index>=START)&(f.status=="OK")].to_numpy()
        points = np.unique(np.r_[ix[::90],ix[-1],ix[f.loc[ix,"first"]==1],
                                ix[f.loc[ix,"divergence"]==1]])
        for i in points:
            cf = features(a.iloc[:i+1]).iloc[-1]
            cols = COLS["X"]
            err = abs(f.loc[i,cols].astype(float)-cf[cols].astype(float)).max()
            assert err<1e-10 and cf["first"]==f.at[i,"first"]
            cuts.append([code,i,err,*cf[cols]])
        for h in H:
            g = pd.concat([f,labels(a,f,h)],axis=1)
            g["code"],g["group"],g["date"],g["i"],g["h"] = code,prior.GROUP[code],CAL,g.index,h
            rows.append(g[g.date>=prior.D["train_from"]])
    cut = pd.DataFrame(cuts,columns=["code","i","error",*cols]).set_index(["code","i"])
    return pd.concat(rows,ignore_index=True),cut


def score(t,cut,logs,models,checks):
    h = int(t.h.iloc[0])
    t[PRED] = np.nan
    for year,g,tr,te in groups(t):
        assert len(tr)>=1000 and len(te)
        stats = [h,year,g,len(tr),len(te),CAL[int(tr.maturity.max())]," ".join(sorted(set(tr.code)))]
        logs.append(stats+[tr[k].sum() for k in TASKS])
        idx = te.set_index(["code","i"]).index
        sub = cut.loc[cut.index.intersection(idx)]
        for m,cols in COLS.items():
            x = tr[cols].to_numpy()
            mu,sd = x.mean(0),x.std(0)
            sd[sd<1e-14] = 1
            z = standard(x,mu,sd)
            u = standard(te[cols].to_numpy(),mu,sd)
            short = standard(sub[cols].to_numpy(),mu,sd)
            params = dict(h=h,year=year,group=g,model=m,columns=cols,mean=mu.tolist(),sd=sd.tolist())
            for k in TASKS:
                y = tr[k].to_numpy()
                assert min(y.sum(),len(y)-y.sum())>=50
                w = fit(z,y)
                params[k] = w.tolist()
                p = expit(u@w)
                t.loc[te.index,k+"_"+m] = p
                delta = abs(expit(short@w)-pd.Series(p,index=idx).loc[sub.index].values)
                assert np.all(delta<1e-10)
                checks.append([h,year,g,m,k,len(sub),max(delta,default=0)])
            models.append(params)
    ev = t[t.i>=START].sort_values(["code","i"]).reset_index(drop=True)
    before = read(OLD/"report"/f"events{h}.csv.xz")
    for k in ["code","i","status","label","maturity","F","P","R","recovery"]:
        pd.testing.assert_series_equal(ev[k],before[k],check_dtype=False)
    for k in ["F_T","P_T","R_T"]:
        np.testing.assert_allclose(ev[k].round(8),before[k],atol=1e-7,rtol=0,equal_nan=True)
    assert ev.loc[ev.status=="OK",PRED].notna().all().all()
    pub = ev[IDENT+FLAGS+TASKS+["recovery","safe_days"]+PRED].copy()
    pub.loc[ev.status!="OK",["d","S",*FLAGS]] = np.nan
    pub[PRED] = pub[PRED].round(8)
    pub[["v","acc","S"]] = pub[["v","acc","S"]].round(10)
    save(pub,f"events{h}.csv.xz")
    save(t,f"private{h}.csv",TMP)
    print("R50 labels and T probabilities checked",h,flush=True)
    return ev


def run():
    guard()
    OUT.mkdir(exist_ok=True)
    TMP.mkdir(exist_ok=True)
    t,cut = panel()
    save(cut[["error"]].reset_index(),"cuts.csv")
    logs,models,checks = [],[],[]
    for h in H:
        ev = score(t[t.h==h].copy(),cut,logs,models,checks)
        if h==10:
            obs = ev.loc[ev.status=="OK","code i d S abs20 sigma stable v exhaust first".split()]
            pairs = []
            for kind in ["speed","fade"]:
                paired = match(obs,kind)
                for end in (2024,2025,2026):
                    j = CAL.searchsorted(str(end))
                    previous = match(obs[obs.i<j],kind)
                    ref = paired[(paired.pos<j)&(paired.neg<j)]
                    pd.testing.assert_frame_equal(previous,ref.reset_index(drop=True))
                pairs.append(paired)
            save(pd.concat(pairs).round(6),"pairs.csv")
    save(pd.DataFrame(logs,columns="h year group train forecasts last_mature codes F P R K".split()),"folds.csv")
    save(pd.DataFrame(checks,columns="h year group model task n max_error".split()),"prefix.csv")
    save(pd.DataFrame([[p.name,sha(p)] for p in sorted(TMP.glob("private*.csv"))],columns=["file","sha256"]),
         "private_index.csv")
    (OUT/"models.json").write_text(json.dumps(models,ensure_ascii=False,allow_nan=False)+"\n")


if __name__=="__main__":
    run()

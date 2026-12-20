"""Annual leave-sector-out forecasts. Run from private scratch, single threaded."""
import json
import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.optimize import minimize
from trend50 import (D,START,CAL,MY,GROUP,H,TASKS,KINDS,TMP,OUT,
                     inputs,features,targets,save,sha)

BASE = ["d","sigma"]+[s+str(n) for n in D["windows"] for s in ("net","abs")]
COLS = {"B":BASE, "T":BASE+["S","d_S"], "C":BASE+KINDS+["d_"+k for k in KINDS]}
PUBLIC = ["code","group","i","date","status","band","d","S",*KINDS,
          "label","maturity","F","P","R","recovery","nextOpen","days"]
IDENT = ["code","i","date","group"]
DIAG = ["signed","adverse","drawdown"]


def standard(a,mu,sd):
    return np.column_stack([np.ones(len(a)),np.clip((a-mu)/sd,-5,5)])


def fit(x,y):
    def cost(w):
        score = x@w
        loss = (np.logaddexp(0.,score)-y*score).mean()+D["penalty"]*(w[1:]@w[1:])/2
        grad = x.T@(expit(score)-y)/len(y)
        grad[1:] += D["penalty"]*w[1:]
        return loss,grad
    result = minimize(cost,np.zeros(x.shape[1]),jac=True,method="L-BFGS-B",
                      options={"gtol":1e-10,"ftol":1e-14})
    # Preserve converged estimates. If line search stalls, refine the same
    # strictly convex objective with its exact, positive-definite Hessian.
    w = result.x
    if not result.success or max(abs(result.jac))>=1e-6:
        print("solver check",result.message,max(abs(result.jac)),flush=True)
        penalty = np.diag(np.r_[0.,np.full(len(w)-1,D["penalty"])])
        for _ in range(12):
            p = expit(x@w)
            hessian = (x.T*(p*(1-p)))@x/len(y)+penalty
            w = w-np.linalg.solve(hessian,cost(w)[1])
            if np.max(abs(cost(w)[1]))<1e-10:
                break
    assert np.max(abs(cost(w)[1]))<1e-6
    return w


def panel():
    table,checks,coverage = [],[],[]
    for k,a,obs,bad in inputs():
        f = features(a)
        coverage.append([k,GROUP[k],len(a),obs,bad,len(a)-obs])
        # Every annual boundary, quarterly samples, and last eligible day.
        ix = np.arange(START,len(a))[f.status.to_numpy()[START:]=="OK"]
        cuts = np.unique(np.r_[ix[::60],ix[-1],[ix[CAL[ix]>=str(yr)][0] for yr in range(2023,2027)]])
        for i in cuts:
            row = features(a.iloc[:i+1]).iloc[-1]
            assert row.status==f.status[i] and row.band==f.band[i]
            cols = list(dict.fromkeys(COLS["C"]+COLS["T"]))
            err = abs(row[cols].astype(float)-f.loc[i,cols].astype(float)).max()
            assert err < 1e-10
            checks.append([k,i,CAL[i],err,*row[cols]])
        for h in H:
            y = targets(a,f,h)
            t = pd.concat([f,y],axis=1)
            t["code"],t["group"],t["h"],t["i"],t["date"] = k,GROUP[k],h,t.index,CAL
            table.append(t.loc[t.date>=D["train_from"]])
    save(pd.DataFrame(coverage,columns=["code","group","calendar","observed","isolated","missing"]),"coverage.csv")
    cut = pd.DataFrame(checks,columns=["code","i","date","feature_error",*cols]).set_index(["code","i"])
    return pd.concat(table,ignore_index=True),cut


def groups(t):
    x = t.loc[t.i>=START]
    for (yr,g),test in x.groupby([x.date.str[:4],x.group],sort=True):
        omit = "养殖" if g=="MY" else g
        first = int(CAL.searchsorted(yr))
        train = t.loc[(t.label=="READY")&(t.maturity<first)&(t.code!=MY)&(t.group!=omit)]
        assert train.i.max()<first and not set(train.code)&set(test.code)
        assert len(set(train.code))==15 and test.i.min()>=first
        yield yr,g,train,test[test.status=="OK"]


def run():
    OUT.mkdir(exist_ok=True)
    TMP.mkdir(exist_ok=True)
    allrows,cut = panel()
    logs,models,audits,aux = [],[],[],[]
    for h in H:
        t = allrows.loc[allrows.h==h].copy()
        preds = [task+"_"+m for task in TASKS for m in "NBTC"]
        t[preds] = np.nan
        for yr,g,tr,te in groups(t):
            assert len(tr)>=1000 and len(te)>0
            stamp = [h,yr,g,len(tr),len(te),CAL[int(tr.maturity.max())]," ".join(sorted(set(tr.code)))]
            logs.append(stamp+[int(tr[task].sum()) for task in TASKS])
            ref = te.set_index(["code","i"])
            sampled = cut.loc[cut.index.intersection(ref.index)]
            for model,cols in COLS.items():
                x = tr[cols].to_numpy()
                mu,sd = x.mean(0),x.std(0)
                sd[sd<1e-14] = 1
                z = standard(x,mu,sd)
                test = standard(te[cols].to_numpy(),mu,sd)
                data = dict(h=h,year=yr,group=g,model=model,columns=cols,mean=mu.tolist(),sd=sd.tolist())
                for task in TASKS:
                    y = tr[task].to_numpy()
                    assert 50<=y.sum()<=len(y)-50
                    w = fit(z,y)
                    data[task] = w.tolist()
                    p = expit(test@w)
                    t.loc[te.index,task+"_N"] = y.mean()
                    t.loc[te.index,task+"_"+model] = p
                    pc = expit(standard(sampled[cols].to_numpy(),mu,sd)@w)
                    delta = abs(pd.Series(p,index=ref.index).loc[sampled.index].values-pc)
                    assert np.all(delta<1e-10)
                    audits.extend([h,*idx,task,model,e] for idx,e in zip(sampled.index,delta))
                models.append(data)
        ev = t.loc[t.i>=START].sort_values(["code","i"]).copy()
        assert ev.loc[ev.status=="OK",preds].notna().all().all()
        assert ev.loc[ev.status!="OK",preds].isna().all().all()
        # Public probabilities at 8 decimals are the definitive scoring input.
        pub = ev[PUBLIC+preds].copy()
        pub.loc[pub.status!="OK",["d","S",*KINDS]] = np.nan
        pub[preds] = pub[preds].round(8)
        pub[KINDS+["S"]] = pub[KINDS+["S"]].round(8)
        save(pub,f"events{h}.csv.xz")
        save(t,f"panel{h}.csv",TMP)
        good = ev[ev.label=="READY"]
        for group,sub in [("peers",good[good.code!=MY]),("MY",good[good.code==MY])]:
            for side,q in [("both",sub),("up",sub[sub.d==1]),("down",sub[sub.d==-1])]:
                for band,r in q.groupby("band"):
                    aux.append([h,group,side,band,len(r),*r[DIAG].mean(),*r[DIAG].median()])
        print(h,"daily predictions complete",flush=True)
    save(pd.DataFrame(logs,columns="h year group n_train n_forecast last_matured codes F P R".split()),"folds.csv")
    save(pd.DataFrame(audits,columns="h code i task model probability_error".split()),"prefix.csv.xz")
    save(cut[["date","feature_error"]].reset_index(),"cuts.csv")
    save(pd.DataFrame(aux,columns="h panel side band n signed adverse drawdown med_signed med_adverse med_drawdown".split()),"magnitude.csv")
    (OUT/"models.json").write_text(json.dumps(models,ensure_ascii=False,allow_nan=False,indent=1)+"\n")
    save(pd.DataFrame([[x.name,x.stat().st_size,sha(x)] for x in sorted(TMP.glob("panel*.csv"))],
                      columns=["name","bytes","sha256"]),"private_index.csv")


if __name__=="__main__":
    run()

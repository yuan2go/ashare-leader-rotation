"""Sealed annual forecasts. Run each phase separately with single-thread BLAS and OpenMP."""
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit
from sklearn.ensemble import HistGradientBoostingClassifier

from inputs60 import (BRIDGE,CAL,EXT,KEY,LAYERS,MY,POOL,TARGETS,blocks,digest,panel,save,truth)
from data56 import fold_groups
from train56 import check_dev,seal


def linear(x,y,z):
    def objective(w):
        v = x@w[1:]+w[0]
        r = (expit(v)-y)/len(x)
        loss = np.mean(np.logaddexp(0,v)-v*y)+.05*np.sum(w[1:]**2)
        return loss,np.r_[r.sum(),x.T@r+.1*w[1:]]
    fit = minimize(objective,np.zeros(x.shape[1]+1),jac=True,method="L-BFGS-B",
                   options=dict(ftol=1e-15,gtol=1e-10,maxiter=500))
    assert np.max(abs(fit.jac))<1e-7,fit.message
    return expit(z@fit.x[1:]+fit.x[0])


def predict(tx,sub,layer,dev,idx):
    b = blocks(layer)
    p = sub[["i","code","year","layer","sector","rankM","rv20"]].copy()
    p["fold"] = idx
    result = {}
    for t in TARGETS:
        result["M0_"+t] = np.full(len(p),tx[t].mean())
    def add(key,names,nonlinear=False):
        raw = tx[names].to_numpy(float)
        mu,sd = raw.mean(0),raw.std(0)
        sd[sd<1e-14] = 1.
        def standard(a):
            return np.ascontiguousarray(np.clip((a-mu)/sd,-5,5))
        x,z = standard(raw),standard(sub[names].to_numpy(float))
        for t in TARGETS:
            y = tx[t].to_numpy(float)
            result[key+"_"+t] = linear(x,y,z)
            if nonlinear:
                result[key[:-2]+"A"+key[-1]+"_"+t] = linear(
                    np.c_[x,np.abs(x)],y,np.c_[z,np.abs(z)])
                tree = HistGradientBoostingClassifier(max_depth=2,max_leaf_nodes=4,learning_rate=.08,
                       max_iter=40,min_samples_leaf=100,l2_regularization=10,max_bins=32,
                       early_stopping=False,random_state=6002)
                result[key[:-2]+"T"+key[-1]+"_"+t] = tree.fit(x,y).predict_proba(z)[:,1]
    cols = []
    for j,names in b.items():
        tag = str(j)
        add("M"+tag,cols+names,j in (2,6))
        if not dev:
            for a in ("f","d"):
                add(a+tag,cols+[a+"_"+k for k in names])
                if j in (2,6):
                    add(a+"M"+tag,[a+"_"+k for k in cols+names],True)
        cols.extend(names)
    if not dev and len(b)==6:
        for j,names in b.items():
            add("omit"+str(j),[c for c in cols if c not in names])
    return pd.concat([p,pd.DataFrame(result,index=p.index)],axis=1)



def train(out,phase):
    assert phase in ("dev","eval") and not (out/(phase+".lock")).exists()
    dev = phase=="dev"
    if not dev:
        check_dev(out)

    years = range(2020,2023) if dev else range(2023,2027)
    records,folds,flow = [],[],[]
    idx = 0
    for layer in LAYERS:
        if dev and layer==EXT:
            continue
        frame = panel(out,layer,dev)
        train_layer = BRIDGE if layer==EXT else layer
        source = panel(out,BRIDGE) if layer==EXT else frame
        assert blocks(layer)==blocks(train_layer)
        candidates = frame[frame.risk]
        ok = candidates.ok
        for my in (False,True):
            part = (candidates.code.eq(MY)==my)&candidates.year.isin(years)
            flow.append([layer,my,int(part.sum()),int((part&ok).sum())])
        test = candidates[ok]
        pool = source[source.ok&(source.code!=MY)]
        assert set(pool.code)==set(POOL)-{MY}
        for yr in years:
            cut = CAL.searchsorted(pd.Timestamp(yr,1,1))
            hist = source[(source.i<cut)&(source.code!=MY)]
            labels = truth(hist,cut-1)
            tr = pool[pool.i+11<cut].merge(labels[labels.status=="READY"],on=KEY,validate="one_to_one")
            q = test[test.year==yr]
            groups = [({MY},q)] if layer==EXT else fold_groups(q,hist)
            batch = []
            for ban,sub in groups:
                tx = tr[~tr.code.isin(ban)]
                assert not set(tx.sector)&set(sub.sector) and not set(tx.code)&(set(sub.code)|{MY})
                assert (tx.i+11<cut).all() and set(tx.code)<=set(POOL)
                if layer==EXT:
                    assert not set(hist.sector.dropna())&set(sub.sector)
                binary = tx[["E",*TARGETS]].to_numpy(float)
                assert np.isfinite(binary).all()
                counts = binary.sum(0).astype(int)
                enough = len(tx)>=1000 and min(counts.min(),len(tx)-counts.max())>=50
                folds.append([layer,yr,idx,len(tx),*counts,len(sub),enough])
                idx += 1
                if not enough:
                    continue
                batch.append(executor.submit(predict,tx,sub,layer,dev,idx-1))
            for job in batch:
                records.append(job.result())
            print(phase,layer,yr,"folds",idx,"issued",sum(len(p) for p in records),flush=True)
    pred = pd.concat(records,ignore_index=True)
    assert not pred.duplicated(["layer",*KEY]).any()
    for layer,g in pred.groupby("layer"):
        base = ["i","code","year","layer","sector","rankM","rv20","fold"]
        assert not g[base].isna().any().any()
        probs = g.drop(columns=base).dropna(axis=1,how="all").to_numpy()
        assert ((0<=probs)&(probs<=1)).all()
    assert not set(pred)&set(["V","E","close","status",*TARGETS])
    pred.to_parquet(out/(phase+".parquet"),index=False)
    pd.DataFrame(folds,columns=["layer","year","fold","train","E",*TARGETS,"n","ok"]).to_csv(
        out/(phase+".csv"),index=False)
    lock = {k:digest(out/(phase+"."+k)) for k in ("parquet","csv")}
    lock.update(input=digest(out/"inputs.lock"),flow=flow)
    if not dev:
        lock["power"] = digest(out/"power.lock")
    save(out/(phase+".lock"),lock)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    with ThreadPoolExecutor(max_workers=4) as executor:
        train(Path(sys.argv[1]),sys.argv[2])

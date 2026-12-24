"""Fold-local projections and fitted classifiers, with separate prediction seals."""
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from inputs62 import (B,M,I,CAL,DEV,KEY,LAYERS,LIMIT,MY,POOL,TARGETS,fold_groups,
                      digest,load,read,save,truth)
from freeze61 import estimate,predict
from train56 import seal,check_dev

# name: controls, added columns, residualize
DESIGNS = {
    "B":(B,[],False),"M":(B,M,False),"I":(B+M,I,True),
    "J":(B,I,False),"raw":(B+M,I,False),
    "fM":(B,["f_"+c for c in M],False),"dM":(B,["d_"+c for c in M],False),
    "fI":(B+M,["f_"+c for c in I],True),"dI":(B+M,["d_"+c for c in I],True)}
ARMS = list(DESIGNS)


def project(x,y,fit=None):
    if fit is None:
        sd = x.std(0)
        sd[sd<1e-14] = 1.
        fit = dict(mu=x.mean(0).tolist(),sd=sd.tolist())
    a = np.c_[np.ones(len(x)),np.clip((x-fit["mu"])/fit["sd"],-5,5)]
    if "coef" not in fit:
        fit["coef"] = np.linalg.lstsq(a,y,rcond=None)[0].tolist()
    return y-a@np.asarray(fit["coef"]),fit


def design(data,arm,fit=None):
    cols,group,residual = DESIGNS[arm]
    x = data[cols].to_numpy(float)
    if not group:
        return x,None
    y = data[group].to_numpy(float)
    if residual:
        y,fit = project(x,y,fit)
    return np.c_[x,y],fit


def model(train,arm):
    x,proj = design(train,arm)
    return dict(projection=proj,targets={t:estimate(x,train[t].to_numpy(float)) for t in TARGETS})


def apply(sub,arm,m):
    z,_ = design(sub,arm,m["projection"])
    return {arm+"_"+t:predict(m["targets"][t],z) for t in TARGETS}


def forecast(tx,sub,idx,arms):
    a = sub[["layer","year","i","code","sector","rankM"]].copy()
    a["fold"] = idx
    for arm in arms:
        for k,v in apply(sub,arm,model(tx,arm)).items():
            a[k] = v
    return a


def training(source,cut):
    hist = source[(source.i<cut)&(source.code!=MY)]
    labels = truth(hist,cut-1)
    tr = hist[hist.common&(hist.i+11<cut)].merge(labels[labels.status=="READY"],on=KEY,validate="one_to_one")
    assert set(tr.code)==set(POOL)-{MY} and (tr.i+11<cut).all()
    return hist,tr


def isolate(pool,sub,ban):
    tx = pool[~pool.code.isin(ban)]
    assert not set(tx.sector)&set(sub.sector) and not set(tx.code)&(set(sub.code)|{MY})
    y = tx[["E",*TARGETS]].to_numpy(float)
    n = y.sum(0).astype(int)
    if not (np.isfinite(y).all() and len(tx)>=1000 and min(n.min(),len(tx)-n.max())>=50):
        raise ValueError("INCONCLUSIVE: fold support")
    return tx,n


def run(out,phase):
    assert phase in ("dev","eval") and not (out/(phase+".lock")).exists()
    dev = phase=="dev"
    if not dev:
        check_dev(out)
    arms = ARMS[:3] if dev else ARMS
    records,folds,flow = [],[],[]
    years = range(2020,2023) if dev else range(2023,2027)
    with ThreadPoolExecutor(max_workers=3) as jobs:
        for layer in LAYERS:
            src = load(out,layer,dev)
            for my in (False,True):
                s = src[src.year.isin(years)&(src.code.eq(MY)==my)]
                flow.append([layer,my,int(s.risk.sum()),int(s.ok.sum()),int(s.common.sum())])
            for year in years:
                cutoff = CAL.searchsorted(pd.Timestamp(year,1,1))
                hist,pool = training(src,cutoff)
                q = src[src.common&(src.year==year)]
                waiting = []
                for ban,sub in fold_groups(q,hist):
                    tx,n = isolate(pool,sub,ban)
                    idx = len(folds)
                    folds.append([layer,year,idx,len(tx),*n,len(sub)])
                    waiting.append(jobs.submit(forecast,tx,sub,idx,arms))
                records.extend(job.result() for job in waiting)
                print(layer,year,len(folds),flush=True)
    p = pd.concat(records,ignore_index=True)
    assert len(p)==sum(v[-1] for v in flow) and not p.duplicated(["layer",*KEY]).any()
    assert not p.isna().any().any() and not set(p)&{"close","status","E",*TARGETS}
    assert all(p[k+"_"+t].between(0,1).all() for k in arms for t in TARGETS)
    p.to_parquet(out/(phase+".parquet"),index=False)
    pd.DataFrame(folds,columns=["layer","year","fold","train","E",*TARGETS,"test"]).to_csv(
        out/(phase+".csv"),index=False)
    lock = {ext:digest(out/(phase+"."+ext)) for ext in ("parquet","csv")}
    lock.update(input=digest(out/"inputs.lock"),flow=flow,folds=len(folds))
    if not dev:
        lock["power"] = digest(out/"power.lock")
    save(out/(phase+".lock"),lock)


def joined(out,phase):
    info = seal(out,phase)
    p = pd.read_parquet(out/(phase+".parquet"))
    for layer in LAYERS:
        src = load(out,layer,phase=="dev")
        y = truth(src,int(src.i.max()))
        a = p[p.layer==layer].merge(y,on=KEY,how="left",validate="one_to_one")
        assert a.status.notna().all()
        yield layer,src,a,info


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(Path(sys.argv[1]),sys.argv[2])

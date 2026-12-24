"""Yearly out-of-group fits and empirical forecast distributions."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from features59 import (BRIDGE, CAL, EVENTS, EXT, KEY, LAYERS, MY, POOL, design,
                        digest, load, save, truth)
from data56 import fold_groups
from train56 import check_dev, seal

ARMS = ["base","plus","fake","delay"]


def fit_models(x,y,z,events):
    # One shared standardization. Solve the four separate penalized logistic objectives.
    mean,sd = x.mean(0),x.std(0)
    sd[sd<1e-14] = 1.
    def transform(a):
        return np.ascontiguousarray(np.column_stack([np.ones(len(a)),np.clip((a-mean)/sd,-5,5)]))
    a,b = transform(x),transform(z)
    penalty = np.full(a.shape[1],.1)
    penalty[0] = 0
    target = np.log(np.maximum(y,1e-6))
    coef = np.linalg.solve(a.T@a+len(a)*np.diag(penalty),a.T@target)
    scale = np.exp(b@coef)
    residual = np.sort(np.exp(target-a@coef))
    prob = []
    for event in events.T:
        w = np.zeros(len(penalty))
        for _ in range(80):
            p = 1/(1+np.exp(-np.clip(a@w,-700,700)))
            grad = a.T@(p-event)/len(a)+penalty*w
            if abs(grad).max()<1e-9:
                break
            hess = (a.T*(p*(1-p)))@a/len(a)+np.diag(penalty)
            w -= np.linalg.solve(hess,grad)
        else:
            raise ArithmeticError("logistic convergence")
        prob.append(1/(1+np.exp(-np.clip(b@w,-700,700))))
    return scale,residual,np.column_stack(prob)


def valid(frame,layer):
    required = sorted({k for v in design(layer).values() for k in v})
    scope = frame.loc[frame.risk].copy()
    scope["year"] = CAL[scope.i].year
    ok = np.isfinite(scope[required]).all(1)&scope.sector.notna()&(scope.rv20>0)
    return scope,ok


def verify(out,phase):
    m = seal(out,phase)
    assert digest(out/(phase+".npz"))==m["distributions"]
    return m


def train(out,phase):
    assert phase in ("dev","eval") and not (out/(phase+".lock")).exists()
    dev = phase=="dev"
    if not dev:
        check_dev(out)
        verify(out,"dev")
    years = range(2020,2023) if dev else range(2023,2027)
    distributions,records,folds,flow = {},[],[],[]
    idx = 0
    for layer in LAYERS:
        if dev and layer==EXT:
            continue
        panel = load(out,layer,dev)
        train_layer = BRIDGE if layer==EXT else layer
        source = load(out,BRIDGE) if layer==EXT else panel
        cols = design(layer)
        assert cols==design(train_layer)
        candidates,ok = valid(panel,layer)
        for my in (False,True):
            part = (candidates.code.eq(MY)==my)&candidates.year.isin(years)
            flow.append([layer,my,int(part.sum()),int((part&ok).sum())])
        test = candidates[ok]
        pool,use = valid(source,train_layer)
        pool = pool[use&(pool.code!=MY)]
        assert set(pool.code)==set(POOL)-{MY}
        for yr in years:
            cut = CAL.searchsorted(pd.Timestamp(yr,1,1))
            hist = source[(source.i<cut)&(source.code!=MY)]
            labels = truth(hist,cut-1)
            tr = pool[pool.i+11<cut].merge(labels[labels.status=="READY"],on=KEY,validate="one_to_one")
            q = test[test.year==yr]
            groups = [({MY},q)] if layer==EXT else fold_groups(q,hist)
            for ban,sub in groups:
                tx = tr[~tr.code.isin(ban)]
                assert not set(tx.sector)&set(sub.sector) and not set(tx.code)&(set(sub.code)|{MY})
                assert (tx.i+11<cut).all() and set(tx.code)<=set(POOL)
                if layer==EXT:
                    assert not set(hist.sector.dropna())&set(sub.sector)
                binary = tx[["E",*EVENTS]].to_numpy(float)
                assert np.isfinite(binary).all()
                counts = binary.sum(0).astype(int)
                enough = len(tx)>=1000 and min(counts.min(),len(tx)-counts.max())>=50
                folds.append([layer,yr,idx,len(tx),*counts,len(sub),enough])
                idx += 1
                if not enough:
                    continue
                p = sub[["i","code","year","layer","sector","rankM","rv20"]].copy()
                p["fold"] = idx-1
                distributions[f"raw{idx-1}"] = np.sort(tx.V.to_numpy(float))
                for j,k in enumerate(EVENTS):
                    p["prior_"+k] = counts[j+1]/len(tx)
                for arm in ARMS[:2] if dev else ARMS:
                    names = cols[arm]
                    scale,resid,prob = fit_models(tx[names].to_numpy(float),tx.V.to_numpy(float),
                                                 sub[names].to_numpy(float),binary[:,1:])
                    distributions[arm+str(idx-1)] = resid
                    p[arm] = scale
                    p[[arm+"_"+k for k in EVENTS]] = prob
                records.append(p)
            print(phase,layer,yr,"folds",idx,"issued",sum(len(p) for p in records),flush=True)
    pred = pd.concat(records,ignore_index=True)
    assert not pred.duplicated(["layer",*KEY]).any() and not pred.isna().any().any()
    assert not set(pred)&set(["V","E","close","status",*EVENTS])
    pred.to_parquet(out/(phase+".parquet"),index=False)
    np.savez(out/(phase+".npz"),**distributions)
    pd.DataFrame(folds,columns=["layer","year","fold","train","E",*EVENTS,"n","ok"]).to_csv(
        out/(phase+".csv"),index=False)
    lock = {k:digest(out/(phase+"."+k)) for k in ("parquet","csv")}
    lock.update(input=digest(out/"inputs.lock"),distributions=digest(out/(phase+".npz")),flow=flow)
    if not dev:
        lock["power"] = digest(out/"power.lock")
    save(out/(phase+".lock"),lock)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    train(Path(sys.argv[1]),sys.argv[2])

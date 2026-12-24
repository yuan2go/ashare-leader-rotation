"""Rebuild and bind the 2026 R60 linear folds, without using evaluation outcomes."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit

from source61 import (CAL,KEY,LAYERS,MY,POOL,TARGETS,blocks,digest,panel,read,save,truth,validate)
from data56 import fold_groups


def estimate(x,y):
    mu,sd = x.mean(0),x.std(0)
    sd[sd<1e-14] = 1.
    a = np.column_stack([np.ones(len(x)),np.clip((x-mu)/sd,-5,5)])
    w = np.zeros(a.shape[1])
    reg = np.diag(np.r_[0.,np.repeat(.1,len(w)-1)])
    for _ in range(80):
        p = expit(a@w)
        grad = a.T@(p-y)/len(y)+reg@w
        if np.max(abs(grad))<1e-10:
            return dict(mu=mu.tolist(),sd=sd.tolist(),w=w.tolist())
        w -= np.linalg.solve((a.T*(p*(1-p)))@a/len(y)+reg,grad)
    raise ArithmeticError("convergence")


def predict(m,x):
    z = np.clip((np.asarray(x)-m["mu"])/m["sd"],-5,5)
    return expit(m["w"][0]+z@np.array(m["w"][1:]))


def freeze(ev,out):
    root = validate(ev)
    pred = pd.read_parquet(root/"eval.parquet")
    cut = CAL.searchsorted("2026-01-01")
    model = dict(year=2026,protocol=read(out/"inputs.lock")["protocol"],folds={},mapping={},features={})
    error,count = 0.,0
    for layer in LAYERS:
        f = panel(root,layer)
        hist = f[(f.i<cut)&(f.code!=MY)]
        y = truth(hist,cut-1)
        pool = hist[hist.ok&(hist.i+11<cut)].merge(y[y.status=="READY"],on=KEY,validate="one_to_one")
        cols = blocks(layer)
        names = {k:sum([cols[j] for j in range(1,n+1)],[]) for k,n in [("M2",2),("M4",4)]}
        model["features"][layer] = names
        test = f[f.ok&(f.year==2026)]
        for idx,(ban,q) in enumerate(fold_groups(test,hist)):
            a = pool[~pool.code.isin(ban)]
            assert not set(a.sector)&set(q.sector) and not set(a.code)&(set(q.code)|{MY})
            assert len(a)>=1000 and (a.i+11<cut).all()
            ref = q[KEY].merge(pred[pred.layer==layer],on=KEY,validate="one_to_one")
            assert len(ref)==len(q) and ref.fold.nunique()==1
            key = layer+"_"+str(idx)
            fold = model["folds"][key] = {}
            for z in q[["code","sector"]].drop_duplicates().itertuples():
                model["mapping"]["|".join((layer,z.code,z.sector))] = key
            for arm,columns in names.items():
                for t in TARGETS:
                    tag = arm+"_"+t
                    m = estimate(a[columns].to_numpy(float),a[t].to_numpy(float))
                    scores = predict(m,q[columns].to_numpy(float))
                    error = max(error,float(abs(scores-ref[tag].to_numpy()).max()))
                    count += len(q)
                    fold[tag] = m
    assert error<1e-6
    for layer in LAYERS:
        assert {k.split("|")[1] for k in model["mapping"] if k.startswith(layer+"|")}==set(POOL)
    save(out/"models.json",model)
    summary = dict(sha=digest(out/"models.json"),folds=len(model["folds"]),
                   compared=count,max_abs_error=error,year=2026)
    save(out/"freeze.json",summary)
    print(summary)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    freeze(*map(Path,sys.argv[1:]))

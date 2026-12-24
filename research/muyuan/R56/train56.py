"""Annual fit with an explicit label cutoff and mandatory dev/eval seals."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from data56 import (BASE, BINARY, CAL, COMP, DEV, INSIDE, KEY, LAYERS, MY, TASKS,
                    digest, fold_groups, labels, load, logistic, save)

BLOCKS = {"P":(BASE,INSIDE),"C":(BASE+INSIDE,COMP)}
ARMS = ("base","plus","fake","delay")


def predict(tx,te,cols,targets):
    """Separate ridge objectives solved in one matrix factorization."""
    x = tx[cols].to_numpy(float)
    z = te[cols].to_numpy(float)
    y = tx[targets].to_numpy(float)
    sd,mu = x.std(0),x.mean(0)
    sd[sd<1e-14] = 1.
    a = np.clip((x-mu)/sd,-5,5)
    b = np.clip((z-mu)/sd,-5,5)
    center = a.mean(0)
    d = a-center
    w = np.linalg.solve(d.T@d+.1*len(d)*np.eye(d.shape[1]),d.T@(y-y.mean(0)))
    return np.maximum(0,y.mean(0)+(b-center)@w)


def candidates(f,columns):
    scope = f.loc[f.risk].copy()
    scope["year"] = CAL[scope.i].year
    ok = np.isfinite(scope[columns]).all(1)&scope.sector.notna()&scope.industry.notna()
    return scope,ok


def trainable(tx):
    yes = int(tx.E.sum())
    return len(tx)>=1000 and min(yes,len(tx)-yes)>=50


def seal(out,phase):
    info = json.loads((out/(phase+".lock")).read_bytes())
    assert info["input"]==digest(out/"inputs.lock")
    for k in ("parquet","csv"):
        assert info[k]==digest(out/(phase+"."+k))
    if phase=="eval":
        assert info["power"]==digest(out/"power.lock")
    return info


def check_dev(out):
    seal(out,"dev")
    assert json.loads((out/"power.lock").read_bytes())==[digest(out/"dev.lock"),digest(out/"power.json")]


def train(out,phase):
    assert phase in ("dev","eval") and not (out/(phase+".lock")).exists()
    dev = phase=="dev"
    if not dev:
        check_dev(out)
    f = load(out,dev)
    years = range(2020,2023) if dev else range(2023,2027)
    records,folds,coverage = [],[],[]
    for layer in LAYERS:
        frame = f[f.layer==layer]
        cuts = {yr:CAL.searchsorted(pd.Timestamp(yr,1,1)) for yr in years}
        train_truth = {yr:labels(frame[frame.code!=MY],cut-1) for yr,cut in cuts.items()}
        for block,(base,extra) in BLOCKS.items():
            cols = dict(base=base,plus=base+extra,fake=base+["lag_"+k for k in extra],
                        delay=base+["late_"+k for k in extra])
            scope,ok = candidates(frame,list(dict.fromkeys(k for a in cols.values() for k in a)))
            for my in [False,True]:
                sub = scope.year.isin(years)&(scope.code.eq(MY)==my)
                coverage.append([layer,block,my,int(sub.sum()),int((sub&ok).sum())])
            use = scope[ok]
            for yr,cut in cuts.items():
                hist = frame[(frame.i<cut)&(frame.code!=MY)]
                tr = use[(use.i+11<cut)&(use.code!=MY)].merge(train_truth[yr],on=KEY,validate="one_to_one")
                tr = tr[tr.status=="READY"]
                for ban,sub in fold_groups(use[use.year==yr],hist):
                    tx = tr[~tr.code.isin(ban)]
                    assert not tx.code.isin(set(sub.code)|{MY}).any()
                    assert not tx.sector.isin(sub.sector).any() and (tx.i+11<cut).all()
                    enough = trainable(tx)
                    for (sector,code),z in sub.groupby(["sector","code"]):
                        folds.append([layer,block,yr,sector,code,len(tx),int(tx.E.sum()),len(z),enough])
                    if not enough:
                        continue
                    a = sub[["code","i","sector","year","compressed","span10"]].copy()
                    a["block"],a["layer"] = block,layer
                    for arm in ARMS:
                        if dev and arm not in ("base","plus"):
                            continue
                        x = cols[arm]
                        a[[t+"_"+arm for t in TASKS]] = predict(tx,sub,x,TASKS)
                        if not dev and arm in ("base","plus"):
                            for k in BINARY:
                                y = tx[k].to_numpy(float)
                                assert min(y.sum(),len(y)-y.sum())>=50
                                a[k+"_"+arm] = logistic(tx[x].to_numpy(float),y,sub[x].to_numpy(float))
                    records.append(a)
                print(phase,layer,block,yr,sum(len(a) for a in records),flush=True)
    pred = pd.concat(records,ignore_index=True)
    assert not pred.duplicated(["layer","block",*KEY]).any()
    assert not set(pred)&set(TASKS+BINARY+["status","high","low","close","E"])
    pred.to_parquet(out/(phase+".parquet"),index=False)
    pd.DataFrame(folds,columns="layer block year sector code train positive test eligible".split()).to_csv(
        out/(phase+".csv"),index=False)
    lock = {k:digest(out/(phase+"."+k)) for k in ["csv","parquet"]}
    lock.update(coverage=coverage,input=digest(out/"inputs.lock"))
    if not dev:
        lock["power"] = digest(out/"power.lock")
    save(out/(phase+".lock"),lock)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    train(Path(sys.argv[1]),sys.argv[2])

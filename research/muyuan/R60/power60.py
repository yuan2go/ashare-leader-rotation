"""Paired estimands and pre-evaluation power gate."""
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd
from inputs60 import (BRIDGE,CAL,DEV,EXT,FIXED,KEY,LAYERS,MY,REVISED,TARGETS,
                      blocks,digest,panel,save,truth)
from data56 import totals
from score56 import daily
from train56 import seal


def comparisons(layer):
    pairs = {}
    prev = "M0"
    for j in blocks(layer):
        key = "M"+str(j)
        pairs[key] = prev
        prev = key
    for j in ("2","6"):
        for a in ("A","T"):
            pairs[a+j] = "M"+j
    return pairs


def paired(q,t,base,plus):
    a = q[["i","year","sector","code","rankM"]].copy()
    a["l0"] = (q[t]-q[base+"_"+t])**2
    a["l1"] = (q[t]-q[plus+"_"+t])**2
    assert np.isfinite(a[["l0","l1"]]).all().all()
    return a


def joined(out,phase):
    lock = seal(out,phase)
    pred = pd.read_parquet(out/(phase+".parquet"))
    folds = pd.read_csv(out/(phase+".csv"))
    for layer,my,risk,valid in lock["flow"]:
        if my and layer in (BRIDGE,EXT):
            continue
        f = panel(out,layer,phase=="dev")
        mask = f.code.eq(MY)==my
        f = f[mask]
        sub = pred[(pred.layer==layer)&(pred.code.eq(MY)==my)]
        labels = truth(f,int(f.i.max()))
        rows = sub.merge(labels,on=KEY,how="left",validate="one_to_one")
        assert rows.status.notna().all()
        missed = folds[(folds.layer==layer)&~folds.ok]
        yield layer,my,f,rows,missed,dict(risk=risk,valid=valid,issued=len(rows),failed=len(missed))


def power(q,failed):
    years = [y for y in [2020,2021,2022] if y in set(q.year) and y not in set(failed.year)]
    n = int(CAL.year.isin(years).sum())
    r = dict(days=n,mature=len(q),years=years,failed=len(failed),power=None)
    if n<600 or len(failed):
        return r
    d = daily(q,True)
    try:
        _,a,b = totals(d,60,870,5303)
    except ValueError:
        return r
    noise = d[:,2].sum()/d[:,1].sum()-b/a
    se = float(noise.std(ddof=1))
    if se<=0:
        return r
    quant = 1-.05/20
    normal = NormalDist()
    approx = normal.cdf(.02/se-normal.inv_cdf(quant))
    sim = float(np.mean(.03+noise>.01+np.quantile(noise,quant)))
    r.update(se=se,normal=approx,sim=sim,power=min(approx,sim))
    return r


def run(out):
    result = {}
    for layer,my,f,rows,missed,flow in joined(out,"dev"):
        if my or layer not in (FIXED,REVISED):
            continue
        q = rows[rows.status=="READY"]
        pairs = comparisons(layer)
        result[layer] = {k+"_"+t:power(paired(q,t,b,k),missed)
                         for t in TARGETS for k,b in pairs.items()}
        assert len(result[layer])==20
        print(layer,flow,len(q),flush=True)
    save(out/"power.json",result)
    save(out/"power.lock",[digest(out/"dev.lock"),digest(out/"power.json")])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(Path(sys.argv[1]))

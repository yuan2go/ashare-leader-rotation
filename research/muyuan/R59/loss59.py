"""Only sealed forecasts can be scored. Work in the original daily volatility units."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from fit59 import (ARMS, CAL, EVENTS, EXT, KEY, LAYERS, MY, check_dev, digest,
                   load, save, truth, verify)
from features59 import DEV
from score56 import power

TARGET = ["burst","crps","interval","dd","crash","run"]
H = ["H"+str(i) for i in range(1,7)]


def distribution(x,scale,y,hv):
    """CRPS for sorted empirical draws x multiplied by a positive case-specific scale."""
    n = len(x)
    assert (np.diff(x)>=0).all() and np.isfinite(x).all() and (scale>0).all()
    k = np.searchsorted(x,y/scale)
    cum = np.r_[0.,x.cumsum()]
    first = (y*(2*k-n)+scale*(cum[n]-2*cum[k]))/n
    half_pair = ((2*np.arange(n)+1-n)@x)/n**2
    crps = first-scale*half_pair
    low,high = np.quantile(x,[.05,.95])[:,None]*scale
    interval = high-low+20*(np.maximum(0,low-y)+np.maximum(0,y-high))
    prob = 1-np.searchsorted(x,1.5*hv/scale,side="left")/n
    assert np.min(crps)>=-1e-12
    return np.column_stack([crps,interval,low,high,prob])


def join(out,phase,layer):
    dev = phase=="dev"
    if not dev:
        check_dev(out)
    verify(out,phase)
    p = pd.read_parquet(out/(phase+".parquet"),filters=[("layer","=",layer)])
    f = load(out,layer,dev)
    a = p.merge(truth(f,DEV if dev else len(CAL)-1),on=KEY,validate="one_to_one")
    assert len(a)==len(p)
    q = a[a.status=="READY"].copy().reset_index(drop=True)
    assert np.isfinite(q[["V","E",*EVENTS]]).all().all()
    arms = ARMS[:2] if dev else ARMS+["prior"]
    parts = [q]
    with np.load(out/(phase+".npz"),allow_pickle=False) as fit:
        for arm in arms:
            z = np.empty((len(q),5))
            for idx,g in q.groupby("fold"):
                scale = g[arm].to_numpy() if arm!="prior" else np.ones(len(g))
                sample = fit[("raw" if arm=="prior" else arm)+str(idx)]
                z[g.index] = distribution(sample,scale,g.V.to_numpy(),g.rv20.to_numpy())
            scores = pd.DataFrame(z,columns=["loss_crps","loss_interval","lo","hi","implied"])
            for t in EVENTS:
                scores["loss_"+t] = (q[t]-q[arm+"_"+t])**2
            parts.append(scores.add_prefix(arm+"_"))
    return a,pd.concat(parts,axis=1)


def loss(q,t):
    return q.assign(l0=q["base_loss_"+t],l1=q["plus_loss_"+t])


def development(out):
    folds = pd.read_csv(out/"dev.csv")
    report = {}
    for layer in LAYERS:
        if layer==EXT:
            continue
        issued,q = join(out,"dev",layer)
        q = q[q.code!=MY]
        missing = folds[(folds.layer==layer)&(~folds.ok)]
        report[layer] = {h:power(loss(q,t),missing) for h,t in zip(H,TARGET)}
        print(layer,len(q),[v["power"] for v in report[layer].values()],flush=True)
    save(out/"power.json",report)
    save(out/"power.lock",[digest(out/"dev.lock"),digest(out/"power.json")])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    development(Path(sys.argv[1]))

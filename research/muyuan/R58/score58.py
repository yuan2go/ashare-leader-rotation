"""Joint positive and negative part loss accounting, with full-clock uncertainty."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from fit58 import (CAL, H, KEY, LAYERS, MY, STARTS, STEPS, check_dev, digest, load,
                   old_outcomes, save, seal)
from data56 import DEV, contrast
from fit57 import in_window
from score57 import adjust, coverage, daily, power, skill


def join(out,phase):
    dev = phase=="dev"
    if not dev:
        check_dev(out)
    lock = seal(out,phase)
    if not dev:
        assert lock["power"]==digest(out/"power.lock")
    pred = pd.read_parquet(out/(phase+".parquet"))
    f = load(out,dev)
    y = pd.concat([old_outcomes(f[f.layer==l],DEV if dev else len(CAL)-1).assign(layer=l)
                   for l in LAYERS])
    a = pred.merge(y,on=["layer",*KEY],validate="one_to_one")
    assert len(a)==len(pred)
    return a,lock


def side(error,j):
    if j==4:
        return error.clip(lower=0)**2
    if j==5:
        return error.clip(upper=0)**2
    return error**2


def losses(q,j):
    part = q if j<3 else q[q.rankM>=.8]
    return part.assign(l0=side(part[STARTS[j]]-part.V,j),l1=side(part[STEPS[j]]-part.V,j))


def effect(q,m,j):
    g = losses(q,j)
    a = dict(n=len(g),base=float(g.l0.mean()),plus=float(g.l1.mean()),skill=skill(g),
             my=skill(losses(m,j)))
    for arm in ["fake","delay"]:
        err = g[arm+str(min(j,3))]-g.V
        a[arm] = skill(g.assign(l1=side(err,j)))
    for k in ["year","sector","i"]:
        big = g.groupby(k).size().idxmax()
        a["drop_"+k] = [str(CAL[big].date()) if k=="i" else str(big),skill(g[g[k]!=big])]
        if k!="i":
            a[k] = {str(v):[len(z),skill(z),skill(g[g[k]!=v])] for v,z in g.groupby(k)}
    for k,mask in {"window":in_window(g.i),"clean":~in_window(g.i,10),
                   "post":g.year>=2025,"top10":g.rankM>=.9,"market_up":g.market_sum>0,
                   "market_down":g.market_sum<=0}.items():
        a[k] = [int(mask.sum()),skill(g[mask])]
    for w in (20,60,120):
        try:
            a[str(w)] = contrast(daily(g,False),w)
        except ValueError:
            a[str(w)] = None
    return a


def evaluate(out,phase):
    dev = phase=="dev"
    a,lock = join(out,phase)
    folds = pd.read_csv(out/(phase+".csv"),dtype={"code":str})
    results = {}
    for l in LAYERS:
        peer = a[(a.layer==l)&(a.code!=MY)]
        my = a[(a.layer==l)&(a.code==MY)]
        q,m = peer[peer.status=="READY"],my[my.status=="READY"]
        fail = folds[(folds.layer==l)&(~folds.eligible)&(folds.code!=MY)]
        if dev:
            t = {h:power(losses(q,j),fail) for j,h in enumerate(H)}
            print(l,[(k,v["power"]) for k,v in t.items()])
        else:
            t = dict(coverage=[r[1:] for r in lock["coverage"] if r[0]==l],failed=len(fail),
                     all=coverage(peer),extreme=coverage(peer[peer.rankM>=.8]),
                     my=coverage(my),my_extreme=coverage(my[my.rankM>=.8]))
            for j,h in enumerate(H):
                t[h] = effect(q,m,j)
            for w in ("20","60","120"):
                t["holm"+w] = adjust({h:t[h][w]["diagnostic_p"] if t[h][w] else 1. for h in H})
            for k in ("base","plus"):
                assert abs(t["H4"][k]-t["H5"][k]-t["H6"][k])<1e-14
            print(l,t["extreme"],[t[h]["skill"] for h in H],t["holm60"])
        results[l] = t
    if dev:
        save(out/"power.json",results)
        save(out/"power.lock",[digest(out/"dev.lock"),digest(out/"power.json")])
    else:
        results["formal"] = dict(STRICT="INCONCLUSIVE",PUBLIC_RECONSTRUCTION="NOT_RUN",
                                 state="DRAFT_NOT_LOCKED",T_lock=None,new_oos=0,
                                 placeholders=adjust({h:1. for h in H}))
        save(out/"results.json",results)


if __name__=="__main__":
    if not __debug__ or sys.argv[2] not in ("dev","eval"):
        raise RuntimeError("expected dev or eval with assertions")
    evaluate(Path(sys.argv[1]),sys.argv[2])

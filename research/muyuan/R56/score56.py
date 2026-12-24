"""Independent process for development power and retrospective diagnostics."""
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

from data56 import (BINARY,CAL,DEV,KEY,LIMIT,MY,START,TASKS,contrast,digest,
                    labels,load,save,totals)
from train56 import BLOCKS,check_dev,seal

FAMILY = [b+"_"+t for b in BLOCKS for t in TASKS]


def holm(raw):
    assert set(raw)==set(FAMILY)
    bound = 0.
    ans = {}
    for i,k in enumerate(sorted(raw,key=raw.get)):
        bound = max(bound,min(1.,(len(FAMILY)-i)*raw[k]))
        ans[k] = bound
    return ans


def daily(q,dev):
    lo,hi = (CAL.searchsorted("2020-01-01"),DEV) if dev else (CAL.get_loc(START),LIMIT)
    d = np.zeros((hi-lo+1,3))
    assert q.i.between(lo,hi).all() and not q.code.eq(MY).any()
    np.add.at(d,q.i.to_numpy()-lo,np.c_[np.ones(len(q)),q.l0,q.l1])
    return d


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
    quant = 1-.05/len(FAMILY)
    normal = NormalDist()
    approx = normal.cdf(.02/se-normal.inv_cdf(quant))
    sim = float(np.mean(.03+noise>.01+np.quantile(noise,quant)))
    r.update(se=se,normal=approx,sim=sim,power=min(approx,sim))
    return r


def loss(q,t):
    return q.assign(l0=(q[t]-q[t+"_base"])**2,l1=(q[t]-q[t+"_plus"])**2)


def skill(q):
    return float(1-q.l1.sum()/q.l0.sum()) if len(q) and q.l0.sum()>0 else None


def effect(q,t,my):
    a = loss(q,t)
    d = dict(skill=skill(a),mean=float(a[t].mean()),base=float(a.l0.mean()),plus=float(a.l1.mean()),
             mae_base=float((a[t]-a[t+"_base"]).abs().mean()),mae_plus=float((a[t]-a[t+"_plus"]).abs().mean()))
    if t in TASKS:
        for k in ["fake","delay"]:
            d[k] = float(1-((a[t]-a[t+"_"+k])**2).sum()/a.l0.sum())
        for k in ["year","sector","i"]:
            biggest = a.groupby(k).size().idxmax()
            d["drop_"+k] = [str(CAL[biggest].date()) if k=="i" else str(biggest),skill(a[a[k]!=biggest])]
            if k!="i":
                d["by_"+k] = {str(v):[len(g),skill(g)] for v,g in a.groupby(k)}
    if not my:
        for w in ([60,20,120] if t in TASKS else [60]):
            try:
                d[str(w)] = contrast(daily(a,False),w)
            except ValueError:
                d[str(w)] = None
    return d


def first_starts(g):
    # Eligibility and cooldown depend only on issued rows, never the outcome.
    found = []
    for _,a in g.sort_values("i").groupby("code"):
        prev = a.compressed.shift()
        first = a[a.compressed.eq(1)&prev.eq(0)&a.i.diff().eq(1)]
        last = -100
        for row in first.itertuples():
            if row.i-last>=10:
                found.append(row.Index)
                last = row.i
    return found


def expanded(a,prior):
    # log(h/l) and log(h)-log(l) can disagree at identical high/low pairs.
    return (a-prior)>1e-12


def describe(q):
    if not len(q):
        return dict(n=0)
    return dict(n=len(q),means={k:float(q[k].mean()) for k in [*TASKS,*BINARY,"span10"]},
                expands=float(expanded(q.A,q.span10).mean()),skill={t:skill(loss(q,t)) for t in TASKS+BINARY})


def stats(g,my):
    q = g[g.status=="READY"]
    r = dict(issued=len(g),ready=len(q),pending=int((g.status=="PENDING").sum()),
             unknown=int((g.status=="UNKNOWN").sum()),dates=q.i.nunique(),codes=q.code.nunique(),
             years=q.year.nunique(),events=int(q.E.sum()),sectors=q.sector.nunique())
    r["support"] = bool(r["dates"]>=100 and min(r["events"],len(q)-r["events"])>=100 and
                        r["years"]>=3 and r["sectors"]>=3)
    for t in TASKS+BINARY:
        r[t] = effect(q,t,my)
    if g.block.iloc[0]=="C":
        r["regime"] = dict(compressed=describe(q[q.compressed==1]),normal=describe(q[q.compressed==0]),
                            first=describe(q[q.index.isin(first_starts(g))]))
    return r


def evaluate(out,phase):
    dev = phase=="dev"
    if not dev:
        check_dev(out)
    info = seal(out,phase)
    f = load(out,dev)
    pred = pd.read_parquet(out/(phase+".parquet"))
    folds = pd.read_csv(out/(phase+".csv"),dtype={"code":str})
    result = {}
    for layer,frame in f.groupby("layer"):
        truth = labels(frame,DEV if dev else len(CAL)-1)
        table = {}
        for group in BLOCKS:
            sample = pred[(pred.layer==layer)&(pred.block==group)]
            a = sample.merge(truth,on=KEY,validate="one_to_one")
            assert len(a)==len(sample)
            fail = folds[(folds.layer==layer)&(folds.block==group)&(~folds.eligible)&(folds.code!=MY)]
            peers = a[a.code!=MY]
            if dev:
                for t in TASKS:
                    val = power(loss(peers[peers.status=="READY"],t),fail)
                    print(layer,group,t,val["days"],val["mature"],val["power"],flush=True)
                    table[group+"_"+t] = val
                continue
            table[group] = dict(peer=stats(peers,False),MY=stats(a[a.code==MY],True),failed=len(fail),
                                coverage=[z[2:] for z in info["coverage"] if z[:2]==[layer,group]])
            print(layer,group,[(k,round(table[group]["peer"][k]["skill"]*100,5)) for k in TASKS+BINARY])
        if not dev:
            for w in ["60","20","120"]:
                raw = {}
                for b in BLOCKS:
                    for k in TASKS:
                        z = table[b]["peer"][k][w]
                        raw[b+"_"+k] = z["diagnostic_p"] if z else 1.
                table["diagnostic_holm_"+w] = holm(raw)
        result[layer] = table
    if dev:
        save(out/"power.json",result)
        save(out/"power.lock",[digest(out/"dev.lock"),digest(out/"power.json")])
    else:
        result["formal"] = dict(STRICT="INCONCLUSIVE",PUBLIC_RECONSTRUCTION="NOT_RUN",
                                state="DRAFT_NOT_LOCKED",T_lock=None,new_oos=0,
                                placeholders=holm({k:1. for k in FAMILY}))
        save(out/"results.json",result)


if __name__=="__main__":
    if not __debug__ or sys.argv[2] not in ("dev","eval"):
        raise RuntimeError("expected dev or eval with assertions")
    evaluate(Path(sys.argv[1]),sys.argv[2])

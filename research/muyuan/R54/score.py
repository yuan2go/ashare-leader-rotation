"""Score sealed proxy forecasts. No hypothesis is promoted by this program."""
import json
from math import ceil
from pathlib import Path
from statistics import NormalDist
import sys

import numpy as np
import pandas as pd

from audit import CAL, MY, START, digest, save
from fit import CASES, DEV, LIMIT, labels, load, seal


def totals(d,width,length,seed,draws=10000):
    if not 0<width<=len(d):
        raise ValueError("block")
    starts=np.random.default_rng(seed).integers(len(d),size=(draws,ceil(length/width)))
    sizes=np.minimum(width,length-np.arange(starts.shape[1])*width)
    acc=np.vstack([np.zeros(3),np.tile(d,(2,1)).cumsum(axis=0)])
    s=(acc[starts+sizes]-acc[starts]).sum(axis=1)
    if not np.isfinite(s).all() or (s[:,:2]<=0).any():
        raise ValueError("undefined resample")
    return s.T


def daily(q,lo,hi):
    d=np.zeros((hi-lo+1,3))
    assert q.i.between(lo,hi).all() and not q.code.eq(MY).any()
    np.add.at(d,q.i.to_numpy()-lo,np.c_[np.ones(len(q)),q.l0,q.l1])
    return d


def contrast(d,width):
    n,l0,l1=d.sum(0)
    count,base,plus=totals(d,width,len(d),5301)
    s=1-l1/l0
    v=(.99*l0-l1)/n
    stars=(.99*base-plus)/count
    p=(1+int(np.count_nonzero(stars-v>=v)))/(1+len(stars))
    return dict(interval=(2*s-np.quantile(1-plus/base,[.975,.025])).tolist(),diagnostic_p=p)


def power(q,failed):
    years=[yy for yy in (2020,2021,2022) if yy in set(q.year) and yy not in set(failed.year)]
    n=int(CAL.year.isin(years).sum())
    r=dict(days=n,mature=len(q),years=years,failed=len(failed),power=None)
    if n<600 or len(failed):
        return r
    d=daily(q,CAL.searchsorted("2020-01-01"),DEV)
    try:
        _,a,b=totals(d,60,870,5303)
    except ValueError:
        return r
    noise=d[:,2].sum()/d[:,1].sum()-b/a
    se=float(noise.std(ddof=1))
    if se<=0:
        return r
    norm=NormalDist()
    approx=norm.cdf(.02/se-norm.inv_cdf(.9875))
    sim=float(np.mean(.03+noise>.01+np.quantile(noise,.9875)))
    r.update(se=se,normal=approx,sim=sim,power=min(approx,sim))
    return r


def skill(q,col="l1"):
    return float(1-q[col].sum()/q.l0.sum()) if len(q) and q.l0.sum()>0 else None


def metrics(q,k):
    y,p=q.y.to_numpy(float),q[k].to_numpy(float)
    n=y.sum()
    ranks=q[k].rank().to_numpy()
    auc=float((ranks[y==1].sum()-n*(n+1)/2)/(n*(len(y)-n))) if 0<n<len(y) else None
    p=np.clip(p,1e-12,1-1e-12)
    x=np.c_[np.ones(len(p)),np.log(p/(1-p))]
    w=np.zeros(2)
    cal=None
    for _ in range(40):
        v=1/(1+np.exp(-np.clip(x@w,-600,600)))
        grad=x.T@(v-y)
        if np.linalg.norm(grad)<1e-7:
            cal=w.tolist()
            break
        try:
            w-=np.linalg.solve((x.T*(v*(1-v)))@x,grad)
        except np.linalg.LinAlgError:
            break
    return dict(brier=float(np.mean((p-y)**2)),logloss=float(-np.mean(y*np.log(p)+(1-y)*np.log1p(-p))),
                auc=auc,calibration=cal)


def summary(g,my):
    q=g[g.status=="READY"]
    r=dict(issued=len(g),pending=int((g.status=="PENDING").sum()),unknown=int((g.status=="UNKNOWN").sum()),
           mature=len(q),positive=int(q.y.sum()),dates=q.i.nunique(),codes=q.code.nunique(),sectors=q.sector.nunique(),
           years=q.year.nunique(),skill=skill(q),placebo=skill(q,"fake"))
    if not len(q):
        return r
    r.update(base=metrics(q,"base"),plus=metrics(q,"plus"),fake=metrics(q,"placebo"))
    for k in ["year","sector","i"]:
        key=q.groupby(k).size().idxmax()
        r["drop_"+k]=[str(CAL[key].date()) if k=="i" else str(key),skill(q[q[k]!=key])]
        if k!="i":
            r["by_"+k]={str(name):[len(a),skill(a)] for name,a in q.groupby(k)}
    if not my:
        d=daily(q,CAL.get_loc(START),LIMIT)
        assert len(d)==870
        for width in [60,20,120]:
            try:
                r[str(width)]=contrast(d,width)
            except ValueError:
                r[str(width)]=None
        r["support"]=bool(r["dates"]>=100 and min(r["positive"],len(q)-r["positive"])>=100
                          and r["sectors"]>=3 and r["years"]>=3)
    return r


def score(ev,out,phase):
    dev=phase=="dev"
    info=seal(out,phase)
    if not dev:
        seal(out,"dev")
        assert json.loads((out/"power.lock").read_bytes())==[digest(out/"dev.lock"),digest(out/"power.json")]
    f,_=load(ev,out,dev)
    preds=pd.read_parquet(out/(phase+".parquet"))
    assert not {"y","status","close"}&set(preds)
    folds=pd.read_csv(out/(phase+"_folds.csv"),dtype={"code":str})
    ans={}
    for layer,frame in f.groupby("layer"):
        truth=labels(frame,DEV if dev else len(CAL)-1)
        for case in CASES:
            p=preds[(preds.layer==layer)&(preds.case==case)]
            g=p.merge(truth,on=["i","code"],validate="one_to_one")
            assert len(g)==len(p)
            for k,c in [("base","l0"),("plus","l1"),("placebo","fake")]:
                assert g[k].between(0,1).all()
                g[c]=(g.y-g[k])**2
            peer=g[g.code!=MY]
            fail=folds[(folds.case==case)&(folds.layer==layer)&(~folds.eligible)&(folds.code!=MY)]
            key=layer+"_"+case
            if dev:
                ans[key]=power(peer[peer.status=="READY"],fail)
                print(key,ans[key])
            else:
                ans[key]=dict(peer=summary(peer,False),MY=summary(g[g.code==MY],True),
                              failed_peer=len(fail),coverage=[r[2:] for r in info["coverage"] if r[:2]==[layer,case]])
                print(key,[(k,ans[key]["peer"].get(k)) for k in ("mature","skill","placebo","60")])
    if dev:
        save(out/"power.json",ans)
        save(out/"power.lock",[digest(out/"dev.lock"),digest(out/"power.json")])
    else:
        save(out/"diagnostics.json",ans)


if __name__=="__main__":
    if not __debug__ or sys.argv[1] not in ("dev","eval"):
        raise ValueError("use dev or eval with assertions")
    score(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[1])

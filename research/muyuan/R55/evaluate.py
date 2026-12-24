"""Score sealed predictions. Diagnostics do not authorize a formal historical verdict."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from forecast import ARMS, AUX, PRIMARY, load, outcomes, power_seal, seal
from panel import CAL, DEV, LIMIT, MY, START, contrast, digest, metrics, power, save


def skill(q,col="l1"):
    return float(1-q[col].sum()/q.l0.sum()) if len(q) and q.l0.sum()>0 else None


def loss_frame(a,task,dev):
    q = a[a.status=="READY"].copy()
    q["y"] = q[task]
    for arm,key in [("base","l0"),("plus","l1"),("naive","naive"),("fake","fake"),("delay","delay")]:
        if dev and arm in ("fake","delay"):
            continue
        x = q[task+"_"+arm]
        assert np.isfinite(x).all() and x.ge(0).all() and (task=="V" or x.le(1).all())
        q[key] = (x-q.y)**2
    return q


def daily(q):
    assert not q.code.eq(MY).any()
    d = np.zeros((870,3))
    assert LIMIT-CAL.get_loc(START)+1==len(d)
    assert q.i.between(CAL.get_loc(START),LIMIT).all()
    np.add.at(d,q.i.to_numpy()-CAL.get_loc(START),np.c_[np.ones(len(q)),q.l0,q.l1])
    return d


def summary(q,task,my):
    result = dict(n=len(q),skill=skill(q),fake=skill(q,"fake"),delay=skill(q,"delay"),
                  naive_loss=float(q.naive.mean()),mean=float(q.y.mean()))
    for arm in ("base","plus"):
        k = task+"_"+arm
        if task=="V":
            result[arm] = dict(mse=float(((q[k]-q.y)**2).mean()),mae=float((q[k]-q.y).abs().mean()),
                               forecast_mean=float(q[k].mean()))
        else:
            result[arm] = metrics(q,k)
    if task in PRIMARY:
        for k in ("sector","year","i"):
            biggest = q.groupby(k).size().idxmax()
            result["drop_"+k] = [str(CAL[biggest].date()) if k=="i" else str(biggest),skill(q[q[k]!=biggest])]
            if k!="i":
                result["by_"+k] = {str(v):[len(g),skill(g)] for v,g in q.groupby(k)}
    if not my:
        d = daily(q)
        for width in ([60,20,120] if task in PRIMARY else [60]):
            try:
                result[str(width)] = contrast(d,width)
            except ValueError:
                result[str(width)] = None
    return result


def strata(a):
    ready = a[a.status=="READY"].sort_values(["code","year","i"])
    groups = ready.groupby(["code","year"]).E_plus
    high = groups.rank(method="first",ascending=False)<=np.ceil(groups.transform("size")/5)
    def stats(q):
        return dict(n=len(q),event=float(q.E.mean()),v=float(q.V.mean()),up=float(q.up.mean()),
                    down=float(q.down.mean()),both=float((q.up*q.down).mean()),end_up=float(q.U.mean()),
                    continuation=float(q.K.mean()),expected=float(q.E_plus.mean()))
    return dict(all=stats(ready),highest_fifth=stats(ready[high]))


def holm(p):
    assert set(p)=={"H1","H2","H3","H4"}
    adj,prev = {},0.
    for j,k in enumerate(sorted(p,key=p.get)):
        prev = max(prev,min(1.,(4-j)*p[k]))
        adj[k] = prev
    return adj


def evaluate(out,phase):
    dev = phase=="dev"
    if not dev:
        power_seal(out)
    lock = seal(out,phase)
    full = load(out,phase)
    pred = pd.read_parquet(out/(phase+".parquet"))
    folds = pd.read_csv(out/(phase+".csv"),dtype={"code":str})
    report = {}
    for layer,frame in full.groupby("layer"):
        truth = outcomes(frame,DEV if dev else len(CAL)-1)
        table = {}
        for group in ("G","M"):
            sample = pred[(pred.layer==layer)&(pred.block==group)]
            a = sample.merge(truth,on=["i","code"],validate="one_to_one")
            assert len(a)==len(sample)
            fail = folds[(folds.layer==layer)&(folds.block==group)&(~folds.eligible)&(folds.code!=MY)]
            if dev:
                for task in PRIMARY:
                    q = loss_frame(a[a.code!=MY],task,True)
                    val = power(q,fail)
                    print(layer,group,task,val,flush=True)
                    table[group+"_"+task] = val
                continue
            group_result = dict(coverage=[x[2:] for x in lock["coverage"] if x[:2]==[layer,group]],
                                failed_peer_folds=len(fail))
            for my in (False,True):
                b = a[a.code.eq(MY)==my]
                q = b[b.status=="READY"]
                dates,years,sectors = q.i.nunique(),q.year.nunique(),q.sector.nunique()
                result = dict(issued=len(b),pending=int((b.status=="PENDING").sum()),
                              unknown=int((b.status=="UNKNOWN").sum()),ready=len(q),dates=dates,
                              codes=q.code.nunique(),years=years,sectors=sectors,events=int(q.E.sum()),
                              support=bool(dates>=100 and years>=3 and sectors>=3 and min(q.E.sum(),len(q)-q.E.sum())>=100),
                              strata=strata(b))
                for task in PRIMARY+AUX:
                    result[task] = summary(loss_frame(b,task,False),task,my)
                group_result["MY" if my else "peer"] = result
                print(layer,group,my,len(q),[round(result[t]["skill"]*100,5) for t in PRIMARY+AUX],flush=True)
            table[group] = group_result
        if not dev:
            for width in ("60","20","120"):
                p = {}
                for j,(block,task) in enumerate([("G","V"),("G","E"),("M","V"),("M","E")],1):
                    info = table[block]["peer"][task][width]
                    p[f"H{j}"] = info["diagnostic_p"] if info else 1.
                table["diagnostic_holm_"+width] = holm(p)
        report[layer] = table
    if dev:
        save(out/"power.json",report)
        save(out/"power.lock",[digest(out/"dev.lock"),digest(out/"power.json")])
    else:
        report["formal"] = dict(state="DRAFT_NOT_LOCKED",T_lock=None,new_oos=0,
            STRICT="INCONCLUSIVE",PUBLIC_RECONSTRUCTION="NOT_RUN",
            holm_placeholders=holm({f"H{k}":1. for k in range(1,5)}))
        save(out/"results.json",report)


if __name__=="__main__":
    if not __debug__ or sys.argv[2] not in ("dev","eval"):
        raise RuntimeError("expected dev or eval with assertions")
    evaluate(Path(sys.argv[1]),sys.argv[2])

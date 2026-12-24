"""Sealed historical evaluation. No forecast feature ever receives a peer outcome."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from source61 import CAL,LAYERS,MY,PREV,TARGETS,digest,read,save
from alarm61 import ARMS,data,match,timeline
from stats61 import inference,series
from score57 import coverage

LEFT,RIGHT = CAL.searchsorted(["2024-10-01","2024-12-01"])


def paired(a,b):
    x,y = np.asarray(a),np.asarray(b)
    same = (x>0)&(y>0)
    return dict(n=len(a),hit2=int((x>0).sum()),hit4=int((y>0).sum()),
                unique2=int(((x>0)&(y==0)).sum()),unique4=int(((x==0)&(y>0)).sum()),
                both=int(same.sum()),delta=float(np.mean(y>0)-np.mean(x>0)) if len(x) else None,
                earlier=int((same&(y>x)).sum()),later=int((same&(y<x)).sum()),
                paired_median=float(np.median((y-x)[same])) if same.any() else None,
                all_mean=float((y-x).mean()) if len(x) else None)


def describe(e,log,days,b,spent=None):
    result = paired(e["M2_"+b],e["M4_"+b])
    for arm in (ARMS if b!="equal" else ["M2","M4"]):
        lead = e[arm+"_"+b]
        hit = int((lead>0).sum())
        if spent is None:
            sub = log[(log.budget==int(b))&(log.arm==arm)]
            n = int(sub.ready.sum())
            issued = len(sub)
            assert hit==(sub.event>0).sum()
        else:
            n,issued = spent+hit,None
        result[arm] = dict(issued=issued,alerts=n,hits=hit,miss=len(e)-hit,false=n-hit,
                           precision=hit/n if n else None,recall=hit/len(e) if len(e) else None,
                           false242=242*(n-hit)/days if days else None,
                           lead=float(lead[lead>0].median()) if hit else None,
                           recall3=float((lead>=3).mean()) if len(e) else None,
                           recall5=float((lead>=5).mean()) if len(e) else None)
    return result


def slices(e):
    def take(u):
        a,b = u.M2_8,u.M4_8
        s = paired(a,b)
        s["dates"] = u.i.nunique()
        s["date_equal"] = float(((b>0).astype(float)-(a>0)).groupby(u.i).mean().mean()) if len(u) else None
        s["hits3"] = int((u.M3_8>0).sum())
        return s
    r = dict(all=take(e))
    for k in ("sector","year","kind","market","joint"):
        r[k] = {str(v):take(h) for v,h in e.groupby(k)}
        if k in ("sector","year"):
            r["without_"+k] = {str(v):take(e[e[k]!=v]) for v in e[k].unique()}
    for name,test in [("oct_nov",e.i.between(LEFT,RIGHT-1)),("without_window",~e.i.between(LEFT,RIGHT-1)),
                      ("without_overlap",(e.ref+10<LEFT)|(e.ref>=RIGHT)),
                      ("stress",e.rankM>=.8),("normal",e.rankM<.8)]:
        r[name] = take(e[test])
    return r


def brier(q,t):
    loss = {k:float(((q[t]-q[k+"_"+t])**2).mean()) for k in ARMS}
    return dict(loss=loss,skill=1-loss["M4"]/loss["M2"],vs3=1-loss["M4"]/loss["M3"],
                fake=1-loss["f4"]/loss["M3"],delay=1-loss["d4"]/loss["M3"])


def primary(a,t,event,support,pwr):
    def metric(s):
        if not len(s):
            return None
        return paired(s.M2_8,s.M4_8)["delta"] if event else brier(s,t)["skill"]
    z = series(a,t,event,False)
    x = {str(w):inference(z,event,w) for w in (20,60,120)}
    x.update(effect=metric(a),support=bool(support),powered=(pwr["power"] or 0)>=.8)
    for k in ("i","sector","year"):
        value = a.groupby(k).size().idxmax()
        x["drop_"+k] = metric(a[a[k]!=value])
        if k!="i" and not event:
            x[k] = {str(v):metric(s) for v,s in a.groupby(k)}
            x["without_"+k] = {str(v):metric(a[a[k]!=v]) for v in a[k].unique()}
    if not event:
        for key,mask in [("stress",a.rankM>=.8),("normal",a.rankM<.8),
                         ("oct_nov",a.i.between(LEFT,RIGHT-1)),("without_overlap",(a.i+10<LEFT)|(a.i>=RIGHT))]:
            x[key] = metric(a[mask])
    return x


def adjust(primary,old):
    for w in ("20","60","120"):
        both = {**old,**primary}
        assert len(both)==24
        raw = {k:a[w]["diagnostic_p"] if a[w] else 1. for k,a in both.items()}
        last = 0.
        for j,k in enumerate(sorted(raw,key=raw.get)):
            last = max(last,min(1.,(24-j)*raw[k]))
            if k in primary:
                primary[k]["holm"+w] = last


def run(ev,out):
    assert read(out/"power.lock")==[digest(out/"inputs.lock"),digest(out/"power.json")]
    assert digest(out/"peers.parquet")==read(out/"inputs.lock")["peers"]
    peers = pd.read_parquet(out/"peers.parquet")
    pwr = read(out/"power.json")
    old = read(PREV.parent/"results.json")
    diag = read(PREV.parent/"diagnostics.json")
    results,groups,events,logs = {},{},[],[]
    for layer,f,p in data(ev,out,False):
        for my in (False,True):
            key = layer+("_MY" if my else "")
            a = p[p.code.eq(MY)==my]
            q = a[a.status=="READY"]
            cov = coverage(a)
            assert cov["ready"]==old[key]["coverage"]["ready"]
            r = dict(coverage=cov)
            groups[key] = {}
            tests = {}
            for t in TARGETS:
                e,l,days = timeline(f,a,t,False)
                prior = diag[key][t]["events"]
                assert days==prior["days"] and len(e)==prior["observable"]
                picked = peers[(peers.layer==layer)&(peers.target==t)]
                e = e.merge(picked[["i","code","kind","rate"]],how="left",on=["i","code"],validate="one_to_one")
                e["kind"] = e.kind.fillna("unknown")
                e["market"] = np.select([e.rate.isna(),e.rate>=.1],["unknown","broad"],default="other")
                e["joint"] = e.kind+"_"+e.market
                spent = match(e,l)
                d = {str(b):describe(e,l,days,str(b)) for b in (4,8,12)}
                d.update(equal=describe(e,l,days,"equal",spent),days=days,brier=brier(q,t))
                r[t] = d
                groups[key][t] = slices(e)
                events.append(e.assign(layer=layer,target=t))
                logs.append(l.assign(layer=layer,target=t))
                if not my:
                    ok = cov["support"] and min(q[t].sum(),len(q)-q[t].sum())>=100
                    extra = len(e)>=100 and e.sector.nunique()>=3 and e.year.nunique()>=3
                    for tag,u,event in [("Brier",q,False),("recall",e,True)]:
                        name = tag+"_"+t
                        tests[name] = primary(u,t,event,ok and (not event or extra),pwr[layer][name])
            if not my:
                adjust(tests,old[layer]["contrasts"])
                r["tests"] = tests
            results[key] = r
            print(key,[(t,r[t]["8"]["n"],r[t]["8"]["delta"]) for t in TARGETS],flush=True)
    results["formal"] = dict(STRICT="INCONCLUSIVE",PUBLIC_RECONSTRUCTION="NOT_RUN",
                             T_lock=None,state="DRAFT_NOT_LOCKED",new_oos=0,
                             p={k:1. for k in results[LAYERS[0]]["tests"]})
    for name,x in [("events",events),("alarms",logs)]:
        pd.concat(x,ignore_index=True).to_parquet(out/(name+".parquet"),index=False)
    save(out/"results.json",results)
    save(out/"groups.json",groups)
    save(out/"eval.lock",{k:digest(out/k) for k in ["power.lock","results.json","groups.json",
                                                    "alarms.parquet","events.parquet"]})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(*map(Path,sys.argv[1:]))

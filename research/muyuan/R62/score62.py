"""Evaluate prior-locked decisions, keeping alarm and label ledgers separate."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from inputs62 import LAYERS,MY,PRIOR as PREV,TARGETS,digest,read,save
from fit62 import ARMS,check_dev,joined,seal
from power62 import PAIRS,rename,timeline
from alarm61 import match
from score61 import paired,slices,LEFT,RIGHT
from stats61 import series,inference
from score57 import coverage


def primary(a,t,event,support,pwr):
    def metric(s):
        if not len(s):
            return None
        return paired(s.M2_8,s.M4_8)["delta"] if event else float(1-((s[t]-s["M4_"+t])**2).sum()/((s[t]-s["M2_"+t])**2).sum())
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


def holm(tests,layer):
    older = read(PREV.parent.parent.parent/"R60/report/results.json")[layer]["contrasts"]
    prior = read(PREV.parent/"results.json")[layer]["tests"]
    family = {**older,**prior,**tests}
    assert len(family)==32
    for w in ("20","60","120"):
        raw = {k:a[w]["diagnostic_p"] if a[w] else 1. for k,a in family.items()}
        bound = 0.
        for j,k in enumerate(sorted(raw,key=raw.get)):
            bound = max(bound,min(1.,(32-j)*raw[k]))
            if k in tests:
                tests[k]["holm"+w] = bound


def details(e,log,days,b):
    table = {}
    for name in ARMS:
        lead = e[name+"_"+str(b)]
        use = log[(log.budget==b)&(log.arm==name)]
        n,hit = int(use.ready.sum()),int((lead>0).sum())
        assert hit==(use.event>0).sum()
        table[name] = dict(issued=len(use),alerts=n,hits=hit,false=n-hit,miss=len(e)-hit,
                           precision=hit/n if n else None,recall=hit/len(e) if len(e) else None,
                           lead=float(lead[lead>0].median()) if hit else None,
                           false242=242*(n-hit)/days if days else None,
                           recall3=float((lead>=3).mean()),recall5=float((lead>=5).mean()))
    for name,(k,v) in PAIRS.items():
        table[name] = paired(e[k+"_"+str(b)],e[v+"_"+str(b)])
    return table


def exact(e,log,pair):
    z = rename(e,pair,"8").copy()
    x = log[log.arm.isin(pair)].copy()
    x["arm"] = x.arm.map(dict(zip(pair,("M2","M4"))))
    b = match(z,x)
    return dict(false=b,**paired(z.M2_equal,z.M4_equal))


def stratify(e,pair):
    z = rename(e,pair,"8")
    z["M3_8"] = z.J_8
    sections = slices(z)
    def keep(a):
        return [a[k] for k in ("n","dates","hit2","hit4","delta","date_equal","paired_median","all_mean")]
    return {k:(keep(v) if "n" in v else {s:keep(x) for s,x in v.items()}) for k,v in sections.items()}


def evaluate(ev,out):
    check_dev(out)
    pwr = read(out/"power.json")
    prev = ev/"R61/v1"
    assert digest(prev/"peers.parquet")==read(PREV)["peers"]
    peers = pd.read_parquet(prev/"peers.parquet")
    r,g,logs,onsets = {},{},[],[]
    for layer,src,rows,lock in joined(out,"eval"):
        for my in (False,True):
            key = layer+("_MY" if my else "")
            a = rows[rows.code.eq(MY)==my]
            q = a[a.status=="READY"]
            cov = coverage(a)
            prior = next(v for v in lock["flow"] if v[:2]==[layer,my])
            cov.update(risk=prior[2],r60=prior[3],common=prior[4])
            tests = {}
            r[key] = dict(coverage=cov)
            g[key] = {}
            for t in TARGETS:
                e,l,days = timeline(src,a,t,False)
                ref = peers[(peers.layer==layer)&(peers.target==t)]
                e = e.merge(ref[["i","code","kind","rate"]],on=["i","code"],how="left",validate="one_to_one")
                e["kind"] = e.kind.fillna("unknown")
                e["market"] = np.select([e.rate.isna(),e.rate>=.1],["unknown","broad"],default="other")
                e["joint"] = e.kind+"_"+e.market
                logs.append(l.assign(layer=layer,target=t))
                onsets.append(e.assign(layer=layer,target=t))
                d = {str(b):details(e,l,days,b) for b in [4,8,12]}
                d.update(days=days,n=len(e),rate=float(q[t].mean()),positives=int(q[t].sum()),
                         loss={k:float(((q[t]-q[k+"_"+t])**2).mean()) for k in ARMS},
                         mean={k:float(q[k+"_"+t].mean()) for k in ARMS})
                d["equal"] = {k:exact(e,l,pair) for k,pair in PAIRS.items()}
                r[key][t] = d
                g[key][t] = {k:stratify(e,pair) for k,pair in PAIRS.items()}
                if my:
                    continue
                ok = cov["support"] and min(q[t].sum(),len(q)-q[t].sum())>=100
                extra = len(e)>=100 and e.sector.nunique()>=3 and e.year.nunique()>=3
                for k,pair in PAIRS.items():
                    for kind,frame,tag,flag in [("Brier",q,t,False),("recall",e,"8",True)]:
                        name = k+"_"+kind+"_"+t
                        tests[name] = primary(rename(frame,pair,tag),t,flag,
                            ok and (not flag or extra),pwr[layer][name])
            if not my:
                holm(tests,layer)
                r[key]["tests"] = tests
            print(key,cov["ready"],[(t,r[key][t]["n"]) for t in TARGETS],flush=True)
    r["formal"] = dict(STRICT="INCONCLUSIVE",PUBLIC_RECONSTRUCTION="NOT_RUN",T_lock=None,
                       state="DRAFT_NOT_LOCKED",new_oos=0,p={k:1. for k in r[LAYERS[0]]["tests"]})
    for x,k in [(logs,"alarms"),(onsets,"events")]:
        pd.concat(x,ignore_index=True).to_parquet(out/(k+".parquet"),index=False)
    save(out/"results.json",r)
    save(out/"groups.json",g)
    save(out/"score.lock",{k:digest(out/k) for k in [
        "eval.lock","results.json","groups.json","alarms.parquet","events.parquet"]})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    evaluate(*map(Path,sys.argv[1:]))

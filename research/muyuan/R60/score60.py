"""Score only after dev, power and evaluation forecasts are sealed."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from inputs60 import CAL, FIXED, REVISED, TARGETS, blocks, save
from power60 import comparisons, joined, paired
from events60 import diagnose
from train56 import check_dev
from score56 import daily, skill
from score57 import coverage
from data56 import contrast


def holm(raw):
    assert len(raw)==20
    bound = 0.
    result = {}
    for i,k in enumerate(sorted(raw,key=raw.get)):
        bound = max(bound,min(1.,(len(raw)-i)*raw[k]))
        result[k] = bound
    return result


def detail(a):
    result = {}
    for key in ["i","year","sector"]:
        biggest = a.groupby(key).size().idxmax()
        result["drop_"+key] = skill(a[a[key]!=biggest])
        if key!="i":
            result[key] = {str(v):[len(g),skill(g)] for v,g in a.groupby(key)}
    result["without_year"] = {str(y):skill(a[a.year!=y]) for y in sorted(a.year.unique())}
    left,right = CAL.searchsorted(["2024-10-01","2024-12-01"])
    for name,mask in [("stress",a.rankM>=.8),("normal",a.rankM<.8),
                      ("oct_nov",a.i.between(left,right-1)),
                      ("without_overlap",(a.i+10<left)|(a.i>=right))]:
        result[name] = [int(mask.sum()),skill(a[mask])]
    return result


def effect(q,t,base,plus,primary):
    a = paired(q,t,base,plus)
    d = dict(skill=skill(a))
    for tag,name in [("f","fake"),("d","delay")]:
        j = plus[-1]
        old,new = (base,tag+j) if plus[0]=="M" else (tag+base,tag+plus)
        d[name] = skill(paired(q,t,old,new))
    if primary:
        d.update(detail(a))
        series = daily(a,False)
        for w in (20,60,120):
            try:
                d[str(w)] = contrast(series,w)
            except ValueError:
                d[str(w)] = None
    return d


def run(out):
    check_dev(out)
    power = json.loads((out/"power.json").read_bytes())
    result,scores,groups = {},{},{}
    for layer,my,f,rows,missed,flow in joined(out,"eval"):
        key = layer+("_MY" if my else "")
        full = layer in (FIXED,REVISED)
        main = full and not my
        q = rows[rows.status=="READY"]
        flow.update(coverage(rows))
        flow["through"] = str(CAL[int(q.i.max())].date())
        flow["annual"] = {str(y):[len(g),g.code.nunique(),g.sector.nunique()] for y,g in q.groupby("year")}
        pairs = comparisons(layer)
        r = dict(coverage=flow,contrasts={})
        scores[key] = {}
        for t in TARGETS:
            stats = diagnose(f,rows,t,["M0",*pairs])
            scores[key][t] = stats
            if full:
                stats["conditional"] = {str(j):skill(paired(q,t,"omit"+str(j),"M6")) for j in blocks(layer)}
            n = stats["positives"]
            for k,b in pairs.items():
                label = k+"_"+t
                d = effect(q,t,b,k,main)
                if main:
                    d["support"] = bool(flow["support"] and min(n,len(q)-n)>=100 and not len(missed))
                    d["powered"] = (power[layer][label]["power"] or 0)>=.8
                r["contrasts"][label] = d
        if main:
            for w in ("20","60","120"):
                adjusted = holm({k:v[w]["diagnostic_p"] if v[w] else 1.
                                 for k,v in r["contrasts"].items()})
                for k,v in r["contrasts"].items():
                    v["holm"+w] = adjusted[k]
            groups[key] = {k:{z:v.pop(z) for z in ("year","sector","without_year","stress","normal",
                                                  "oct_nov","without_overlap")}
                           for k,v in r["contrasts"].items()}
        result[key] = r
        print(key,flow,flush=True)
    result["formal"] = dict(STRICT="INCONCLUSIVE",PUBLIC_RECONSTRUCTION="NOT_RUN",
                            state="DRAFT_NOT_LOCKED",T_lock=None,new_oos=0,
                            holm=holm({k:1. for k in result[FIXED]["contrasts"]}))
    save(out/"results.json",result)
    save(out/"diagnostics.json",scores)
    save(out/"groups.json",groups)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(Path(sys.argv[1]))

"""Public aggregate summaries. Score every arm on identical mature rows."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from loss59 import (ARMS, CAL, EVENTS, EXT, H, LAYERS, MY, TARGET, join, loss, save, verify)
from features59 import BRIDGE, START
from data56 import contrast
from fit57 import in_window
from score57 import adjust, coverage, daily, skill


def effect(g,t,held=False):
    q = loss(g,t)
    r = dict(n=len(q),base=float(q.l0.mean()),plus=float(q.l1.mean()),skill=skill(q))
    for k in ["fake","delay","prior"]:
        r[k] = float(1-q[k+"_loss_"+t].sum()/q.l0.sum()) if q.l0.sum()>0 else None
    if t in EVENTS:
        r["events"] = int(q[t].sum())
        r["classes"] = min(r["events"],len(q)-r["events"])>=100
    if held:
        return r
    for k in ("year","sector","i"):
        biggest = q.groupby(k).size().idxmax()
        r["drop_"+k] = [str(CAL[biggest].date()) if k=="i" else str(biggest),skill(q[q[k]!=biggest])]
        if k!="i":
            r[k] = {str(v):[len(a),skill(a),skill(q[q[k]!=v])] for v,a in q.groupby(k)}
    for k,mask in {"stress":q.rankM>=.8,"normal":q.rankM<.8,"window":in_window(q.i),
                   "clean":~in_window(q.i,10),"post":q.year>=2025}.items():
        sub = q[mask]
        r[k] = [len(sub),skill(sub)]
    for w in (20,60,120):
        try:
            r[str(w)] = contrast(daily(q,False),w)
        except ValueError:
            r[str(w)] = None
    return r


def interval(q,k):
    y,lo,hi = q.V,q[k+"_lo"],q[k+"_hi"]
    return dict(coverage=float(((lo<=y)&(y<=hi)).mean()),width=float((hi-lo).mean()),
                low=float((y<lo).mean()),high=float((y>hi).mean()),
                excess=float((y-hi).clip(lower=0).mean()),upper=float(hi.mean()),
                lower=float(lo.mean()),actual=float(y.mean()),
                crps=float(q[k+"_loss_crps"].mean()),score=float(q[k+"_loss_interval"].mean()))


def probabilities(q,t,k,detail):
    p = q[k+"_"+t]
    r = dict(n=len(q),actual=float(q[t].mean()),pred=float(p.mean()),
             brier=float(q[k+"_loss_"+t].mean()))
    if t=="burst":
        implied = q[k+"_implied"]
        r.update(implied=float(implied.mean()),implied_brier=float(((implied-q[t])**2).mean()))
    if detail:
        order = q.sort_values([k+"_"+t,"i","code"])
        g = order.groupby((5*np.arange(len(order)))//len(order))
        r["bins"] = [[len(v),float(v[k+"_"+t].mean()),float(v[t].mean())] for _,v in g]
    return r


def calibration(q):
    assert len(q)
    out = {}
    for key,a in [("all",q),("stress",q[q.rankM>=.8]),("normal",q[q.rankM<.8])]:
        if not len(a):
            continue
        arms = ["base","plus","prior"]
        out[key] = dict(n=len(a),days=a.i.nunique(),
                        interval={k:interval(a,k) for k in arms},
                        probability={t:{k:probabilities(a,t,k,key=="all" and k!="prior") for k in arms}
                                     for t in EVENTS})
    out["years"] = {str(y):{k:interval(g,k) for k in ["base","plus"]} for y,g in q.groupby("year")}
    return out


def run(out):
    info = verify(out,"eval")
    folds = pd.read_csv(out/"eval.csv")
    result,diag = {},{}
    for layer in LAYERS:
        a,all_rows = join(out,"eval",layer)
        q = all_rows[all_rows.code!=MY]
        m = all_rows[all_rows.code==MY]
        r = dict(coverage=[z[1:] for z in info["flow"] if z[0]==layer],
                 peer=coverage(a[a.code!=MY]),failed=int(((folds.layer==layer)&(~folds.ok)).sum()))
        diag[layer] = calibration(q)
        if len(m):
            r["my"] = coverage(a[a.code==MY])
            r["holdout"] = {h:effect(m,t,True) for h,t in zip(H,TARGET)}
            diag[layer]["holdout"] = calibration(m)
        if layer==EXT:
            r["mature_by_year"] = {str(y):[len(g),g.code.nunique(),g.sector.nunique()]
                                    for y,g in q.groupby("year")}
            r["sector_span"] = {str(v):[len(g),g.code.nunique(),g.i.nunique()]
                                for v,g in q.groupby("sector")}
        for h,t in zip(H,TARGET):
            r[h] = effect(q,t)
        for w in ("20","60","120"):
            r["holm"+w] = adjust({h:r[h][w]["diagnostic_p"] if r[h][w] else 1. for h in H})
        print(layer,r["peer"],[r[h]["skill"] for h in H],r["holm60"],flush=True)
        result[layer] = r
    result["formal"] = dict(STRICT="INCONCLUSIVE",PUBLIC_RECONSTRUCTION="NOT_RUN",
                            state="DRAFT_NOT_LOCKED",T_lock=None,new_oos=0,
                            placeholders=adjust({h:1. for h in H}))
    save(out/"results.json",result)
    save(out/"calibration.json",diag)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(Path(sys.argv[1]))

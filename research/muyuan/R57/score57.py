"""Independent scoring process. Both proxy layers are diagnostic only."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from fit57 import (CAL, DEV, H, KEY, LAYERS, MY, check_dev, digest, in_window,
                   load, old_outcomes, save, seal)
from data56 import contrast
from score56 import daily, power, skill


def read(out,style):
    if style!="dev":
        check_dev(out)
    meta = seal(out,style)
    assert style=="dev" or meta["power"]==digest(out/"power.lock")
    return pd.read_parquet(out/(style+".parquet"))


def scored(out,style):
    dev = style=="dev"
    p = read(out,style)
    f = load(out,dev)
    y = old_outcomes(f[f.layer==LAYERS[0]],DEV if dev else len(CAL)-1)
    # Same R34 close, but the risk eligibility flag can differ by layer.
    ys = [y.assign(layer=LAYERS[0]),old_outcomes(f[f.layer==LAYERS[1]],
          DEV if dev else len(CAL)-1).assign(layer=LAYERS[1])]
    a = p.merge(pd.concat(ys),on=["layer",*KEY],validate="one_to_one")
    assert len(a)==len(p)
    return a


def loss(g,h):
    return g.assign(l0=(g.V-g[h+"_base"])**2,l1=(g.V-g[h+"_plus"])**2)


def adjust(raw):
    assert set(raw)==set(H)
    last = 0.
    out = {}
    for rank,k in enumerate(sorted(raw,key=raw.get)):
        last = max(last,min(1.,(len(raw)-rank)*raw[k]))
        out[k] = last
    return out


def coverage(a):
    q = a[a.status=="READY"]
    n = int(q.E.sum())
    return dict(issued=len(a),ready=len(q),pending=int((a.status=="PENDING").sum()),
                unknown=int((a.status=="UNKNOWN").sum()),dates=q.i.nunique(),codes=q.code.nunique(),
                sectors=q.sector.nunique(),years=q.year.nunique(),events=n,
                support=bool(q.i.nunique()>=100 and min(n,len(q)-n)>=100 and q.sector.nunique()>=3
                             and q.year.nunique()>=3))


def slices(q,h):
    def part(g):
        return dict(n=len(g),skill=skill(g),contribution=float((g.l0-g.l1).sum()/q.l0.sum()),
                    actual=float(g.V.mean()),base_bias=float((g[h+"_base"]-g.V).mean()),
                    plus_bias=float((g[h+"_plus"]-g.V).mean()))
    z = in_window(q.i)
    delta = (q.l0-q.l1).groupby(q.i).sum()/q.l0.sum()
    r = dict(inside=part(q[z]),outside=part(q[~z]),post=part(q[q.year>=2025]),
             no_overlap=part(q[~in_window(q.i,10)]))
    for k in ("year","sector","i"):
        largest = q.groupby(k).size().idxmax()
        key = str(CAL[largest].date()) if k=="i" else str(largest)
        r["drop_"+k] = [key,skill(q[q[k]!=largest])]
        if k!="i":
            r[k] = {str(v):[len(g),skill(g),skill(q[q[k]!=v])] for v,g in q.groupby(k)}
    r["months"] = {v:[len(g),skill(g),float((g.l0-g.l1).sum()/q.l0.sum())]
                   for v,g in q.groupby(CAL[q.i].strftime("%Y-%m"))}
    r["extremes"] = {str(CAL[k].date()):float(delta[k]) for k in (delta.idxmin(),delta.idxmax())}
    return r


def evaluate(out,phase):
    dev = phase=="dev"
    a = scored(out,phase)
    folds = pd.read_csv(out/(phase+".csv"),dtype={"code":str})
    meta = seal(out,phase)
    result = {}
    for layer in LAYERS:
        allrows = a[a.layer==layer]
        peer = allrows[allrows.code!=MY]
        my = allrows[allrows.code==MY]
        q,m = peer[peer.status=="READY"],my[my.status=="READY"]
        fail = folds[(folds.layer==layer)&(~folds.eligible)&(folds.code!=MY)]
        table = {}
        if dev:
            for h in H:
                # R56 power uses the same six-test family and clock.
                table[h] = power(loss(q,h),fail)
            print(layer,[v["power"] for v in table.values()])
        else:
            table.update(peer=coverage(peer),MY=coverage(my),failed=len(fail),
                         coverage=[z[1:] for z in meta["coverage"] if z[0]==layer])
            for h in H:
                g = loss(q,h)
                s = dict(skill=skill(g),my=skill(loss(m,h)),base=float(g.l0.mean()),plus=float(g.l1.mean()),
                         mean=float(g.V.mean()),mae_base=float((g.V-g[h+"_base"]).abs().mean()),
                         mae_plus=float((g.V-g[h+"_plus"]).abs().mean()))
                for k in ("fake","delay"):
                    s[k] = float(1-((g.V-g[h+"_"+k])**2).sum()/g.l0.sum())
                s.update(slices(g,h))
                for width in (60,20,120):
                    try:
                        s[str(width)] = contrast(daily(g,False),width)
                    except ValueError:
                        s[str(width)] = None
                table[h] = s
            for w in ("60","20","120"):
                table["holm"+w] = adjust({h:table[h][w]["diagnostic_p"] if table[h][w] else 1 for h in H})
            print(layer,table["peer"],[table[h]["skill"] for h in H])
        result[layer] = table
    if dev:
        save(out/"power.json",result)
        save(out/"power.lock",[digest(out/"dev.lock"),digest(out/"power.json")])
    else:
        result["formal"] = dict(STRICT="INCONCLUSIVE",PUBLIC_RECONSTRUCTION="NOT_RUN",
                                state="DRAFT_NOT_LOCKED",T_lock=None,new_oos=0,
                                placeholders=adjust({h:1. for h in H}))
        save(out/"results.json",result)


if __name__=="__main__":
    if not __debug__ or sys.argv[2] not in ("dev","eval"):
        raise RuntimeError("use dev or eval with assertions")
    evaluate(Path(sys.argv[1]),sys.argv[2])

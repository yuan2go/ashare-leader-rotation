"""Descriptive calibration and pre-specified same-key benchmark comparisons."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from score58 import KEY, LAYERS, MY, coverage, join, save
from fit58 import BENCH, MINUTE
from fit57 import in_window


def measure(x,y):
    e = x-y
    return dict(mean=float(x.mean()),bias=float(e.mean()),mae=float(abs(e).mean()),
                over_freq=float((e>0).mean()),under_freq=float((e<0).mean()),
                high=float(e.clip(lower=0).pow(2).mean()),low=float(e.clip(upper=0).pow(2).mean()),
                mse=float(e.pow(2).mean()))


def compare(q,models):
    report = dict(n=len(q),days=q.i.nunique(),actual=float(q.V.mean()),
                  recent=float(q.rv5.mean()),long=float(q.rv60.mean()),
                  below_recent=float((q.V<q.rv5).mean()))
    for k in models:
        report[k] = measure(q[k],q.V)
    sides = list(zip(["over","under"],[q.Z>q.V,q.Z<q.V]))
    report["switch"] = {k+"_"+v:int((mask&flag).sum()) for k,mask in sides
                        for v,flag in [("over",q.RDC>q.V),("under",q.RDC<q.V)]}
    return report


def bins(g):
    # Retrospective reliability plot data. Never used to screen or train.
    a = g.sort_values(["year","Z","i","code"]).copy()
    ix = a.groupby("year").cumcount()
    a["bin"] = ((5*ix)//a.groupby("year").Z.transform("size")).astype(int)
    return [dict(n=len(q),actual=float(q.V.mean()),base=float(q.Z.mean()),plus=float(q.RDC.mean()))
            for _,q in a.groupby("bin")]


def evaluate(out):
    main,_ = join(out,"eval")
    minute,_ = join(out,"minute")
    assert len(main.merge(minute[["layer",*KEY]],on=["layer",*KEY],validate="one_to_one"))==len(minute)
    clock = pd.read_parquet(out/"market.parquet")
    folds = pd.read_csv(out/"minute.csv")
    assert folds.eligible.all()
    results = {}
    for l in LAYERS:
        def pool(a):
            return a[(a.layer==l)&(a.code!=MY)]
        peer = pool(main)
        q = peer[peer.status=="READY"].copy()
        x = pool(minute)
        s = x[x.status=="READY"]
        my = main[(main.layer==l)&(main.code==MY)&(main.status=="READY")]
        stressful = q.rankM>=.8
        market = clock.market5/clock.market60
        gap = q.rv5/q.rv60-market.reindex(q.i).to_numpy()
        high = q.rv5>q.rv60
        extreme = q[stressful]
        t = dict(minute=coverage(x),minute_extreme=coverage(x[x.rankM>=.8]),
                 all=compare(q,BENCH),normal=compare(q[~stressful],BENCH),stress=compare(extreme,BENCH),
                 minute_all=compare(s,MINUTE),minute_stress=compare(s[s.rankM>=.8],MINUTE),
                 my=compare(my,BENCH),my_stress=compare(my[my.rankM>=.8],BENCH),
                 bins_all=bins(q),bins_stress=bins(extreme))
        for label,keep in {"up":q.market_sum>0,"down":q.market_sum<=0,"top10":q.rankM>=.9,
                           "slower":gap<0,"faster":gap>=0,"hot":high,"cool":~high,
                           "window":in_window(q.i),"clean":~in_window(q.i,10)}.items():
            part = q[stressful&keep]
            t[label] = compare(part,BENCH) if len(part) else {"n":0}
        for name,mask in [("all_hot",high),("all_cool",~high)]:
            t[name] = compare(q[mask],BENCH)
        results[l] = t
        print(l,len(s),t["stress"]["Z"],t["stress"]["RDC"])
    save(out/"diagnostics.json",results)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    evaluate(Path(sys.argv[1]))

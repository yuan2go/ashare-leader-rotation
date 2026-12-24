"""Independent price paths, resampling, ranking and alarm matching checks."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from inputs60 import (BRIDGE,CAL,EXT,FIXED,KEY,LAYERS,LIMIT,MY,POOL,REVISED,START,TARGETS,
                      blocks,digest,panel,save,verify)
from data56 import logistic,raw_prices
from check59 import bootstrap,independent_labels,near,weights
from power60 import comparisons
from train56 import check_dev,seal


def confirm_alarms(price,rows,t,summary):
    """Roll trigger sums. Match the first event by scanning forward from each alarm."""
    base = price.rolling(11).max() if t=="dd" else price.shift(1)
    ratio = price/base
    flags = (ratio<=(.9 if t=="dd" else .95)).astype(float).where(ratio.notna())
    onset = (flags.eq(1)&flags.rolling(11).sum().eq(1))
    onset = onset[onset.index>=CAL.get_loc(START)]
    near(onset.sum().sum(),summary["events"]["first"])
    tab = summary["models"]
    names = ["rv20" if k=="HV20" else k+"_"+t for k in tab]
    leads = [[] for _ in names]
    issued = np.zeros(len(names))
    scored = issued.copy()
    observable = exposure = 0
    for code,a in rows.sort_values("i").groupby("code"):
        hits = onset.index[onset[code]].to_numpy()
        c = price[code].to_numpy()
        times = a.i.to_numpy()
        p = a[names].to_numpy()
        if len(p)<=60:
            continue
        # Linear percentile via the two adjacent order statistics on past predictions.
        last = np.full(len(names),-100)
        ready = a.ready.to_numpy()
        exposed = set()
        past = np.full((len(p),len(names)),np.nan)
        for k in range(60,min(len(p),120)):
            x = np.sort(p[:k],axis=0)
            j = int((k-1)*.8)
            past[k] = x[j]+((k-1)*.8-j)*(x[j+1]-x[j])
        if len(p)>120:
            w = np.lib.stride_tricks.sliding_window_view(p[:-1],120,axis=0)
            u = np.partition(w,[95,96],axis=-1)
            past[120:] = u[:,:,95]+(119*.8-95)*(u[:,:,96]-u[:,:,95])
        exceed = p>past
        for k in range(60,len(p)):
            i = times[k]
            active = exceed[k]&(last<=i-10)
            last[active] = i
            issued += active
            if not ready[k]:
                continue
            scored += active
            exposure += 1
            j = np.searchsorted(hits,i,side="right")
            if j==len(hits) or hits[j]>i+10:
                continue
            h = hits[j]
            if t=="dd" and c[h]/max(c[i:h+1])>.9:
                continue
            exposed.add(h)
            for col in np.flatnonzero(active):
                leads[col].append(h-i)
        observable += len(exposed)
    near([observable,exposure],[summary["events"]["observable"],summary["events"]["days"]])
    for j,record in enumerate(tab.values()):
        near([issued[j],scored[j],len(leads[j])],[record["issued"],record["alerts"],record["hits"]])
        if leads[j]:
            near(np.median(leads[j]),record["lead"])
    return len(names)


def confirm_auc(q,t,tab,by,metric):
    names = ["rv20" if k=="HV20" else k+"_"+t for k in tab]
    ratios = []
    for _,g in q.groupby(by):
        x = g[names].to_numpy()
        y = g[t].to_numpy(bool)
        if y.any() and not y.all():
            a,b = x[y],x[~y]
            wins = (a[:,None,:]>b).sum((0,1))+.5*(a[:,None,:]==b).sum((0,1))
            ratios.append(wins/(len(a)*len(b)))
    if ratios:
        near(np.mean(ratios,0),[r[metric] for r in tab.values()])
        return len(names)
    assert all(r[metric] is None for r in tab.values())
    return 0


def check_fold(out,layer,rows,labels):
    # First annual fold. Rebuild the exclusion set and use the R54 Newton solver.
    src = panel(out,BRIDGE if layer==EXT else layer)
    test = rows[rows.fold==rows.fold.min()]
    hist = src[(src.i<CAL.get_loc(START))&(src.code!=MY)]
    ban = set(hist.loc[hist.sector.isin(test.sector),"code"])|{MY}|set(test.code)
    tr = hist[hist.ok&~hist.code.isin(ban)&(hist.i+11<CAL.get_loc(START))].merge(labels,on=KEY)
    assert set(tr.code)<=set(POOL)-{MY} and len(tr)>=1000
    names = sum(blocks(layer).values(),[])
    z = test[KEY].merge(panel(out,layer),on=KEY,validate="one_to_one")
    for t in TARGETS:
        near(test["M0_"+t],tr[t].mean())
        pred = logistic(tr[names].to_numpy(float),tr[t].to_numpy(),z[names].to_numpy(float))
        np.testing.assert_allclose(pred,test["M6_"+t],rtol=0,atol=1e-6)


def check(ev,out):
    check_dev(out)
    seal(out,"eval")
    inputs = json.loads((out/"inputs.lock").read_bytes())
    for k,v in verify(ev,out).items():
        assert inputs[k]==v
    result = json.loads((out/"results.json").read_bytes())
    diag = json.loads((out/"diagnostics.json").read_bytes())
    main = raw_prices(ev).c.unstack().reindex(CAL)
    main.index = range(len(main))
    external = pd.read_parquet(out/"recheck/raw_external.parquet").pivot(index="i",columns="code",values="close")
    labels = independent_labels(main)
    alt = independent_labels(external)
    pred = pd.read_parquet(out/"eval.parquet")
    bank = {w:weights(w) for w in (20,60,120)}
    counts = dict(mature={},skills=0,intervals_p=0,auc=0,alarm_series=0,newton=0)
    for layer in LAYERS:
        a = pred[pred.layer==layer].merge(alt if layer==EXT else labels,on=KEY,how="left",validate="one_to_one")
        a["ready"] = a.dd.notna()
        check_fold(out,layer,a,labels)
        counts["newton"] += 2
        for my,g in a.groupby(a.code==MY):
            key = layer+("_MY" if my else "")
            q = g[g.ready]
            cov = result[key]["coverage"]
            counts["mature"][key] = len(q)
            assert len(g)==cov["issued"] and len(q)==cov["ready"]
            if layer==EXT:
                price = external
            elif my:
                price = main[[MY]]
            else:
                price = main.drop(columns=MY).iloc[:LIMIT+1]
            for t in TARGETS:
                info = diag[key][t]
                counts["alarm_series"] += confirm_alarms(price,g,t,info)
                for by,metric in [("i","cross"),("code","timing")]:
                    counts["auc"] += confirm_auc(q,t,info["models"],by,metric)
                for k,b in comparisons(layer).items():
                    ref = result[key]["contrasts"][k+"_"+t]
                    obs = pd.DataFrame(dict(i=q.i,one=1.,base_x=(q[b+"_"+t]-q[t])**2,
                                            plus_x=(q[k+"_"+t]-q[t])**2))
                    near(1-obs.plus_x.mean()/obs.base_x.mean(),ref["skill"])
                    counts["skills"] += 1
                    if not my and layer in (FIXED,REVISED):
                        for w,v in bank.items():
                            bootstrap(obs,"x",w,v,ref)
                            counts["intervals_p"] += 1
            print(key,counts,flush=True)
    save(out/"crosscheck.json",counts)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check(*map(Path,sys.argv[1:]))

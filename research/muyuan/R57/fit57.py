"""Sealed walk-forward forecasts. No evaluation outcomes written."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from inputs57 import TYPES, load
from data56 import (B, CAL, DEV, INSIDE, KEY, LAYERS, MY, OUTSIDE, RANGE,
                    REVISED, digest, fold_groups, old_outcomes, save)
from train56 import candidates, check_dev, seal, trainable

H = [f"H{i}" for i in range(1,7)]
EXTRA = ["fixed_"+k for k in ("g3","g5","g9","g11")]
LO = CAL.searchsorted("2024-10-01")
HI = CAL.searchsorted("2024-12-01")


def in_window(i, lead=0):
    return (i+lead>=LO)&(i<HI)


def spec(layer, style):
    z = B+RANGE+INSIDE+(OUTSIDE if layer==REVISED else [])
    plans = {}
    pools = TYPES+["both"] if style=="paired" else ["orig"]
    for pool in pools:
        tag = pool+"_" if style=="paired" else ""
        prefix = "orig" if pool=="both" else pool
        for j,h in enumerate(H[:3] if style=="paired" else H):
            add = "DXW"[j%3]
            ctrl = ["","W","X"][j%3]
            base = z+(EXTRA if j>=3 else [])
            if pool=="both":
                base += ["match_"+k+s for k in "DXW" for s in ("","5")]
            if ctrl:
                base += [prefix+"_"+ctrl+s for s in ("","5")]
            plus = [prefix+"_"+add+s for s in ("","5")]
            plans[tag+h+"_base"] = base
            plans[tag+h+"_plus"] = base+plus
            if style!="paired":
                for arm,key in [("fake","lag_"),("delay","late_")]:
                    plans[h+"_"+arm] = base+[key+k for k in plus]
    return plans


def fits(tx,sub,plans,style):
    keep = {k:v for k,v in plans.items() if style=="eval" or k.endswith(("_base","_plus"))}
    cols = list(dict.fromkeys(v for col in keep.values() for v in col))
    a, b = tx[cols].to_numpy(float), sub[cols].to_numpy(float)
    y = tx.V.to_numpy(float)
    mu,sd = a.mean(0),a.std(0)
    sd[sd<1e-14] = 1
    a,b = np.clip((a-mu)/sd,-5,5),np.clip((b-mu)/sd,-5,5)
    b -= a.mean(0)
    a -= a.mean(0)
    gram = a.T@a+.1*len(tx)*np.eye(len(cols))
    rhs = a.T@(y-y.mean())
    cache, predictions = {}, {}
    for k,v in keep.items():
        key = tuple(sorted(v))
        if key not in cache:
            ix = [cols.index(c) for c in v]
            assert len(ix)==len(set(ix))
            beta = np.linalg.solve(gram[np.ix_(ix,ix)],rhs[ix])
            cache[key] = np.maximum(0,y.mean()+b[:,ix]@beta)
        predictions[k] = cache[key]
    return pd.concat([sub[KEY+["year","sector","layer"]].reset_index(drop=True),
                      pd.DataFrame(predictions)],axis=1)


def run(out,style):
    assert style in ("dev","eval","paired","purged") and not (out/(style+".lock")).exists()
    dev = style=="dev"
    if not dev:
        check_dev(out)
    if style in ("paired","purged"):
        seal(out,"eval")
    frame = load(out,dev)
    folds,records,coverage = [],[],[]
    for layer in LAYERS:
        f = frame[frame.layer==layer]
        plans = spec(layer,style)
        # Auxiliary baskets also require the primary lag, delay and strength controls.
        allcols = sorted({k for plan in (plans,spec(layer,"eval")) for val in plan.values() for k in val})
        scope, valid = candidates(f,allcols)
        years = range(2020,2023) if dev else range(2023,2027)
        for my in (False,True):
            test = scope.year.isin(years)&(scope.code.eq(MY)==my)
            coverage.append([layer,my,int(test.sum()),int((test&valid).sum())])
        use = scope[valid]
        for yr in years:
            cut = CAL.searchsorted(pd.Timestamp(yr,1,1))
            hist = f[(f.i<cut)&(f.code!=MY)]
            truth = old_outcomes(hist,cut-1)
            tr = use[(use.i+11<cut)&(use.code!=MY)].merge(truth[KEY+["V","E"]],on=KEY,
                                                          validate="one_to_one").dropna(subset=["V","E"])
            if style=="purged":
                tr = tr[~in_window(tr.i,10)]
            for ban,sub in fold_groups(use[use.year==yr],hist):
                tx = tr[~tr.code.isin(ban)]
                assert not tx.code.isin(set(sub.code)|{MY}).any()
                assert not tx.sector.isin(sub.sector).any() and (tx.i+11<cut).all()
                ok = trainable(tx)
                for (sector,code),g in sub.groupby(["sector","code"]):
                    folds.append([layer,yr,sector,code,len(tx),int(tx.E.sum()),len(g),ok])
                if ok:
                    records.append(fits(tx,sub,plans,style))
            print(style,layer,yr,flush=True)
    pred = pd.concat(records,ignore_index=True)
    assert not pred.duplicated(["layer",*KEY]).any()
    assert not set(pred)&{"close","V","E","status"}
    pred.to_parquet(out/(style+".parquet"),index=False)
    pd.DataFrame(folds,columns="layer year sector code train positive test eligible".split()).to_csv(
        out/(style+".csv"),index=False)
    lock = {k:digest(out/(style+"."+k)) for k in ["csv","parquet"]}
    lock.update(coverage=coverage,input=digest(out/"inputs.lock"))
    if not dev:
        lock["power"] = digest(out/"power.lock")
    save(out/(style+".lock"),lock)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(Path(sys.argv[1]),sys.argv[2])

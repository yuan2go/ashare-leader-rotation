"""Independent event paths, CRPS via CDF integration, explicit resample weights."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from lake59 import (CAL,EXT,KEY,LAYERS,LIMIT,MY,POOL,START,digest,save)
from loss59 import ARMS,EVENTS,H,TARGET,verify
from inputs57 import raw_prices


def near(a,b):
    np.testing.assert_allclose(a,b,rtol=0,atol=1e-10)


def independent_labels(price):
    r = np.log(price).diff()
    hv = r.pow(2).rolling(20).mean().pow(.5)
    v = r.pow(2).rolling(10).mean().shift(-10).pow(.5)
    valid_path = price.rolling(11).count().shift(-10).eq(11)
    peak = price.copy()
    dd = pd.DataFrame(False,index=price.index,columns=price.columns)
    for j in range(1,11):
        c = price.shift(-j)
        peak = np.maximum(peak,c)
        dd |= c/peak<=.9
    crash = (price/price.shift()).rolling(10).min().shift(-10)<=.95
    run_end = (price<price.shift()).rolling(3).sum().eq(3)
    run = run_end.rolling(8).max().shift(-10).eq(1)
    arrays = {"V":v,"burst":v>=1.5*hv,"dd":dd,"crash":crash,"run":run}
    cols = {}
    for k,x in arrays.items():
        y = x.astype(float).where(valid_path)
        y.index = range(len(y))
        cols[k] = y.rename_axis(index="i",columns="code").stack()
    z = pd.DataFrame(cols).reset_index()
    return z[z.i+11<=np.where(z.code==MY,len(CAL)-1,LIMIT)]


def integrate(x,y,scale):
    # Integrate F^2 up to the observation and (1-F)^2 above it on the real line.
    a = y/scale
    d = np.diff(x)
    frac = np.arange(1,len(x))/len(x)
    left = np.r_[0.,np.cumsum(d*frac**2)]
    right = np.r_[np.cumsum((d*(1-frac)**2)[::-1])[::-1],0.]
    val = np.interp(a,x,left)+np.interp(a,x,right)
    return scale*(val+np.maximum(0,x[0]-a)+np.maximum(0,a-x[-1]))


def weights(w):
    n = LIMIT-CAL.get_loc(START)+1
    assert n==870
    starts = np.random.default_rng(5301).integers(n,size=(10000,(n+w-1)//w))
    bank = np.empty((len(starts),n))
    for i,s in enumerate(starts):
        days = ((s[:,None]+np.arange(w))%n).ravel()[:n]
        bank[i] = np.bincount(days,minlength=n)
    return bank


def bootstrap(g,k,w,bank,expected):
    obs = g.groupby("i")[["one","base_"+k,"plus_"+k]].sum().reindex(
        range(CAL.get_loc(START),LIMIT+1),fill_value=0).to_numpy()
    n,a,b = obs.sum(0)
    count,v,z = (bank@obs).T
    ci = 2*(1-b/a)-np.quantile(1-z/v,[.975,.025])
    p = (1+np.sum((.99*v-z)/count>=2*(.99*a-b)/n))/10001
    near(ci,expected[str(w)]["interval"])
    near(p,expected[str(w)]["diagnostic_p"])


def check(ev,out):
    verify(out,"eval")
    report = json.loads((out/"results.json").read_bytes())
    diag = json.loads((out/"calibration.json").read_bytes())
    main = independent_labels(raw_prices(ev).c.unstack().reindex(CAL))
    meta = json.loads((out/"inputs.lock").read_bytes())
    assert digest(out/"raw_external.parquet")==meta["external"]
    assert meta["external"]!=meta["files59"][EXT]
    e = pd.read_parquet(out/"raw_external.parquet")
    assert not set(e.code)&set(POOL)
    external = independent_labels(e.pivot(index="i",columns="code",values="close"))
    preds = pd.read_parquet(out/"eval.parquet")
    bank = {w:weights(w) for w in (20,60,120)}
    result = dict(mature={},skills=0,intervals_p=0,distributions=0)
    with np.load(out/"eval.npz",allow_pickle=False) as draws:
        for layer in LAYERS:
            ref = report[layer]
            a = preds[preds.layer==layer].merge(external if layer==EXT else main,on=KEY,validate="one_to_one")
            result["mature"][layer] = len(a)
            obs = pd.DataFrame({"i":a.i,"one":np.ones(len(a)),"code":a.code})
            for arm in ARMS+["prior"]:
                for t in EVENTS:
                    obs[arm+"_"+t] = (a[arm+"_"+t]-a[t])**2
                actual = np.zeros((len(a),3))
                for idx,g in a.groupby("fold"):
                    x = draws[("raw" if arm=="prior" else arm)+str(idx)]
                    scale = g[arm].to_numpy() if arm!="prior" else np.ones(len(g))
                    y = g.V.to_numpy()
                    lo,hi = np.percentile(x,[5,95])[:,None]*scale
                    penalty = np.where(y<lo,lo-y,np.where(y>hi,y-hi,0))
                    actual[g.index] = np.c_[integrate(x,y,scale),hi-lo+20*penalty,(y>=lo)&(y<=hi)]
                obs[arm+"_crps"],obs[arm+"_interval"] = actual[:,0],actual[:,1]
                if arm in ["base","plus","prior"]:
                    near(actual[a.code!=MY,2].mean(),diag[layer]["all"]["interval"][arm]["coverage"])
                result["distributions"] += len(a)
            q,m = obs[obs.code!=MY],obs[obs.code==MY]
            assert len(q)==ref["peer"]["ready"]
            for h,t in zip(H,TARGET):
                for rows,summary in [(q,ref[h])]+([(m,ref["holdout"][h])] if len(m) else []):
                    base = rows["base_"+t].mean()
                    near(base,summary["base"])
                    for k in ["plus","fake","delay","prior"]:
                        near(1-rows[k+"_"+t].mean()/base,summary["skill" if k=="plus" else k])
                        result["skills"] += 1
                for w,v in bank.items():
                    bootstrap(q,t,w,v,ref[h])
                    result["intervals_p"] += 1
            print(layer,result,flush=True)
    assert result["skills"]==144 and result["intervals_p"]==72
    save(out/"crosscheck.json",result)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check(*map(Path,sys.argv[1:]))

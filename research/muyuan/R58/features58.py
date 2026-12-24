"""All forecast inputs, including calibration history, use prefixes only."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from market58 import CAL, POOL, PROTOCOL, digest, save
from inputs57 import LAYERS, KEY, load as prior, raw_prices
from data56 import DEV
from panel import minute

HAR = ["sq1","sq5","sq22"]
INTRA = ["rv_intra1","rv_intra5","rv_intra22"]
MARKET = ["market_ret","market1","market5","market20","market60","rankM","stress"]
MEAN = ["ratio5","ratioE","decay","age"]
GAP = ["rel","rho20","rho60","diff"]
BIAS = [s+"_"+k for s in ("ew","rv20") for k in ("over","under","freq")]


def interact(cols):
    return cols+["stress_"+k for k in cols]


GROUPS = [interact(cols) for cols in (MEAN,GAP,BIAS)]
ALL = sum(GROUPS,[])


def ewma(r):
    values = np.full(len(r),np.nan)
    n = 0
    for i,x in enumerate(r):
        if not np.isfinite(x):
            n = 0
            continue
        n += 1
        if n==20:
            values[i] = np.mean(r[i-19:i+1]**2)
        elif n>20:
            values[i] = .94*values[i-1]+.06*x*x
    return np.sqrt(values)


def calibration(g,r):
    # At t, the last completed label uses r[t-10:t] and the forecast made at t-11.
    actual = r.pow(2).rolling(10).mean().pow(.5).shift(1)
    out = {}
    for k in ("ew","rv20"):
        error = g[k].shift(11)-actual
        for name,v in [("over",error.clip(lower=0)),("under",(-error).clip(lower=0)),
                       ("freq",error.gt(0).astype(float).where(error.notna()))]:
            out[k+"_"+name] = v.rolling(60,min_periods=45).mean()
    return pd.DataFrame(out,index=g.index)


def features(g,market,u):
    g = pd.concat([g,market[MARKET+["market_sum"]].iloc[:len(g)]],axis=1)
    r = np.log(g.close).diff()
    for k in (1,5,22):
        g["sq"+str(k)] = r.pow(2).rolling(k).mean()
        g["rv_intra"+str(k)] = u.pow(2).rolling(k).mean()
    g["ew"] = ewma(r.to_numpy())
    for k in (5,20,60):
        np.testing.assert_allclose(g["rv"+str(k)],r.pow(2).rolling(k).mean().pow(.5),atol=1e-12)
    short,long = g.rv5.where(g.rv5>0),g.rv60.where(g.rv60>0)
    ms,ml = g.market5.where(g.market5>0),g.market60.where(g.market60>0)
    g["ratio5"] = np.log(short/long)
    g["ratioE"] = np.log(g.ew.where(g.ew>0)/long)
    g["decay"] = g.rv5-g.rv5.shift(5)
    g["age"] = r.abs().rolling(20).apply(lambda x:x[::-1].argmax()/19,raw=True)
    g["rel"] = g.ratio5-np.log(ms/ml)
    for k in (20,60):
        g["rho"+str(k)] = r.rolling(k).corr(g.market_ret)
    g["diff"] = short/long-ms/ml
    g = pd.concat([g,calibration(g,r)],axis=1)
    g = pd.concat([g,g[MEAN+GAP+BIAS].mul(g.stress,axis=0).add_prefix("stress_")],axis=1)
    return g


def prepare(ev,out):
    meta = json.loads((out/"market.lock").read_bytes())
    assert digest(out/"market.parquet")==meta["market"] and digest(PROTOCOL)==meta["protocol"]
    assert digest(ev/"R57/v2/features.parquet")==meta["r57"]
    f = prior(ev/"R57/v2")
    market = pd.read_parquet(out/"market.parquet")
    u = pd.read_parquet(ev/"R55/v1/panel.parquet",columns=["layer","code","i","u0"])
    daily = raw_prices(ev).c.unstack().reindex(CAL)
    intraday = {code:minute(ev/"R34-verified",code).iloc[:,0].reset_index(drop=True) for code in POOL}
    rng = np.random.default_rng(5801)
    frames = []
    meta.update(lags={},market_lock=digest(out/"market.lock"))
    for layer in LAYERS:
        for code in POOL:
            g = f[(f.layer==layer)&(f.code==code)].sort_values("i").reset_index(drop=True)
            assert np.array_equal(g.i,np.arange(len(g)))
            np.testing.assert_allclose(g.close,daily[code].iloc[:len(g)],atol=1e-12)
            x = u[(u.layer==layer)&(u.code==code)].sort_values("i").u0
            np.testing.assert_allclose(intraday[code][:len(g)],x,atol=1e-12)
            g = features(g,market,intraday[code])
            parts = [g]
            for j,cols in enumerate(GROUPS+[ALL]):
                lag = int(rng.integers(21,61))
                meta["lags"][layer+code+str(j)] = lag
                z = g[cols].replace([np.inf,-np.inf],np.nan)
                parts.append(z.dropna().shift(lag).reindex(g.index).add_prefix(f"fake{j}_"))
            parts.append(g[ALL].shift().add_prefix("delay_"))
            frames.append(pd.concat(parts,axis=1))
    df = pd.concat(frames,ignore_index=True)
    assert not df.duplicated(["layer",*KEY]).any() and df.columns.is_unique
    df.to_parquet(out/"features.parquet",index=False)
    meta["features"] = digest(out/"features.parquet")
    save(out/"inputs.lock",meta)
    print(len(df),meta["features"])


def load(out,dev=False):
    meta = json.loads((out/"inputs.lock").read_bytes())
    assert digest(PROTOCOL)==meta["protocol"] and digest(out/"features.parquet")==meta["features"]
    a = pd.read_parquet(out/"features.parquet")
    return a[a.i<=DEV].copy() if dev else a


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    prepare(*map(Path,sys.argv[1:]))

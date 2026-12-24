"""Causal lagged event histories and raw paths. No future target columns persisted."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from lake59 import (BRIDGE, CAL, DEV, EXT, FIXED, KEY, LAYERS, LIMIT, MY, POOL,
                    PROTOCOL, REVISED, START, digest, save)
from features58 import BIAS, calibration, ewma, load as prior
from fit58 import plans

EVENTS = ["burst","dd","crash","run"]
TAIL = BIAS+["hist_"+k for k in EVENTS]+["ratio90"]
OWN = "r1 r5 r10 r20 sigma abs1 rv5 rv10 rv20 rv60 max20 downside ew sq1 sq5 sq22".split()
INFO = ["i","code","sector","layer","close","risk","rankM"]


def design(layer):
    full = layer in (FIXED,REVISED)
    z = plans(layer)["Z"] if full else OWN
    extra = TAIL+(["x_"+k for k in TAIL] if full else [])
    return {"base":z,"plus":z+extra,"fake":z+["fake_"+k for k in extra],
            "delay":z+["delay_"+k for k in extra]}


def paths(price,hv,sigma):
    """For each available t, compute outcomes on [t,t+10]. Caller enforces maturity."""
    n = len(price)
    result = np.full((n,6),np.nan)
    if n>=11:
        window = np.lib.stride_tricks.sliding_window_view(np.asarray(price,float),11)
        hv,sigma = np.asarray(hv,float)[:-10],np.asarray(sigma,float)[:-10]
        ok = np.isfinite(window).all(1)&(window>0).all(1)
        p = window[ok]
        logp = np.log(p)
        v = np.sqrt(np.mean(np.diff(logp,axis=1)**2,axis=1))
        ret = p[:,1:]/p[:,:-1]
        down = ret<1
        runs = (down[:,2:]&down[:,1:-1]&down[:,:-2]).any(1)
        dd = (p/np.maximum.accumulate(p,axis=1)).min(1)<=.9
        e = np.abs(logp[:,1:]-logp[:,[0]]).max(1)>=1.5*np.sqrt(10)*sigma[ok]
        result[np.flatnonzero(ok)] = np.c_[v,e,v>=1.5*hv[ok],dd,ret.min(1)<=.95,runs]
        result[:-10,1][~np.isfinite(sigma)] = np.nan
        result[:-10,2][~np.isfinite(hv)|(hv<=0)] = np.nan
    return pd.DataFrame(result,columns=["V","E",*EVENTS])


def history(g):
    old = paths(g.close,g.rv20,g.sigma)
    ratio = old.V/g.rv20.where(g.rv20>0)
    freq = old[EVENTS].shift(11).rolling(120,min_periods=90).mean().add_prefix("hist_")
    freq["ratio90"] = ratio.shift(11).rolling(120,min_periods=90).quantile(.9)
    return freq


def own(g):
    f = g[INFO].copy()
    logp = np.log(f.close)
    r = logp.diff()
    for k in [1,5,10,20]:
        f["r"+str(k)] = logp.diff(k)
    f["sigma"],f["abs1"] = r.rolling(20).std(),r.abs()
    for k in [5,10,20,60]:
        f["rv"+str(k)] = r.pow(2).rolling(k).mean().pow(.5)
    f["max20"] = r.abs().rolling(20).max()
    f["downside"] = r.clip(upper=0).pow(2).rolling(20).mean().pow(.5)
    f["ew"] = ewma(r.to_numpy())
    for k in [1,5,22]:
        f["sq"+str(k)] = r.pow(2).rolling(k).mean()
    return pd.concat([f,calibration(f,r)],axis=1)


def build(ev,out):
    meta = json.loads((out/"lake.lock").read_bytes())
    assert digest(PROTOCOL)==meta["protocol"]
    assert digest(out/"selection.parquet")==meta["selection"]
    assert digest(out/"raw_external.parquet")==meta["external"]
    assert not (out/"inputs.lock").exists()
    f = prior(ev/"R58/v1")
    assert digest(ev/"R58/v1/features.parquet")==meta["r58"]
    ext = pd.read_parquet(out/"raw_external.parquet")
    ext["layer"] = EXT
    revised = f[(f.layer==REVISED)&(f.code!=MY)]
    occupied = revised.dropna(subset=["sector"]).groupby("sector").i.min()
    ext["overlap"] = ext.i>=ext.sector.map(occupied).fillna(len(CAL))
    ext["risk"] = ext.eligible & ~ext.overlap & ext.sector.notna() & ext.close.notna()
    assert not set(ext.code)&set(POOL)
    e = ext[ext.i>=CAL.get_loc(START)]
    steps = {"all":len(e),"eligible":int(e.eligible.sum()),
             "with_close":int((e.eligible&e.close.notna()).sum()),
             "with_sector":int((e.eligible&e.close.notna()&e.sector.notna()).sum()),
             "nonoverlap":int(e.risk.sum())}
    rng = np.random.default_rng(5901)
    meta.update(flow=steps,offset={},files59={},lake_lock=digest(out/"lake.lock"))
    for layer in LAYERS:
        rows = []
        source = ext if layer==EXT else (revised if layer==BRIDGE else f[f.layer==layer])
        for code,g in source.groupby("code",sort=True):
            g = g.sort_values("i").reset_index(drop=True)
            assert np.array_equal(g.i,np.arange(len(g)))
            if layer in (BRIDGE,EXT):
                a = own(g)
                a["layer"] = layer
                if layer==BRIDGE:
                    np.testing.assert_allclose(a.rv20,g.rv20,equal_nan=True,atol=1e-12)
                else:
                    a["risk"] &= (a.sigma>0)&(a.i>=CAL.get_loc(START))
            else:
                a = g[list(dict.fromkeys(INFO+design(layer)["base"]+BIAS))].copy()
                a["risk"] &= g.industry.notna()
            a = pd.concat([a,history(a)],axis=1)
            if layer in (FIXED,REVISED):
                a = pd.concat([a,a[TAIL].mul(a.stress,axis=0).add_prefix("x_")],axis=1)
            names = design(layer)
            extra = a[names["plus"][len(names["base"]):]].replace([np.inf,-np.inf],np.nan)
            lag = int(rng.integers(21,61))
            meta["offset"][layer+code] = lag
            fake = extra.dropna().shift(lag).reindex(a.index).add_prefix("fake_")
            rows.append(pd.concat([a,fake,extra.shift().add_prefix("delay_")],axis=1))
        panel = pd.concat(rows,ignore_index=True)
        assert not panel.duplicated(KEY).any() and not set(panel)&set(["V","E",*EVENTS])
        path = out/(layer+".parquet")
        assert not path.exists()
        panel.to_parquet(path,index=False)
        meta["files59"][layer] = digest(path)
        print(layer,len(panel),int(panel.risk.sum()),flush=True)
    print(steps)
    save(out/"inputs.lock",meta)


def load(out,layer,dev=False):
    meta = json.loads((out/"inputs.lock").read_bytes())
    p = out/(layer+".parquet")
    assert digest(PROTOCOL)==meta["protocol"] and meta["files59"][layer]==digest(p)
    f = pd.read_parquet(p)
    return f[f.i<=DEV].copy() if dev else f


def truth(f,through):
    rows = []
    for code,g in f[f.i<=through].groupby("code"):
        a = g.sort_values("i").reset_index(drop=True)
        assert np.array_equal(a.i,np.arange(len(a)))
        y = paths(a.close,a.rv20,a.sigma)
        ready = a.i+11<len(a)
        y.loc[~ready,:] = np.nan
        y["status"] = np.where(~ready,"PENDING",np.where(y.V.notna(),"READY","UNKNOWN"))
        y["code"],y["i"] = code,a.i
        rows.append(y[a.risk])
    return pd.concat(rows,ignore_index=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path,sys.argv[1:]))

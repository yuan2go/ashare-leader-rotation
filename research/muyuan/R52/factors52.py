"""Historical close features only. A bar sign does not identify an aggressor or investor."""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
OUT = HERE/"report"
TMP = Path("prior52")
sys.path.insert(0,str(SRC/"R51"))
import paths51 as old
from paths51 import prior, CAL, MY, START, GROUP, sha, read
from trend50 import ratio
from fit50 import standard,fit,groups
from scipy.special import expit

D = json.loads((HERE/"design.json").read_text())
TASKS,MODELS,H = D["tasks"],D["models"],D["horizons"]
END = {k:int(CAL.searchsorted(D["my_end" if k==MY else "peer_end"])) for k in GROUP}
STOP = int(CAL.searchsorted(D["peer_end"]))
PRICE = "clv ret intraday tail upfrac offhigh".split()
B = PRICE+[k+"5" for k in PRICE]
DAY = "rv money impact delta stall breakout_vol highmass balance".split()
MINUTE = "support resistance stuck absorption retention dense".split()
PRESS = "I breadth late hhi center activity candidate persistent I5".split()
COLS = {}
for m,cols in zip(MODELS,[B,B+DAY,B+DAY+MINUTE,B+DAY+MINUTE+PRESS]):
    COLS[m] = old.COLS["T"]+cols+["d_"+k for k in cols]
PRED = [k+"_"+m for k in TASKS for m in MODELS]
CENSOR = read(SRC/"R44/report/bar_review.csv")
DIGEST = {s.split()[1]:s.split()[0] for s in (SRC/"R42/inputs.sha256").read_text().splitlines()}


def guard():
    if not __debug__ or D["T_lock"] is not None or D["formal_start_allowed"] or D["new_oos"]:
        raise RuntimeError("research only")
    assert sha(HERE/"design.json")=="8565a60218d771d24a2b2473c3ccebb354db0beb8b7dc5ae049f275508af1dd9"
    assert sha(HERE/"protocol.md")=="d6b2d63e6ee5a32d2eb60e1c55fe7ee850b131742844bbd3b794cd07cf29cfb2"
    assert sha(SRC/"R51/SHA256SUMS")=="787c1f73d5eb133a2b3c99d4fbf6cb826be361be3c8b631de8b284fff13316d3"
    for s in (SRC/"R51/SHA256SUMS").read_text().splitlines():
        h,n = s.split()
        assert sha(SRC/"R51"/n)==h
    old.guard()


def save(df,name,folder=OUT):
    if name.endswith(".xz"):
        df.to_csv(folder/name,index=False,float_format="%.12g",compression={"method":"xz","preset":1})
    else:
        df.to_csv(folder/name,index=False,float_format="%.12g")


def panels():
    raw = read("r34/assets.csv.gz")
    for code,daily,_,_ in prior.inputs():
        n = END[code]+1
        a = daily.iloc[:n].copy()
        g = raw[raw.code==code].set_index("dt").reindex(CAL[:n])
        a[["amount","volume"]] = g[["amount","volume"]].to_numpy()
        a.loc[a.c.isna(),["amount","volume"]] = np.nan
        file = f"r34/{code}.npz"
        assert sha(file)==DIGEST[file]
        with np.load(file) as z:
            ix = np.searchsorted(CAL,z["dt"].astype(str))
            use = ix<n
            assert np.array_equal(CAL[ix[use]],z["dt"].astype(str)[use]) and (np.diff(ix[use])>0).all() and (z["dt"][1:]>z["dt"][:-1]).all()
            mat = np.full((n,48,3),np.nan)
            mat[ix[use]] = np.stack([z[k][use] for k in "ocv"],axis=-1)
        bad = np.isin(CAL[:n],CENSOR.loc[CENSOR.code==code,"date"])
        bars = int(use.sum())
        mat[bad] = np.nan
        o,c,v = mat.transpose(2,0,1)
        live = np.isfinite(o[:,0])
        assert np.isfinite(mat[live]).all() and (o[live]>0).all() and (c[live]>0).all()
        assert (v[live]>=0).all() and (v[live].sum(1)>0).all()
        assert np.allclose((c[live,-1]/o[live,0]),(a.c/a.o).values[live],rtol=1e-7,atol=1e-8)
        yield code,a,mat,bars,int(bad.sum())


def features(a,mat):
    f = prior.features(a)
    price = np.log(a.c)
    ret = price.diff()
    f["ret"] = ret
    f["clv"] = ((a.c-a.l)/(a.h-a.l)).mask(a.h==a.l,.5)
    f["rv"] = a.volume/a.volume.shift().rolling(20).median()
    f["money"] = a.amount/a.amount.shift().rolling(20).median()
    f["impact"] = ret/(f.sigma*f.rv)
    avg = f.impact.rolling(5).mean()
    f["delta"] = avg-avg.shift(5)
    f["stall"] = ((f.rv>=1.5)&(abs(ret)<=.5*f.sigma)).astype(float)
    high = a.c>a.c.shift().rolling(20).max()
    low = a.c<a.c.shift().rolling(20).min()
    f["breakout"] = high.astype(int)-low.astype(int)
    f["breakout_vol"] = f.rv*f.breakout
    vol5 = a.volume.rolling(5).sum()
    f["balance"] = (np.sign(ret)*a.volume).rolling(5).sum()/vol5
    near = a.c>=.97*a.c.rolling(20).max()
    f["highmass"] = (near*a.volume).rolling(5).sum()/vol5

    o,c,v = mat.transpose(2,0,1)
    u = v/np.maximum(1,pd.DataFrame(v).shift().rolling(20,min_periods=15).median().values)
    live = np.isfinite(u+o+c).all(1)
    r = np.log(c/o)
    total = v.sum(1)
    weight = v/total[:,None]
    rel = u>=D["relative_volume"]
    large = u>=D["large_bar"]
    f["intraday"] = np.sqrt((r*r).sum(1))
    f["tail"] = np.log(c[:,-1]/o[:,-6])
    f["upfrac"] = (r>0).mean(1)
    f["offhigh"] = np.log(c[:,-1]/c.max(1))
    for side,col in [(1,"support"),(-1,"resistance")]:
        mask = rel&(side*r>0)
        f[col] = ratio((mask*r*side).sum(1),(mask*u).sum(1))*10000
    f["stuck"] = (rel&(abs(r)<=.0005)).mean(1)
    f["absorption"] = (weight*rel*(r<0)*(c[:,-1:]>=o)).sum(1)
    f["retention"] = (weight*rel*(r>0)*(c[:,-1:]>=c)).sum(1)
    f["dense"] = (weight*(c>=.995*c.max(1)[:,None])).sum(1)
    signed = large*np.sign(r)*weight
    f["I"] = signed.sum(1)
    f["breadth"] = (large*np.sign(r)).mean(1)
    f["late"] = signed[:,-6:].sum(1)
    f["hhi"] = (weight**2).sum(1)
    f["center"] = np.log(c[:,-1]/(c*weight).sum(1))
    f["activity"] = (weight*large).sum(1)
    f["control"] = ((f.money>=1.5)&(f.clv>=2/3)&(f.center>=0)).astype(float)
    f["candidate"] = (f.control.eq(1)&f.I.ge(D["pressure"])).astype(float)
    f.loc[~live,MINUTE+PRESS[:-2]+["control","intraday","tail","upfrac","offhigh"]] = np.nan
    f["I5"] = f.I.rolling(5).mean()
    f["persistent"] = ((f.candidate==1)&(f.candidate.rolling(5).sum()>=2)).astype(float)
    f["push"] = np.where((f.rv>=1.5)&(ret>0),np.sign(f.delta),0)
    f["absorb"] = (f.absorption>=.10).astype(float)
    f["held"] = (f.retention>=.10).astype(float)
    f["readyMinute"] = pd.Series(live).rolling(5).sum().eq(5)
    for k in PRICE:
        f[k+"5"] = f[k].rolling(5).mean()
    extra = B+DAY+MINUTE+PRESS
    f = pd.concat([f,f[extra].mul(f.d,axis=0).add_prefix("d_")],axis=1)
    valid = np.isfinite(f[COLS["X"]]).all(axis=1)
    f["status"] = np.select([f.status!="OK",~f.readyMinute,~valid],
                            [f.status,"BAR_GAP","DAILY_GAP"],default="OK")
    return f


def labels(a,f,h):
    y = old.labels(a,f,h)
    x = np.log(a.c.to_numpy())
    path = np.lib.stride_tricks.sliding_window_view(np.r_[x,np.full(h,np.nan)],h+1)
    y["out"] = path[:,-1]-np.log(a.o.shift(-1))
    y["mae"] = np.maximum(0,np.log(a.o.shift(-1))-path[:,1:].min(1))
    y["U"] = (y.out>0).astype(float)
    y.loc[y.label!="READY",["U","out","mae"]] = np.nan
    return y

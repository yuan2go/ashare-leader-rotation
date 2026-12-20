"""R51 daily close information only. No execution or orders."""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"R50"
OUT = HERE/"report"
TMP = Path("prior51")
sys.path.insert(0,str(OLD))
import trend50 as prior
from trend50 import CAL, START, GROUP, MY, trailing, ratio, sha
from fit50 import COLS as BASE

D = json.loads((HERE/"design.json").read_text())
H, TASKS, MODELS = (D[k] for k in ("horizons","tasks","models"))
V = "v incomplete stable".split()
A = V + ["acc","positive"]
E = "new divergence spacing few since efficiency5 push recovery10 depth age exhaust".split()
LAYERS = dict(T=[],V=V,A=A,E=E,X=A+E)
COLS = {m:BASE["T"]+l+["side_"+k for k in l] for m,l in LAYERS.items()}
PRED = [k+"_"+m for k in TASKS for m in MODELS]
IDENT = "code group i date status d S label maturity".split()


def guard():
    if not __debug__ or D["T_lock"] is not None or D["new_oos"] or D["formal_start_allowed"]:
        raise RuntimeError("historical only")
    assert sha(HERE/"design.json")=="16fe14ac5c0bdea0f24eb3a65ddff13473ce9f6c7ba475cacbb398c06709b22a"
    assert sha(HERE/"protocol.md")=="b705c6d5fee5bb9aa6bb238802b4f415480f6decca83c2eb04a869de38bee462"
    assert sha(OLD/"SHA256SUMS")=="0e22d8f1ac38701df106a2c7a296c6fd437454bfb054124e10bc8fbb8cc26bd8"
    for line in (OLD/"SHA256SUMS").read_text().splitlines():
        digest,name = line.split()
        assert sha(OLD/name)==digest,name
    prior.guard()


def save(t,name,folder=OUT):
    t.to_csv(folder/name,index=False,float_format="%.12g",lineterminator="\n",
             compression={"method":"xz","preset":1} if name.endswith(".xz") else None)


def read(file):
    return pd.read_csv(file,dtype={"code":str},keep_default_na=False,na_values=[""])


def features(a):
    f = prior.features(a)
    x = np.log(a.c.to_numpy())
    ok = (f.status=="OK").to_numpy()
    d = f.d.to_numpy()
    s = trailing(np.where(ok,f.S,np.nan),11)
    complete = np.isfinite(s).all(1)
    f["incomplete"] = (~complete).astype(int)
    f["stable"] = (complete & (trailing(d,11)==d[:,None]).all(1)).astype(int)
    f["v"] = np.where(complete,s[:,-1]-s[:,5],0).round(10)
    f["acc"] = np.where(complete,s[:,-1]-2*s[:,5]+s[:,0],0).round(10)
    f["positive"] = np.where(complete,(np.diff(s[:,5:],axis=1)>0).mean(1),0.)
    peak = s[:,:-1].max(1)
    fade = complete & ((peak-s[:,-1]).round(10)>=10)
    # Orient all historical extremes by the direction known at the current close.
    last = np.arange(len(x))
    new = np.zeros((len(x),40),bool)
    for side in (1,-1):
        p = side*x
        crossing = p>trailing(p,21)[:,:-1].max(1)
        new[d==side] = trailing(crossing,40)[d==side]==1
    hits = np.sort(np.where(new,np.arange(40),-1),axis=1)[:,-3:]
    f["new"] = new[:,-1].astype(int)
    f["divergence"] = (new[:,-1]&fade).astype(int)
    f["few"] = (hits[:,0]<0).astype(int)
    f["spacing"] = np.where(f.few,0,hits[:,2]-2*hits[:,1]+hits[:,0])
    f["since"] = 39-hits[:,2]
    price = trailing(x,11)*d[:,None]
    r = np.diff(price,axis=1)
    def eff(v):
        return ratio(v.sum(1),abs(v).sum(1))
    f["efficiency5"] = eff(r[:,5:])
    f["push"] = f.efficiency5-eff(r[:,:5])
    dd = np.maximum.accumulate(price,axis=1)-price
    valley = dd.argmax(1)
    depth = dd[last,valley]
    f["depth"] = ratio(depth,f.sigma.to_numpy())
    f["recovery10"] = np.where(depth<=1e-14,1.,np.clip(
        ratio(price[:,-1]-price[last,valley],depth),0,1))
    start = (~ok)|(~np.r_[False,ok[:-1]])|(d!=np.r_[np.nan,d[:-1]])
    f["age"] = np.minimum(60,1+last-np.maximum.accumulate(np.where(start,last,0)))
    f["exhaust"] = ((f.stable==1)&(peak>=70)&fade&(f.v<0)&(f.push<0)).astype(int)
    f["first"] = ((f.exhaust==1)&(f.exhaust.shift(fill_value=0)==0)).astype(int)
    for k in A+E:
        f["side_"+k] = d*f[k]
    assert np.isfinite(f.loc[ok,COLS["X"]].to_numpy()).all()
    return f


def labels(a,f,h):
    y = prior.targets(a,f,h)
    x = np.log(a.c.to_numpy())
    path = np.lib.stride_tricks.sliding_window_view(np.r_[x,np.full(h,np.nan)],h+1)
    z = f.d.to_numpy()[:,None]*(path[:,1:]-path[:,[0]])
    def run(b):
        hits = z<=-b
        return hits[:,:-1]&hits[:,1:]
    hit = run(.75*np.sqrt(h)*f.sigma.to_numpy()[:,None])
    fixed = run(D["fixed"])
    y["K"] = (fixed.any(1)&(z[:,-1]<=-D["fixed"]/2)).astype(float)
    y["safe_days"] = np.where(hit.any(1),hit.argmax(1)+1,h).astype(float)
    y.loc[y.label!="READY",["K","safe_days"]] = np.nan
    return y


def match(t,kind):
    # Input is restricted to observables. Each observation is consumed at most once per design.
    assert list(t)=="code i d S abs20 sigma stable v exhaust first".split()
    lower,upper,ds,dr,sv = D["match"]
    result = []
    for (code,d),g in t[t.stable==1].groupby(["code","d"]):
        assert g.i.is_monotonic_increasing
        pools = {1:[], -1:[]}
        for row in g.itertuples():
            if kind=="speed":
                arm = 1 if row.v>=10 else -1 if row.v<=-10 else 0
            else:
                arm = 1 if row.first else -1 if not row.exhaust else 0
            if not arm:
                continue
            pool = [p for p in pools[-arm] if row.i-p.i<=upper]
            pools[-arm] = pool
            best = None
            for j,p in enumerate(pool):
                if row.i-p.i<lower:
                    continue
                r = abs(row.abs20-p.abs20)
                u = max(row.sigma,p.sigma)/min(row.sigma,p.sigma)
                s = abs(row.S-p.S)
                if s<=ds and r<=dr and u<=sv:
                    dist = (s/ds)**2+(r/dr)**2+(np.log(u)/np.log(sv))**2
                    key = (dist,-p.i,j)
                    if best is None or key<best:
                        best = key
            if best is None:
                pools[arm].append(row)
                continue
            p = pool.pop(best[2])
            pos,neg = (row,p) if arm==1 else (p,row)
            result.append([kind,code,d,pos.i,neg.i,best[0],abs(pos.S-neg.S),
                           abs(pos.abs20-neg.abs20),max(pos.sigma,neg.sigma)/min(pos.sigma,neg.sigma)])
    return pd.DataFrame(result,columns="kind code d pos neg distance S_gap return_gap vol_ratio".split())

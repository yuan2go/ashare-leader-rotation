"""Walk-forward forecasts. Labels are derived only through the specified fold boundary."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from panel import B, G, M, MY, CAL, DEV, LIMIT, LAYERS, digest, save, logistic

PRIMARY = ("V","E")
AUX = ("U","K","F")
ARMS = ("base","plus","fake","delay")


def load(out,phase):
    lock = json.loads((out/"panel.lock").read_bytes())
    assert lock["panel"]==digest(out/"panel.parquet")
    f = pd.read_parquet(out/"panel.parquet")
    return f[f.i<=DEV].copy() if phase=="dev" else f


def outcomes(frame,through):
    rows = []
    for code,part in frame[frame.i<=through].groupby("code"):
        last = through if code==MY else min(through,LIMIT)
        c = part.set_index("i").close.reindex(range(last+1)).to_numpy()
        risk = part[part.risk]
        t = risk.i.to_numpy()
        valid = t+11<=last
        ix = np.flatnonzero(valid)
        prices = c[t[ix,None]+np.arange(11)]
        good = np.isfinite(prices).all(1)&(prices>0).all(1)
        ix = ix[good]
        path = np.log(prices[good])
        v = np.sqrt(np.mean(np.diff(path,axis=1)**2,axis=1))
        x = path[:,1:]-path[:,[0]]
        threshold = 1.5*np.sqrt(10)*risk.sigma.to_numpy()[ix]
        up,down = x.max(1)>=threshold,x.min(1)<=-threshold
        k = x[:,-1]*risk.r20.to_numpy()[ix]>0
        vals = np.full((len(t),7),np.nan)
        vals[ix] = np.c_[v,up|down,x[:,-1]>0,k,np.abs(x).max(1)>=.05,up,down]
        a = pd.DataFrame(vals,columns=[*PRIMARY,*AUX,"up","down"])
        a["status"] = np.where(~valid,"PENDING",np.where(a.V.isna(),"UNKNOWN","READY"))
        a["i"],a["code"] = t,code
        rows.append(a)
    return pd.concat(rows,ignore_index=True)


def ridge(x,y,test):
    mu,sd = x.mean(0),x.std(0)
    sd[sd<1e-14] = 1.
    a = np.clip((x-mu)/sd,-5,5)
    b = np.clip((test-mu)/sd,-5,5)
    center = a.mean(0)
    d = a-center
    coefs = np.linalg.solve(d.T@d+.1*len(d)*np.eye(d.shape[1]),d.T@(y-y.mean()))
    return np.maximum(0,y.mean()+(b-center)@coefs)


def fold_groups(test,history):
    # Share a fit only for identical exclusion sets. Exclude past members even after migration.
    groups = {}
    for (sector,code),sub in test.groupby(["sector","code"]):
        ban = frozenset(history.loc[history.sector==sector,"code"]) | {MY,code}
        groups.setdefault(ban,[]).append(sub)
    for ban,rows in groups.items():
        yield ban,pd.concat(rows)


def seal(out,phase):
    info = json.loads((out/(phase+".lock")).read_bytes())
    assert info["input"]==digest(out/"panel.lock")
    for k in ("parquet","csv"):
        assert info[k]==digest(out/(phase+"."+k))
    if phase=="eval":
        assert info["power"]==digest(out/"power.lock")
    return info


def power_seal(out):
    seal(out,"dev")
    assert json.loads((out/"power.lock").read_bytes())==[digest(out/"dev.lock"),digest(out/"power.json")]


def train(out,phase):
    assert phase in ("dev","eval") and not (out/(phase+".lock")).exists()
    dev = phase=="dev"
    if not dev:
        power_seal(out)
    f = load(out,phase)
    years = range(2020,2023) if dev else range(2023,2027)
    records,folds,coverage = [],[],[]
    for layer in LAYERS:
        frame = f[f.layer==layer]
        risk = frame[frame.risk].copy()
        risk["year"] = CAL[risk.i].year
        cuts = {yr:CAL.searchsorted(pd.Timestamp(yr,1,1)) for yr in years}
        truth = {yr:outcomes(frame[frame.code!=MY],cut-1) for yr,cut in cuts.items()}
        for block,base,extra in [("G",B,G),("M",B+G,M)]:
            cols = dict(base=base,plus=base+extra,fake=base+["fake_"+k for k in extra],
                        delay=base+["delay_"+k for k in extra])
            inputs = list(dict.fromkeys(k for a in cols.values() for k in a))
            ok = np.isfinite(risk[inputs]).all(1)&risk.sector.notna()&risk.industry.notna()
            for my in [False,True]:
                scope = risk.year.isin(years)&(risk.code.eq(MY)==my)
                coverage.append([layer,block,my,int(scope.sum()),int((scope&ok).sum())])
            use = risk[ok]
            for yr,cut in cuts.items():
                hist = frame[(frame.i<cut)&(frame.code!=MY)]
                tr = use[(use.i+11<cut)&(use.code!=MY)].merge(truth[yr],on=["code","i"],validate="one_to_one")
                tr = tr[tr.status=="READY"]
                test = use[use.year==yr]
                for ban,sub in fold_groups(test,hist):
                    tx = tr[~tr.code.isin(ban)]
                    assert not tx.code.isin(set(sub.code)|{MY}).any()
                    assert not tx.sector.isin(sub.sector).any() and (tx.i+11<cut).all()
                    n,yes = len(tx),int(tx.E.sum())
                    enough = n>=1000 and min(yes,n-yes)>=50
                    for (sector,code),z in sub.groupby(["sector","code"]):
                        folds.append([layer,block,yr,sector,code,n,yes,len(z),enough])
                    if not enough:
                        continue
                    a = sub[["code","i","sector","year","r20"]].copy()
                    a["block"],a["layer"] = block,layer
                    tasks = PRIMARY if dev else PRIMARY+AUX
                    for task in tasks:
                        y = tx[task].to_numpy(float)
                        if task!="V":
                            assert min(y.sum(),len(y)-y.sum())>=50
                        a[task+"_naive"] = sub.rv20 if task=="V" else y.mean()
                        for arm in ARMS:
                            if dev and arm in ("fake","delay"):
                                continue
                            x = tx[cols[arm]].to_numpy(float)
                            xt = sub[cols[arm]].to_numpy(float)
                            a[task+"_"+arm] = (ridge if task=="V" else logistic)(x,y,xt)
                    records.append(a)
                print(phase,layer,block,yr,"forecasts",sum(len(a) for a in records),flush=True)
    pred = pd.concat(records,ignore_index=True)
    assert not pred.duplicated(["layer","block","i","code"]).any()
    assert not set(pred.columns)&set(PRIMARY+AUX+("close","status"))
    pred.to_parquet(out/(phase+".parquet"),index=False)
    pd.DataFrame(folds,columns="layer block year sector code train positive test eligible".split()).to_csv(
        out/(phase+".csv"),index=False)
    lock = {k:digest(out/(phase+"."+k)) for k in ["csv","parquet"]}
    lock.update(coverage=coverage,input=digest(out/"panel.lock"))
    if not dev:
        lock["power"] = digest(out/"power.lock")
    save(out/(phase+".lock"),lock)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    train(Path(sys.argv[1]),sys.argv[2])

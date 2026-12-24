"""Cent attribution and incident-level warning diagnostics, independent of bootstrap scoring."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

from signals65 import POOL,CORE,NAMES,BASE,LAYERS,BEGIN,LIMIT,CAL,read,save,check_files
from book65 import CAPITAL,MAIN

DATES = CAL[BEGIN:LIMIT+1]
WARN = ("P","H","E")


def is_cut(weight):
    return weight<=.75+1e-12


def warning(w):
    # Open t+1 contains the target from close t. The last date is not a scheduled decision.
    assert (len(w)-1)%5!=0
    current = is_cut(w.mean(1))
    alarm = np.r_[current[1:]&~current[:-1],False]
    assert np.all(np.flatnonzero(alarm)%5==0)
    return alarm,current


def coverage(alarm,starts):
    times = np.flatnonzero(alarm)
    distance = starts[:,None]-times
    early = (distance>=1)&(distance<=10)
    lead = np.where(early,distance,0).max(1,initial=0)
    mature = times+10<len(alarm)
    return lead,int((~early.any(0)&mature).sum()),int((~mature).sum())


def alerts(w,starts):
    alarm,current = warning(w)
    lead,false,pending = coverage(alarm,starts)
    rows = []
    for t,a in zip(starts,lead):
        after = np.flatnonzero(alarm[t+1:t+11])
        rows.append(dict(day=str(DATES[t].date()),lead=int(a),open_cut=bool(current[t]),
            same_day_only=bool(not a and alarm[t]),after_only=int(after[0]+1)
                if not a and not alarm[t] and len(after) else 0))
    rolls = []
    for k in range(1,len(alarm)):
        r,f,_ = coverage(np.roll(alarm,k),starts)
        rolls.append((int((r>0).sum()),f))
    shift = np.array(rolls)
    hits = int((lead>0).sum())
    group = {}
    for y in np.unique(DATES.year):
        ix = DATES.year==y
        used = ix[starts]
        group[str(y)] = dict(events=int(used.sum()),hits=int((lead[used]>0).sum()),
            alarms=int(alarm[ix].sum()),drop_hits=int((lead[~used]>0).sum()))
    return dict(events=rows,alarms=int(alarm.sum()),early=hits,lead2=int((lead>=2).sum()),
            median=float(np.median(lead[lead>0])) if hits else None,active=int(current[starts].sum()),
            same_day_only=sum(r["same_day_only"] for r in rows),after_only=sum(r["after_only"]>0 for r in rows),
            false=false,pending=pending,years=group,offsets=len(shift),ge_early=int((shift[:,0]>=hits).sum()),
            le_false=int((shift[:,1]<=false).sum()),joint=int(((shift[:,0]>=hits)&(shift[:,1]<=false)).sum()),
            quantiles=np.quantile(shift,[.025,.5,.975],axis=0).tolist())


def cash_parts(b,w,marks,starts):
    # b: days x stocks x arms x fields. All accounting is in cents until final presentation.
    previous = np.roll(b[...,0],1,axis=0)
    previous[0] = CAPITAL
    profit = b[...,0]-previous
    gross = profit+b[...,2]+b[...,3]
    diff = np.diff(marks,axis=0,prepend=marks[:1])
    down,up = diff<0,diff>0
    rebound = np.zeros(len(b),bool)
    for t in starts:
        rebound[t+1:t+6] = True
    result = {}
    for pair in dict.fromkeys(BASE+[k+"_vs_F" for k in CORE[1:]]):
        a,base = [NAMES.index(name) for name in pair.split("_vs_")]
        g = gross[:,:,a]-gross[:,:,base]
        release = np.diff(w[:,:,a],axis=0,prepend=w[:1,:,a])>1e-12
        recent = pd.DataFrame(release).rolling(5,min_periods=1).max().to_numpy(bool)
        lost = -int(g[up].sum())
        shield = int(g[down].sum())
        flat = int(g[~(up|down)].sum())
        commission,slippage = (int((b[:,:,a,k]-b[:,:,base,k]).sum()) for k in (2,3))
        net = int((b[-1,:,a,0]-b[-1,:,base,0]).sum())
        assert shield-lost+flat-commission-slippage==net
        assert net==int((profit[:,:,a]-profit[:,:,base]).sum())
        result[pair] = dict(down=shield/100,lost=lost/100,other=flat/100,fees=commission/100,
            impact=slippage/100,net=net/100,after_shock=-int(g[up&rebound[:,None]].sum())/100,
            after_release=-int(g[up&recent].sum())/100,release_stock_days=int(release.sum()),
            reduced_stock_days=int((w[:,:,a]<.8-1e-12).sum()))
    return result


def compute(ev,out):
    check_files(out,read(out/"score.lock"))
    reports = read(out/"results.json")
    prices = pd.read_parquet(ev/"R63/v1/prices.parquet",filters=[("i",">=",BEGIN)])
    marks = prices.pivot(index="i",columns="code",values="mark").reindex(columns=POOL).to_numpy()
    assert np.isfinite(marks).all()
    data = {}
    for layer in LAYERS:
        events = reports[layer]["crisis"]["events"]
        starts = DATES.get_indexer(pd.to_datetime([r["start"] for r in events]))
        assert (starts>=10).all() and (starts+10<len(DATES)).all()
        report = {}
        for slip in (2,7):
            with np.load(out/f"{layer}_{slip}.npz") as z:
                b,w = z["ledger"],z["targets"]
            for name,mask in [("main",MAIN),("muyuan",~MAIN)]:
                g = w[:,mask]
                r = report.setdefault(name,{})
                r[str(slip)] = cash_parts(b[:,mask],g,marks[:,mask],starts)
                if slip==2:
                    r["warning"] = {k:alerts(g[:,:,CORE.index(k)],starts) for k in WARN}
                    diff = g[:,:,4].mean(1)-g[:,:,3].mean(1)
                    r["mean_budget_gap"] = float(abs(diff).mean())
                    r["max_budget_gap"] = float(abs(diff).max())
        data[layer] = report
    return data


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    ev,out = map(Path,sys.argv[1:])
    data = compute(ev,out)
    save(out/"diagnostics.json",data)
    for l,r in data.items():
        print(l,[(k,t["early"],t["false"],t["pending"]) for k,t in r["main"]["warning"].items()])

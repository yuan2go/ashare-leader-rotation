"""Ranking diagnostics and first-passage alarms on the issued clock."""
import numpy as np
import pandas as pd
from inputs60 import CAL, START


def auc(q,by,target,cols):
    group = q.groupby(by)
    size = group[target].agg(["sum","size"])
    pos = size["sum"]
    neg = size["size"]-pos
    ranks = group[cols].rank(method="average")
    total = ranks.mul(q[target],axis=0).groupby(q[by]).sum()
    keep = (pos>0)&(neg>0)
    score = total.sub(pos*(pos+1)/2,axis=0).div(pos*neg,axis=0)
    return int(keep.sum()),score[keep].mean().to_dict() if keep.any() else {}


def first(price,target):
    """Require complete lookback also for each of ten previous trigger states."""
    width = 10 if target=="dd" else 1
    p = np.asarray(price,float)
    a = np.lib.stride_tricks.sliding_window_view(p,width+1)
    valid = np.isfinite(a).all(1)&(a>0).all(1)
    trigger = a[:,-1]/a.max(1)<=.9 if target=="dd" else a[:,-1]/a[:,0]<=.95
    win = np.lib.stride_tricks.sliding_window_view
    hit = win(valid,11).all(1)&~win(trigger,11)[:,:10].any(1)&trigger[10:]
    return np.flatnonzero(hit)+10+width


def issue(times,values):
    """Outcome-blind scheduling. Keep non-mature alarm dates in cooldown."""
    threshold = values.shift().rolling(120,min_periods=60).quantile(.8)
    assert threshold.notna().all(axis=1).equals(threshold.notna().any(axis=1))
    warm = threshold.notna().all(axis=1).to_numpy()
    flags = values.gt(threshold).to_numpy()
    for j in range(flags.shape[1]):
        last = -100
        for k in np.flatnonzero(flags[:,j]):
            if times[k]-last<10:
                flags[k,j] = False
            else:
                last = times[k]
    return warm,flags


def events(f,rows,target,cols):
    begin = CAL.get_loc(START)
    total = eligible = exposure = 0
    alerts = np.zeros(len(cols),int)
    raw = alerts.copy()
    leads = [[] for c in cols]
    dates = set()
    stock = {c:g.sort_values("i") for c,g in rows.groupby("code")}
    for code,g in f.groupby("code"):
        price = g.sort_values("i").close.to_numpy()
        triggers = first(price,target)
        triggers = triggers[triggers>=begin]
        total += len(triggers)
        if code not in stock:
            continue
        a = stock[code]
        times = a.i.to_numpy()
        warm,signals = issue(times,a[cols])
        ready = a.status.eq("READY").to_numpy()
        raw += signals.sum(0)
        signals &= ready[:,None]
        alerts += signals.sum(0)
        exposure += int((ready&warm).sum())
        for j in triggers:
            choices = np.flatnonzero(ready&warm&(times>=j-10)&(times<j))
            if target=="dd":
                choices = [k for k in choices if price[j]/price[times[k]:j+1].max()<=.9]
            if not len(choices):
                continue
            eligible += 1
            dates.add(int(j))
            assert a[target].iloc[choices].eq(1).all()
            assert (signals[choices].sum(0)<=1).all()
            for k in choices:
                for col in np.flatnonzero(signals[k]):
                    leads[col].append(int(j-times[k]))
    stats = {}
    for j,c in enumerate(cols):
        hit,n = len(leads[j]),int(alerts[j])
        assert hit<=min(eligible,n)
        stats[c] = dict(issued=int(raw[j]),alerts=n,hits=hit,miss=eligible-hit,
                        recall=hit/eligible if eligible else None,precision=hit/n if n else None,
                        lead=float(np.median(leads[j])) if hit else None,
                        false242=242*(n-hit)/exposure if exposure else None)
    return dict(first=total,observable=eligible,distinct_dates=len(dates),days=exposure),stats


def diagnose(f,rows,t,models):
    cols = ["rv20"]+[k+"_"+t for k in models]
    q = rows[rows.status=="READY"]
    nday,cross = auc(q,"i",t,cols)
    ncode,timing = auc(q,"code",t,cols)
    info,alarms = events(f,rows,t,cols)
    table = {}
    for k,c in zip(["HV20",*models],cols):
        table[k] = dict(cross=cross.get(c),timing=timing.get(c),**alarms[c])
        if k!="HV20":
            table[k].update(mean=float(q[c].mean()),brier=float(((q[c]-q[t])**2).mean()))
    return dict(days=nday,stocks=ncode,rate=float(q[t].mean()),positives=int(q[t].sum()),
                events=info,models=table)

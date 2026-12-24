"""Prediction-driven alarm clock. A hit may release its slot only after t+11."""
import numpy as np
import pandas as pd

from source61 import (BEGIN,CAL,DEV,FIXED,KEY,LAYERS,LIMIT,MY,POOL,PREV,PROTOCOL,
                      REVISED,TARGETS,digest,panel,read,truth)
from events60 import first
from train56 import seal

ARMS = ["M2","M3","M4","f4","d4"]


def allowed(i,history,budget):
    """history contains (warning index, release index). Pending never grants credit."""
    if history and i-history[-1][0]<10:
        return False
    return sum(t>i-242 and release>i for t,release in history)<budget


def schedule(times,candidates,credited,budget):
    chosen = []
    active = []
    for k in np.flatnonzero(candidates):
        t = int(times[k])
        if allowed(t,active,budget):
            chosen.append(k)
            active.append((t,t+11 if credited[k] else t+242))
    return np.array(chosen,dtype=int)


def data(ev,out,dev):
    info = read(out/"inputs.lock")
    assert digest(PROTOCOL)==info["protocol"] and digest(PREV)==info["previous"]
    root = ev/"R60/v1"
    phase = "dev" if dev else "eval"
    prior = read(PREV)["artifacts"]
    for name in (phase+".parquet",phase+".lock","inputs.lock"):
        assert digest(root/name)==prior[name]
    seal(root,phase)
    pred = pd.read_parquet(root/(phase+".parquet"))
    for layer in LAYERS:
        assert digest(root/(layer+".parquet"))==prior[layer+".parquet"]
        frame = panel(root,layer,dev)
        a = pred[pred.layer==layer]
        rows = a.merge(truth(frame,int(frame.i.max())),on=KEY,how="left",validate="one_to_one")
        assert rows.status.notna().all() and set(rows.code)==set(POOL)
        yield layer,frame,rows


def run_stock(g,a,t,arms,budgets):
    a = a.sort_values("i").reset_index(drop=True)
    prices = g.sort_values("i")
    price = prices.close.to_numpy()
    times = a.i.to_numpy()
    ready = a.status.eq("READY").to_numpy()
    p = a[[k+"_"+t for k in arms]]
    assert np.isfinite(p).all().all()
    trigger = p.gt(p.shift().rolling(120,min_periods=60).quantile(.8)).to_numpy()
    qualified = (np.arange(len(a))>=60)&ready
    assert not trigger[:60].any()
    # This lookup is used for outcome accounting only, never to admit an alarm before maturity.
    possible = np.zeros(len(a),int)
    events = []
    for j in first(price,t):
        candidates = np.flatnonzero(qualified&(times>=j-10)&(times<j))
        if t=="dd":
            candidates = [k for k in candidates if price[j]/price[times[k]:j+1].max()<=.9]
        if not len(candidates):
            continue
        assert not possible[candidates].any() and a[t].iloc[candidates].eq(1).all()
        possible[candidates] = j
        last = candidates[-1]
        events.append([j,prices.sector.iloc[j],times[last],a.rankM.iloc[last]])
    e = pd.DataFrame(events,columns=["i","sector","ref","rankM"])
    assert e.sector.notna().all()
    e["code"] = a.code.iat[0]
    logs = []
    for budget in budgets:
        for col,arm in enumerate(arms):
            name = arm+"_"+str(budget)
            take = schedule(times,trigger[:,col],possible>0,budget)
            alarms = pd.DataFrame(dict(i=times[take],event=possible[take],ready=ready[take],
                                      code=a.code.iat[0],budget=budget,arm=arm))
            logs.append(alarms)
            hits = alarms[alarms.event>0].set_index("event",verify_integrity=True)
            e[name] = (e.i-e.i.map(hits.i)).fillna(0).astype(int)
            assert e[name].between(0,10).all()
    return e,pd.concat(logs,ignore_index=True),int(qualified.sum())


def match(e,log):
    """Equal realized errors. Only post hoc, no scoring threshold is fitted here."""
    for arm in ("M2","M4"):
        e[arm+"_equal"] = 0
    spent = 0
    for code,a in log[(log.budget==8)&log.ready].groupby("code"):
        paths = {k:a[a.arm==k].sort_values("i") for k in ("M2","M4")}
        b = min(int((p.event==0).sum()) for p in paths.values())
        if b==0:
            continue
        spent += b
        for k,p in paths.items():
            last = p[p.event==0].iloc[b-1].i
            sub = p[p.i<=last]
            assert (sub.event==0).sum()==b
            use = (e.code==code)&e.i.isin(sub.event)
            e.loc[use,k+"_equal"] = e.loc[use,k+"_8"]
            assert use.sum()==(sub.event>0).sum()
    return spent


def timeline(frame,rows,t,dev):
    parts,logs,days = [],[],0
    prices = dict(tuple(frame.groupby("code")))
    for code,a in rows.groupby("code"):
        e,l,d = run_stock(prices[code],a,t,["M2","M4"] if dev else ARMS,[8] if dev else [4,8,12])
        parts.append(e)
        logs.append(l)
        days += d
    events = pd.concat(parts,ignore_index=True)
    events["year"] = CAL[events.i].year
    assert not events.duplicated(KEY).any()
    log = pd.concat(logs,ignore_index=True)
    return events,log,days

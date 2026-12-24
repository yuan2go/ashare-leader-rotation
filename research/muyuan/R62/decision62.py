"""Isolated long-only accounting diagnostic. No production or order imports."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from inputs62 import (BEGIN,CAL,LAYERS,LIMIT,MY,POOL,TARGETS,digest,raw_prices,read,save)
from inputs57 import BAD

CAPITAL = 2250000  # cents per stock
N = LIMIT-BEGIN+1
SWITCH = CAL.searchsorted("2023-08-28")


def bars(ev,out):
    assert digest(out/"lake.parquet")==read(out/"inputs.lock")["lake"]
    q = pd.read_parquet(out/"lake.parquet")
    p = q[q.trade_date<=CAL[LIMIT]].copy()
    p["i"] = CAL.get_indexer(p.trade_date)
    assert len(p)==len(POOL)*N and p.i.between(BEGIN,LIMIT).all()
    assert not p.duplicated(["i","code"]).any()
    ref = pd.read_csv(ev/"R34-verified/assets.csv.gz",dtype={"code":str},parse_dates=["dt"])
    a = p.merge(ref,left_on=["trade_date","code"],right_on=["dt","code"],how="left",validate="one_to_one")
    assert a.is_suspended.equals(a.is_suspended_at_open)
    isolated = BAD[BAD.close_mismatch]
    assert not isolated.date.between(CAL[BEGIN],CAL[LIMIT]).any()
    assert (a.adj_factor>0).all()
    for k,v in zip(["open","high","low","close"],"ohlc"):
        assert a[k].isna().equals(a.is_suspended) and a[v].isna().equals(a.is_suspended)
        np.testing.assert_allclose(a[k],a[v],rtol=0,atol=1e-9,equal_nan=True)
    ratio = (a.adj_factor/a.f).groupby(a.code)
    gap = float((ratio.max()/ratio.min()-1).max())
    assert (a.open.dropna()>0).all() and (a.close.dropna()>0).all()
    return p,dict(stock_days=len(p),suspended=int(p.is_suspended.sum()),matched=int(p.open.notna().sum()),
                  max_relative_factor_range=gap)


def cents(x):
    return int(np.floor(x+.500000001))


def terms(price,qty,sell,i,slip):
    raw = cents(price*qty*100)
    fill = cents(price*qty*100*(1+(-1 if sell else 1)*slip/10000))
    com = max(500,cents(fill*.00025))
    tax = cents(fill*(.001 if i<SWITCH else .0005)) if sell else 0
    return (fill if sell else -fill)-com-tax,com+tax,abs(fill-raw)


def sleeve(path,alarms,slip):
    cash,units = CAPITAL,0.
    owned = cut = False
    last_price = 0.
    until = -1
    result = []
    for day in path:
        i = day.i
        if i-1 in alarms:
            until = i+10
        active = i<until
        fee = impact = value = block = odd = 0
        op,f = day.open,day.adj_factor
        sell = owned and active and not cut
        buy = (not owned or cut) and not active
        if buy or sell:
            valid = (not day.is_suspended_at_open and np.isfinite(op+day.up_limit+day.down_limit)
                     and day.down_limit-.005<=op<=day.up_limit+.005)
            if not valid or (sell and op<=day.down_limit+.005) or (buy and op>=day.up_limit-.005):
                block = 1
            else:
                if sell:
                    qty = int(np.floor((units*f+1e-8)/200))*100
                else:
                    qty = int(cash/(op*10000))*100
                    while qty and cash+terms(op,qty,False,i,slip)[0]<0:
                        qty -= 100
                if qty:
                    flow,fee,impact = terms(op,qty,sell,i,slip)
                    cash += flow
                    units += (-qty if sell else qty)/f
                    value = (-1 if sell else 1)*cents(qty*op*100)
                    owned = True
                    cut = sell
                else:
                    odd = 1
                    if buy and owned:
                        cut = False
        if np.isfinite(day.close):
            last_price = day.close*f
        stock = cents(units*last_price*100)
        if value and not active and units>0:
            assert abs(stock/100-units*last_price)<.00501
        assert cash>=0 and units>=0 and (not units or last_price>0)
        result.append([cash+stock,stock,fee,impact,value,block,odd,int(active),int(cut),int(not owned)])
    return np.array(result,dtype=np.int64)


def summary(a):
    assert a.shape[0]==N
    x = a.sum(1)
    start = CAPITAL*a.shape[1]
    eq = np.r_[start,x[:,0]]
    r = np.diff(eq)/eq[:-1]
    gross = np.abs(a[:,:,4]).sum()
    return dict(net=float(eq[-1]/start-1),drawdown=float((1-eq/np.maximum.accumulate(eq)).max()),
                vol=float(r.std(ddof=1)*np.sqrt(242)),exposure=float((x[:,1]/x[:,0]).mean()),
                fee=int(x[:,2].sum())/100,slippage=int(x[:,3].sum())/100,
                turnover=float(gross/start),sells=int((a[:,:,4]<0).sum()),buys=int((a[:,:,4]>0).sum()),
                blocked=int(x[:,5].sum()),lot_limited_days=int(x[:,6].sum()),
                requested_days=int(x[:,7].sum()),reduced_days=int(x[:,8].sum()),
                uninvested_days=int(x[:,9].sum()),terminal_cut=int(x[-1,8]))


def run(ev,out):
    price,meta = bars(ev,out)
    assert digest(out/"alarms.parquet")==read(out/"score.lock")["alarms.parquet"]
    log = pd.read_parquet(out/"alarms.parquet",columns=["layer","target","budget","arm","code","i"])
    # Deliberately cannot see hit or maturity status.
    log = log[log.budget==8]
    path = {c:list(g.sort_values("i").itertuples()) for c,g in price.groupby("code")}
    export,book = {"audit":meta},{}
    for my in (False,True):
        codes = [c for c in POOL if (c==MY)==my]
        bucket = "hold_MY" if my else "hold"
        for slip in (2,7):
            tag = str(slip)
            initial = np.stack([sleeve(path[c],set(),slip) for c in codes],axis=1)
            export.setdefault(bucket,{})[tag] = summary(initial)
            book[bucket+"_"+tag] = initial
            for layer in LAYERS:
                key = layer+("_MY" if my else "")
                for t in TARGETS:
                    table = {}
                    for arm in ["B","M","I","J"]:
                        sub = log[(log.layer==layer)&(log.target==t)&(log.arm==arm)]
                        days = {c:set(v.i) for c,v in sub.groupby("code")}
                        result = np.stack([sleeve(path[c],days.get(c,set()),slip) for c in codes],axis=1)
                        table[arm] = summary(result)
                        book["_".join([key,t,tag,arm])] = result
                    export.setdefault(key,{}).setdefault(t,{})[tag] = table
    np.savez_compressed(out/"books.npz",**book)
    save(out/"decisions.json",export)
    print(meta,len(book))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(*map(Path,sys.argv[1:]))

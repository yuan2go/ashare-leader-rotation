"""Independent price paths, alarm schedule, bootstrap and cent-based transactions."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from inputs62 import BEGIN,CAL,LAYERS,LIMIT,MY,POOL,TARGETS,digest,read,save,raw_prices
from fit62 import ARMS,check_dev,seal
from check59 import independent_labels,near,weights
from power62 import PAIRS
from forward62 import check as journal


def one_stock(a,price,t,log,e):
    ratio = price/(price.rolling(11).max() if t=="dd" else price.shift())
    flag = (ratio<=(.90 if t=="dd" else .95)).astype(float).where(ratio.notna())
    j = np.flatnonzero(flag.eq(1)&flag.rolling(11).sum().eq(1))
    times = a.i.to_numpy()
    ready = a.dd.notna().to_numpy()
    arms = ARMS
    p = a[[k+"_"+t for k in arms]].to_numpy()
    threshold = np.full_like(p,np.inf)
    for i in range(60,min(120,len(p))):
        threshold[i] = np.percentile(p[:i],80,axis=0)
    if len(p)>120:
        v = np.lib.stride_tricks.sliding_window_view(p[:-1],120,axis=0)
        threshold[120:] = np.percentile(v,80,axis=2)
    lookup = {}
    for i in np.flatnonzero(ready&(np.arange(len(a))>=60)):
        k = times[i]
        for h in j[(j>k)&(j<=k+10)]:
            if t=="crash" or price.iloc[h]/price.iloc[k:h+1].max()<=.9:
                lookup[k] = h
    assert set(lookup.values())==set(e.i)
    seq = {(k,b):g.sort_values("i") for (k,b),g in log.groupby(["arm","budget"])}
    maximum = 0
    for col,arm in enumerate(arms):
        for b in (4,8,12):
            # Each alarm initially occupies all 242 dates. At maturity a successful
            # alarm cancels only its remaining scheduled occupancy.
            busy = np.zeros(len(CAL)+243,int)
            issued,hits = [],{}
            for idx in np.flatnonzero(p[:,col]>threshold[:,col]):
                k = times[idx]
                if busy[k]>=b or (issued and k-issued[-1]<10):
                    continue
                issued.append(k)
                busy[k:k+242] += 1
                if k in lookup:
                    busy[k+11:k+242] -= 1
                    assert lookup[k] not in hits
                    hits[lookup[k]] = lookup[k]-k
            assert busy.max()<=b
            maximum = max(maximum,int(busy.max()))
            recorded = seq.get((arm,b),log.iloc[:0])
            assert recorded.i.tolist()==issued
            assert recorded.event.tolist()==[lookup.get(k,0) for k in issued]
            assert recorded.ready.tolist()==ready[np.searchsorted(times,issued)].tolist()
            assert e[arm+"_"+str(b)].tolist()==[hits.get(k,0) for k in e.i]
    return maximum


def verify_books(out):
    report = read(out/"decisions.json")
    bars = pd.read_parquet(out/"lake.parquet")
    prices = bars.pivot(index="trade_date",columns="code",values=["open","close","adj_factor"])
    ndays = LIMIT-BEGIN+1
    num,entries = 0,0
    with np.load(out/"books.npz",allow_pickle=False) as books:
        for key in books.files:
            book = books[key]
            tag,slip = key.rsplit("_",1) if key.startswith("hold") else (None,key.split("_")[-2])
            if tag:
                ref = report[tag][slip]
            else:
                name,t,slip,arm = key.rsplit("_",3)
                ref = report[name][t][slip][arm]
            codes = [k for k in POOL if (k==MY)==("_MY" in key)]
            data = prices.loc[CAL[BEGIN:LIMIT+1]]
            op = data.open[codes].to_numpy()
            factor = data.adj_factor[codes].to_numpy()
            adj = (data.close[codes]*data.adj_factor[codes]).ffill().to_numpy()
            notional = book[:,:,4]
            shares = np.rint(notional/np.nan_to_num(op,nan=1)/100)
            trade = shares!=0
            assert np.isfinite(op[trade]).all() and (shares%100==0).all()
            assert np.max(abs(shares*np.nan_to_num(op)*100-notional))<.01
            fill = np.floor(abs(notional)*(1+np.sign(shares)*int(slip)/1e4)+.50000001)
            commission = np.where(trade,np.maximum(500,np.floor(fill/4000+.5)),0)
            taxrate = np.where(CAL[BEGIN:LIMIT+1]<pd.Timestamp("2023-08-28"),.001,.0005)
            tax = np.where(shares<0,np.floor(fill*taxrate[:,None]+.5),0)
            cash = 2250000+np.cumsum(-np.sign(shares)*fill-commission-tax,axis=0)
            mark = np.cumsum(shares/factor,axis=0)*adj*100
            assert np.all(cash>=0) and np.all(mark>=-1e-7)
            np.testing.assert_array_equal(cash,book[:,:,0]-book[:,:,1])
            assert np.max(abs(mark-book[:,:,1]))<.50001
            np.testing.assert_array_equal(commission+tax,book[:,:,2])
            np.testing.assert_array_equal(abs(fill-abs(notional)),book[:,:,3])
            total = np.r_[2250000*len(codes),book[:,:,0].sum(1)]
            near(total[-1]/total[0]-1,ref["net"])
            near((1-total/np.maximum.accumulate(total)).max(),ref["drawdown"])
            near(np.std(np.diff(total)/total[:-1],ddof=1)*np.sqrt(242),ref["vol"])
            num += 1
            entries += ndays*len(codes)
    return num,entries


def check(ev,out):
    journal(out)
    check_dev(out)
    seal(out,"eval")
    for k,v in read(out/"score.lock").items():
        assert digest(out/k)==v
    r = read(out/"results.json")
    p = pd.read_parquet(out/"eval.parquet")
    records = pd.read_parquet(out/"alarms.parquet")
    events = pd.read_parquet(out/"events.parquet")
    x = raw_prices(ev).c.unstack().reindex(CAL)
    x.index = np.arange(len(x))
    labels = independent_labels(x)
    book,entries = verify_books(out)
    bank = {w:weights(w) for w in [20,60,120]}
    summary = dict(sequences=0,first=0,intervals=0,alarms=len(records),max_busy=0,
                   books=book,stock_days=entries)
    for layer in LAYERS:
        a = p[p.layer==layer].merge(labels,on=["i","code"],how="left",validate="one_to_one")
        q = a[(a.code!=MY)&a.dd.notna()]
        for t in TARGETS:
            l = records[(records.layer==layer)&(records.target==t)]
            e = events[(events.layer==layer)&(events.target==t)]
            for code,g in a.groupby("code"):
                peak = one_stock(g.sort_values("i"),x[code],t,l[l.code==code],e[e.code==code])
                summary["max_busy"] = max(summary["max_busy"],peak)
                summary["sequences"] += len(ARMS)*3
            summary["first"] += len(e)
            for key,pair in PAIRS.items():
                for name,s in [("Brier",q),("recall",e[e.code!=MY])]:
                    ref = r[layer]["tests"][key+"_"+name+"_"+t]
                    mat = pd.DataFrame(index=s.index)
                    mat["n"] = 1.
                    for k in pair:
                        mat[k] = ((s[k+"_"+t]-s[t])**2 if name=="Brier" else (s[k+"_8"]>0).astype(float))
                    d = mat.groupby(s.i).sum().reindex(range(BEGIN,LIMIT+1),fill_value=0).to_numpy()
                    n,b,c = d.sum(0)
                    for w,counts in bank.items():
                        size,u,v = (counts@d).T
                        if name=="Brier":
                            skill,dist = 1-c/b,1-v/u
                            base,draw = (.99*b-c)/n,(.99*u-v)/size
                        else:
                            skill,dist = (c-b)/n,(v-u)/size
                            base,draw = skill-.01,dist-.01
                        near(skill,ref["effect"])
                        near(2*skill-np.percentile(dist,[97.5,2.5]),ref[str(w)]["interval"])
                        near((1+np.sum(draw>=2*base))/10001,ref[str(w)]["diagnostic_p"])
                        summary["intervals"] += 1
    print(summary)
    save(out/"crosscheck.json",summary)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check(*map(Path,sys.argv[1:]))

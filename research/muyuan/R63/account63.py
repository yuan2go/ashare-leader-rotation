"""Daily cent ledgers and the separate full-window attribution experiment."""
import numpy as np
import pandas as pd
from signals63 import ARMS,KEY,POOL,MY,span,seal,digest,read
from decision62 import CAPITAL,cents,terms

NAMES = ARMS+["HOLD"]
MAIN = np.array(POOL)!=MY


def weights(g,lo,hi):
    # The close at lo first changes the portfolio at open lo+1.
    x = g.set_index("i")[ARMS].reindex(range(lo,hi+1))
    x.iloc[1::5] = x.iloc[2::5] = x.iloc[3::5] = x.iloc[4::5] = np.nan
    w = x.shift().ffill().fillna(.8).to_numpy()
    return np.c_[w,np.ones(len(w))]


def account(days,w,slip):
    entries = np.zeros((len(days),len(NAMES),7),dtype=np.int64)
    for k,name in enumerate(NAMES):
        cash,units,pending = CAPITAL,0.,True
        for t,d in enumerate(days):
            if t%5==1 and name!="HOLD":
                pending = True
            flow = fee = impact = value = blocked = odd = 0
            if pending:
                if not (d.can_buy or d.can_sell):
                    blocked = 1
                else:
                    lot = d.open*10000
                    owned = units*d.adj_factor
                    gap = (cash+owned*d.open*100)*w[t,k]-owned*d.open*100
                    sell = gap<0
                    qty = int(abs(gap)/lot+1e-12)*100
                    if sell:
                        qty = min(qty,int((owned+1e-8)/100)*100)
                    if qty and not (d.can_sell if sell else d.can_buy):
                        blocked = 1
                    else:
                        while qty and not sell and cash+terms(d.open,qty,False,d.i,slip)[0]<0:
                            qty -= 100
                        if qty:
                            flow,fee,impact = terms(d.open,qty,sell,d.i,slip)
                            value = (-1 if sell else 1)*cents(d.open*qty*100)
                            units += (-1 if sell else 1)*qty/d.adj_factor
                            cash += flow
                        else:
                            odd = 1
                        pending = False
            stock = cents(units*d.mark*100)
            assert cash>=0 and units>=-1e-8 and stock>=0
            entries[t,k] = cash+stock,stock,fee,impact,value,blocked,odd
    return entries


def residual(w,h,d):
    p = d/d.sum()
    x = h-p@h
    r = w-(w@p)[...,None]
    if p@(x*x)>1e-20:
        r -= (r@(p*x)/(p@(x*x)))[...,None]*x
    return r


def match(w,h,d):
    e = residual(w,h,d)
    scale = np.abs(e).max(axis=-1,keepdims=True)
    z = .8+.15*np.divide(e,scale,where=scale>1e-12,out=np.zeros_like(e))
    check(z,h,d)
    return z


def check(z,h,d):
    delta = (z-.8)*d/d.sum()
    assert abs(delta.sum(-1)).max()<1e-10 and abs(delta@h).max()<1e-10
    assert z.min()>=0 and z.max()<=1


def rotate(w,h,d,rng):
    tv = np.abs(np.diff(w)).sum()
    if tv<=1e-12:
        return None
    n = len(w)
    r = residual(w[(np.arange(n)-np.arange(1,n)[:,None])%n],h,d)
    variation = abs(np.diff(r,axis=1)).sum(1)
    ok = variation>1e-12
    z = .8+r[ok]*(tv/variation[ok,None])
    z = z[(z.min(1)>=0)&(z.max(1)<=1)]
    if not len(z):
        return None
    check(z,h,d)
    assert abs(abs(np.diff(z,axis=1)).sum(1)-tv).max()<1e-10
    return z[rng.integers(len(z),size=999)].T


def compute(out,phase,layer,rng=None):
    seal(out,phase)
    assert digest(out/"prices.parquet")==read(out/"inputs.lock")["prices"]
    lo,hi = span(phase)
    n = hi-lo+1
    a = pd.read_parquet(out/"prices.parquet",filters=[("i",">=",lo),("i","<=",hi)])
    p = pd.read_parquet(out/(phase+".parquet"))
    p = p[p.layer==layer]
    slips = [2,7] if phase=="eval" else [2]
    books = {s:[] for s in slips}
    random = {k:np.zeros((n,999)) for k in ARMS[1:5]} if rng else {}
    gross = np.zeros((n,len(POOL),len(ARMS)))
    raw = np.zeros_like(gross)
    for j,code in enumerate(POOL):
        path = a[a.code==code].sort_values("i")
        assert path.i.tolist()==list(range(lo,hi+1))
        w = weights(p[p.code==code],lo,hi)
        days = list(path.itertuples(index=False))
        for s in slips:
            books[s].append(account(days,w,s))
        loc = np.flatnonzero(path.can_buy&path.can_sell)
        end = np.r_[loc[1:],n-1]
        d = np.diff(np.r_[loc,n])
        h = path.lag_hv.to_numpy()[loc]
        op = (path.open*path.adj_factor).to_numpy()[loc]
        gain = np.diff(np.r_[op,path.mark.iloc[-1]])/op
        assert np.isfinite(gain+h).all()
        x = w[loc,:-1].T
        z = match(x,h,d)
        np.add.at(gross[:,j],end,z.T*gain[:,None])
        np.add.at(raw[:,j],end,x.T*gain[:,None])
        if code!=MY:
            for k in list(random):
                u = rotate(z[ARMS.index(k)],h,d,rng)
                if u is None:
                    del random[k]
                else:
                    np.add.at(random[k],end,u*gain[:,None]/MAIN.sum())
    result = {}
    for s in slips:
        b = np.stack(books[s],axis=1)
        previous = np.full_like(b[...,0],CAPITAL)
        previous[1:] = b[:-1,...,0]
        cost = ((b[...,2]+b[...,3])/previous)[:,:,:5].mean(2,keepdims=True)
        result[s] = (b,gross-cost,raw-cost)
        for k in random:
            if s==2:
                random[k] -= cost[:,MAIN].mean(1)
    return result,random

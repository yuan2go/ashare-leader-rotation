"""R63 cent execution, equal-cost attribution and common calendar rotations."""
import numpy as np
import pandas as pd

from signals65 import (PAIRS,CORE,ARMS,NAMES,POOL,MY,span,sealed,verify_input,digest)
from account63 import CAPITAL,MAIN,account,NAMES as LAYOUT
from book64 import path,align
from measure63 import draw

# R63 execution only treats the last (buy-and-hold) column specially.
assert len(NAMES)==len(LAYOUT) and NAMES[-1]==LAYOUT[-1]=="HOLD"


def targets(pred,lo,hi):
    a = pred.set_index("i")[ARMS].reindex(range(lo,hi+1))
    a.loc[(a.index-lo)%5!=0] = np.nan
    return np.c_[a.shift().ffill().fillna(.8).to_numpy(),np.ones(len(a))]


def rotate(w,parts,shuffled,feasible):
    # All stocks and strategies use exactly the same offsets on the market calendar.
    loc,d,h,gain,end,_,z = parts
    index = (loc[None,:]-np.arange(1,len(w))[:,None])%len(w)
    for j in range(len(CORE)):
        raw = w[index,j]
        tv = abs(np.diff(z[j])).sum()
        adjusted,ok = align(raw,h,d,tv)
        feasible &= ok
        for arm,x in zip(shuffled,(raw,adjusted)):
            # The final open may have two gains booked to the same calendar date.
            arm[:,end[:-1],j] += x[:,:-1]*(gain[:-1]/MAIN.sum())
            arm[:,end[-1],j] += x[:,-1]*(gain[-1]/MAIN.sum())


def compute(ev,out,phase,layer):
    lo,hi = span(phase)
    n = hi-lo+1
    price = ev/"R63/v1/prices.parquet"
    assert digest(price)==verify_input(out)["prices"]
    daily = pd.read_parquet(price,filters=[("i",">=",lo),("i","<=",hi)])
    pred,m = sealed(out,phase)
    pred = pred[pred.layer==layer]
    slips = (2,7) if phase=="eval" else (2,)
    ledgers = {s:[] for s in slips}
    gross = np.zeros((n,len(POOL),len(ARMS)))
    raw = np.zeros_like(gross)
    shuffled = np.zeros((2,n-1,n,len(CORE))) if phase=="eval" else None
    feasible = np.ones(n-1,bool)
    weights = []
    for j,code in enumerate(POOL):
        g = daily[daily.code==code].sort_values("i")
        assert g.i.tolist()==list(range(lo,hi+1))
        w = targets(pred[pred.code==code],lo,hi)
        weights.append(w)
        days = list(g.itertuples(index=False))
        for s in slips:
            ledgers[s].append(account(days,w,s))
        parts = path(g,w)
        loc,d,h,gain,end,x,z = parts
        np.add.at(gross[:,j],end,z.T*gain[:,None])
        np.add.at(raw[:,j],end,x.T*gain[:,None])
        if shuffled is not None and code!=MY:
            rotate(w,parts,shuffled,feasible)
    books = {}
    for s in slips:
        b = np.stack(ledgers[s],axis=1)
        prev = np.roll(b[...,0],1,axis=0)
        prev[0] = CAPITAL
        fees = ((b[...,2]+b[...,3])/prev)[:,:,:len(CORE)].mean(2,keepdims=True)
        books[s] = (b,gross-fees,raw-fees)
        if s==2 and shuffled is not None:
            shuffled -= fees[:,MAIN].mean(1)
    return books,np.stack(weights,axis=1),shuffled,feasible,m,pred


def effect(a):
    r = a.mean(axis=-2)*242
    d = draw(a.swapaxes(-1,-2))
    t,c = np.array([(CORE.index(x),CORE.index(y)) for x,y in PAIRS]).T
    return np.stack((r[...,t]-r[...,c],d[...,c]-d[...,t]),axis=-1)

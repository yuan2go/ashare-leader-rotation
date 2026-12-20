"""Public prediction diagnostics. Statistical unit is the synchronized market date."""
import numpy as np
import pandas as pd
from paths51 import D, CAL, START, TASKS, MODELS
from evaluate50 import holm, auc

RULES = [("H1","F","X","T"),("H2","P","X","T"),("H3","RK","X","T"),
         ("H4","RK","A","V"),("H5","RK","E","T")]


def estimate(t):
    n = len(CAL)-START
    # Aggregate sufficient statistics once, keeping empty dates.
    x = [np.ones(len(t))]
    for k in TASKS:
        x.extend((t[k+"_"+m].values-t[k].values)**2 for m in MODELS)
    daily = np.zeros((n,len(x)))
    np.add.at(daily,t.i.to_numpy()-START,np.column_stack(x))
    rows,details = [],[]
    for b in D["blocks"]:
        # Block sums computed via prefix differences. No sampling across stocks.
        pref = np.vstack([np.zeros(len(x)),np.tile(daily,(2,1)).cumsum(0)])
        starts = np.random.default_rng(D["seed"]).integers(n,size=(D["bootstrap"],(n+b-1)//b))
        ends = starts+np.minimum(b,n-np.arange(starts.shape[1])*b)
        sums = (pref[ends]-pref[starts]).sum(1)
        check = np.concatenate([np.arange(i,j)%n for i,j in zip(starts[0],ends[0])])
        assert len(check)==n and np.allclose(sums[0],daily[check].sum(0))
        sums = np.vstack([daily.sum(0),sums])
        def loss(k,m):
            return sums[:,1+TASKS.index(k)*len(MODELS)+MODELS.index(m)]/sums[:,0]
        group = []
        for name,tasks,m,ref in RULES:
            pv = []
            support = t.i.nunique()>=500
            for k in tasks:
                y = t[k]
                support &= min(y.sum(),len(y)-y.sum())>=100
                base,new = loss(k,ref),loss(k,m)
                gain = 1-new/base
                gap = (1-D["gain"])*base-new
                q = gain[0]-np.quantile(gain[1:]-gain[0],[.975,.025])
                p = (1+np.sum(gap[1:]-gap[0]>=gap[0]))/len(gap)
                pv.append(p)
                details.append([b,name,k,m,ref,base[0],new[0],gain[0],*q,gap[0],p])
            group.append([b,name,tasks,m,ref,support,max(pv) if support else 1.])
        for row,p in zip(group,holm([r[-1] for r in group])):
            rows.append(row+[p,"INCONCLUSIVE" if not row[-2] else "PASS" if p<=D["alpha"] else "FAIL"])
    return (pd.DataFrame(rows,columns="block test tasks model base support p holm decision".split()),
            pd.DataFrame(details,columns="block test task model base old new gain low high margin p".split()))


def subsets(t,h):
    yield "all","all",t
    for name,by in [("year",t.date.str[:4]),("group",t.group),("side",t.d),("stock",t.code),
                    ("stable",t.stable),("offset",(t.i-START)%h)]:
        for k,q in t.groupby(by):
            yield name,k,q
            if name=="stock" and t.code.nunique()>1:
                yield "drop",k,t[t.code!=k]


def scores(t,h,panel,rows,cal):
    for name,key,g in subsets(t,h):
        for k in TASKS:
            y = g[k].values
            pred = g[[k+"_"+m for m in MODELS]].values
            loss = np.mean((pred-y[:,None])**2,axis=0)
            rank = [auc(y,v) if name=="all" else np.nan for v in pred.T]
            rows.append([h,panel,name,key,k,len(y),y.mean(),*loss,*rank,1-loss[-1]/loss[0]])
            if name=="all":
                for m,p in zip(MODELS,pred.T):
                    bins = np.minimum(9,(10*p).astype(int))
                    for j in np.unique(bins):
                        mask = bins==j
                        cal.append([h,panel,k,m,j,mask.sum(),p[mask].mean(),y[mask].mean()])

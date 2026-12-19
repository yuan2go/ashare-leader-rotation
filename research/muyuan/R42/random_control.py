"""Permutation constrained by first-report vintage and realized fills, plus causal MC."""
from book import *
from collections import Counter, defaultdict
from multiprocessing import Pool
from copy import copy
N=1000
def run(k):
    m=Market(k)
    ix=cal.searchsorted(FIRST)
    mid=cal.searchsorted(CUT)
    root=replay(m,'H',stop=ix)[0]
    assert root.lastHigh==-100 and root.sale<0
    # Draw a uniform assignment of the observed 1/2/3/skip multiset.
    # Exact conditioning is diagnostic, not an online rule.
    rng=np.random.default_rng([42,int(k),1]);online=np.random.default_rng([42,int(k),2])
    b,marks,fills,trades,_=replay(m,'B')
    acts={cal.get_loc(t[3]):cal.get_loc(t[2])-cal.get_loc(t[3]) for t in fills if t[1]=='sell'}
    assert set(acts)<=set(m.first) and set(acts.values())<={1,2,3}
    assert len(acts)==b.sales
    def strata(i):return (cal[i][:4], i>=mid)
    quota=Counter(strata(cal.get_loc(t[0])) for t in fills if t[1]=='sell')
    groups=defaultdict(list)
    for i in m.first:groups[strata(i)].append(i)
    schedule=[(days,[acts.get(i,0) for i in days]) for days in groups.values()]
    mutable=sum(len(days) for days,lags in schedule if len(set(lags))>1)
    def play(plan):
        s,path,_,closed,_=replay(m,'MC',state=copy(root),start=ix,lagmap=plan,light=True)
        sale=[t[2] for t in closed]+([s.sale] if s.sale>=0 else [])
        assert len(sale)==s.sales
        return s,path,closed,sale
    z,y,_,_=play(acts)
    assert z.prev==b.prev and z.shares==b.shares
    np.testing.assert_allclose([t[0] for t in y],[t[1] for t in marks[ix-m.start:]],rtol=0,atol=1e-6)
    cum=np.array([[m.hot[d].q0,m.hot[d].q1,m.hot[d].q2,m.hot[d].q3] for d in m.first]).reshape(-1,4).cumsum(1)
    rows=[];info=[]
    for kind in ['match','online']:
        n=trials=0;seen=set()
        while n<N:
            trials+=1
            if trials>100000:raise RuntimeError(('insufficient support',k))
            if kind=='match':
                plan={d:int(lag) for days,lags in schedule for d,lag in zip(days,rng.permutation(lags))}
            else:
                plan=dict(zip(m.first,(online.random((len(cum),1))>cum[:,:3]).sum(1).tolist()))
            s,path,closed,sale=play(plan)
            if kind=='match' and Counter(strata(i) for i in sale)!=quota:continue
            seen.add(tuple(sale))
            nav=np.r_[root.prev,np.array(path)[:,0]]
            for name,beg,end in [('main',ix,mid),('late',mid,m.stop),('active',ix,m.stop)]:
                v=nav[beg-ix:end-ix+1]
                # risk of completed sales by origin of execution, observed by each period end
                g=[t[6] for t in closed if beg<=t[2] and t[3]<end]
                rows.append([k,U[k],kind,n,name,math.log(v[-1]/v[0])/(len(v)-1),
                             v[-1]/v[0]-1,min(v/np.maximum.accumulate(v)-1),
                             sum(beg<=i<end for i in sale),len(g),sum(a<=-.05 for a in g),
                             min(g,default=np.nan),s.shares if m.real and name!='main' else np.nan])
            n+=1
        info.append([k,kind,len(m.first),len(acts),mutable,trials,len(seen)])
    return rows, info
if __name__=='__main__':
    with Pool(5) as pool:res=pool.map(run, sorted(U))
    r=frame([r for a,b in res for r in a],
            'code sector kind draw win logDay ret dd sales closed heavy worst finalMY')
    info=frame([r for a,b in res for r in b],'code kind first soldB mutable attempts uniqueSalePaths')
    save(info,'random_audit')
    gz(r,'draws')
    print('draw-window rows',len(r),'attempts',info.attempts.sum())

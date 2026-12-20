"""Offline causal attribution is impossible using future confirmation.
These fixed-selection bridges are ex-post accounting contrasts only."""
from common import *
N=1000
def run(k):
    m=Market(k)
    ix=cal.get_loc(FIRST);mid=cal.get_loc(CUT)
    bench={r:replay(m,r) for r in ['H',*arms]}
    ex=[z for z in bench['B'][2] if z[1]=='sell']
    accepted={cal.get_loc(t[3]):cal.get_loc(t[2])-cal.get_loc(t[3]) for t in ex}
    assert len(accepted)==len(ex) and set(accepted.values())<={1,2,3}
    def cell(i):return (cal[i][:4],int(i>=mid))
    target=Counter(cell(cal.get_loc(t[0])) for t in ex)
    groups=defaultdict(list)
    for d in accepted:groups[cell(d)].append(d)
    bins=[(u,[accepted[j] for j in u]) for u in groups.values()]
    flex=sum(len(g) for g,a in bins if len(set(a))>1)
    # Only the first eligible close within each ex-post selected wave can activate.
    # Non-F high dates must still advance the detector.
    mm=copy(m)
    mm.hot={i:t._replace(F=i in accepted) for i,t in m.hot.items()}
    det={'selectedA':replay(mm,'A'),'selectedD1':replay(mm,'D1')}
    det.update(bench)
    for r in ('selectedA','selectedD1'):
        sells=[t for t in det[r][2] if t[1]=='sell']
        assert set(cal.get_loc(t[3]) for t in sells)==set(accepted)
    stats=[];legs=[]
    for r,p in det.items():
        stats.extend(outputs(m,p,r))
        for x in convert(m,p[3]):legs.append([k,r,*x])
        if p[0].sale>=0:
            s=p[0]
            legs.append([k,r,m.date(s.origin),m.date(s.signal),m.date(s.sale),'',-1,'open',np.nan,np.nan,s.lost])
    root=replay(m,'H',stop=ix)[0]
    def play(plan):
        s,rows,_,closed,_=replay(mm,'MC',state=copy(root),start=ix,lagmap=plan,light=True)
        sold=[c[2] for c in closed]+([s.sale] if s.sale>=0 else [])
        return s,rows,closed,sold
    z,y,_,_=play(accepted)
    assert z.prev==bench['B'][0].prev and z.shares==bench['B'][0].shares
    assert [t[0] for t in y]==[t[1] for t in bench['B'][1][ix-m.start:]]
    rng=np.random.default_rng([42,int(k),4])
    trials=n=0;paths=set();draws=[]
    while n<N:
        trials+=1
        assert trials<=100000
        plan={d:int(t) for ds,a in bins for d,t in zip(ds,rng.permutation(a))}
        s,y,c,sale=play(plan)
        if Counter(cell(i) for i in sale)!=target:continue
        assert len(sale)==len(ex)
        paths.add(tuple(sale))
        nav=np.r_[root.prev,np.array(y)[:,0]]
        for win,i,j in [('main',ix,mid),('late',mid,m.stop),('active',ix,m.stop)]:
            v=nav[i-ix:j-ix+1]
            g=[t[6] for t in c if t[2]>=i and t[3]<j]
            draws.append([k,sample(k),n,win,v[-1]/v[0]-1,min(v/np.maximum.accumulate(v)-1),
                          1e4*math.log(v[-1]/v[0])/(j-i),sum(i<=a<j for a in sale),len(g),
                          sum(a<=-.05 for a in g),s.shares if m.real and win!='main' else np.nan])
        n+=1
    return stats,legs,draws,[k,sample(k),len(m.first),len(ex),flex,trials,len(paths)]
def main():
    with Pool(5) as pool:r=pool.map(run,sorted(U))
    a=table([t for z in r for t in z[0]],cols,'controlled.csv')
    check_reference(a)
    s=summary(a);emit(s,'controlled_summary.csv')
    table([t for z in r for t in z[1]],'code rule '+cyccols,'controlled_cycles.csv.gz')
    table([z[3] for z in r],'code sample first selected mutable attempts distinct','support.csv')
    draws=table([t for z in r for t in z[2]],'code sample draw win ret dd logBP sales closed heavy endMY','fixed_draws.csv.gz')
    agg=draws.groupby(['sample','win','draw']).agg(ret=('ret','mean'),dd=('dd','mean'),bp=('logBP','mean'),
          sales=('sales','sum'),closed=('closed','sum'),heavy=('heavy','sum')).reset_index()
    out=[];deltas=[]
    for (g,w),v in agg.groupby(['sample','win']):
        f=s[(s['sample']==g)&(s.win==w)].set_index('rule')
        b=f.loc['B']
        assert len(v)==N and v.sales.eq(b.sales).all()
        out.append([g,w,b.sales,b.ret,v.ret.mean(),*v.ret.quantile([.025,.975]),b.dd,v.dd.mean(),b.logBP,v.bp.mean(),
                    (1+sum(v.bp>=b.logBP-1e-8))/(N+1),b.heavy,v.heavy.mean(),v.closed.mean()])
        for col in ['ret','dd','logBP','heavy']:
            vals=f[col].loc[['A','selectedA','selectedD1','B']].values
            ds=np.diff(vals)
            np.testing.assert_allclose(ds.sum(),vals[-1]-vals[0],atol=1e-10)
            deltas.append([g,w,col,*ds,ds.sum()])
    table(out,'sample win sales B mean q025 q975 Bdd meanDD Bbp meanBP tail Bheavy meanHeavy meanClosed','fixed_random.csv')
    table(deltas,'sample win metric filter lag1 confirmation total','decomposition.csv')
    print(len(draws),'stock-window draws matched, exactly reconstructed every B NAV')
if __name__=='__main__':main()

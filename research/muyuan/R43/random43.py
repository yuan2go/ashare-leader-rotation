"""No rejection. One reproducible stream per security and Monte Carlo draw.
Only development data. Unobserved years do not enter probability tables.
"""
from kernel import *
from collections import defaultdict
def chance(ms,m,i):
    year=m.dates[i][:4];cut=np.searchsorted(m.dates,year)
    alln=np.zeros(4);nz=alln.copy()
    def z(x,j):return x.bstate[j],x.vstate[j]
    for x in ms.values():
        if x.g==m.g or x.k==MY:continue
        for d,a in x.alert.items():
            if a!=1 or d+3>=cut or d+3>x.end:continue
            u=next((j for j in (1,2,3) if x.alert.get(d+j)==2),0)
            alln[u]+=1
            if z(x,d)==z(m,i):nz[u]+=1
    prob=(nz+20*(alln/alln.sum() if alln.sum() else np.full(4,.25)))/(nz.sum()+20)
    return [m.k,i,*z(m,i),alln.sum(),nz.sum(),*prob]
def paths(ms,m):
    alerts=sorted(i for i,v in m.alert.items() if v==1)
    probs=[chance(ms,m,i) for i in alerts];dist=np.cumsum(np.array([z[-4:] for z in probs],float),axis=1)
    plan=np.array([(np.random.default_rng(np.random.SeedSequence([43,int(m.k),j,1])).random((len(alerts),1))>dist).sum(1)
                  for j in range(1000)],dtype='uint8')
    assert np.max(plan)<=3
    return probs,alerts,plan
def simulate(m,r,alerts,plan,home):
    # Compress identical action prefixes by grouping full instructions only for replay.
    # No decision uses that grouping. No outcome enters sampling.
    init=Book('random',r)
    for i in range(m.start,m.first):init.day(m,i)
    nav=np.zeros((m.end-m.first+1,len(plan)))
    groups=defaultdict(list)
    for n,row in enumerate(plan):groups[tuple(i+int(a) for i,a in zip(alerts,row) if a)].append(n)
    records=[];cache={}
    def advance(b,i):
        # Cache only fractions while a trade is open. Relative price trigger and
        # timestamps are invariant to size. Reprice every buy/sell, including minima.
        if m.raw or not b.e or b.pending is not None:return b.day(m,i)
        key=(b.e.due,i)
        if key not in cache:
            prev=len(b.issued);b.day(m,i)
            cache[key]=(b.issued[prev:],b.unknown)
            return
        signals,uncertain=cache[key];b.morning(m,i)
        if b.e.D==i:b.sell(m,b.e.due)
        if b.e and signals:
            t,due,why=signals[0];b.commit(t,due-r.delay,why)
            if due//48==i:
                while b.pending is not None and b.pending//48==i:b.buy(m,b.pending,'cover')
        # Only timing is memoized. Prior uncertainty never propagates across draws.
        if m.stale[i] or i in m.black:b.unknown=True
    for gid,(days,draws) in enumerate(groups.items()):
        b=copy.copy(init);b.fresh=init.fresh.copy();b.lots=init.lots.copy()
        b.orders=[];b.issued=[]
        prescribed=set(days)
        v=np.empty(len(nav));i=m.first
        todo=sorted({*days,*(m.actions if m.raw else []),m.end+1})
        while i<=m.end:
            # Between events with no cash changes q and cash are exactly constant.
            if not m.raw and not b.e and not b.fresh and not b.recv and i not in prescribed and not (m.raw and i in m.actions):
                j=next(d for d in todo if d>i)
                v[i-m.first:j-m.first]=b.q*m.c[i:j]+b.reserve
                i=j;continue
            advance(b,i)
            if i in prescribed:
                if b.e:b.record(i*48+47,'skip',reason='busy')
                elif m.stale[i]:b.record(i*48+47,'skip',reason='unknown');b.unknown=True
                else:b.submit(lock(m,b,i,m.k+'r'+str(i)))
            v[i-m.first]=b.state(m,i)[6];i+=1
        nav[:,draws]=v[:,None]
        records.extend([[gid,*o] for o in b.orders])
        if gid<2:
            check=copy.deepcopy(init)
            for i in range(m.first,m.end+1):
                check.day(m,i)
                if i in prescribed and not check.e and not m.stale[i]:check.submit(lock(m,check,i,m.k+'r'+str(i)))
                assert abs(check.state(m,i)[6]-v[i-m.first])<.00001,(m.k,r,i)
    save(home/(m.k+'.csv.gz'),records,'path_group '+ORDER)
    np.save(home/(m.k+'.npy'),nav)
    return nav
def main():
    from admission import guard
    guard("historical")
    import sys
    if len(sys.argv)!=1: raise SystemExit("historical only")
    ms=universe()
    for mode in ('pool','raw'):
        sub={k:m.mode(mode=='raw') for k,m in ms.items() if mode=='pool' or k in COVER}
        probs=[];plans={}
        for k,m in sub.items():
            p,alerts,plan=paths(sub,m);plans[k]=(alerts,plan);probs+=p
        save(PUB/('prob_'+mode+'.csv'),probs,'code i market vol n nz skip wait1 wait2 wait3')
        np.savez_compressed(PUB/('plans_'+mode+'.npz'),**{k:z[1] for k,z in plans.items()})
        for sc in SCENES:
            home=PRIV/(mode+'_'+sc)/'random';home.mkdir(parents=True,exist_ok=True)
            for k,m in sub.items():simulate(m,Rules(sc),*plans[k],home)
            print(mode,sc,'1000 each',len(sub),flush=True)
if __name__=='__main__':main()

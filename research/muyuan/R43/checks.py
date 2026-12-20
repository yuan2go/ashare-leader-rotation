"""Synthetic contracts and real process-boundary replay. Only trusted local scratch."""
from run43 import *
from random43 import paths
from stats43 import holm,counts
def same(a,b):
    np.testing.assert_allclose(a,b,rtol=1e-12,atol=1e-9,equal_nan=True)
def synthetic(m):
    m=copy.deepcopy(m);m.mode(True)
    for x in (m.c,m.o,m.bar,m.close):x[:]=10.
    m.mult[:]=1;m.stale[:]=False;m.actions={};m.status={};m.black=set()
    i=m.first;d=i+1;t=d*48
    def init(scene='free'):
        b=Book('B_N',Rules(scene),0);b.lots=[(2000,i-1,0)]
        return b,lock(m,b,i,'synthetic')
    b,e=init()
    assert (e.q,e.P,e.N,e.D,e.T)==(1000,10,10000,d,d+5)
    c,h,w,y,k=local(m,b,e,risk=True)
    assert len(c.risks)==240 and y==0 and w==h and c.reason=='timeout'
    assert (after(t),after(t+22),after(t+23),after(t+47))==(t+2,t+24,t+24,t+48)
    for x in (.001,None,-1):
        z=local(m,b,e,lambda *args:x)[0]
        assert c.orders==z.orders
    u=local(m,b,e,lambda *args:.001001)[0]
    assert len(u.issued)==1 and u.issued[0][:2]==(t,t+2) and u.last==e.T
    # First bar threshold, same slot illegal. Last bar across overnight.
    m.close[d,0]=9.69;assert local(m,b,e)[0].issued[0][1]==t+2;m.close[d,0]=10
    m.close[d,47]=9.69;assert local(m,b,e)[0].issued[0][1]==t+48;m.close[d,47]=10
    m.o[d+1]=9.6;assert local(m,b,e)[0].issued[0][1]==t+49;m.o[d+1]=10
    for status in ('DOWN','HALT','NO_FILL','UNKNOWN'):
        m.status={t:status};u,H,W,Y,S=local(m,b,e)
        assert not u.e and u.sold==0 and ((status=='UNKNOWN' and np.isnan(Y)) or (S=='ZERO' and Y==0))
    m.status={e.T*48+j:'UP' for j in range(48)}
    u,H,W,Y,S=local(m,b,e)
    assert S=='OPEN' and u.wallet==10000 and u.pending==(e.T+1)*48
    u.day(m,e.T+1);assert not u.e
    m.status={};m.cap={t:499}
    z,h,w,y,k=local(m,b,e)
    assert z.sold==400 and len([o for o in z.orders if o[2]=='sell'])==1 and y==0
    m.cap={};m.close[d,1]=9.6;m.bar[d,3]=9.6
    m.o[e.T]=8.5
    early=local(m,b,e,force=t)[3];late=local(m,b,e)[3]
    assert early<late # earlier repurchase can be worse
    m.o[e.T]=10.;m.close[d,1]=m.bar[d,3]=10.
    b,e=init('base')
    z,h,w,y,k=local(m,b,e)
    assert y<0 and abs(w-h+z.fees+(10*.0002)*(1000+z.q))<1e-6
    b.reserve=20000.;b.submit(e)
    for j in range(d,d+6):b.day(m,j)
    assert b.reserve==20000. and b.cash>20000. and b.q<2000
    assert b.fresh[0][0]==e.T+1
    assert b.q*10+b.cash < 2000*10+20000
    assert (1100*10+0)<(1000*10+1100)
    # 930 yuan cannot buy one lot. Cover releases dust at the same open.
    rr,ee=init('base');rr.arm='B_R_native';rr.reserve=930.;rr.submit(ee)
    for j in range(d,d+6):rr.day(m,j)
    assert rr.reserve==930 and rr.cash>1005 and rr.q==1900
    rr.day(m,d+6);assert rr.q==2000 and rr.cash<1000
    b.external(t+6*48,2000);assert b.flow==2000
    b=Book('H_R',Rules('free'),0);b.lots=[(1000,i-1,0)]
    m.actions={d:(1.,.2,d+2,d+1)}
    m.c[d:]=7.5
    b.day(m,d);assert b.cash==0 and b.state(m,d)[6]==10000.
    b.day(m,d+1);assert b.q==1200 and b.cash==0 and b.state(m,d+1)[6]==10000.
    b.day(m,d+2);assert b.reserve==0 and b.cash==1000 and b.q==1200
    m.c[d+2:]=10
    e=lock(m,b,d+2,'tax');b.submit(e);b.day(m,d+3)
    assert b.q==700 and b.tax==120 and b.wallet==5880 and b.liability==0
    assert take([(100,i,0),(100,i+1,0)],100,i+1,m)[0]==[(100,i+1,0)]
    assert [taxrate('2025-01-01',x) for x in ('2025-02-01','2025-02-02','2026-01-02')]==[.20,.10,0.]
    print('cash, costs, rights, taxes, one slot, suspension, unknown, partial, opportunity cost, timing OK')
def prefix_check(ms,heads):
    m=ms[MY].mode(False)
    z=np.load('r34/'+MY+'.npz')
    o,c,v=[z[k][:144].astype(float) for k in 'ocv']
    ref=prefix(o,c,v)
    for k in range(1,49):
        x=[]
        for a in [o,c,v]:
            cut=a.copy();cut[-1,k:]=np.nan;x.append(cut)
        same(prefix(*x)[-1,:k],ref[-1,:k])
    a=prefix(o,c,v*3.15);same(ref[:,:,:5],a[:,:,:5])
    b=Book('H_R',Rules()); i=next(i for i,a in m.alert.items() if a==2)
    for j in range(m.start,i+1):b.day(m,j)
    e=lock(m,b,i,'prefix')
    vec=m.vec('sell',e.decision,sell_pre(m,b,e))
    x=copy.deepcopy(m)
    for a in (x.c,x.bar,x.close,x.o,x.daily,x.x):a[i+1:]=np.nan
    x.F={j:v for j,v in x.F.items() if j<=i};x.alert={j:v for j,v in x.alert.items() if j<=i}
    same(vec,x.vec('sell',e.decision,sell_pre(x,b,e)))
    assert sell_pre(x,b,e)==sell_pre(m,b,e)
    pre=play(m,Rules(),heads,stop=i);alt=play(x,Rules(),heads,stop=i)
    assert pre[1]==alt[1] and pre[0][REF].orders==alt[0][REF].orders
    assert not set(PRE)&set(POST)
    for task in TASKS:
        assert names(task,'DPV')[:len(names(task,'DP'))]==names(task,'DP')
    g=np.random.default_rng(43);x=g.normal(size=(120,7));x[1,0]=np.nan
    y=g.normal(size=120);w=np.ones(120)
    assert Ridge(x,y,w).encode()==Ridge(x,y,w).encode()
    same(holm(np.array([.02,.005,.6,.01])),[.04,.02,.6,.03])
    p,t,u=paths(ms,m)
    for j in range(1000):
        rng=np.random.default_rng(np.random.SeedSequence([43,int(MY),j,1]))
        for i,prob in enumerate(p[:5]):assert (rng.random()>np.cumsum(prob[-4:])).sum()==u[j,i]
    print('48 truncated prefixes, price nesting, future alignment, deterministic models and 1000 seed streams OK')
def snaps(ms,heads,save_mode):
    # Independent call of this command must deserialize from disk.
    path=PRIV/'resume';path.mkdir(exist_ok=True)
    # Restore predeclared random streams with their own independent process boundary.
    f=PRIV/'stream_states.json'
    if save_mode:
        states=[]
        for j in range(1000):
            g=np.random.default_rng(np.random.SeedSequence([43,int(MY),j,1]))
            g.random(5);states.append(g.bit_generator.state)
        dump(f,states)
    else:
        for j,state in enumerate(json.loads(f.read_text())):
            g=np.random.default_rng(43);g.bit_generator.state=state
            expected=np.random.default_rng(np.random.SeedSequence([43,int(MY),j,1])).random(25)
            same(expected[5:],g.random(20))
        print('1000 generator states independently restored')
    proof=[]
    for k in (MY,'601088','600428'):
        m=ms[k].mode(k=='600428')
        full=play(m,Rules(),heads)
        alerts=[i for i,v in m.alert.items() if v==2]
        i=alerts[-2]
        t0=next(j for j,v in m.alert.items() if v==1)
        for cut in sorted(set([t0,i,i+1,i+5,m.idx['2024-12-31'],m.idx['2025-12-31'],m.end-1])):
            f=path/(k+'_'+str(cut)+'.bin')
            if save_mode:
                p=play(m,Rules(),heads,stop=cut)
                assert p[1]==full[0][:len(p[1])]
                with open(f,'wb') as file:pickle.dump(p,file)
                q=p
            else:
                with open(f,'rb') as file:q=pickle.load(file)
            p=q[0][REF];pending=bool(p.e);committed=p.pending is not None
            out=play(m,Rules(),heads,pack=q)
            for one,two in zip(out[:-1],full[:-1]):
                assert len(one)==len(two)
                for a1,a2 in zip(one,two):
                    assert a1==a2 or repr(a1)==repr(a2),(cut,a1,a2)
            for a in ARMS:assert vars(out[-1][a])==vars(full[-1][a])
            proof.append([k,cut,pending,committed,sha(f),len(out[0])])
    if not save_mode:save(PUB/'restore.csv',proof,'code cut live committed private_sha256 rows')
    print('save + memory' if save_mode else 'cross process',len(proof),'checkpoints x 9 books, all marks/orders/events/terminal state equal')
def crosscheck():
    checks=[]
    for mode in ('pool','raw'):
        for sc in SCENES:
            home=PRIV/(mode+'_'+sc)
            l=read(home/'ledger.csv.gz');o=read(home/'orders.csv.gz')
            e=read(home/'events.csv.gz')
            s=read(home/'sell.csv.gz');p=read(home/'repair.csv.gz')
            for d in [s,p]:
                assert d[SETS].notna().sum(axis=1).isin([0,3]).all()
                assert (d.loc[d.y.notna(),'matured']>d.loc[d.y.notna(),'T']).all()
                assert not d[d.status.str.startswith('UNKNOWN')].y.notna().any()
            assert not l.external.ne(0).any() and l[['reserve','sale','fresh']].min().min()>=0
            z=l.pivot(index=['code','i'],columns='arm',values='nav')
            assert ((z.B_N-z.V00)+(z.H_R-z.V00)+(z.B_R_native-z.B_N-z.H_R+z.V00)-(z.B_R_native-z.V00)).abs().max()<.005
            if mode=='raw':
                a=o[o.kind.isin(['sell','cover','reinvest','initial'])]
                assert a.quantity.mod(100).eq(0).all()
            ids=set(e[e.arm==REF].event)
            for a in [*SETS,'early2']:
                assert set(e[e.arm==a].event)==ids
            commits=o[o.kind=='commit']
            assert (commits.t<commits.eligible_at).all() and not commits.duplicated(['arm','event']).any()
            for a in [REF,*SETS,'early2']:
                sub=e[(e.arm==a)&(e.sold>0)]
                intent=o[(o.arm==a)&(o.kind=='sell')].set_index('event')
                same(intent.loc[sub.event].t,sub.due)
                same(sub['T'],sub.due//48+5)
                if a==REF:
                    tmp=p.dropna(subset=['weight','y']).groupby('event').weight.sum()
                    same(tmp,np.ones(len(tmp)))
            checks.append([mode,sc,len(z),len(o),len(e),len(p),len(s)])
    save(PUB/'checks.csv',checks,'mode scene checked_dates orders intents risk_rows highs')
    print('8 scenarios ledger decomposition, order causality, sets, maturity and lots OK')
if __name__=='__main__':
    ms=universe()
    with open(PRIV/'historical.bin','rb') as f:heads=pickle.load(f)
    if sys.argv[1]=='save':
        synthetic(ms[MY]);prefix_check(ms,heads);crosscheck()
    snaps(ms,heads,sys.argv[1]=='save')

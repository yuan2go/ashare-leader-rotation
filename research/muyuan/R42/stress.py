"""Exploratory checks after the primary result. No model refitting."""
from book import *
import book
from copy import copy
from collections import Counter,defaultdict
from multiprocessing import Pool

def regimes():
    a=old.A
    p=a.assign(px=a.c*a.f).pivot(index='dt',columns='code',values='px').reindex(cal)
    v=p.pct_change(fill_method=None).rolling(20).std()
    r=p.pct_change(20,fill_method=None)
    # This is a fixed peer basket proxy only. Never call it a market-wide index.
    x=r[[k for k in U if k!=MY]].median(axis=1)
    y=v-v.rolling(120,min_periods=60).median()
    return x,y
X,Y=regimes()

def simulate(k):
    m=Market(k)
    ix=cal.searchsorted(FIRST);mid=cal.searchsorted(CUT)
    h=replay(m,'H',stop=ix)[0]
    _,_,fills,_,_=replay(m,'B')
    def bucket(i):return (cal[i][:4],i>=mid)
    sales=[t for t in fills if t[1]=='sell']
    observed={cal.get_loc(t[3]):cal.get_loc(t[2])-cal.get_loc(t[3]) for t in sales}
    quota=Counter(bucket(cal.get_loc(t[0])) for t in sales)
    groups=defaultdict(list)
    state=[]
    for i in m.first:
        x=X.iloc[i];y=Y[k].iloc[i]
        flag=lambda v: 'na' if pd.isna(v) else 'plus' if v>=0 else 'minus'
        groups[(bucket(i),flag(x),flag(y))].append(i)
        state.append([k,cal[i],flag(x),flag(y),observed.get(i,0)])
    strata=[(d,[observed.get(i,0) for i in d]) for d in groups.values()]
    mutate=sum(len(d) for d,l in strata if len(set(l))>1)
    rng=np.random.default_rng([42,int(k),3])
    n=attempts=0;paths=set();rows=[];jack=[]
    while n<1000:
        attempts+=1
        assert attempts<=100000
        plan={i:int(l) for days,lags in strata for i,l in zip(days,rng.permutation(lags))}
        s,path,_,c,_=replay(m,'MC',state=copy(h),start=ix,lagmap=plan,light=True)
        sold=[t[2] for t in c]+([s.sale] if s.sale>=0 else [])
        if Counter(bucket(i) for i in sold)!=quota:continue
        paths.add(tuple(sold));v=np.r_[h.prev,np.array(path)[:,0]]
        for win,i,j in [('active',ix,m.stop),('main',ix,mid),('late',mid,m.stop)]:
            b=v[i-ix:j-ix+1]
            rows.append([k,n,win,math.log(b[-1]/b[0])/(j-i),b[-1]/b[0]-1,min(b/np.maximum.accumulate(b)-1),
                         sum(i<=l<j for l in sold),sum(t[6]<=-.05 and t[2]>=i and t[3]<j for t in c)])
        n+=1
    # Remove the order identified by ONE shared origin from BOTH arms. Preserve
    # all state updates for that wave, including the fact that its alert was seen.
    orig=book.advance
    try:
        for omit in m.first:
            def drop(s,m,i,rule,lagmap):
                d=orig(s,m,i,rule,lagmap)
                return -1 if d==omit else d
            book.advance=drop
            b={}
            for rule in ('A','B'):
                _,path,_,_,_=replay(m,rule,state=copy(h),start=ix,light=True)
                b[rule]=np.array(path)[:,1]
            diff=b['B']-b['A']
            jack.append([k,cal[omit],diff[:mid-ix].mean(),diff[mid-ix:].mean(),diff.mean()])
    finally:
        book.advance=orig
    return rows,jack,state,[k,len(m.first),len(groups),mutate,attempts,len(paths)]

def main():
    with Pool(5) as pool:res=pool.map(simulate,sorted(U))
    draws=frame([r for a,b,c,d in res for r in a],'code draw win logDay ret dd sales heavy')
    gz(draws,'state_draws')
    save(frame([r for a,b,c,d in res for r in c],'code origin basket vol lag'),'state_strata')
    save(frame([d for a,b,c,d in res],'code first groups mutable attempts distinct'),'state_audit')
    p=read(out/'performance.csv')
    p=p[(p['case']=='base')&p.rule.isin(['A','B'])]
    jack=frame([r for a,b,c,d in res for r in b],'code omit main late active')
    rows=[];effects=[]
    for w in ['main','late','active']:
        for g,sub in [('MY',[MY]),('peers',[k for k in U if k!=MY])]:
            a=p[(p.win==w)&p.code.isin(sub)].copy()
            a['daily']=np.log1p(a.ret)/a.sessions
            d=a.pivot(index='code',columns='rule',values='daily')
            base=(d.B-d.A).mean()
            for t in jack[jack.code.isin(sub)].itertuples():
                val=base+(getattr(t,w)-(d.B-d.A)[t.code])/len(sub)
                effects.append([w,g,t.code,t.omit,base,val])
            y=draws[(draws.win==w)&draws.code.isin(sub)]
            m=y.groupby('draw')[['logDay','ret','dd']].mean()
            s=y.groupby('draw')[['sales','heavy']].sum()
            assert s.sales.eq(a[a.rule=='B'].sales.sum()).all()
            rows.append([w,g,s.sales.mean(),m.ret.mean(),m.dd.mean(),s.heavy.mean(),
                         (1+sum(m.logDay>=d.B.mean()-1e-13))/1001])
    save(frame(rows,'win sample sales avgReturn avgDD heavy tailLog'),'state_control')
    save(frame(effects,'win sample code omit base after'),'omit_trade')
    print(len(draws),'state draws',len(effects),'paired omissions')
if __name__=='__main__':main()

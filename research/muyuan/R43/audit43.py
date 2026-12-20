"""Independent diagnostics. No new model is admitted to the four-claim family."""
from run43 import *
from stats43 import dd
def mirror(m):
    # Subscriber receives the decision synchronously even when cover cannot be filled.
    shadow=Book('B_R_native',Rules()); h=Book('B_N',Rules())
    inbox=[];requests=[];ledger=[]
    def receive(t,slot,why):
        Book.commit(shadow,t,slot,why)
        assert t<shadow.pending
        requests.append([shadow.e.key,t,shadow.pending,why]);inbox.append(shadow.pending)
    shadow.commit=receive
    for i in range(m.start,m.end+1):
        h.day(m,i)
        shadow.day(m,i)
        while inbox and inbox[0]//48==i:
            t=inbox.pop(0)
            status,n,p,fee=h.r.buy(m,t,h.reserve)
            if status not in ('DUST','SIM'):inbox.insert(0,t+1)
            else:h.buy(m,t,'mirror')
            requests[-1].extend([t,status,n])
        if shadow.confirm(m,i)==2 and not shadow.e:shadow.submit(lock(m,shadow,i,m.k+'b'+str(i)))
        ledger.append([i,*h.state(m,i)])
    s=read(PRIV/'raw_base'/'ledger.csv.gz')
    q=s[(s.code==MY)&(s.arm=='B_R_native')].iloc[-1]
    assert abs(shadow.state(m,m.end)[6]-q.nav)<.0001
    save(PRIV/'strict_mirror.csv',ledger,'i '+STATE)
    save(PUB/'strict_requests.csv',requests,'event t due reason attempted status shares')
    print('conditional mirror requests, final shares, nav',len(requests),h.q,h.state(m,m.end)[6])

def aux(mode,rows,prices):
    home=PRIV/(mode+'_base');d=read(home/'sell.csv.gz')
    end=read(home/'ledger.csv.gz',usecols=['code','i']).groupby('code').i.max()
    d.loc[d.matured>d.code.map(end),'y']=np.nan
    x=np.load(home/'sell.npy');fits=read(home/'fits.csv')
    c=read(home/'cf_orders.csv.gz');c=c[(c.task=='sell')&(c.kind=='commit')]
    hits=set(c[c.reason.isin(['open97','close97'])].key)
    d['hit']=d.event.isin(hits)
    for arm in SETS:d['prob_'+arm]=np.nan
    for r in fits[(fits.task=='sell')&fits.supported].itertuples():
        train=(d.group!=r.group)&(d.code!=MY)&(d.matured>0)&(d.matured<r.cut)&d.y.notna()
        test=(d.group==r.group)&(d.year==r.year)
        for a in SETS:
            # Auxiliary loss probability from the training residual CDF only.
            n=len(names('sell',a));y=d.y[train].to_numpy()
            model=Ridge(x[train,:n],y,np.ones(len(y)))
            residual=np.sort(y-model.predict(x[train,:n]))
            d.loc[test,'prob_'+a]=np.searchsorted(residual,-d.loc[test,a].values)/len(y)
    save(home/'aux.csv.gz',d[['event','hit',*['prob_'+a for a in SETS]]])
    for g,z in [('MY',d[d.code==MY]),('peers',d[d.code!=MY])]:
        z=z.dropna(subset=['y',*SETS]);y=(z.y<0).astype(float)
        for a in SETS:
            p=z['prob_'+a]
            rows.append([mode,g,a,len(z),y.mean(),p.mean(),((y-p)**2).mean(),p.cov(y)/p.var() if p.var() else np.nan,
                    z.hit.mean(),z.y.quantile(.1),z.y.nsmallest(int(np.ceil(.1*len(z)))).mean()])
    l=read(home/'ledger.csv.gz')
    ev=read(home/'events.csv.gz')
    for g,keys in d.groupby('group'):
        q=l[l.code.isin(keys.code.unique())]
        for a,t in q.groupby('arm'):
            v=t.groupby('i').nav.sum();e=ev[(ev.group==g)&(ev.arm==a)]
            prices.append([mode,g,a,t.code.nunique(),float(v.iloc[-1]),float(v.iloc[-1]/(t.code.nunique()*CASH)-1),dd(np.r_[t.code.nunique()*CASH,v]),len(e),e.L.count(),(e.L>=.05).sum()])
def main():
    rows=[];prices=[]
    for mode in ('pool','raw'):aux(mode,rows,prices)
    save(PUB/'aux.csv',rows,'mode sample arm n loss_rate mean_p brier slope touch97 p10 bottom10')
    save(PUB/'groups.csv',prices,'mode group arm stocks terminal arithmetic_return mdd intents mature severe')
    ms=universe()
    mirror(ms[MY].mode(True))
    # Explicit simulated-time and maturity fields. Suffix slot convention in README.
    cal=ms[MY].dates
    save(PUB/'calendar.csv',list(enumerate(cal)),'i market_date')
    for mode in ('pool','raw'):
        for sc in SCENES:
            h=PRIV/(mode+'_'+sc)
            for task in TASKS:
                d=read(h/(task+'.csv.gz'))
                d['slot']=d.t%48
                d['feature_asof']=d.t
                d['data_available_at']=d.t
                d['predicted_at']=d.t.where(d.D.notna())
                d['model_id']=d.fit
                d['label_matured_at']=d.matured.where(d.matured>0)*48
                d['first_eligible_fill_at']=d.due if task=='sell' else d.t.map(after)+Rules(sc).delay
                save(h/(task+'_clock.csv.gz'),d[['event','feature_asof','data_available_at','predicted_at','model_id','first_eligible_fill_at','label_matured_at']])
if __name__=='__main__':main()

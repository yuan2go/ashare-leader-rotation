"""Post-protocol accounting diagnostics. No refit, no alternative rule selection."""
from book import *

def cash_and_reinvestment(trs,cy):
    m=Market(MY)
    def px(day,j):
        p,_,_,_,_,_,_,intr,_=m.quotes[cal.get_loc(day)]
        return intr[0][j] if j>0 else p
    rows=[]; total=[]
    for r in ['A','B','D1']:
        t=trs[(trs.code==MY)&(trs.rule==r)]
        c=cy[(cy.code==MY)&(cy.rule==r)]
        assert not c.date.duplicated().any()
        assert len(c)==sum(t.action=='sell') and c.missedDiv.eq(0).all()
        for e in c.itertuples():
            a=t[(t.signal==e.signal)&(t.action=='sell')].iloc[0]
            b=t[(t.signal==e.signal)&(t.action.isin(['cover','roundtrip']))].iloc[0]
            assert a.date==e.sale and b.date==e.date and b.slot==e.slot
            proceeds=-a.quantity*px(a.date,0)-a.fee
            only=purchase(proceeds,px(b.date,b.slot),b.date,True,1)[0]
            assert b.quantity+a.quantity==e.lotChange and only<=b.quantity
            rows.append([r,a.origin,a.date,b.date,-a.quantity,b.quantity,e.gain,e.lotChange,
                        only+a.quantity,b.quantity-only,proceeds/px(b.date,b.slot)/1.00045+a.quantity])
        # Separate no-sale account investing all available dividends and residual
        # cash on the same cover dates. Feasible ledger counterfactual, not a new rule.
        ix=cal.get_loc(FIRST)
        h=replay(m,'H',stop=ix)[0]
        init=h.shares
        schedule={e.date:e.slot for e in c.itertuples()}
        for i in range(ix,m.stop):
            d=m.days[i]
            p,close,_,div,split,_,up,_,_=m.quotes[i]
            assert split==1
            h.cash+=h.shares*div
            if d in schedule:
                price=px(d,schedule[d]);assert price<up
                q,fc=purchase(h.cash,price,d,True,1)
                h.cash-=price*q+fc;h.shares+=q
        actual=replay(m,r)[0]
        z=np.array([v[7:] for v in rows if v[0]==r]).sum(0)
        assert abs(actual.shares-init-z[0])<1e-7
        total.append([r,init,actual.shares,*z,h.shares,h.cash,h.shares*close+h.cash,actual.prev,
                      actual.shares-h.shares,actual.prev-(h.shares*close+h.cash)])
    save(frame(rows,'rule origin sale cover sold bought rate delta saleOnlyDelta extraLotsShares fractionalDelta'),'cash_legs')
    save(frame(total,'rule startShares actualShares delta saleOnlyDelta extraLotsShares fractionalDelta reinvestShares reinvestCash reinvestNAV actualNAV diffShares diffNAV'),'cash_summary')

def audit(trs,cy):
    marks=read(out/'signals.csv.gz')
    ords=read(out/'orders.csv.gz')
    ords=ords[ords['case']=='base']
    draws=read(out/'draws.csv.gz')
    for r,flag,i in [('A','markF',1),('B','markF',2),('A0','markF0',1),('B0','markF0',2)]:
        a=ords[ords.rule==r]
        b=marks[marks[flag]==i]
        assert sorted(zip(a.code,a.date))==sorted(zip(b.code,b.date))
    for win in ('main','late','active'):
        start,stop=periods[win]
        fills=trs[(trs.rule=='B')&(trs.action=='sell')&(trs.date>=start)&(trs.date<=stop)]
        v=draws[(draws.kind=='match')&(draws.win==win)]
        assert len(v)==21000 and v.sales.eq(v.code.map(fills.code.value_counts()).fillna(0)).all()
    # Separately reconstruct the prespecified test from published account levels.
    d=read(out/'ledger.csv.gz')
    m=d[(d['case']=='base')&d.rule.isin(['A','B'])&(d.code!=MY)&(d.date<CUT)]
    p=m.pivot(index='date',columns=['rule','code'],values='value')
    q=np.log(p).diff().loc[FIRST:]
    x=(q.B-q.A).mean(axis=1).to_numpy()
    ref=read(out/'test.csv').iloc[0]
    n=len(x);assert n==645 and np.isclose(x.mean(),ref.meanLogDiff,rtol=0,atol=1e-12)
    starts=np.random.default_rng(42).integers(0,n,size=(10000,(n+59)//60))
    ii=(starts[:,:,None]+np.arange(60)).reshape(10000,-1)[:,:n]%n
    vals=x[ii].mean(axis=1)
    np.testing.assert_allclose(np.quantile(vals,[.025,.975]),[ref.lower,ref.upper],rtol=0,atol=1e-11)
    assert abs((1+sum(vals>=2*x.mean()-1e-14))/10001-ref.p)<1e-11
    # Expose unfinished cycles and orders at window edges; a completed cycle
    # spanning a border appears once in active, never forced closed at a split.
    rows=[]
    for date in [CUT,'2026-07-31']+[str(y)+'-01-01' for y in range(2024,2027)]:
        a=cal[cal.searchsorted(date)-1]
        t=d[(d.date==a)&(d['case']=='base')&d.rule.isin(['A','B','D1'])]
        for z in t.itertuples():
            if not (z.waiting or z.pending):continue
            k=cy[(cy.code==z.code)&(cy.rule==z.rule)&(cy.signal<=a)&(cy.date>a)]
            assert len(k)<=1
            if len(k):
                c=k.iloc[0]
                leg=[c.origin,c.signal,c.sale,c.date,c.gain]
            else:
                # The position can remain unresolved even at the last available session.
                assert d[(d.code==z.code)&(d.rule==z.rule)&(d['case']=='base')].iloc[-1].waiting
                c=trs[(trs.code==z.code)&(trs.rule==z.rule)&(trs.action=='sell')].iloc[-1]
                assert c.signal<=a and (c.date>a)==z.pending
                leg=[c.origin,c.signal,c.date,'',np.nan]
            rows.append([z.code,z.rule,a,z.shares,z.cash,z.waiting,z.pending,*leg])
    save(frame(rows,'code rule edge units cash waiting pending origin signal sale cover rate'),'bridge')
    print('order dates, 63000 matched counts, NAV block test and boundary audit passed',len(rows))
if __name__=='__main__':
    t=read(out/'fills.csv.gz');c=read(out/'cycles.csv.gz')
    t=t[t['case']=='base'];c=c[c['case']=='base']
    cash_and_reinvestment(t,c)
    audit(t,c)

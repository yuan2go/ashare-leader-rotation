"""Audit tables derived after running the book. No values here enter a strategy."""
from book import *
def build():
    m=read(out/'signals.csv.gz')
    old39=read(out.parent/'R39'/'predictions.csv.gz')
    a=read(out/'eligibility.csv.gz')
    labs=read(out/'labels.csv.gz')
    sched=[];flows=[];acct=[];tape=[]
    d=read(out/'ledger.csv.gz')
    d=d[(d['case']=='base')&d.rule.isin(['H','A','B','D1'])]
    fills=read(out/'fills.csv.gz');fills=fills[fills['case']=='base']
    orders=read(out/'orders.csv.gz');orders=orders[orders['case']=='base']
    for k in U:
        days=cal[(cal>=FIRST)&(cal<=END[k])]
        u=a[a.code==k].set_index('date').high.reindex(days)
        x=m[m.code==k].set_index('date').reindex(days)
        prev=old39[old39.code==k].set_index('date').reindex(days)
        ev=labs[labs.code==k].set_index('date').reindex(days)
        block=d[d.code==k]
        assert x.day.notna().eq(u.eq(True)).all()
        for i,t in enumerate(days):
            at=x.loc[t]
            flag=('suspension' if k=='601088' and '2025-08-04'<=t<='2025-08-15' else 'no_quote') if pd.isna(u[t]) else (
              'ordinary' if not u[t] else 'first' if at.markF==1 else 'confirm' if at.markF==2 else
              'same_wave' if at.F else 'high_no_alert')
            sched.append([k,t,flag,at.waveDay,at.firstF])
        for w in ('main','late','active'):
            lo,hi=periods[w]
            y=x.loc[lo:hi].dropna(subset=['day'])
            prior=prev.loc[lo:hi]
            z=ev.loc[lo:hi]
            n=prior.day.notna()
            cross=set(x.loc[:'2025-08-29','waveDay'].dropna()) & set(x.loc[CUT:,'waveDay'].dropna())
            edge=y.waveDay.isin(cross)
            flows.append([k,'MY' if k==MY else 'peers',w,len(prior),sum(u.loc[lo:hi].isna()),len(y),
                          sum(n),sum(prior.complete.eq(True)),sum(prior.complete.eq(False)),
                          len(y)-sum(n),y.waveDay.nunique(),sum(edge),sum(y.markF==1),sum(y.markF==2),
                          sum(z.end.notna()&(z.end<=hi)),sum(z.end>hi)])
            for rule in ('H','A','B','D1'):
                q=block[block.rule==rule].set_index('date').sort_index()
                v=q.loc[lo:hi,'value']
                prevday=q.index[q.index<lo][-1];b=pd.concat([q.loc[[prevday],'value'],v])
                dd=b/b.cummax()-1
                j=int(np.argmin(dd))
                peak=int(np.argmax(b.iloc[:j+1]))
                ok=np.flatnonzero(b.values[j:]>=b.iloc[peak])
                back=j+ok[0] if len(ok) else len(b)-1
                acct.append([k,U[k],w,rule,b.index[peak],b.index[j],dd.iloc[j],j-peak,
                             b.index[back] if len(ok) else '',back-j,int(not len(ok))])
        for r in ('A','B','D1'):
            t=fills[(fills.code==k)&(fills.rule==r)&(fills.action=='sell')].set_index('origin')
            o=orders[(orders.code==k)&(orders.rule==r)].set_index('origin')
            q=block[block.rule==r].set_index('date')
            for v in x[x.markF==1].itertuples():
                org=v.Index
                if org not in o.index:
                    assert r=='B'
                    why='pending_confirmation' if v.day+3>cal.get_loc(END[k]) else 'expired'
                    tape.append([k,org,r,why,'','','','','','',''])
                    continue
                signal=o.loc[org,'date']
                due=cal.get_loc(signal)+1
                allowed=cal[due] if due<len(cal) else ''
                why=o.loc[org,'disposition']
                if org not in t.index:
                    tape.append([k,org,r,why,signal,allowed,'','','','',''])
                    continue
                s=t.loc[org];assert s.signal==signal and s.date>=allowed
                # The initial inventory and every repurchase predate this sale.
                prev=cal[cal.get_loc(s.date)-1]
                inventory=q.loc[prev,'shares']
                assert inventory>=-s.quantity and not q.loc[prev,'waiting']
                tape.append([k,org,r,'filled',signal,allowed,s.date,inventory,-s.quantity,
                             q.loc[prev,'cash'],s.cash])
    gz(frame(sched,'code date visible waveDay firstF'),'calendar')
    gz(frame(tape,'code origin rule status signal earliest filled previousInventory sold previousCash afterCash'),'decision')
    save(frame(acct,'code sector win rule peak trough dd fallDays recovery observedDaysAfterTrough censored'),'recovery')
    save(frame(flows,'code sample win sessions gap high old oldCompleteRows oldOtherRows new waves crossRows first second mature outside'),'flow')
    vals=read(out/'performance.csv')
    y=vals[(vals['case']=='base')&vals.rule.isin(['A','B','D1','H'])&vals.win.isin(['active','main','late'])]
    a=y.pivot(index=['code','rule'],columns='win',values=['ret','opening','closing'])
    assert (a['closing','main']==a['opening','late']).all()
    np.testing.assert_allclose((1+a['ret','main'])*(1+a['ret','late']),1+a['ret','active'],rtol=1e-9)
    print(len(sched),'daily eligibility',len(tape),'decisions',len(acct),'risk traces')
if __name__=='__main__':build()

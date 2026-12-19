from book import *
from pathlib import Path

def check_recovery(m,rule,orig,checkpoints):
    lo=m.start
    rows=[[],[],[],[]]
    s=State()
    snap=[]
    for j in sorted({m.stop,*[cal.searchsorted(v) for v in checkpoints if m.start<cal.searchsorted(v)<m.stop]}):
        a=replay(m,rule,state=s,start=lo,stop=j)
        s=State(**json.loads(json.dumps(asdict(a[0]))))
        for r,p in zip(rows,a[1:]):r.extend(p)
        snap.append([m.k,rule,m.date(j-1),s.shares,s.cash,s.prev,s.sale,s.buy,s.order,s.first,s.second,s.delay])
        lo=j
    assert s==orig[0]
    for p,q in zip(rows,orig[1:]):
        pd.testing.assert_frame_equal(pd.DataFrame(p),pd.DataFrame(q),check_exact=True)
    return snap
def reconcile(m,result):
    s,marks,fills,cyc,act=result
    nav=frame(marks,dailycols)
    trs=frame(fills,fillcols)
    assert np.isclose(marks[-1][1],s.prev)
    assert abs((INITIAL*np.exp(nav.log.sum()))-s.prev)<1e-5
    assert len(cyc)+int(s.sale>=0)==s.sales
    if not trs.empty:
        assert all(trs.loc[trs.action=='sell','date']>trs.loc[trs.action=='sell','signal'])
        assert abs(trs.fee.sum()-s.fees)<.0001
        legs=[]
        for t in trs.itertuples():
            p,_,_,_,_,_,_,intr,unit=m.quotes[cal.get_loc(t.date)]
            px=unit*(intr[0][t.slot] if t.slot>0 else p)
            if not t.quantity: continue
            legs.append((t.date,t.quantity,-px*t.quantity-t.fee))
        l=frame(legs,'date dq dc').groupby('date').sum().reindex(nav.date,fill_value=0)
        np.testing.assert_allclose((l.dq.values+nav.splitGain).cumsum(),nav.shares,atol=.00001)
        np.testing.assert_allclose(INITIAL+(l.dc.values+nav.dividend).cumsum(),nav.cash,atol=.00001)
    return nav

def main():
    books=[];fills=[];cycles=[];orders=[];stats=[];snaps=[];restart=[];stock=[]
    anchors=read('prior42/R33/accounts.csv')
    for k in U:
        m=Market(k)
        ls=rules+(['L'] if m.real else [])
        for case in ['base','cost2','delay']:
            for rule in ls if case=='base' else ['H','A','B','D1']:
                result=replay(m,rule,case)
                d=reconcile(m,result)
                tags=dict(code=k,sector=U[k],rule=rule,case=case)
                if case=='base':
                    snaps.extend(check_recovery(m,rule,result,['2020-09-01',CUT,'2026-07-31']+
                        [str(j)+'-01-01' for j in range(2017,2027)]+[m.date(t[2]+1) for t in result[3]]))
                books.append(d.assign(**tags))
                fills.append(frame(result[2],fillcols).assign(**tags))
                cycles.append(frame(convert(m,result[3]),cyccols).assign(**tags))
                orders.append(frame(result[4],'date origin disposition').assign(**tags))
                for win,(lo,hi) in periods.items():
                    v=measures(d,lo,hi)
                    if v: stats.append([k,U[k],rule,case,win,*v])
                if k==MY and rule in ('H','R','G') and case=='base':
                    ref=anchors[(anchors.code==k)&(anchors.window=='十年')&(anchors.rule==rule)&(anchors.cost==1)].iloc[0]
                    np.testing.assert_allclose([d.value.iloc[-1],d.shares.iloc[-1],d.cash.iloc[-1]],
                                               [ref.value,ref.shares,ref.cash],atol=.0001,rtol=1.e-11)
                stock.append([k,case,rule,len(d),len(result[2]),len(result[3]),len(result[4]),result[0].blocks])
        for begin in ([FIRST,CUT,'2026-07-31'] if m.real else [FIRST,CUT]):
            # identical timestamps but reset account and detector, kept separate
            b=Market(k,begin)
            for rule in ls:
                a=replay(b,rule)
                rd=reconcile(b,a)
                restart.append([k,U[k],rule,begin,*measures(rd,begin,'2099')])
        if k==MY:
            # full causal truncation at a distinct date
            sub=Market(k,stop='2025-08-01')
            for rule in ls:
                a=replay(m,rule,stop=sub.stop);b=replay(sub,rule)
                assert a[0]==b[0] and a[1]==b[1] and a[2]==b[2]
    daily=pd.concat(books,ignore_index=True)
    assert not daily.duplicated(['date','code','case','rule']).any()
    gz(daily,'ledger')
    gz(pd.concat(fills,ignore_index=True),'fills')
    gz(pd.concat(cycles,ignore_index=True),'cycles')
    gz(pd.concat(orders,ignore_index=True),'orders')
    gz(frame(snaps,'code rule at units cash value sale buy order first second delay'),'snapshots')
    save(frame(stats,'code sector rule case win '+scorecols),'performance')
    save(frame(restart,'code sector rule reset '+scorecols),'restart')
    save(frame(stock,'code case rule days trades closed orders blocks'),'audit')
    print('reconciled',len(daily),'marks',len(snaps),'checkpoints',len(stats),'reports')
if __name__=='__main__':main()

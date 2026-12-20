"""MY pre-existing cash is never spent on repurchases in the sale-only arm.
Apply identical execution timestamps to two separate, path-dependent lot ledgers."""
from common import *
def walk(m,r,begin):
    sim=replay(m,r)
    byday=defaultdict(list)
    for f in sim[2]: byday[f[0]].append(f)
    reference=frame(sim[1],dailycols).set_index('date')
    tr=[];path=[];results=[]
    for mode in ['all','saleOnly']:
        q=0;cash=INITIAL;budget=0.;feeSum=0.;divs=0.;closed=0
        values=[];qty=0
        for i in m.ids:
            day=m.days[i]
            p,c,f,div,split,low,up,intr,mult=m.quotes[i]
            assert mult==1
            cash+=q*div;divs+=q*div
            q=round(q*split)
            for t in byday[day]:
                act=t[1]
                if not t[5]:continue
                px=p if t[4]==0 else intr[0][t[4]]
                before=cash
                if act=='sell':
                    assert not budget and p>low
                    qty=(q//200)*100
                    cost=fee(qty*px,True,day,True,1)
                    budget=qty*px-cost;cash+=budget;q-=qty
                    delta=-qty;assert qty>0
                else:
                    assert act in ('initial','cover','roundtrip') and px<up
                    assert (act=='initial')==(budget==0.)
                    available=cash if mode=='all' or act=='initial' else budget
                    delta,cost=purchase(available,px,day,True,1)
                    cash-=px*delta+cost;q+=delta
                    if act!='initial':closed+=1
                feeSum+=cost
                tr.append([begin,r,mode,day,act,t[3],delta,q,qty if budget else 0,before,cash,cost,budget])
                if act!='sell':budget=0.
                assert cash>=-.00001 and q>0 and q==int(q)
            v=cash+q*c
            if mode=='all':
                baseRow=reference.loc[day]
                assert baseRow.shares==q and abs(v-baseRow.value)<1e-6 and abs(cash-baseRow.cash)<1e-6
            values.append([day,v,q,cash,divs,feeSum,closed])
        assert budget==0
        data=frame(values,'date value shares cash dividend costs closed')
        path.append(data.assign(rule=r,mode=mode,begin=begin))
        for win in (['history','main','late','active','recent'] if begin==START else ['reset']):
            lo,hi=periods[win] if win!='reset' else (begin,'2099')
            t=data[(data.date>=lo)&(data.date<=hi)]
            prev=data[data.date<lo]
            q0,v0,c0,d0,n0,f0=(0,INITIAL,INITIAL,0,0,0) if prev.empty else tuple(prev.iloc[-1][['shares','value','cash','dividend','closed','costs']])
            z=t.iloc[-1];v=np.r_[v0,t.value]
            results.append([begin,r,mode,win,len(t),v0,q0,c0,z.value,z.shares,z.cash,z.value/v0-1,
                            min(v/np.maximum.accumulate(v)-1),z.dividend-d0,z.costs-f0,z.closed-n0])
    return results,tr,path
def main():
    stats=[];tr=[];paths=[]
    for begin in [START,FIRST,'2026-07-31']:
        m=Market(MY,begin)
        for rule in ['H',*arms]:
            a,b,c=walk(m,rule,begin)
            stats.extend(a);tr.extend(b);paths+=c
    x=table(stats,'begin rule mode win days initNAV initShares initCash nav shares cash ret dd dividends fees closed','cash.csv')
    z=x[(x.rule=='H')&(x['mode']=='all')].set_index(['begin','win'])
    q=x.set_index(['begin','win'])
    ref=z.reindex(q.index)
    q['vsHshares']=q.shares-ref.shares;q['vsHnav']=q.nav-ref.nav
    assert q.vsHnav.notna().all() and q[q.rule=='H'].vsHnav.eq(0).all()
    emit(q.reset_index(),'cash.csv')
    table(tr,'begin rule mode date action origin delta shares sold beforeCash afterCash fee netSale','cash_fills.csv')
    emit(pd.concat(paths,ignore_index=True),'cash_path.csv.gz')
    print(len(tr),'cash events',sum(map(len,paths)),'daily wallet marks')
if __name__=='__main__':main()

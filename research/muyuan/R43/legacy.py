"""R42 compatibility, not used for R43 labels. Publish causal requests before fills."""
import sys, math, json
from pathlib import Path
import pandas as pd
import numpy as np
DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR.parent/'R42'))
from book import Market,MY,INITIAL,FIRST,cal,read,purchase,fee,START

def main():
    m=Market(MY)
    # Independent recursive calculation, no R42 replay(), closed schedules or future plans as inputs.
    cash=[INITIAL]*3
    q=[0]*3 # original B, segregated B and causal no-sale mirror
    pending=None;cover=None;req=[];last=first=-100;second=False;entry=None
    tapes=[];sale_wallet=0
    for i in m.ids:
        day=m.days[i]
        p,c,f,div,split,lo,up,intra,_=m.quotes[i]
        for j in range(3):
            cash[j]+=q[j]*div
            q[j]=round(q[j]*split)
        if i==m.start:
            for j in range(3):
                n,cost=purchase(cash[j],p,day,True,1)
                cash[j]-=n*p+cost;q[j]+=n
        if i==pending:
            assert p>lo
            for j in [0,1]:
                n=q[j]//200*100
                proceeds=n*p-fee(n*p,True,day,True,1)
                q[j]-=n;cash[j]+=proceeds
                if j==1:sale_wallet=proceeds
            pending=None;entry=(i,p*f)
        if entry and cover is None:
            sold,basis=entry
            hit=next((k for k,v in enumerate([p,*intra[1]]) if v*f<=.97*basis+1e-8),None)
            if hit is not None or i-sold>=4:
                if hit is None or hit==48:due=(i+1,0)
                else:due=(i,max(1,hit))
                # Same schedule under the old slot convention. The mirror order is
                # issued now, independently of whether a future fill succeeds.
                cover=due
                req.append([day,hit if hit is not None else 48,m.date(due[0]),due[1],cash[2]])
        if cover and cover[0]==i:
            px=p if not cover[1] else intra[0][cover[1]]
            if px>=up:
                cover=(i+1,0)
            else:
                delta=[]
                for j in range(3):
                    n,cost=purchase(sale_wallet if j==1 else cash[j],px,day,True,1)
                    cash[j]-=n*px+cost;q[j]+=n;delta.append(n)
                req[-1].extend([day,*delta])
                entry=cover=None;sale_wallet=0
        e=m.hot.get(i)
        if e:
            if i-last>5:first=-100;second=False
            last=i
            if e.F:
                if first<0:first=i
                elif i-first<=3 and not second:
                    second=True
                    if not entry and not pending:pending=i+1
        tapes.append([day,*q,*cash,*[x*c+y for x,y in zip(q,cash)]])
    # Read comparison results only after generating the full tape.
    b=read(DIR.parent/'R42'/'cash_summary.csv').query("rule=='B'").iloc[0]
    d=read(DIR.parent/'R42'/'addendum'/'cash_path.csv.gz')
    d=d[(d.begin==START)&(d.rule=='B')]
    x=pd.DataFrame(tapes,columns='date Bq Nq Hq Bcash Ncash Hcash Bnav Nnav Hnav'.split())
    for key,mode in [('B','all'),('N','saleOnly')]:
        a=d[d['mode']==mode]
        assert x.date.tolist()==a.date.tolist()
        np.testing.assert_allclose(x[[key+j for j in ('q','cash','nav')]].values,a[['shares','cash','value']].values,atol=.0001,rtol=1e-10)
    assert q[2]==b.reinvestShares and abs(cash[2]-b.reinvestCash)<.0001
    assert len(req)==11 and b.delta==b.saleOnlyDelta+b.extraLotsShares==7800
    out=DIR/'report';out.mkdir(exist_ok=True)
    pd.DataFrame(req,columns='decision observedSlot due slot ownCash fill Bbuy Nbuy mirrorBuy'.split()).to_csv(out/'mirror.csv',index=False)
    x.to_csv(out/'legacy.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    print('legacy: 11 independently signalled mirror orders, reconstructed all 2429 days',tapes[-1])
if __name__=='__main__':main()

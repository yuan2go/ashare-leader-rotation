"""Daily close decisions and next eligible slot orders. No forward labels."""
from signals import *
import json, os, math, importlib.util
from dataclasses import dataclass, asdict
from functools import lru_cache

INITIAL=400000.
periods={'history':(START,'2099'),'minute':('2020-09-01','2099'),
         'main':(FIRST,'2025-08-29'),'late':(CUT,'2099'),'active':(FIRST,'2099'),
         'recent':('2026-07-31','2099')}
rules='H A B D1 A0 B0 R G'.split()
def shadow_L(start,end):
    """Use archived R05 B as a separate shadow account for L."""
    here=Path.cwd()
    try:
        os.chdir('prior42/R05')
        # R37 has a module named features (plural), R05 uses feature.
        sys.path.insert(0,str(Path.cwd()))
        import base
        path,_=base.replay(start,end,'B')
        return set(path.index[path['收盘信号'].isin(['趋势破坏','利润保护'])])
    finally:
        os.chdir(here)
        sys.path.pop(0)

@dataclass
class State:
    cash:float=INITIAL
    shares:float=0.
    entered:bool=False
    lastHigh:int=-100
    first:int=-100
    second:bool=False
    delay:int=-1
    order:int=-1
    signal:int=-1
    origin:int=-1
    buy:int=-1
    sale:int=-1
    saleBasis:float=0.
    proceeds:float=0.
    passive:float=0.
    lost:float=0.
    age:int=0
    reason:str=''
    lastClose:float=0.
    prev:float=INITIAL
    fees:float=0.
    sales:int=0
    blocks:int=0
    lastDay:int=-1

class Market:
    def __init__(self,k,start=START,stop=None):
        self.k=k;self.real=k==MY
        self.start=cal.searchsorted(start)
        self.stop=cal.searchsorted(stop or END[k],'right')
        self.ids=range(self.start,self.stop)
        self.days=cal.tolist()
        self.quotes={}
        a=old.A[old.A.code==k].set_index('dt').sort_index()
        data=read('data.csv').set_index('date')
        z=np.load('r34/'+k+'.npz')
        intraday={d:(o/o[0],c/o[0]) for d,o,c in zip(z['dt'].astype(str),z['o'],z['c']) if d>=FIRST}
        refs=a.c.shift()*a.f.shift()/a.f
        for d,r in a.loc[start:stop or END[k]].iterrows():
            i=cal.get_loc(d)
            if self.real:
                t=data.loc[d]
                assert t.open==r.o and t.close==r.c
                ref,div,split=t.ref,t['div'],t.split
            else:
                ref,div,split=refs[d],0.,1.
            bound=.20 if k.startswith('300') and d>='2020-08-24' else .10
            lower=round(ref*(1-bound)+1e-8,2);upper=round(ref*(1+bound)+1e-8,2)
            mult=1. if self.real else r.f
            intr=None
            if d in intraday:
                o,c=intraday[d]
                assert abs(c[-1]*r.o-r.c)<.0001
                intr=(o*r.o,c*r.o)
            # price, close, reference factor, cash action, split, bounds, intraday, unit
            self.quotes[i]=(r.o,r.c,r.f,div,split,lower,upper,intr,mult)
        tape=read(out/'signals.csv.gz')
        self.hot={r.day:r for r in tape[tape.code==k].itertuples() if self.start<=r.day<self.stop}
        self.first=[i for i,r in self.hot.items() if r.markF==1]
        sig=pd.read_csv('prior42/R33/signals.csv',dtype={'code':str},usecols='code date side G'.split())
        self.legacy={cal.get_loc(r.date):r.G for r in sig[(sig.code==k)&(sig.side==1)].itertuples()}
        self.lset=set()
        if self.real:self.lset={cal.get_loc(d) for d in shadow_L(start,stop or END[k])}
    def date(self,x):
        return self.days[x] if 0<=x<len(self.days) else ''

def fee(notional,selling,day,real,cost):
    if not notional:return 0.
    return (max(5. if real else 0.,notional*.00025)+.0002*notional)*cost+(
        notional*(.001 if day<'2023-08-28' else .0005) if selling else 0.)
def purchase(cash,price,day,real,cost):
    q=cash/(price*(1+cost*.00045))
    if real:
        q=int(q//100)*100
        while q and q*price+fee(q*price,False,day,real,cost)>cash:q-=100
    return q,fee(q*price,False,day,real,cost)
def advance(s,m,i,rule,lagmap):
    """At the close, consume current high/alert or a pending fixed delay."""
    h=m.hot.get(i); zero=rule in ('A0','B0')
    if h is not None:
        if i-s.lastHigh>5:
            s.first=-100;s.second=False;s.delay=-1
        s.lastHigh=i
        if h.F0 if zero else h.F:
            if s.first<0:
                s.first=i
                if rule in ('A','A0'):return i
                if rule=='D1':s.delay=1
                if rule=='MC':s.delay=lagmap.get(i,-1)
            elif not s.second and i-s.first<=3:
                s.second=True
                if rule in ('B','B0'):return s.first
    if rule in ('D1','MC') and s.delay>0 and i==s.first+s.delay:
        return s.first
    if rule=='R' and i in m.legacy:return i
    if rule=='G' and m.legacy.get(i,False):return i
    if rule=='L' and i in m.lset:return i
    return -1

def replay(m,rule,case='base',state=None,start=None,stop=None,lagmap=None,light=False):
    s=state if state is not None else State()
    lo=m.start if start is None else start
    hi=m.stop if stop is None else stop
    assert (s.lastDay<0 and lo==m.start) or s.lastDay+1==lo
    extra=int(case=='delay');cost=2 if case=='cost2' else 1
    real=m.real; oldrule=rule in ('L','R','G')
    marks=[];fills=[];cycles=[];actions=[]
    for i in range(lo,hi):
        day=m.days[i];s.lastDay=i
        t=m.quotes.get(i)
        act='';charge=0.;delta=0.;dividend=0.;splitgain=0.;slot=-1
        if t is not None:
            p,c,f,div,split,low,up,intr,unit=t
            if real and (div or split!=1):
                dividend=s.shares*div;s.cash+=dividend
                splitgain=round(s.shares*split)-s.shares;s.shares+=splitgain
                if s.sale>=0:
                    s.lost+=s.passive*div
                    s.passive=round(s.passive*split)
            s.lastClose=c*unit
            buy_slot=-1
            if not s.entered:
                buy_slot=0
            elif s.sale>=0 and 0<=s.buy<=i:
                buy_slot=0
            elif 0<=s.order<=i:
                assert s.sale<0 and s.shares>0
                s.order=-1
                if p<=low:
                    s.blocks+=1;act='sell_limit'
                else:
                    qty=(int(s.shares*.5//100)*100 if real else s.shares*.5)
                    if rule=='L':
                        goal=int((s.cash+s.shares*p)/2/(100*p))*100
                        qty=max(0,int((s.shares-goal)//100)*100)
                    if qty>0:
                        slot=0;act='sell';delta=-qty
                        price=p*unit
                        charge=fee(price*qty,True,day,real,cost)
                        s.proceeds=price*qty-charge;s.cash+=s.proceeds;s.shares-=qty
                        s.sale=i;s.age=0;s.passive=qty;s.lost=0.
                        s.saleBasis=p*f;s.fees+=charge;s.sales+=1
            if s.sale>=0 and s.buy<0:
                s.age+=1
                if oldrule:
                    if c*f<=.97*s.saleBasis or s.age>=20:
                        s.buy=i+1;s.reason='close' if c*f<=.97*s.saleBasis else 'expiry'
                else:
                    # First touch at the open or at a bar close; never fill at the trigger.
                    assert intr is not None
                    op,cl=intr
                    level=.97*s.saleBasis/f+1.e-9
                    hit=0 if p<=level else next((j+1 for j,x in enumerate(cl) if x<=level),-1)
                    if hit>=0:
                        s.reason='hit'
                        if hit==48 or extra:s.buy=i+1+extra
                        else:buy_slot=max(1,hit)
                    elif i-s.sale>=4:
                        s.buy=i+1+extra;s.reason='expiry'
            if buy_slot>=0:
                px=p if buy_slot==0 else intr[0][buy_slot]
                if px>=up:
                    s.blocks+=1;s.buy=i+1;act='buy_limit'
                else:
                    initial=not s.entered
                    price=px*unit
                    added,fc=purchase(s.cash,price,day,real,cost)
                    assert added>0
                    s.cash-=price*added+fc;s.shares+=added;s.fees+=fc
                    if initial:
                        s.entered=True;act='initial'
                    else:
                        # ratio of sold-leg proceeds to the cost of restoring the passive lot
                        # net of the missed dividend and the cover fee allocated to the leg
                        gross=s.passive*price
                        rate=(s.proceeds-s.lost-fee(gross,False,day,real,cost))/gross-1
                        cycles.append((s.origin,s.signal,s.sale,i,buy_slot,s.reason,rate,
                                       added-s.passive if real else np.nan,s.lost))
                        act='roundtrip' if act=='sell' else 'cover'
                    if not light and delta<0:
                        fills.append((day,'sell',m.date(s.signal),m.date(s.origin),0,delta,charge,
                                      s.shares-added,s.cash+price*added+fc))
                    slot=buy_slot;delta=added;charge=fc
                    s.buy=s.sale=-1;s.reason='';s.age=0
            if act and not light:
                fills.append((day,act,m.date(s.signal),m.date(s.origin),slot,delta,charge,s.shares,s.cash))
        elif s.sale>=0 and not oldrule and s.buy<0 and i-s.sale>=4:
            s.buy=i+1+extra;s.reason='expiry'
        # An unavailable quote cannot manufacture a new decision. Queued orders persist.
        origin=advance(s,m,i,rule,lagmap)
        if origin>=0:
            if not t:why='no_quote'
            elif not s.entered:why='no_inventory'
            elif s.sale>=0 or s.order>=0:why='occupied'
            else:
                s.order=i+1+extra;s.origin=origin;s.signal=i;why='queue'
            if not light:actions.append((day,m.date(origin),why))
        assert s.cash>-.001 and s.shares>=0 and not(s.sale>=0 and s.order>=0)
        if real:assert s.shares==round(s.shares)
        v=s.cash+s.lastClose*s.shares
        marks.append((v,math.log(v/s.prev)) if light else
                     (day,v,math.log(v/s.prev),s.shares,s.cash,s.fees,s.sales,s.blocks,
                      s.sale>=0,s.order>=0,s.buy>=0,s.first,s.lastHigh,s.second,s.delay,
                      dividend,splitgain,act,1-s.cash/v))
        s.prev=v
    return s,marks,fills,cycles,actions
dailycols='date value log shares cash fees sales blocks waiting pending buyQueued first lastHigh second delay dividend splitGain action exposure'
fillcols='date action signal origin slot quantity fee shares cash'
cyccols='origin signal sale date slot reason gain lotChange missedDiv'
def convert(m,cycles):
    return [tuple(m.date(i) for i in z[:4])+z[4:] for z in cycles]
def measures(d,lo,hi):
    x=d[(d.date>=lo)&(d.date<=hi)]
    if x.empty:return []
    q=x.iloc[-1]; b=d[d.date<lo]
    v=b.value.iloc[-1] if len(b) else INITIAL
    nav=np.r_[v,x.value]
    return [x.date.iloc[0],q.date,len(x),v,q.value,q.value/v-1,
            min(nav/np.maximum.accumulate(nav)-1),x.exposure.mean(),
            q.fees-(b.fees.iloc[-1] if len(b) else 0),q.sales-(b.sales.iloc[-1] if len(b) else 0),
            q.blocks-(b.blocks.iloc[-1] if len(b) else 0),q.shares,q.cash,int(q.waiting),int(q.pending)]
scorecols='start end sessions opening closing ret dd exposure fees sales blocks units cash waiting pending'

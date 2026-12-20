"""One historical matching kernel. Clock = market date index * 48 + open slot.
Closing observations are identified separately by phase. Not connected to any broker.
"""
from data43 import *
from dataclasses import dataclass
from math import isfinite,floor
from functools import lru_cache
import copy
CASH=400000.
SCENES=('base','cost7','slot','day')
REF='B_R_repair_ref'
ARMS=['V00','H_R','B_N','B_R_native',REF,'early2',*SETS]
def after(t): # completed bar, skip coincident open; lunch and overnight are positive gaps
    return t+(1 if t%48 in (23,47) else 2)
@lru_cache(None)
def taxrate(start,end):
    d=pd.Timestamp(start);e=pd.Timestamp(end)
    return .20 if e<=d+pd.DateOffset(months=1) else (.10 if e<=d+pd.DateOffset(years=1) else 0.)
@dataclass(frozen=True)
class Rules:
    scene:str='base'
    @property
    def delay(self):return {'slot':1,'day':48}.get(self.scene,0)
    def fee(self,day,gross,sell):
        if gross<=0 or self.scene=='free':return 0.
        transfer=.00002 if day<'2022-04-29' else .00001
        return max(5.,.00025*gross)+gross*(transfer+sell*(.001 if day<'2023-08-28' else .0005))
    def quote(self,m,t,sell):
        i,j=divmod(t,48)
        status=m.status.get(t)
        if status in ('HALT','UNKNOWN','NO_FILL') or status==('DOWN' if sell else 'UP'):
            return status,None
        p=m.o[i] if not j else m.bar[i,j]
        if not isfinite(p) or i in m.black:return 'UNKNOWN',None
        ratio=p*m.mult[i]/(m.c[i-1]*m.mult[i-1])
        # Conditional price-band screen only, not exchange status or queue proof.
        if (sell and ratio<=1-m.limit+.00001) or (not sell and ratio>=1+m.limit-.00001):
            return 'BAND_PROXY',None
        slip={'cost7':.0007,'free':0}.get(self.scene,.0002)
        return 'SIM',p*(1-slip if sell else 1+slip)
    def buy(self,m,t,budget):
        status,p=self.quote(m,t,False)
        if p is None:return status,0.,0.,0.
        day=m.dates[t//48]
        x=0 if self.scene=='free' else (.00002 if day<'2022-04-29' else .00001)
        gross=budget if self.scene=='free' else min(budget/(1+.00025+x),max(0,budget-5)/(1+x))
        n=min(gross/p,m.cap.get(t,float('inf')))
        if m.raw:n=100*floor(n/100+1e-12)
        fee=self.fee(day,n*p,False)
        assert n*p+fee<=budget+1e-6
        return ('CAP' if t in m.cap and n*p+fee<budget-1.e-6 else 'SIM') if n else 'DUST',n,p,fee

@dataclass(frozen=True)
class Intent:
    key:str
    decision:int
    q:float
    P:float
    N:float
    due:int
    D:int
    T:int

def lock(m,b,i,key):
    # Sale is next market day. Include today's buys then, never today.
    due=(i+1)*48+b.r.delay; D=due//48
    eligible=sum(n for n,d,a in b.lots if d<D)
    q=100*floor(eligible/200) if m.raw else eligible/2
    p=m.c[i]
    return Intent(key,i*48+47,q,p,q*p,due,D,D+5)
def sell_pre(m,b,e):
    i=e.decision//48
    return [e.P,b.q,sum(n for n,d,a in b.lots if d<e.D),e.q,b.r.fee(m.dates[i],e.N,True),float(not m.stale[i])]
def repair_post(m,b,t):
    e=b.e; i,j=divmod(t,48)
    return [b.price,b.wallet,m.close[i,j]*m.mult[i]/b.basis-1,i-e.D,e.T-i,j+1,0]
def take(lots,n,day=None,m=None):
    left=[];picked=[];tax=0.
    for q,d,a in lots:
        x=min(n,q) if day is None or d<day else 0.
        if x>0:
            picked.append((x,d,a));n-=x
            if day is not None and a:tax+=x*a*taxrate(m.dates[d],m.dates[day])
        if q-x>1e-9:left.append((q-x,d,a))
    assert n<1e-6
    return left,picked,tax
class Book:
    def __init__(self,arm,r,cash=CASH,log=True):
        self.arm=arm;self.r=r;self.lots=[]
        self.reserve=cash;self.fresh=[];self.recv=[];self.wallet=0.;self.liability=0.
        self.e=None;self.pending=None;self.price=self.basis=self.sold=0.
        self.orders=[] if log else None;self.unknown=False;self.reason='';self.first=None
        self.last=-1;self.fees=self.tax=self.flow=0.;self.maxup=0.
        self.issued=[];self.risks=None;self.preds=None;self.cancelled=0
        self.wave=-100;self.last_high=-100;self.alert=-100;self.double=False
        self.unfilled=None
    @property
    def q(self):return sum(n for n,d,a in self.lots)
    @property
    def cash(self):return self.reserve+sum(z[1] for z in self.fresh)
    def state(self,m,i):
        p=m.c[i]; a=sum(c+n*p for pay,c,n in self.recv)
        v=self.q*p+self.cash+self.wallet+a-self.liability
        assert min(self.wallet,self.reserve,self.q)>-1e-5 and v>=-1e-5
        return [self.q,self.reserve,self.cash-self.reserve,self.wallet,a,self.liability,v,self.fees,self.tax,self.flow,
                self.e.key if self.e else '',self.pending if self.pending is not None else -1,int(m.stale[i]),int(self.unknown)]
    def record(self,t,kind,n=0.,p=0.,fee=0.,tax=0.,reason='',due=-1):
        if self.orders is not None:self.orders.append((self.e.key if self.e else '',t,kind,n,p,fee,tax,reason,due))
    def credit(self,t,amount,source):
        if amount>1e-7:
            self.fresh.append((t//48+1,amount,source))
            self.record(t,source,amount,due=(t//48+1)*48)
    def external(self,t,x):
        self.flow+=x;self.credit(t,x,'external')
    def morning(self,m,i):
        t=i*48
        for d,v,s in self.fresh:
            if d==i:self.reserve+=v
        self.fresh=[z for z in self.fresh if z[0]>i]
        if not m.raw:return
        if i in m.actions:
            # Prior close positions, before any ex-date trade. No value before ex.
            div,bonus,pay,deliver=m.actions[i]
            assert pay>=i and deliver>=i
            if div:self.recv.append((pay,self.q*div,0))
            if bonus:self.recv.append((deliver,0,round(self.q*bonus)))
            self.record(t,'ex',self.q,div,reason=str(bonus))
            self.lots=[(n,d,a+div) for n,d,a in self.lots]
        for due,c,n in self.recv:
            if due!=i:continue
            if n:self.lots.append((n,i,0.));self.record(t,'shares',n)
            if c:self.credit(t,c,'dividend')
        self.recv=[z for z in self.recv if z[0]>i]
    def submit(self,e):
        assert self.e is None and self.wallet==0 and e.decision<e.due
        self.e=e;self.sold=self.price=self.maxup=0.;self.first=None;self.reason=''
        self.record(e.decision,'intent',e.q,e.P,reason='close',due=e.due)
    def sell(self,m,t):
        e=self.e;assert t==e.due
        status,p=self.r.quote(m,t,True);i=t//48
        qty=min(e.q,m.cap.get(t,e.q),sum(n for n,d,a in self.lots if d<i))
        if m.raw:qty=100*floor(qty/100)
        if not p or not qty:
            self.unknown|=status in ('UNKNOWN','BAND_PROXY')
            self.reason=status if not p else 'INVENTORY'
            self.record(t,'cancel',e.q,reason=self.reason);self.e=None
            return
        self.lots,_,tax=take(self.lots,qty,i,m)
        fee=self.r.fee(m.dates[i],qty*p,True);self.fees+=fee
        self.liability+=tax;self.wallet=qty*p-fee
        self.wallet-=tax;self.liability-=tax;self.tax+=tax
        self.price=p;self.sold=qty;self.basis=p*m.mult[i]
        self.record(t,'sell',qty,p,fee,tax,status)
        if qty<e.q:self.record(t,'cancel',e.q-qty,reason='PARTIAL')
        if self.arm=='early2' or getattr(self,'commit_on_sale',False):self.commit(t,(e.D+1)*48,'second')
    def commit(self,t,slot,why):
        assert self.e and self.pending is None and slot>t
        self.pending=slot+self.r.delay;self.first=t;self.reason=why
        self.issued.append((t,self.pending,why))
        self.record(t,'commit',self.wallet,reason=why,due=self.pending)
    def buy(self,m,t,kind):
        cover=kind=='cover';budget=self.wallet if cover else self.reserve
        if budget<=1e-8 and not cover:return
        code,n,p,fee=self.r.buy(m,t,budget)
        if code not in ('DUST','SIM','CAP'):
            self.record(t,'blocked',reason=kind+'/'+code)
            self.unknown|=code in ('UNKNOWN','BAND_PROXY')
            if cover:self.pending=t+1
            return
        if n:self.lots.append((n,t//48,0.))
        if n or cover:self.record(t,kind,n,p,fee,reason=code)
        self.fees+=fee;left=max(0.,budget-n*p-fee)
        if not cover:self.reserve=left;return
        if code=='CAP':
            self.wallet=left;self.pending=t+1;return
        self.wallet=0.;self.credit(t,left,'residual')
        self.e=None;self.pending=None
    def day(self,m,i,model=None,force=None,start=0):
        base=i*48
        if start==0:
            self.morning(m,i)
            if i==m.start and self.arm!='clone':self.buy(m,base,'initial')
        j=start
        while j<48:
            t=base+j
            if self.e and self.e.due==t:self.sell(m,t)
            if self.pending==t:self.buy(m,t,'cover')
            if j==0 and i>m.start and self.arm not in ['V00','B_N','clone']:
                self.buy(m,t,'reinvest')
            if not self.e:break
            if self.e.due>t:
                if self.e.D>i:break
                j=self.e.due%48;continue
            if self.pending is None and not j:
                if not isfinite(m.o[i]):self.unknown=True
                elif m.o[i]*m.mult[i]<=.97*self.basis:self.commit(t,t+1,'open97')
            c=m.close[i,j]
            if not isfinite(c) or i in m.black:
                if m.status.get(t)!='HALT':self.unknown=True
            else:
                rel=c*m.mult[i]/self.basis-1
                self.maxup=max(self.maxup,rel)
                if self.pending is None:
                    if rel<=-.03+1e-12:self.commit(t,after(t),'close97')
                    else:
                        state=repair_post(m,self,t)
                        if self.risks is not None:self.risks.append((t,state))
                        pred=None if not model else model(m,t,state)
                        if self.preds is not None:self.preds.append((self.e.key,t,pred))
                        if force==t or (pred is not None and pred>.001):
                            self.commit(t,after(t),'advantage')
            if j==47 and self.pending is None and i>=self.e.T-1:self.commit(t,t+1,'timeout')
            j+=1
        self.last=i
    def confirm(self,m,i):
        if i not in m.F:return 0
        if i-self.last_high>5:
            self.alert=-100;self.wave=i;self.double=False
        self.last_high=i
        if m.F[i]:
            if self.alert<0:self.alert=i;return 1
            if not self.double and 1<=i-self.alert<=3:self.double=True;return 2
        return 0

STATE='shares reserve fresh sale receivable liability nav fees tax external live pending stale uncertain'
ORDER='event t kind quantity px fee tax reason eligible_at'
def clone(b,e):
    c=Book('clone',b.r,0)
    c.lots=take(b.lots,e.q)[1]
    return c
def local(m,b,e,model=None,force=None,risk=False,arm='clone'):
    # Local wealth earns no independent reserve reinvestment. Common terminal day.
    h=clone(b,e); c=clone(b,e); c.submit(e)
    if arm=='early2':c.commit_on_sale=True
    if risk:c.risks=[]
    for i in range(e.decision//48+1,min(m.end,e.T)+1):
        h.day(m,i)
        c.day(m,i,model,force)
    end=min(m.end,e.T);H=h.state(m,end)[6];W=c.state(m,end)[6]
    verified=not c.sold and c.reason in ('HALT','NO_FILL','DOWN','INVENTORY')
    stale=m.stale[end] and m.status.get(end*48)!='HALT'
    code='PENDING_END' if e.T>m.end else ('ZERO' if verified else
          'UNKNOWN' if c.unknown or stale or not e.N else ('OPEN' if c.e else 'MATURE'))
    y=(W-H)/e.N if code in ('MATURE','OPEN','ZERO') and e.N else np.nan
    return c,H,W,y,code

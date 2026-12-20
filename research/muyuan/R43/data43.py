"""Restricted data adapters. Historical ONLY. Market dates use the union R42 clock."""
import numpy as np, pandas as pd, json, hashlib
from pathlib import Path
DIR=Path(__file__).resolve().parent
PUB=DIR/'report'; PUB.mkdir(exist_ok=True)
PRIV=Path('prior43'); PRIV.mkdir(exist_ok=True)
MY='002714'
COVER=set('002714 002311 601899 601600 601919 600428'.split())
def read(f,**kw):return pd.read_csv(f,dtype={'code':str},**kw)
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def dump(f,x):Path(f).write_text(json.dumps(x,ensure_ascii=False,indent=1,allow_nan=False,default=lambda x:x.item())+'\n')
def save(f,x,cols=None):
    if not isinstance(x,pd.DataFrame):x=pd.DataFrame(x,columns=cols.split() if cols else None)
    x.to_csv(f,index=False,float_format='%.12g',compression={'method':'gzip','mtime':0} if str(f).endswith('.gz') else None)
D='r5 r20 r60 sigma20 amt20 clv ma20 ratio20_60 peak20'.split()
DP='fromOpen rv last6 n6 rv5'.split()
PV='carry recover upBig upSmall dnBig dnSmall rankUp rankDown'.split()
PV+=['chg3_'+x for x in PV]
PRE='reference inventory eligible planned estFees quoted'.split()
POST='soldPrice proceeds relative elapsed left slot committed'.split()
SETS=['D','DP','DPV']
def names(task,arm):
    return (PRE if task=='sell' else POST)+D+([] if arm=='D' else DP)+ (PV if arm=='DPV' else [])
def daily(a):
    p=a.c*a.f; r=p.pct_change(fill_method=None)
    ma=lambda n:p.rolling(n).mean()
    df=pd.concat([p.pct_change(n,fill_method=None) for n in (5,20,60)]+[
      r.rolling(20).std(),a.amount/a.amount.shift().rolling(20).mean(),
      ((a.c-a.l)/(a.h-a.l)).mask(a.h==a.l,.5),p/ma(20)-1,ma(20)/ma(60)-1,p/p.rolling(20).max()-1],axis=1)
    df.columns=D
    return df.replace([np.inf,-np.inf],np.nan)
def prefix(o,c,v):
    # Day x slot. Rolling across rows always compares identical prefixes.
    def roll(x,n):return pd.DataFrame(x).rolling(n).sum().to_numpy()
    r=1e4*(c/o-1)
    u=v/np.maximum(1,pd.DataFrame(v).shift().rolling(20).median().to_numpy())
    j=np.arange(c.shape[1]); ok=np.isfinite(c+o)&(c>0)&(o>0)
    starts=np.maximum(0,j-5)
    seg=np.cumsum(~ok,axis=1); valid=seg==np.c_[np.zeros(len(c)),seg][:,starts]
    rv=np.sqrt(np.cumsum(np.log(c/np.c_[o[:,0],c[:,:-1]])**2,axis=1))
    rv5=pd.Series(rv[:,-1]).shift().rolling(5).mean().to_numpy()
    out=[c/o[:,[0]]-1,rv,np.where(valid,c/o[:,starts]-1,np.nan),
         np.where(valid,j-starts+1,np.nan),np.broadcast_to(rv5[:,None],c.shape)]
    carry=[];eff=[];rank=[]
    for s in (1,-1):
        z=np.where((j<24)&(s*r>0)&np.isfinite(u),u,-np.inf)
        prev=np.c_[-np.inf*np.ones(len(o)),np.maximum.accumulate(z,axis=1)[:,:-1]]
        pick=np.maximum.accumulate(np.where(z>prev,j,-1),axis=1)
        val=np.where(pick<0,np.nan,c/np.take_along_axis(c,pick,axis=1)-1)
        carry.append(roll(val,3)/3)
        for n,gate in [(3,u>=1.5),(3,u<1.5),(5,np.isfinite(u))]:
            use=(s*r>0)&gate
            total=lambda a:roll(np.cumsum(np.where(use,a,0.),axis=1),n)
            num,den=total(abs(r)),total(u)
            ratio=num/np.where(den>0,den,np.nan)
            if n==5:rank.append(pd.DataFrame(ratio).rolling(120,min_periods=60).rank(pct=True).to_numpy())
            else:eff.append(ratio)
    pv=np.stack(carry+eff+rank,axis=2)
    change=pv-np.roll(pv,3,axis=0);change[:3]=np.nan
    return np.concatenate([np.stack(out,axis=2),pv,change],axis=2)

class Tape:
    def __init__(self,k,g,a,z,s,act,cal):
        self.k=k;self.g=g;self.dates=cal.tolist();self.start=cal.get_loc('2016-12-09')
        self.first=cal.get_loc('2023-01-03')
        self.end=cal.get_loc('2026-12-10' if k==MY else '2026-08-06')
        self.idx=dict(zip(self.dates,range(len(cal))))
        self.raw=False;self.limit=.2 if k.startswith('30') else .1
        dailyx=daily(a).reindex(cal);self.daily=dailyx.to_numpy()
        self.high=((dailyx.r20>0)&(dailyx.ma20>0)&(dailyx.ratio20_60>0)&(dailyx.peak20>=-.03)).to_numpy()
        prev=dailyx.sigma20.shift().rolling(120,min_periods=60).median()
        self.vstate=np.where(prev.isna()|dailyx.sigma20.isna(),-1,(dailyx.sigma20>=prev).astype(int))
        self.alert={self.idx[r.date]:int(r.markF) for r in s.itertuples() if r.markF}
        self.F={self.idx[r.date]:bool(r.F) for r in s.itertuples()}
        b=a.reindex(cal)
        self.factor=b.f.ffill().to_numpy()
        self.ro=b.o.to_numpy(); self.rc=b.c.to_numpy()
        self.stale=b.c.isna().to_numpy()
        self.mark=b.c.ffill().to_numpy()
        self.actions={}; self.status={}; self.cap={};self.black=set()
        for e in act.itertuples():
            if e.ex_date not in self.idx:continue
            i=self.idx[e.ex_date]
            if self.start<i<=self.end:
                self.actions[i]=(float(e.cash_per_share),float(e.bonus_per_share),
                  self.idx.get(e.pay_date,i),self.idx.get(e.share_date,i))
        ix=cal.get_indexer(z['dt'].astype(str));assert (ix>=0).all() and (np.diff(ix)>0).all()
        o,c,v=[z[x].astype(float) for x in 'ocv']
        assert o.shape==(len(ix),48) and np.isfinite(o+c+v).all() and np.min(np.minimum(o,c))>0
        scale=self.ro[ix,None]/o[:,[0]]
        self.mo=np.full((len(cal),48),np.nan);self.mc=self.mo.copy()
        self.mo[ix]=o*scale;self.mc[ix]=c*scale
        bad=abs(self.mc[ix,47]/self.rc[ix]-1)>1.e-7
        self.black=set(ix[bad]);self.min0=int(ix[0]);self.nbars=int(o.size)
        self.x=np.full((len(cal),48,21),np.nan);self.x[ix]=prefix(o,c,v)
        self.x[ix[bad]]=np.nan
        self.identity=hashlib.sha256((sha('r34/'+k+'.npz')+sha('r34/assets.csv.gz')+sha(PRIV/'data_actions.csv')+sha(DIR.parent/'R42/signals.csv.gz')).encode()).hexdigest()
        self.missing_actions=sorted(set(np.flatnonzero((self.factor[1:]!=self.factor[:-1])&np.isfinite(self.factor[:-1]))+1).intersection(range(self.start+1,self.end+1)) ^ set(self.actions))
        if k in COVER:assert not self.missing_actions,(k,self.missing_actions)
    def mode(self,raw):
        if raw and self.k not in COVER:raise ValueError('UNKNOWN rights')
        self.raw=raw
        f=1 if raw else self.factor
        self.o=self.ro*f;self.c=self.mark*f
        self.bar=self.mo if raw else self.mo*self.factor[:,None]
        self.close=self.mc if raw else self.mc*self.factor[:,None]
        self.mult=self.factor if raw else np.ones(len(self.c))
        return self
    def vec(self,task,t,state):
        i,j=divmod(t,48)
        return np.r_[state,self.daily[i-(task=='repair')],self.x[i,j]]
def universe():
    a=read('r34/assets.csv.gz')
    s=read(DIR.parent/'R42/signals.csv.gz',usecols=['code','group','date','F','markF'])
    acts=read(PRIV/'data_actions.csv')
    cal=pd.Index(sorted(a.dt.unique()))
    ms={k:Tape(k,t.group.iloc[0],a[a.code==k].set_index('dt').sort_index(),
        np.load('r34/'+k+'.npz'),t,acts[acts.code==k],cal).mode(False) for k,t in s.groupby('code')}
    med=pd.DataFrame({k:m.daily[:,1] for k,m in ms.items() if k!=MY}).median(axis=1)
    for m in ms.values():m.bstate=np.where(med.isna(),-1,(med>=0).astype(int))
    return ms

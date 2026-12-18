from pathlib import Path
import pandas as pd,numpy as np
out=Path(__file__).parent
T='002714'
U=pd.read_csv('r34/universe.csv',header=None,dtype=str).replace('港口','航运').set_index(0)[2].to_dict()
U[T]='MY'
A=pd.read_csv('r34/assets.csv.gz',dtype={'code':str})
cal=pd.Index(sorted(A.dt.unique()))
S=pd.read_csv('float36.csv',dtype={'code':str})
D='r5 r20 r60 vol amount position size sellRank'.split()
P=['P%02d'%i for i in range(1,13)]
def save(x,name):
 x.to_csv(out/(name+'.csv'),index=False,float_format='%.12g')
def div(x,y):
 return np.divide(x,y,out=np.full_like(x,np.nan,dtype=float),where=y!=0)
def features(k,cut='2026-12-10'):
 z=np.load('r34/'+k+'.npz')
 d=z['dt'].astype(str);d=d[d<=cut];n=len(d);i=np.arange(n)
 assert np.all(d[1:]>d[:-1])
 a=A[A.code==k].set_index('dt').sort_index().loc[:cut]
 x=a.loc[d];price=a.c*a.f
 scale=price.loc[d].values/z['c'][:n,-1]
 o,c,v=[z[j][:n].astype(float) for j in 'ocv']
 assert o.shape==(n,48) and min(c.min(),o.min())>0 and v.min()>=0
 o*=scale[:,None];c*=scale[:,None]
 m=pd.DataFrame(index=d)
 for j in (5,20,60):m['r'+str(j)]=price.pct_change(j)
 m['vol']=price.pct_change().rolling(20).std()
 m['amount']=a.amount/a.amount.shift().rolling(20).mean()
 m['position']=((a.c-a.l)/(a.h-a.l)).fillna(.5)
 s=S[S.code==k].sort_values('date')
 j=np.searchsorted(s.date.to_numpy(),d)-1
 assert j.min()>=0
 m['size']=np.log(s.wan.to_numpy()[j]*x.c.to_numpy())
 r=10000*(c/o-1);u=v/np.maximum(1,pd.DataFrame(v).rolling(20).median().shift().values)
 def roll(b,w=3):return pd.Series(b,index=d).rolling(w).mean()
 trend=np.sign(price.diff().loc[d].values)
 m['pull']=(trend<0)&(m.r20>0)
 for sign,f1,f2 in [(-1,1,8),(1,2,7)]:
  pos=sign*r>0
  mag=np.maximum(sign*r,0).sum(1);qty=(u*pos).sum(1)
  e=roll(mag)/roll(qty).replace(0,np.nan)
  m[P[f1-1]]=np.log(e.where(e>0)).diff(3)
  if sign<0:
   m['sellRank']=(roll(mag,5)/roll(qty,5).replace(0,np.nan)).rolling(120,min_periods=60).rank(pct=True)
   down=e
  else:up=e
  last=np.nan;val=np.nan;tot=den=0.;seg=[]
  for b in i:
   if trend[b]==sign:
    tot+=mag[b];den+=qty[b]
   else:
    if tot>0 and den>0:
     now=tot/den;val=np.log(now/last);last=now
    tot=den=0.
   seg.append(val)
  m[P[f2-1]]=seg
  b=np.where(pos[:,:24],u[:,:24],-1).argmax(1)
  start=o[i,b];finish=c[i,b];ok=sign*(finish-start)>0
  if sign<0:
   hit=c[i[:,None],b[:,None]+np.arange(1,25)]>=((start+finish)/2)[:,None]
   m['P05']=roll(np.where(ok,np.where(hit.any(1),hit.argmax(1)+1,25),np.nan))
  else:m['P06']=roll(np.where(ok,np.clip(div(c[i,b+12]-start,finish-start),-5,5),np.nan))
 m['P03']=m.P02-m.P01
 hot=u>=np.quantile(u,.75,axis=1)[:,None]
 m['P04']=roll(div((hot*abs(r)).sum(1),(hot*u).sum(1)))
 dense=v*(v>=np.quantile(v,.75,axis=1)[:,None])
 m['P09']=c[:,-1]*roll(dense.sum(1),5)/roll((dense*c).sum(1),5)-1
 m['P10']=roll((-r*abs(r)).sum(1))/roll((r*r).sum(1)).replace(0,np.nan)
 b=u[:,:24].argmax(1)
 m['P11']=roll(np.sign(r[i,b])*(c[:,-1]/c[i,b]-1))
 m['P12']=np.sign(up-down).diff(3)
 m['code']=k;m['group']=U[k];m['day']=cal.get_indexer(d);m['date']=d
 return m.replace([np.inf,-np.inf],np.nan),o,c
def panel(k):
 m,o,c=features(k);n=len(m);ix=np.arange(n)
 path=np.column_stack([o[:,0],c]);future=np.column_stack([o,o[:,-1]])
 future[:,48]=np.r_[o[1:,0],c[-1,-1]]
 for h in [3,5,10]:
  idx=ix[:-h,None]+np.arange(1,h+1)
  price=path[idx].reshape(len(idx),-1);base=price[:,[0]]
  change=price/base-1
  hit=(change<=-.03+1e-12)|(change>=.03-1e-12)
  y=np.where(hit.any(1),np.sign(change[np.arange(len(idx)),hit.argmax(1)]),0.)
  valid=m.day.values[h:]-m.day.values[:-h]==h
  m['y'+str(h)]=np.r_[np.where(valid,y,np.nan),np.full(h,np.nan)]
  m['end'+str(h)]=m.date.shift(-h)
  if h==5:
   dn=change<=-.03+1e-12;first=dn.argmax(1)
   # opening gap touch: next 5m bar after the opening bar, not same open
   day,slot=divmod(first,49)
   buy=future[ix[:-h]+1+day,np.maximum(1,slot)]
   end=price[:,-1];entry=base[:,0]
   back=np.where(dn.any(1)&(first<244),buy,end)
   for name,val in [('gain',entry*.9985/back-1),('miss',(~dn.any(1))&(end/entry>=1.05)),('dip',dn.any(1)),('ret',end/entry-1)]:
    m[name]=np.r_[np.where(valid,val,np.nan),np.full(h,np.nan)]
 return m.iloc[120:]
if __name__=='__main__':
 data=[]
 for k in U:
  m=panel(k)
  sub=features(k,'2025-08-01')[0].iloc[120:]
  pd.testing.assert_frame_equal(sub[D+P],m.loc[sub.index,D+P])
  data.append(m)
 data=pd.concat(data,ignore_index=True)
 save(data.groupby('code').agg(first=('date','min'),last=('date','max'),n=('date','size'),usable5=('y5','count')).reset_index(),'coverage')
 data.to_pickle('panel37.pkl')
 print(len(data),data[P].isna().sum().to_dict())

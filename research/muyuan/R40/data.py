from pathlib import Path
import sys,numpy as np,pandas as pd
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/'R39'))
import build as prev
old=prev.old
T=old.T
cols='ret1 amount position buy sell carry repair downside'.split()
life='active age ageRank advance cumulativeVol sumRel lenCh depthCh costCh hold draw accel'.split()
def save(x,name):x.to_csv(out/(name+'.csv'),index=False,float_format='%.11g')
def gz(x,name):x.to_csv(out/(name+'.csv.gz'),index=False,float_format='%.10g',compression={'method':'gzip','mtime':0})
def cycle(k,cut):
 a=old.A[old.A.code==k].set_index('dt').sort_index().loc[:cut]
 c=a.c*a.f;vol=a.volume;rel=vol/vol.shift().rolling(20).mean()
 barrier=c.shift().rolling(20).max();exit=((c<c.rolling(20).mean()).rolling(3).sum()==3)
 ma=c.rolling(5).mean();acc=c.pct_change(3).diff(3)
 age=0;seq=0;last=0;lenCh=depthCh=costCh=np.nan
 lastN=lastCost=lastDepth=np.nan;rows=[]
 for i,d in enumerate(c.index):
  price=c.iloc[i];sg=np.sign(price-c.iloc[i-1]) if i else 0
  if sg!=last:
   if last==1:
    cost=units/(c.iloc[i-1]/start-1)
    lenCh=days-lastN;costCh=np.log(cost/lastCost);lastN=days;lastCost=cost
   if last==-1:
    depth=1-c.iloc[i-1]/start;depthCh=depth-lastDepth;lastDepth=depth
   days=0;units=0;start=c.iloc[i-1]
  if sg:
   days+=1;units+=rel.iloc[i]
  last=sg
  if exit.iloc[i]:age=0
  if not age and price>barrier.iloc[i]:
   seq+=1;base=price;peak=price;v=vr=0;line=barrier.iloc[i];age=1
  elif age:age+=1
  if age:
   peak=max(price,peak);v+=vol.iloc[i];vr+=rel.iloc[i]
   state='start' if age<=3 else ('pull' if price<ma.iloc[i] else ('fast' if acc.iloc[i]>0 else 'rise'))
   val=[price/base-1,v,vr,price/line-1,price/peak-1,seq]
  else:state='cash';val=[0]*6
  rows.append([age,state,lenCh,depthCh,costCh,*val])
 m=pd.DataFrame(rows,index=a.index,columns='age state lenCh depthCh costCh advance cumulativeVol sumRel hold draw seq'.split())
 m['active']=(m.age>0).astype(int);m['ageRank']=m.age.rolling(250,min_periods=60).rank(pct=True)
 m['accel']=acc;m['ret1']=c.pct_change();m['amount']=a.amount/a.amount.shift().rolling(20).mean()
 m['position']=((a.c-a.l)/(a.h-a.l)).fillna(.5)
 return m
def signals(k,cut='2026-12-10'):
 m=cycle(k,cut);z=np.load('r34/'+k+'.npz');d=z['dt'].astype(str);d=d[d<=cut]
 n=len(d);ix=np.arange(n);o,c,v=[z[h][:n].astype(float) for h in 'ocv']
 u=v/np.maximum(1,pd.DataFrame(v).rolling(20).median().shift().values)
 r=10000*(c/o-1);s=m.loc[d].copy()
 for sign,a,b in [(1,'buy','carry'),(-1,'sell','repair')]:
  pos=sign*r>0
  s[a]=old.div(np.maximum(sign*r,0).sum(1),(u*pos).sum(1))
  j=np.where(pos[:,:24],u[:,:24],-1).argmax(1)
  s[b]=np.where(pos[ix,j],c[:,-1]/c[ix,j]-1,np.nan)
 s['downside']=old.div((np.minimum(r,0)**2).sum(1),(r*r).sum(1))
 days=old.cal.get_indexer(d);s['day']=days
 for h in [3,5,10]:
  w=h-1;arr=s[cols].values
  a=np.lib.stride_tricks.sliding_window_view(arr,w,axis=0)[:-1]
  center=np.arange(w)-(w-1)/2;weight=center/(center@center)
  good=(days[w:]-days[:-w]==w)
  for tag,val in [('m',a.mean(2)),('o',a@weight)]:
   s[[tag+str(h)+j for j in cols]]=np.vstack([np.full((w,len(cols)),np.nan),np.where(good[:,None],val,np.nan)])
  if h==5:
   perm=np.random.default_rng(40+int(k)).random((len(a),w)).argsort(1)
   mixed=np.take_along_axis(a,perm[:,None,:],axis=2)
   np.testing.assert_allclose(mixed.mean(2),a.mean(2),atol=1e-9,equal_nan=True)
   s[['x5'+j for j in cols]]=np.vstack([np.full((w,len(cols)),np.nan),np.where(good[:,None],mixed@weight,np.nan)])
 return s
def prepare():
 x=prev.build()
 frames=[]
 for code,t in x.groupby('code'):
  s=signals(code);ss=signals(code,'2025-08-01')
  pd.testing.assert_frame_equal(ss,s.loc[ss.index])
  seq=s.seq.to_numpy();ii=np.arange(len(s)-5);idx=ii[:,None]+np.arange(1,6)
  same=(seq[ii,None]==seq[idx])&(seq[ii,None]>0)
  s['remaining']=np.r_[same.sum(1),[np.nan]*5]
  a=old.A[old.A.code==code].set_index('dt').loc[s.index]
  op=(a.o*a.f).to_numpy();cl=(a.c*a.f).to_numpy()
  s['sameUp']=np.r_[np.maximum(0,np.where(same,cl[idx]/op[ii+1,None]-1,0).max(1)),[np.nan]*5]
  frames.append(t[['code','date','group','win','sample','wave','complete','end','gain','miss','up','down']].join(s,on='date'))
 data=pd.concat(frames,ignore_index=True).sort_values(['code','date'])
 assert data.remaining.notna().all()
 data.to_pickle('data40.pkl')
 save(data.groupby(['win','sample','state']).agg(n=('date','size'),remaining=('remaining','mean'),sameUp=('sameUp','mean'),gain=('gain','mean'),risk=('miss','mean')).reset_index(),'states')
if __name__=='__main__':prepare()

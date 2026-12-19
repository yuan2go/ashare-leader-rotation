from pathlib import Path
import sys,numpy as np,pandas as pd
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/'R40'))
import data as d
old=d.old;T=d.T
def save(x,k):x.to_csv(out/(k+'.csv'),index=False,float_format='%.11g')
def gz(x,k):x.to_csv(out/(k+'.csv.gz'),index=False,float_format='%.10g',compression={'method':'gzip','mtime':0})
sig='buy sell fade repair share move'.split()
blocks=['today','prev12','prev34']
hcols=[a+str(j)+s for a in blocks for j in range(4) for s in sig]
gcols=[a+s for a in blocks for s in sig]+['slope'+str(j)+s for j in [3,5,10] for s in sig[:4]+['volume']]
def make(k,cut='2026-12-10'):
 z=np.load('r34/'+k+'.npz');dates=z['dt'].astype(str);dates=dates[dates<=cut]
 n=len(dates);i=np.arange(n);days=old.cal.get_indexer(dates)
 o,c,v=[z[h][:n].astype(float) for h in 'ocv']
 a=old.A[old.A.code==k].set_index('dt').loc[dates];scale=(a.c*a.f).to_numpy()/c[:,-1]
 o*=scale[:,None];c*=scale[:,None]
 r=1e4*(c/o-1);u=v/np.maximum(1,pd.DataFrame(v).rolling(20).median().shift().values)
 def parts(j):
  cut=slice(j*12,j*12+12) if j>=0 else slice(None)
  O,C,V,R,U=[x[:,cut] for x in (o,c,v,r,u)]
  def ef(sign):return old.div(np.maximum(sign*R,0).sum(1),(U*(sign*R>0)).sum(1))
  return np.column_stack([ef(1),ef(-1),1-C[:,-1]/C.max(1),C[:,-1]/C.min(1)-1,V.sum(1)/v.sum(1),C[:,-1]/O[:,0]-1])
 B=np.stack([parts(j) for j in range(4)],1)
 perm=np.random.default_rng(41+int(k)).random((n,4)).argsort(1)
 D=B[i[:,None],perm,:];np.testing.assert_allclose(np.nansum(B,1),np.nansum(D,1),atol=1e-9)
 f={}
 for title,arr in [('',B),('X',D)]:
  for b,lags in zip(blocks,[[0],[1,2],[3,4]]):
   values=np.mean([np.roll(arr,j,axis=0) for j in lags],axis=0)
   values[(days-np.roll(days,max(lags)))!=max(lags)]=np.nan
   for h in range(4):
    for j,s in enumerate(sig):f[title+b+str(h)+s]=values[:,h,j]
   if not title:
    for j,s in enumerate(sig):f[b+s]=values[:,:,j].mean(1)
 volume=a.amount/a.amount.shift().rolling(20).mean()
 full=np.column_stack([parts(-1)[:,:4],volume])
 for h in [3,5,10]:
  w=np.arange(h)-(h-1)/2;w/=w@w
  values=np.lib.stride_tricks.sliding_window_view(full,h,axis=0)@w
  values[days[h-1:]-days[:1-h]!=h-1]=np.nan
  for j,s in enumerate(sig[:4]+['volume']):f['slope'+str(h)+s]=np.r_[np.full(h-1,np.nan),values[:,j]]
 f['relative']=volume.values;f['price']=c[:,-1]
 paths=[]
 for value in [r,np.log(np.maximum(u,.001))]:
  w=np.lib.stride_tricks.sliding_window_view(value,5,axis=0).transpose(0,2,1).reshape(n-4,240)
  w=(w-w.mean(1,keepdims=True))/np.maximum(1e-10,w.std(1,keepdims=True))
  w[days[4:]-days[:-4]!=4]=np.nan
  paths.append(np.vstack([np.full((4,240),np.nan),w]))
 return pd.DataFrame(f,index=dates),np.column_stack(paths),o,c
def prepare():
 x=pd.read_pickle('data40.pkl');rows=[];seq=[]
 for k,t in x.groupby('code'):
  f,arr,o,c=make(k);short,paths,_,_=make(k,'2025-08-01')
  pd.testing.assert_frame_equal(short,f.loc[short.index])
  np.testing.assert_allclose(paths,arr[:len(paths)],equal_nan=True)
  idx=f.index.get_indexer(t.date);assert idx.min()>=0
  seq.append(arr[idx]);s=t.join(f,on='date').copy()
  days=old.cal.get_indexer(f.index)
  for h in [1,3,5,10]:
   ids=np.where(idx+h<len(f))[0];m=idx[ids];ok=days[m+h]-days[m]==h
   ids=ids[ok];m=m[ok];ind=m[:,None]+np.arange(1,h+1)
   prices=np.column_stack([o[:,0],c])[ind].reshape(len(m),-1)
   ret=prices/prices[:,[0]]-1;dn=ret<=-.03+1e-12
   first=dn.argmax(1);a,b=divmod(first,49)
   buy=o[np.minimum(m+1+a+(b==48),len(f)-1),np.where(b==48,0,np.maximum(b,1))]
   back=np.where(dn.any(1)&(first<49*h-1),buy,prices[:,-1])
   for name,v in [('gain',.9985*prices[:,0]/back-1),('miss',(~dn.any(1))&(ret[:,-1]>=.05-1e-12)),('up',ret.max(1)),('down',-ret.min(1))]:
    y=np.full(len(t),np.nan);y[ids]=v;s[name+str(h)]=y
   limit=np.where(s.win=='main','2025-08-29','2026-12-10' if k==T else '2026-08-06')
   s['ok'+str(h)]=s['gain'+str(h)].notna()&(old.cal.to_numpy()[np.minimum(s.day+h,len(old.cal)-1)]<=limit)
  for col in ['gain','miss','up','down']:np.testing.assert_allclose(s[col+'5'],s[col],atol=1e-9)
  rows.append(s)
 z=pd.concat(rows,ignore_index=True);paths=np.vstack(seq)
 z['valid']=np.isfinite(paths).all(1)
 print(z.groupby(['sample','win']).valid.agg(['sum','size']))
 z.to_pickle('panel41.pkl');np.save('paths41.npy',paths)
if __name__=='__main__':prepare()

"""R36. Run with OPENBLAS_NUM_THREADS=1. Decimal returns, natural logs."""
from pathlib import Path
import pandas as pd,numpy as np
from scipy.stats import rankdata
out=Path(__file__).resolve().parent
def save(df,name):
 df.to_csv(out/(name+'.csv'),index=False,float_format='%.12g')
def read(path):return pd.read_csv(path,dtype={'code':str})
F='keep recover buyRank sellRank buyCost sellCost change3 change5 change10 drift1 drift3 drift5 center hhi'.split()
D='r5 r20 r60 amount position'.split()
T='002714'
S=read('float36.csv')
assert S.date.max()<='2026-12-18' and not S.duplicated(['code','date']).any()
assert S.groupby('code').size().equals(read(out/'sources.csv').set_index('code')['count'].sort_index())
A=read('r34/assets.csv.gz').rename(columns={'dt':'date'}).sort_values(['code','date'])
A['adj']=A.c*A.f
A['ret']=A.groupby('code').adj.pct_change(fill_method=None)
A=A[A.date>='2016-12-12'].copy()
for lag in [1,30]:
 shares=S.assign(visible=pd.to_datetime(S.date)+pd.Timedelta(days=lag)).sort_values('visible')
 z=pd.merge_asof(A.assign(t=pd.to_datetime(A.date)).sort_values('t'),shares[['code','visible','wan']],by='code',left_on='t',right_on='visible')
 assert (z.visible<=z.t).all() and (z.wan>0).all()
 z['mv']=np.log(z.c*z.wan)
 A=A.merge(z[['date','code','mv']].rename(columns={'mv':'mv'+str(lag)}),on=['code','date'],validate='1:1')
A=A.sort_values(['code','date'])
A['ageGap']=(A.mv1-A.mv30).abs()
cov=A.groupby('code').agg(first=('date','min'),last=('date','max'),n=('date','size'),mv=('mv1','count'),lagGapMax=('ageGap','max'))
save(cov.reset_index(),'coverage')
a=A[A.code==T]
yr=a.groupby(a.date.str[:4]).agg(n=('ret','size'),total=('ret',lambda x:(1+x).prod()-1),sd=('ret','std'),mv=('mv1','count'),lagGapMax=('ageGap','max'))
save(yr.rename_axis('year').reset_index(),'muyuan_year')
p=read('r34/panel.csv.gz').merge(A[['code','date','mv1','mv30']],on=['date','code'],validate='1:1')
p=p.dropna(subset=F+D+['vol','ret20','end20','mv1','mv30'])
q=p[p.code!=T].copy()
q=q[q.groupby('date').code.transform('size')==20].sort_values(['date','code'])
dates=q.date.unique();N=len(dates)
names=q.code.unique();assert len(names)==20 and not q.duplicated(['date','code']).any()
assert (q.code.to_numpy().reshape(-1,20)==names).all()
my=p[p.code==T].set_index('date').reindex(dates)
ends=q.end20.to_numpy().reshape(N,20)[:,0]
assert (q.end20.to_numpy().reshape(N,20)==ends[:,None]).all()
assert (my.end20.isna()|(my.end20==ends)).all()
groups=q.sector.to_numpy().reshape(N,20)[0]
G=pd.get_dummies(groups,dtype=float)
g=np.broadcast_to(G.to_numpy(),(N,20,4))
gx=np.broadcast_to((G.columns=='养殖').astype(float),(N,1,4))
def ar(cols):return q[cols].to_numpy().reshape(N,20,-1)
def myar(cols):return my[cols].to_numpy().reshape(N,1,-1)
def rem(Z,x):return x-Z@(np.linalg.pinv(Z)@x)
def corr(x,y,axis=1):
 x=x-x.mean(axis,keepdims=True);y=y-y.mean(axis,keepdims=True)
 return (x*y).sum(axis)/np.sqrt((x*x).sum(axis)*(y*y).sum(axis))
def rank(x):return rankdata(x,axis=1)
wins={'main':(dates>='2023-01-03')&(ends<='2025-08-29'),'late':(dates>='2025-09-01')&(ends<='2026-08-06')}
R=read(out.parent/'R35'/'predictions.csv.gz').set_index(['date','code']).reindex(pd.MultiIndex.from_frame(q[['date','code']]))
ref=read(out.parent/'R35'/'summary.csv')
def score(col):return R[col].to_numpy().reshape(N,20)
Y=ar(['ret20']);B=ar(D+F+['ret20']);M=myar(D+F+['ret20'])
raw=rank(ar(F+['ret20']))
audit=[];effects=[];tests=[];folds=[];phase=[];pred=[];attrib=[];decomp=[];years=[]
def bootstrap(x):
 n=len(x);ids=np.random.default_rng(36).integers(n,size=(10000,(n+59)//60))
 lengths=np.minimum(60,n-60*np.arange(ids.shape[1]))
 cs=np.r_[0,np.cumsum(np.r_[x,x[:60]])]
 return (cs[ids+lengths]-cs[ids]).sum(1)/n
def record(name,values,side,lag):
 for win,mask in wins.items():
  idx=np.where(mask&np.isfinite(values))[0];x=values[idx]
  assert len(x)>60
  b=bootstrap(x);m=x.mean();delta=b-m
  prob=(1+np.sum(abs(delta)>=abs(m) if side==2 else delta>=m))/10001
  effects.append([lag,win,name,len(x),m,*np.percentile(b,[2.5,97.5]),(x>0).mean()])
  if win=='main' and lag==1:tests.append([name,side,len(x),m,prob])
  for j in range(20):phase.append([lag,win,name,j,len(x[j::20]),x[j::20].mean()])
  for year in np.unique([d[:4] for d in dates[idx]]):
   y=x[[d.startswith(year) for d in dates[idx]]];years.append([lag,win,name,year,len(y),y.mean()])
def fit(train,test,label):
 ans=np.full((N,test.shape[1],2),np.nan)
 for year in range(2023,2027):
  tr=ends<str(year);te=np.array([d.startswith(str(year)) for d in dates])
  assert max(ends[tr])<min(dates[te])
  flat=train[tr].reshape(-1,train.shape[-1]);sd=flat[:,:-1].std(0)
  assert np.isfinite(flat).all() and min(sd)>0
  audit.append([lag,label,year,len(flat),max(ends[tr]),min(dates[te])])
  for j,k in enumerate([len(D),len(D+F)]):
   x=(flat[:,:k]/sd[:k]).clip(-5,5)
   w=np.linalg.solve(x.T@x+.1*len(x)*np.eye(k),x.T@flat[:,-1])
   ans[te,:,j]=(test[te,:,:k]/sd[:k]).clip(-5,5)@w
 return ans
for lag in [1,30]:
 col=['mv'+str(lag),'vol']
 Z=np.concatenate([g,ar(col)],axis=2);Zm=np.concatenate([gx,myar(col)],axis=2)
 assert (np.linalg.matrix_rank(Z)==6).all()
 if lag==1:
  parts=[Y-Y.mean(1,keepdims=True),rem(g,Y),rem(Z[:,:,:5],Y),rem(Z,Y)]
  comps=np.concatenate([parts[i]-parts[i+1] for i in range(3)]+[parts[-1]],axis=2)
  for win,mask in wins.items():
   ix=np.where(mask)[0]
   assert np.allclose(score('ret20')[ix],Y[ix,:,0])
   for h in 'DCMJ':
    s=score('s'+h) if h!='J' else np.where(score('industryScore')==score('industryScore').max(1,keepdims=True),score('sC'),-np.inf)
    pick=s[ix].argmax(1);v=comps[ix,pick];tot=v.sum(1)
    base=ref[(ref.rule==h)&(ref.window=={'main':'主期','late':'后段'}[win])].iloc[0]
    assert len(ix)==base.n and np.isclose(tot.mean(),base.excess)
    attrib.append([win,h,len(ix),*v.mean(0),tot.mean()])
    for i,j in enumerate(ix):decomp.append([win,h,dates[j],names[pick[i]],*v[i],tot[i]])
 vals={}
 for title,k in [('raw',0),('sector',4),('sector_size',5),('full',6)]:
  x=rem(Z[:,:,:k],raw) if k else raw
  ic=corr(x[:,:,:-1],x[:,:,[-1]])
  for j,f in enumerate(F):
   vals[title+'_'+f]=ic[:,j]
   if k==6:record(f,ic[:,j],2,lag)
   for win,mask in wins.items():folds.append([lag,win,title,f,mask.sum(),ic[mask,j].mean()])
 loo=[]
 for h in G:
  keep=(groups==h)
  def local(sel):
   design=Z[:,sel];design=design[:,:,np.any(design!=0,axis=(0,1))]
   assert (np.linalg.matrix_rank(design)==design.shape[-1]).all()
   return rem(design,B[:,sel])
  train=local(~keep);test=local(keep)
  est=fit(train,test,h);ic=corr(rank(est),rank(test[:,:,[-1]]))
  diff=ic[:,1]-ic[:,0];loo.append(diff);vals[h]=diff
  for win,mask in wins.items():folds.append([lag,win,'leave_out',h,mask.sum(),*ic[mask].mean(0),diff[mask].mean()])
  for i in np.where(wins['main']|wins['late'])[0]:
   for j,c in enumerate(names[keep]):pred.append([lag,dates[i],h,c,test[i,j,-1],*est[i,j]])
 vals['LOO']=np.mean(loo,axis=0);record('LOO',vals['LOO'],1,lag)
 train=rem(Z,B);test=M-Zm@(np.linalg.pinv(Z)@B)
 est=fit(train,test,T)[:,0,:];y=test[:,0,-1]
 err=(y[:,None]-est)**2;vals['MY']=err[:,0]-err[:,1];record('MY',vals['MY'],1,lag)
 vals['extrapolation']=np.linalg.norm((Zm@np.linalg.pinv(Z))[:,0,:],axis=1)
 for i in np.where((wins['main']|wins['late'])&np.isfinite(y))[0]:pred.append([lag,dates[i],'MY',T,y[i],*est[i]])
 save(pd.DataFrame({'date':dates,'end':ends,**vals}).loc[wins['main']|wins['late']],'daily'+str(lag))
def table(name,rows,cols):save(pd.DataFrame(rows,columns=cols.split()),name)
table('training',audit,'lag holdout year n lastLabel firstSignal')
table('attribution',attrib,'window rule n group size vol residual total')
table('picks',decomp,'window rule date code group size vol residual total')
table('effects',effects,'lag window test n effect lo hi positive')
table('slices',folds,'lag window stage name n rawOrBase enhanced delta')
table('phases',phase,'lag window test offset n mean')
table('annual',years,'lag window test year n mean')
t=pd.DataFrame(tests,columns='test sides n effect p'.split()).sort_values('p')
assert len(t)==16 and t.notna().all().all()
t['holm']=(t.p*np.arange(16,0,-1)).cummax().clip(upper=1)
save(t,'tests');print(t.to_string(index=False))
pd.DataFrame(pred,columns='lag date heldout code residual base enhanced'.split()).to_csv(out/'predictions.csv.gz',index=False,float_format='%.12g',compression={'method':'gzip','mtime':0})

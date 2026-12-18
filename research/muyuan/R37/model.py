from features import *
p=pd.read_pickle('panel37.pkl')
models={'D':D,**{f:D+[f] for f in P},'ALL':D+[f for f in P if f!='P03']}
def project(x):
 u=np.sort(x)[:,::-1];s=u.cumsum(1)-1
 j=(u>s/np.arange(1,4)).sum(1)-1
 q=np.maximum(0,x-(s[np.arange(len(x)),j]/(j+1))[:,None])
 assert np.allclose(q.sum(1),1)
 return q
def boot(x):
 n=len(x);rng=np.random.default_rng(37);length=np.minimum(60,n-60*np.arange((n+59)//60))
 idx=rng.integers(n,size=(10000,len(length)))
 a=np.r_[0,np.cumsum(np.r_[x,x[:60]])];v=(a[idx+length]-a[idx]).sum(1)/n
 return [*np.percentile(v,[2.5,97.5]),(1+sum(v>=2*x.mean()))/10001]
results=[];tests=[];pred=[];audit=[]
for h in [3,5,10]:
 e='end'+str(h);y='y'+str(h)
 sample=p[p[y].notna()].copy()
 sample['win']=np.select([(sample.date>='2023-01-03')&(sample[e]<='2025-08-29'),(sample.date>='2025-09-01')&(sample[e]<=np.where(sample.code==T,'2026-12-10','2026-08-06'))],['main','late'],'')
 records=[]
 for group in sorted(set(U.values())):
  for year in range(2023,2027):
   tr=sample[(sample.code!=T)&(sample.group!=group)&(sample[e]<str(year))]
   te=sample[(sample.group==group)&(sample.win!='')&sample.date.str.startswith(str(year))]
   assert tr[e].max()<te.date.min() and set(tr.code).isdisjoint(te.code)
   assert tr.code.nunique()==(20 if group=='MY' else 15)
   f=tr[D+P];med=f.median();f=f.fillna(med);mu=f.mean();sd=f.std(ddof=0)
   a=((f-mu)/sd).clip(-5,5);b=((te[D+P].fillna(med)-mu)/sd).clip(-5,5)
   Y=np.eye(3)[tr[y].astype(int)+1];Z=np.eye(3)[te[y].astype(int)+1]
   r=te[['date','code','group','win','day','pull',y,'gain','miss','dip','ret']].rename(columns={y:'label'}).copy()
   r['h']=h
   for k,cols in models.items():
    if h!=5 and k not in ['D','ALL']:continue
    X=a[cols].values;avg=X.mean(0);X=X-avg
    w=np.linalg.solve(X.T@X+.1*len(X)*np.eye(len(cols)),X.T@(Y-Y.mean(0)))
    prob=project((b[cols].values-avg)@w+Y.mean(0))
    r['loss'+k]=((Z-prob)**2).sum(1)
    if k in ('D','ALL'):
     fitted=project(X@w+Y.mean(0));lo,hi=np.quantile(fitted[:,0]-fitted[:,2],[.2,.8])
     score=prob[:,0]-prob[:,2]
     r['alert'+k]=np.where(score>=hi,1,np.where(score<=lo,-1,0))
     r['down'+k]=prob[:,0];r['up'+k]=prob[:,2]
     audit.append([h,group,year,k,len(tr),tr[e].max(),len(te),te.date.min(),lo,hi])
   records.append(r)
 f=pd.concat(records).sort_values(['date','code'])
 for win in ['main','late']:
  for g in ['MY','peers']+sorted(set(U.values())-{'MY'}):
   sel=f[(f.win==win)&((f.group!= 'MY') if g=='peers' else (f.group==g))]
   mean=sel.groupby('date')[[k for k in f if k.startswith('loss')]].mean()
   for col in mean:
    diff=(mean.lossD-mean[col]).values
    results.append([h,win,g,col[4:],len(sel),len(diff),mean[col].mean(),diff.mean()])
    if win=='main' and g in ('MY','peers') and h==5 and col!='lossD':
     tests.append([g,col[4:],len(diff),diff.mean(),*boot(diff)])
 if h==5:
  f.drop(columns='h').to_csv(out/'pred5.csv.gz',index=False,float_format='%.9g',compression={'method':'gzip','mtime':0})
 else:
  f[['date','code','win','label','lossD','lossALL','downD','upD','downALL','upALL']].to_csv(out/f'pred{h}.csv.gz',index=False,float_format='%.9g',compression={'method':'gzip','mtime':0})
save(pd.DataFrame(results,columns='h window group model rows days loss improvement'.split()),'summary')
save(pd.DataFrame(audit,columns='h holdout year model nTrain maxLabel nTest firstSignal buy sell'.split()),'audit')
t=pd.DataFrame(tests,columns='group model days delta low high p'.split()).sort_values('p')
assert len(t)==26 and t.notna().all().all()
t['holm']=(t.p*np.arange(26,0,-1)).cummax().clip(upper=1)
save(t,'tests');print(t.head().to_string(index=False));print(t[t.model=='ALL'])

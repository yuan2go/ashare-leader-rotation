from panel import *
def fit(x):
 m=x[x.high].copy();audit=[];weights=[];rows=[]
 for g in sorted(m.group.unique()):
  for y in range(2023,2027):
   tr=m[(m.group!=g)&(m.code!=T)&(m.end<str(y))]
   te=m[(m.group==g)&(m.win!='train_or_gap')&m.date.str.startswith(str(y))].copy()
   if not len(te):continue
   assert tr.end.max()<te.date.min() and not set(tr.code)&set(te.code)
   assert tr.code.nunique()==(20 if g=='MY' else 15)
   Y=tr[targets].values;avg=Y.mean(0)
   te['cap']=avg[1]
   audit.append([g,y,len(tr),tr.code.nunique(),tr.end.max(),te.date.min(),len(te),*avg])
   for k,cols in models.items():
    a=tr[cols];med=a.median();a=a.fillna(med);mu=a.mean();sd=a.std(ddof=0).replace(0,1)
    X=((a-mu)/sd).clip(-5,5).values;offset=X.mean(0);X-=offset
    w=np.linalg.solve(X.T@X+.1*len(X)*np.eye(len(cols)),X.T@(Y-avg))
    b=((te[cols].fillna(med)-mu)/sd).clip(-5,5).values
    z=(b-offset)@w+avg;z[:,1]=np.clip(z[:,1],0,1);z[:,2:]=np.maximum(z[:,2:],0)
    assert np.isfinite(z).all()
    for i,col in enumerate(cols):weights.append([g,y,k,col,med.iloc[i],mu.iloc[i],sd.iloc[i],offset[i],*w[i]])
    for i,col in enumerate(targets):te[k+'_'+col]=z[:,i]
    te[k+'_raw']=(z[:,0]>0)&(z[:,1]<=avg[1])
   rows.append(te)
 f=pd.concat(rows).sort_values(['code','date']).reset_index(drop=True)
 f['sample']=np.where(f.code==T,'MY','peers')
 for k in models:
  f[k+'_sell']=False
  for code,t in f.groupby('code'):
   last=-100
   for idx,d in t.loc[t[k+'_raw'],'day'].items():
    if d-last>=5:f.at[idx,k+'_sell']=True;last=d
 save(pd.DataFrame(audit,columns='group year train stocks maxEnd firstDate test capGain capMiss capUp capDown'.split()),'audit')
 save(pd.DataFrame(weights,columns='group year model feature median mean sd offset gain miss up down'.split()),'weights')
 gz(f[['date','code','group','win','end','cap','top','touch','ret']+targets+[k+'_'+v for k in models for v in targets+['raw','sell']]],'predictions')
 return f
def boot(x):
 n=len(x);rng=np.random.default_rng(38);length=np.minimum(60,n-60*np.arange((n+59)//60))
 idx=rng.integers(n,size=(10000,len(length)))
 a=np.r_[0,np.cumsum(np.r_[x,x[:60]])];v=(a[idx+length]-a[idx]).sum(1)/n
 return [*np.percentile(v,[2.5,97.5]),(1+sum(v>=2*x.mean()))/10001]
def random_sets(t,rng,N=10000):
 # DP over sorted candidate days. k is total outstanding quota.
 d=t.day.to_numpy();years=t.date.str[:4].to_numpy();n=len(t)
 quotas=t.groupby(t.date.str[:4]).F_sell.sum()
 k=int(quotas.sum());nxt=d.searchsorted(d+5)
 ways=np.zeros((n+1,k+1));ways[-1,0]=1
 later=np.array([quotas[quotas.index>y].sum() for y in years],int)
 # A skip or jump into a later year must preserve its full quota.
 def get(i,j,dest):
  if dest==n or years[dest]!=years[i]:
   if j!=later[i]:return 0.
   if dest<n and j!=later[dest]+quotas[years[dest]]:return 0.
  return ways[dest,j]
 take=np.zeros_like(ways)
 for i in reversed(range(n)):
  for j in range(later[i],later[i]+int(quotas[years[i]])+1):
   a=get(i,j,i+1)
   b=get(i,j-1,nxt[i]) if j>later[i] else 0.
   ways[i,j]=a+b
   if a+b:take[i,j]=b/(a+b)
 assert ways[0,k]>0 and np.isfinite(ways[0,k])
 chosen=np.zeros((N,n),bool);left=np.full(N,k);start=np.zeros(N,int)
 for i in range(n):
  yes=(start<=i)&(rng.random(N)<take[i,left]);chosen[:,i]=yes
  start[yes]=nxt[i];left[yes]-=1
 assert (left==0).all()
 for y,count in quotas.items():assert (chosen[:,years==y].sum(1)==count).all()
 for i in range(n):assert not (chosen[:,i]&chosen[:,i+1:nxt[i]].any(1)).any()
 return chosen@t[['gain','miss']].to_numpy(),ways[0,k]
def evaluate(f):
 stats=[];trades=[];tests=[];rand=[];counts=[];draws=[];rng=np.random.default_rng(38)
 for win in ['main','late']:
  for g in ['MY','peers']+sorted(set(old.U.values())-{'MY'}):
   a=f[(f.win==win)&((f['sample']==g) if g in ('MY','peers') else (f.group==g))]
   loss={}
   for k in models:
    loss[k]=pd.DataFrame({col:(a[k+'_'+col]-a[col])**2 for col in targets}).groupby(a.date).mean()
    stats.append([win,g,k,len(a),len(loss[k]),*loss[k].mean(),*a[[k+'_'+v for v in targets]].mean()])
    z=a[a[k+'_sell']]
    trades.append([win,g,k,len(a),a[k+'_raw'].sum(),len(z),z.gain.mean(),(z.gain>0).mean(),z.miss.sum(),z.miss.mean(),z.touch.mean(),z.top.mean(),z.gain.quantile(.1),z.gain.sum()/len(a)])
   if g not in ('MY','peers'):continue
   if win=='main':
    for k in ['V','D']:
     for col in ['gain','miss']:
      diff=(loss[k][col]-loss['F'][col]).values
      tests.append([g,k,col,len(diff),diff.mean(),*boot(diff)])
   sums=np.zeros((10000,2));b=a[a.F_sell];n=len(b)
   for code,t in a.groupby('code'):
    values,ways=random_sets(t,rng);sums+=values
    for y,u in t.groupby(t.date.str[:4]):
     counts.append([win,g,code,y,len(u),u.F_sell.sum(),ways])
   means=sums/max(n,1)
   draws.append(pd.DataFrame(dict(win=win,sample=g,rep=np.arange(10000),gain=means[:,0],miss=means[:,1])))
   for j,col in enumerate(['gain','miss']):
    observed=b[col].mean();v=means[:,j]
    p=(1+sum(v>=observed-1e-12 if j==0 else v<=observed+1e-12))/10001 if n else 1.
    lo,hi=np.quantile(v,[.025,.975]);delta=(observed-v.mean())*(1 if j==0 else -1)
    rand.append([win,g,col,n,observed,v.mean(),lo,hi,delta,p])
    if win=='main':tests.append([g,'random',col,n,delta,np.nan,np.nan,p])
 def put(rows,name,cols):save(pd.DataFrame(rows,columns=cols.split()),name)
 put(stats,'errors','win sample model n days MSEgain Brier MSEup MSEdown predGain predMiss predUp predDown')
 put(trades,'trades','win sample model n raw sells gain positive misses missRate reached nearTop q10 gainSumPerCandidate')
 put(rand,'matched','win sample target sells actual randomMean randomLow randomHigh improvement p')
 put(counts,'quotas','win sample code year candidates sells waysInWindow')
 gz(pd.concat(draws),'random')
 t=pd.DataFrame(tests,columns='sample reference target n improvement low high p'.split()).sort_values('p')
 assert len(t)==12
 t['holm']=(t.p*np.arange(12,0,-1)).cummax().clip(upper=1)
 save(t,'tests');print(t.to_string(index=False))
if __name__=='__main__':
 x=pd.read_pickle('r38.pkl');f=fit(x);evaluate(f)
 cases=x[(x.code==T)&x.date.isin(['2026-'+d for d in '08-14 09-04 09-10 10-28 11-16 11-19'.split()])]
 save(cases['date high r20 above cross dist up down gain miss'.split()].merge(f[['date','code','cap','F_gain','F_miss','F_raw','F_sell']].query("code==@T"),on='date',how='left'),'cases')

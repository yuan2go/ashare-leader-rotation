from data import *
targets=['gain','miss','up','remaining']
models={'S':cols}
for h in [3,5,10]:
 for tag in ['M','O']:
  models[tag+str(h)]=cols+[w+str(h)+a for w in ('m' if tag=='M' else 'mo') for a in cols]
models['X5']=models['M5']+['x5'+j for j in cols];models['L']=models['O5']+life
def fit():
 x=pd.read_pickle('data40.pkl');rows=[];weights=[];audit=[]
 for g in sorted(x.group.unique()):
  for y in range(2023,2027):
   t=x[(x.group!=g)&(x.code!=T)&(x.end<str(y))]
   b=x[(x.group==g)&(x.win!='train_or_gap')&x.date.str.startswith(str(y))].copy()
   if b.empty:continue
   assert not set(t.code)&set(b.code) and t.end.max()<b.date.min() and t.code.nunique()==(20 if g=='MY' else 15)
   Y=t[targets].values;avg=Y.mean(0)
   b['cap']=avg[1]
   audit.append([g,y,len(t),t.end.max(),len(b),b.date.min(),*avg])
   for k,c in models.items():
    a=t[c];med=a.median();a=a.fillna(med);mu=a.mean();sd=a.std(ddof=0).replace(0,1)
    X=((a-mu)/sd).clip(-5,5).values;offset=X.mean(0);X-=offset
    w=np.linalg.solve(X.T@X+.1*len(X)*np.eye(len(c)),X.T@(Y-avg))
    Z=((b[c].fillna(med)-mu)/sd).clip(-5,5).values
    pred=(Z-offset)@w+avg
    assert np.isfinite(pred).all()
    pred[:,1]=np.clip(pred[:,1],0,1);pred[:,2]=np.maximum(0,pred[:,2]);pred[:,3]=np.clip(pred[:,3],0,5)
    for i,j in enumerate(c):weights.append([g,y,k,j,med.iloc[i],mu.iloc[i],sd.iloc[i],offset[i],*w[i]])
    for i,j in enumerate(targets):b[k+j]=pred[:,i]
    b[k+'alert']=(pred[:,0]>0)&(pred[:,1]<=avg[1])
   rows.append(b)
 f=pd.concat(rows).sort_values(['code','day']).reset_index(drop=True)
 save(pd.DataFrame(audit,columns='heldout year train lastLabel test firstDate gain miss up remaining'.split()),'audit')
 gz(pd.DataFrame(weights,columns='heldout year model col median mean sd offset gain miss up remaining'.split()),'weights')
 ref=pd.read_csv(out.parent/'R39'/'predictions.csv.gz',dtype={'code':str})
 f=f.merge(ref[['code','date','F_raw']],on=['code','date'],validate='1:1')
 assert len(f)==len(ref)==3661
 f['string']=''
 for (win,code),b in f.groupby(['win','code']):
  d=old.cal.searchsorted('2023-01-03' if win=='main' else '2025-09-01')
  raw=set(b[b.F_raw].day)
  md=old.cal.get_indexer(np.load('r34/'+code+'.npz')['dt'].astype(str))
  valid=set(md[:-5][md[5:]-md[:-5]==5])
  f.loc[b.index,'string']=[''.join(str(int(i in raw)) for i in range(t-4,t+1)) if t>=d+4 and all(i in valid for i in range(t-4,t+1)) else '' for t in b.day]
 gz(f[['code','date','win','sample','wave','complete','state','string','F_raw','cap']+targets+[k+j for k in models for j in targets+['alert']]],'predictions')
 gz(f[['code','date']+models['L']],'features')
 return f
def check(v,d):
 b=pd.DataFrame({'q':pd.to_datetime(d).dt.to_period('Q'),'v':v}).groupby('q').v.agg(['sum','size'])
 n=len(b);j=np.random.default_rng(40).integers(n,size=(10000,n))
 boot=b['sum'].values[j].sum(1)/b['size'].values[j].sum(1)
 return [len(v),n,v.mean(),*np.percentile(boot,[2.5,97.5]),(1+sum(boot>=2*v.mean()-1e-14))/10001 if np.ptp(v)>1e-12 else 1.]
def evaluate(f):
 z=[];stats=[];tests=[]
 oldW=pd.read_csv(out.parent/'R39'/'waves.csv')
 for (win,w),b in f[f.complete].groupby(['win','wave']):
  b=b.sort_values('day');r=dict(win=win,wave=w,code=b.code.iloc[0],sample=b['sample'].iloc[0],group=b.group.iloc[0],date=b.date.min(),n=len(b))
  for k in models:
   for j in targets:r[k+j]=((b[k+j]-b[j])**2).mean()
  alerts=b[b.F_raw]
  picks={k:b[b[k+'alert']].head(1) for k in models}
  picks['B']=alerts.iloc[1:2] if len(alerts)>1 and alerts.day.iloc[1]-alerts.day.iloc[0]<=3 else b.iloc[:0]
  picks['restart']=alerts[alerts.day.diff()<=3].head(1)
  for k,u in picks.items():
   r[k]=u.gain.sum();r[k+'date']='' if u.empty else u.date.iloc[0];r[k+'miss']=u.miss.sum() if k in ['B','restart'] else r[k+'miss']
  assert np.isclose(r['B'],oldW[(oldW.wave==w)&(oldW.win==win)].B.item())
  z.append(r)
 z=pd.DataFrame(z);save(z,'waves')
 for win in ['main','late']:
  for name in ['MY','peers','养殖','煤炭','金属','航运']:
   a=z[(z.win==win)&((z['sample']==name)|(z.group==name))]
   for k in [*models,'B','restart']:
    sold=a[a[k+'date']!='']
    stats.append([win,name,k,len(a),len(sold),a[k].mean(),sold[k].mean(),(a[k]<=-.05).sum(),*[a[k+j].mean() if k in models else np.nan for j in targets]])
   if name in ('MY','peers') and win=='main':
    diffs={k+'-O5 MSE':a[k+'gain']-a.O5gain for k in ['S','M5','X5']}
    diffs.update({'M5-O5 Brier':a.M5miss-a.O5miss,'O5-M5 gain':a.O5-a.M5,'restart-B gain':a.restart-a.B})
    for key,val in diffs.items():tests.append([name,key,*check(val,a.date)])
 save(pd.DataFrame(stats,columns='win sample rule waves sold perWave perSale losses MSEgain Brier MSEup MSEdays'.split()),'summary')
 t=pd.DataFrame(tests,columns='sample test waves quarters delta low high p'.split()).sort_values('p')
 assert len(t)==12
 t['holm']=(t.p*np.arange(12,0,-1)).cummax().clip(upper=1)
 save(t,'tests');print(t.to_string(index=False))
 d=f[f.complete&(f.string!='')].copy()
 d['count']=d.string.str.count('1');d['run']=d.string.str.extract('(1*)$')[0].str.len()
 for key in ['string','count','run']:
  u=d.groupby(['win','sample',key]).agg(n=('gain','size'),waves=('wave','nunique'),gain=('gain','mean'),miss=('miss','mean'),up=('up','mean'),remaining=('remaining','mean')).reset_index()
  save(u,key)
 save(f[(f.code==T)&(f.date>='2026-07')][['date','wave','string','state','F_raw','M5alert','O5alert','Lalert','gain','O5gain','O5miss','O5up','O5remaining']],'cases')
if __name__=='__main__':evaluate(fit())

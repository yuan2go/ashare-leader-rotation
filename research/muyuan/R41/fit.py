from panel41 import *
from sklearn.ensemble import ExtraTreesRegressor
O=d.cols+['m5'+s for s in d.cols]+['o5'+s for s in d.cols]
G=O+gcols
models={'O':O,'G':G,'H':G+hcols,'X':G+['X'+s for s in hcols],'N':G+hcols}
ys=['gain','miss','up','down'];names=list(models)+['K']
def fit():
 x=pd.read_pickle('panel41.pkl');seq=np.load('paths41.npy')
 save(x[~x.valid][['code','date','wave','complete']],'excluded')
 x=x[x.valid].copy()
 neighbors=[];audit=[];results=[];params=[]
 for group in sorted(x.group.unique()):
  for year in range(2023,2027):
   a=x[(x.code!=T)&(x.group!=group)&(x.end<str(year))]
   b=x[(x.group==group)&(x.win!='train_or_gap')&x.date.str.startswith(str(year))].copy()
   if b.empty:continue
   assert a.end.max()<b.date.min() and not set(a.code)&set(b.code)
   Y=a[ys].values;avg=Y.mean(0);b['cap']=avg[1]
   audit.append([group,year,len(a),a.code.nunique(),a.end.max(),b.date.min(),len(b),*avg])
   def keep(k,z):
    z[:,1]=z[:,1].clip(0,1);z[:,2:]=np.maximum(z[:,2:],0)
    assert np.isfinite(z).all()
    for j,s in enumerate(ys):b[k+s]=z[:,j]
    b[k+'alert']=(z[:,0]>0)&(z[:,1]<=avg[1])
   for k,cols in models.items():
    A=a[cols];med=A.median().fillna(0);A=A.fillna(med);mu=A.mean();sd=A.std(ddof=0).replace(0,1)
    R=((A-mu)/sd).clip(-5,5).values;off=R.mean(0);R-=off
    Z=((b[cols].fillna(med)-mu)/sd).clip(-5,5).values-off
    if k=='N':
     tree=ExtraTreesRegressor(n_estimators=128,max_depth=3,min_samples_leaf=20,random_state=41,n_jobs=1)
     keep(k,tree.fit(R,Y).predict(Z))
    else:
     w=np.linalg.solve(R.T@R+.1*len(R)*np.eye(len(cols)),R.T@(Y-avg))
     keep(k,Z@w+avg)
     for j,col in enumerate(cols):params.append([group,year,k,col,med.iloc[j],mu.iloc[j],sd.iloc[j],off[j],*w[j]])
   P=seq[a.index];Q=seq[b.index];dist=(Q**2).sum(1)[:,None]+(P**2).sum(1)-2*Q@P.T
   idx=a.day.values;codes=a.code.values;waves=a.wave.values;dates=a.date.values;pred=[]
   for i,row in enumerate(b.itertuples()):
    indices=[];used=set();book={}
    for j in np.argsort(dist[i],kind='stable'):
     if idx[j]+5>=row.day-4 or waves[j] in used or any(abs(idx[j]-t)<10 for t in book.get(codes[j],[])):continue
     indices.append(j);used.add(waves[j]);book.setdefault(codes[j],[]).append(idx[j])
     neighbors.append([row.code,row.date,len(indices),codes[j],dates[j],waves[j],np.sqrt(max(0,dist[i,j]))])
     if len(indices)==20:break
    pred.append(Y[indices].mean(0))
   keep('K',np.array(pred))
   results.append(b)
 f=pd.concat(results).sort_values(['code','date'])
 r=pd.read_csv(out.parent/'R40'/'predictions.csv.gz',dtype={'code':str})
 t=f.merge(r,on=['code','date'],validate='1:1')
 unchanged=(t.date<'2026')|(t.group=='煤炭')
 np.testing.assert_allclose(t.Ogain[unchanged],t.O5gain[unchanged],atol=1e-9)
 save(t.assign(diff=(t.Ogain-t.O5gain).abs(),year=t.date.str[:4]).groupby(['year','group']).agg(n=('diff','size'),maxDiff=('diff','max')).reset_index(),'alignment')
 save(pd.DataFrame(audit,columns='heldout year train stocks maxEnd firstDate test gain miss up down'.split()),'audit')
 gz(pd.DataFrame(params,columns='group year model col median mean sd offset gain miss up down'.split()),'params')
 n=pd.DataFrame(neighbors,columns='code date rank peer past wave distance'.split())
 print('matches',len(n),n.groupby(['code','date']).size().min())
 for j in range(2):gz(n[n['rank'].between(1+10*j,10+10*j)],'neighbors'+str(j+1))
 gz(f[['code','date','sample','group','win','complete','wave','cap']+ys+[k+s for k in names for s in ys+['alert']]],'predictions')
 f.to_pickle('fit41.pkl')
def evaluate():
 f=pd.read_pickle('fit41.pkl');rows=[];summary=[];tests=[]
 for (win,w),a in f[f.complete].groupby(['win','wave']):
  row=dict(win=win,wave=w,code=a.code.iloc[0],sample=a['sample'].iloc[0],sector=a.group.iloc[0],start=a.date.min())
  for k in names:
   for y in ys:row[k+y]=((a[k+y]-a[y])**2).mean()
   z=a[a[k+'alert']].head(1);row[k]=z.gain.sum();row[k+'date']=z.date.iloc[0] if len(z) else ''
  rows.append(row)
 w=pd.DataFrame(rows);save(w,'waves')
 for win in ('main','late'):
  for g in ['MY','peers','养殖','金属','煤炭','航运']:
   a=w[(w.win==win)&((w['sample']==g)|(w.sector==g))]
   for k in names:
    v=a[a[k+'date']!=''];summary.append([win,g,k,len(a),len(v),a[k].mean(),v[k].mean(),(v[k]<=-.05).sum(),*[a[k+y].mean() for y in ys]])
   if win=='main' and g in ('MY','peers'):
    for title,val in [('G-H MSE',a.Ggain-a.Hgain),('X-H MSE',a.Xgain-a.Hgain),('G-H Brier',a.Gmiss-a.Hmiss),('H-N MSE',a.Hgain-a.Ngain),('H-K MSE',a.Hgain-a.Kgain),('H-G gain',a.H-a.G)]:
     t=val.groupby(pd.to_datetime(a.start).dt.to_period('Q')).agg(['size','sum'])
     n=len(t);j=np.random.default_rng(41).integers(n,size=(10000,n));b=t['sum'].values[j].sum(1)/t['size'].values[j].sum(1)
     tests.append([g,title,len(a),n,val.mean(),*np.percentile(b,[2.5,97.5]),(1+sum(b>=2*val.mean()-1e-14))/10001])
 save(pd.DataFrame(summary,columns='win sample model waves sold perWave perTrade heavy gainMSE Brier upMSE downMSE'.split()),'summary')
 t=pd.DataFrame(tests,columns='sample test n clusters delta lo hi p'.split()).sort_values('p')
 assert len(t)==12
 t['holm']=(t.p*np.arange(12,0,-1)).cummax().clip(upper=1);save(t,'tests');print(t.to_string(index=False))
if __name__=='__main__':fit();evaluate()

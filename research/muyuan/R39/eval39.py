from build import *
f=pd.read_pickle('r39.pkl')
rows=[];pool=[];err=[];raw=[]
for (win,k,w),a in f.groupby(['win','code','wave']):
 a=a.sort_values('day')
 assert a.complete.nunique()==1
 first=a[a.F_raw].head(1);second=a.iloc[:0]
 if len(first):
  gap=a.day-first.day.iloc[0];second=a[a.F_raw&gap.between(1,3)].head(1)
 meta=dict(win=win,code=k,wave=w,sample=a['sample'].iloc[0],sector=a.group.iloc[0],complete=a.complete.iloc[0],start=a.date.min(),end=a.date.max(),n=len(a))
 row=meta.copy()
 for name,z,col in [('A',first,'base'),('B',second,'base'),('C',first,'fix'),('D',second,'fix'),('E',a[a.L_raw].head(1),'base')]+[('C'+str(t),first,'fix'+str(t)) for t in [1,2,3]]:
  if z.empty:day='';gain=0.;miss=0;fix=0
  else:
   b=z.iloc[0];day=b.date;gain=b[col];miss=b.miss;fix=b[col+'Day'] if col!='base' else 0
  row.update({name+'date':day,name:gain,name+'loss':int(gain<=-.05),name+'miss':miss,name+'fix':fix})
 if len(second) and meta['complete']:
  b=second.iloc[0];candidates=a[(a.bull==b.bull)&(a.hotVol==b.hotVol)]
  for v in candidates.itertuples():pool.append([win,meta['sample'],w,k,v.date,v.bull,v.hotVol,v.fix,v.date==b.date])
 for y in targets:
  for model in ['F','L']:
   row[model+'_'+y]=((a[y]-a[model+'_'+y])**2).mean()
 row['improve']=row['F_gain']-row['L_gain']
 row['origN']=int(a.orig.sum());row['origSum']=a.loc[a.orig,'gain'].sum()
 rows.append(row)
z=pd.DataFrame(rows);save(z,'waves')
pool=pd.DataFrame(pool,columns='win sample wave code date bull hotVol gain chosen'.split());save(pool,'pool')
def boot(v,d):
 q=pd.to_datetime(d).dt.to_period('Q');b=pd.DataFrame({'q':q,'v':v}).groupby('q').v.agg(['sum','size'])
 n=len(b);j=np.random.default_rng(39).integers(n,size=(10000,n))
 x=b['sum'].values[j].sum(1)/b['size'].values[j].sum(1)
 return [len(v),n,v.mean(),*np.percentile(x,[2.5,97.5]),(1+sum(x>=2*v.mean()-1e-14))/10001 if n>1 and np.ptp(v)>1e-12 else 1.]
tests=[];summary=[];matched=[];sizing=[];draws=[]
for win in ['main','late']:
 for g in ['MY','peers','养殖','煤炭','航运','金属']:
  b=z[(z.win==win)&((z['sample']==g)|(z.sector==g))]
  for boundary in [False,True]:
   t=b if boundary else b[b.complete]
   if not len(t):continue
   for m in ['A','B','C','D','E','C1','C2','C3']:
    sold=t[t[m+'date']!='']
    summary.append([win,g,boundary,m,len(t),len(sold),sold[m].mean(),t[m].mean(),(sold[m]>0).mean(),t[m+'loss'].sum(),t[m+'miss'].sum(),(t[m+'fix']>0).sum(),t[m].min()])
  if not len(t[t.complete]):continue
  t=t[t.complete]
  for m in ['F','L']:
   for y in targets:err.append([win,g,m,y,len(t),t[m+'_'+y].mean()])
  if g not in ('MY','peers'):continue
  raw.append([win,g,len(t),t.origN.sum(),t.origSum.sum()/max(1,t.origN.sum()),t.origSum.mean()])
  for m in ['A','B','C','D','E']:
   for pct in [0,.25,.5]:
    v=t[m]*pct
    sizing.append([win,g,m,pct,len(v),v.mean(),v.min(),v.std(),np.prod(1+v)-1 if g=='MY' else np.nan])
  if win=='main':
   for name,v in [('B-A',t.B-t.A),('C-A',t.C-t.A),('D-A',t.D-t.A),('A_loss-D_loss',t.Aloss-t.Dloss),('F_MSE-L_MSE',t.improve)]:
    tests.append([g,name,*boot(v,t.start)])
  rng=np.random.default_rng(39);s=np.zeros(10000);single=0;count=0
  for wave,h in pool[(pool.win==win)&(pool['sample']==g)].groupby('wave'):
   assert h.chosen.sum()==1
   single+=int(len(h)==1);count+=1
   s+=rng.choice(h.gain.values,10000)
  assert count==(t.Ddate!='').sum()
  s/=len(t);actual=t.D.mean();pval=(1+sum(s>=actual-1e-14))/10001 if count else 1.
  matched.append([win,g,len(t),count,single,actual,s.mean(),*np.percentile(s,[2.5,97.5]),pval])
  draws.append(pd.DataFrame(dict(win=win,sample=g,rep=np.arange(10000),gain=s)))
  if win=='main':tests.append([g,'D-random',len(t),None,actual-s.mean(),None,None,pval])
def put(r,cols,name):save(pd.DataFrame(r,columns=cols.split()),name)
put(summary,'win sample includeEdges rule waves sold perSell perWave winRate heavy pathMiss corrected worst','performance')
put(matched,'win sample waves sold singleton actual randomMean low high p','matched')
put(err,'win sample model target waves mse','errors')
put(raw,'win sample waves originalSells originalPerSell sumPerWave','original')
put(sizing,'win sample rule fraction waves mean worst sd theoreticalCompoundedMY','sizing')
gz(pd.concat(draws),'random')
a=pd.DataFrame(tests,columns='sample test n clusters delta low high p'.split()).sort_values('p')
assert len(a)==12
a['holm']=(a.p*np.arange(12,0,-1)).cummax().clip(upper=1)
save(a,'tests')
print(a.to_string(index=False))

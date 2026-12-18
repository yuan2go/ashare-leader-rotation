from features import *
p=pd.read_pickle('panel37.pkl')
p[['date','code','group']+P].to_csv(out/'factors.csv.gz',index=False,float_format='%.9g',compression={'method':'gzip','mtime':0})
f=pd.read_csv(out/'pred5.csv.gz',dtype={'code':str})
m=f[(f.code==T)&f.date.isin(['2026-08-14','2026-09-04','2026-09-10','2026-10-28','2026-11-16','2026-11-19'])]
assert len(m)==6
save(m['date alertD alertALL downALL upALL label dip miss ret gain'.split()],'six_dates')
# Descriptive robustness against an intercept-only predictor trained on identical folds.
rows=[]
for (group,year),b in f.groupby(['group',f.date.str[:4]]):
 t=p[(p.code!=T)&(p.group!=group)&p.y5.notna()&(p.end5<year)]
 prob=np.eye(3)[t.y5.astype(int)+1].mean(0)
 tmp=b[['date','win','lossD','lossALL']].copy()
 tmp['constant']=((np.eye(3)[b.label.astype(int)+1]-prob)**2).sum(1)
 tmp['sample']='MY' if group=='MY' else 'peers'
 rows.append(tmp)
m=pd.concat(rows).groupby(['sample','win','date']).mean().groupby(level=[0,1]).mean()
save(m.reset_index(),'constant')

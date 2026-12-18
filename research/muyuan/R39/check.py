"""Independent event replay, attrition and descriptive controls."""
from build import *
f=pd.read_pickle('r39.pkl')
z=pd.read_csv(out/'waves.csv',dtype={'code':str})
assert z[z.complete].n.sum()==len(f[f.complete])
for k,a in f.groupby('code'):
 m,o,c=old.features(k);index={d:j for j,d in enumerate(m.date)}
 for row in a.itertuples():
  t=index[row.date];sell=o[t+1,0]
  for param,active in [('fix',[1,2,3]),('fix1',[1]),('fix2',[2]),('fix3',[3])]:
   day=0;buy=None
   for j in range(1,6):
    i=t+j
    for h,price in enumerate([o[i,0],*c[i]]):
     if price/sell<=.97+1e-12:
      buy=o[i,max(1,h)] if h<48 else (o[i+1,0] if j<5 else c[i,47])
      break
    if buy is not None:break
    if j in active and c[i,-1]/sell>=1.02-1e-12:
     buy=o[i+1,0];day=j;break
   assert day==getattr(row,param+'Day')
   assert abs(.9985*sell/(buy or c[t+5,47])-1-getattr(row,param))<1e-9
pool=pd.read_csv(out/'pool.csv',dtype={'code':str})
res=[]
for (win,g),a in z[z.complete].groupby(['win','sample']):
 both=a[a.Bdate.notna()];skip=a[a.Adate.notna()&a.Bdate.isna()]
 assert np.isclose((a.B-a.A).sum(),(both.B-both.A).sum()-skip.A.sum())
 s=pool[(pool.win==win)&(pool['sample']==g)]
 assert len(both)==s.wave.nunique()
 orig=s.merge(f[['code','date','base']],on=['code','date'],validate='1:1')
 assert np.isclose(orig[orig.chosen].base.sum(),both.B.sum())
 res.append([win,g,len(a),len(skip),skip.Aloss.sum(),-skip.A.sum()/len(a),len(both),both.Aloss.sum(),both.Bloss.sum(),both.Dloss.sum(),(both.B-both.A).sum()/len(a),(both.D-both.B).sum()/len(a),orig.groupby('wave').base.mean().sum()/len(a),((both.Bloss==1)&(both.Dloss==0)).sum(),((both.Bloss==0)&(both.Dloss==1)).sum()])
save(pd.DataFrame(res,columns='win sample n skipped skippedHeavy avoidContribution confirmed heavyA heavyB heavyD timingContribution correctionContribution randomWithoutCorrection saved newHeavy'.split()),'decompose')
case=f[(f.code==T)&(f.date>='2026-07')].merge(z[['win','wave','Adate','Bdate','Edate']],on=['win','wave'],validate='m:1')
for h in 'ABE':case['exec'+h]=case.date==case[h+'date']
save(case['date wave F_raw L_raw execA execB execE F_up L_up F_tail L_tail gain fix fixDay miss'.split()],'cases')
print('checked',len(f)*4)

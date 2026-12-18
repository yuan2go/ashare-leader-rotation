"""Descriptive checks after primary results. No refits."""
from run import *
from itertools import combinations
f=pd.read_csv(out/'predictions.csv.gz',dtype={'code':str})
x=pd.read_pickle('r38.pkl')
f=f.merge(x[['code','date','day']+sum(B.values(),[])],on=['code','date'],validate='1:1')
f['sample']=np.where(f.code==T,'MY','peers')
f['decision']=np.select([f.F_sell,f.F_raw,f.F_gain<=0],['sell','blocked','gain_veto'],'risk_veto')
parts=[]
for (win,sample),a in f.groupby(['win','sample']):
 for view,z in [('all',a),*a.groupby('decision'),('near_top',a[a.top==1]),('away',a[a.top==0])]:
  parts.append([win,sample,view,len(z),z.F_gain.mean(),z.gain.mean(),z.F_miss.mean(),z.miss.mean(),z.F_up.mean(),z.up.mean(),z.F_down.mean(),z.down.mean(),z.top.mean(),z.gain[z.gain>0].mean(),z.gain[z.gain<=0].mean()])
save(pd.DataFrame(parts,columns='win sample subset n predGain gain predRisk risk predUp up predDown down nearTop meanWin meanLoss'.split()),'selection')
# Retrospective high-zone structure. Standardized difference within each stock.
diff=[]
for (win,code),a in f.groupby(['win','code']):
 for col in sum(B.values(),[]):
  near=a.loc[a.top==1,col];away=a.loc[a.top==0,col]
  diff.append([win,code,col,near.count(),away.count(),near.mean(),away.mean(),(near.mean()-away.mean())/a[col].std() if a[col].std()>0 else np.nan])
d=pd.DataFrame(diff,columns='win code feature nearCount farCount nearMean farMean gapSD'.split())
save(d,'structure')
save(d[d.code!=T].groupby(['win','feature']).gapSD.agg(['count','mean','median',lambda s:(s>0).sum()]).rename(columns={'<lambda_0>':'nPositive'}).reset_index(),'peer_structure')
save(f[(f.code==T)&f.F_sell][['date','win','F_gain','F_miss','cap','F_up','F_down','gain','miss','up','down','touch','top']],'muyuan_sells')
# Validate empirical draws against exact enumerated non-overlap sets across years.
t=pd.DataFrame(dict(day=[0,1,4,6,7,8,12,13,16],date=['2023']*3+['2024']*3+['2025']*3,F_sell=[1,0,0,1,0,0,1,0,0],gain=2.**np.arange(9),miss=0))
options=[]
for ix in combinations(range(9),3):
 b=t.iloc[list(ix)]
 if b.date.nunique()==3 and (np.diff(b.day)>=5).all():options.append(b.gain.sum())
v,ways=random_sets(t,np.random.default_rng(38),50000)
assert ways==len(options) and set(v[:,0])==set(options)
assert max(abs((v[:,0]==i).mean()*ways-1) for i in options)<.1
# Independent chronological replay of all eligible cases.
for code,a in f.groupby('code'):
 m,o,c=old.features(code);order={d:i for i,d in enumerate(m.date)}
 last=-100
 for row in a.sort_values('date').itertuples():
  t=order[row.date];sell=o[t+1,0];buy=None
  assert row.F_sell==bool(row.F_raw and row.day-last>=5)
  if row.F_sell:last=row.day
  for i in range(t+1,t+6):
   for j,price in enumerate([o[i,0],*c[i]]):
    if price/sell<=.97+1e-12 and buy is None:
     buy=o[i,max(1,j)] if j<48 else (o[i+1,0] if i<t+5 else c[i,47])
  assert bool(row.miss)==(buy is None and c[t+5,-1]/sell>=1.05-1e-12)
  assert abs(sell*.9985/(buy or c[t+5,47])-1-row.gain)<1e-8
print(len(f),'checked, DP sets',len(options))

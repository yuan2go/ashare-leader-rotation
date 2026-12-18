"""Exploratory R35 attribution only. No selection/refits. Execute after run.py."""
import numpy as np,pandas as pd
from pathlib import Path
out=Path(__file__).resolve().parent
r=pd.read_csv(out.parent/'R35'/'predictions.csv.gz',dtype={'code':str})
a=pd.read_csv('r34/assets.csv.gz',dtype={'code':str}).rename(columns={'dt':'date'})
s=pd.read_csv('float36.csv',dtype={'code':str})
p=pd.read_csv('r34/panel.csv.gz',dtype={'code':str})
z=r.merge(a[['date','code','c']],on=['date','code']).merge(p[['date','code','vol']],on=['date','code'])
z=pd.merge_asof(z.sort_values('date').assign(day=lambda x:pd.to_datetime(x.date)),s.assign(day=pd.to_datetime(s.date)).drop(columns='date').sort_values('day'),by='code',on='day',allow_exact_matches=False)
dates=pd.read_csv(out/'daily1.csv').date
rows=[]
for d,x in z[z.date.isin(dates)].groupby('date'):
 assert len(x)==20
 Z=np.column_stack([pd.get_dummies(x.sector,dtype=float),np.log(x.wan*x.c),x.vol])
 for k in ['P%02d'%j for j in range(1,11)]+['sD','sC','sM']:
  A=x[[k,'ret20']].rank().to_numpy()
  if np.ptp(A[:,0])==0:continue
  B=A-Z@np.linalg.pinv(Z)@A
  rows.append(['main' if d<'2025-09' else 'late',d,k,np.corrcoef(A.T)[0,1],1-B[:,0]@B[:,0]/np.sum((A[:,0]-A[:,0].mean())**2),np.corrcoef(B.T)[0,1] if np.linalg.norm(B[:,0])>1e-6 else np.nan])
df=pd.DataFrame(rows,columns='window date col rawIC exposureR2 partialIC'.split())
assert df.date.nunique()==830
df.groupby(['window','col']).agg(n=('date','size'),raw=('rawIC','mean'),riskR2=('exposureR2','mean'),residN=('partialIC','count'),controlled=('partialIC','mean')).to_csv(out/'r35_diagnostics.csv')
m=pd.read_csv(out/'predictions.csv.gz');m=m[m.heldout=='MY'].copy()
for k in ['base','enhanced']:m[k]=(m[k]-m.residual)**2
np.sqrt(m.groupby(['lag',np.where(m.date<'2025-09','main','late')])[['base','enhanced']].mean()).rename_axis(['lag','window']).to_csv(out/'my_rmse.csv')

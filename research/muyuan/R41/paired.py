"""Additional within-wave descriptive checks after primary test."""
from panel41 import *
f=pd.read_pickle('fit41.pkl');f=f[f.complete]
rows=[]
for col in sig:
 v=f[['today'+str(i)+col for i in range(4)]].values
 ok=np.isfinite(v).all(1)&((v==v.max(1)[:,None]).sum(1)==1)
 b=f.loc[ok].assign(slot=v[ok].argmax(1)+1)
 for h in (1,3,5,10):
  for (sample,win),a in b[b['ok'+str(h)]].groupby(['sample','win']):
   w=a.pivot_table(index='wave',columns='slot',values='gain'+str(h)).reindex(columns=[1,4]).dropna()
   dlt=w[4]-w[1]
   rows.append([sample,win,col,h,len(w),w[1].mean(),w[4].mean(),dlt.mean(),(dlt>0).mean()])
save(pd.DataFrame(rows,columns='sample win signal horizon waves early late diff lateBetter'.split()),'paired')
a=pd.read_csv(out/'alerts.csv')
a=a[a.complete & a.sameWave & a.interval.isin(['1','2-3','4-5','6-10'])].copy()
a['stronger']=a.strengthChange>0;a['rising']=a.rise>0
for col in ['stronger','rising']:
 g=['sample','win',col,'interval']
 b=a.groupby(g+['wave']).agg(gain=('gain','mean'),miss=('miss','mean'),rise=('rise','mean'),relativeVol=('extraVolume','mean')).groupby(level=[0,1,2,3]).agg(waves=('gain','size'),gain=('gain','mean'),risk=('miss','mean'),rise=('rise','mean'),volume=('relativeVol','mean'))
 save(b.reset_index(),col)
rows=[]
for (sample,win),b in f.groupby(['sample','win']):
 t=a[(a['sample']==sample)&(a.win==win)&(a.interval=='1')].sort_values('date')
 for label,z in [('any',t),('strong',t[t.stronger]),('weak',t[~t.stronger])]:
  u=z.drop_duplicates('wave')
  rows.append([sample,win,label,len(u),b.wave.nunique(),u.gain.mean(),u.gain.sum()/b.wave.nunique(),u.miss.sum()])
save(pd.DataFrame(rows,columns='sample win label sold waves perTrade perWave missed'.split()),'first_strength')

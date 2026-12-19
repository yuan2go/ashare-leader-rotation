from data import *
clock=[];journey=[];trans=[]
for k in old.U:
 a=old.A[old.A.code==k].set_index('dt').sort_index()
 m=cycle(k,'2026-12-10');full=a.loc[m.index]
 for win,lo,hi in [('main','2023-01-03','2025-08-29'),('late','2025-09-01','2026-12-10' if k==T else '2026-08-06'),('daily','2016-12-12','2026-12-10')]:
  t=m.loc[lo:hi];b=full.loc[t.index];pos=m.active.shift().reindex(t.index).values
  op=(b.o*b.f).values;last=b.c.iloc[-1]*b.f.iloc[-1]
  ret=np.r_[op[1:],last]/op-1
  for name,x in [('hold',np.ones(len(t))),('switch',pos)]:
   turnover=np.abs(np.diff(np.r_[0,x]))
   nav=np.cumprod((1-.00075*turnover)*(1+ret*x))
   clock.append([win,k,old.U[k],name,len(t),x.mean(),turnover.sum(),nav[-1]-1,(nav/np.maximum.accumulate(np.r_[1,nav])[1:]-1).min()])
   if k==T:journey.extend(zip([win]*len(t),[name]*len(t),t.index,x,nav))
  trans.extend(zip([win]*(len(t)-1),['MY' if k==T else 'peers']*(len(t)-1),t.state.iloc[:-1],t.state.iloc[1:]))
a=pd.DataFrame(clock,columns='window code sector model days exposure changes total dd'.split())
save(a,'switch')
save(a[a.code!=T].groupby(['window','model'])[['total','dd','exposure']].median().reset_index(),'median')
save(pd.DataFrame(journey,columns='window model date position nav'.split()),'equity')
x=pd.DataFrame(trans,columns='window sample current next'.split()).groupby(['window','sample','current','next']).size().rename('n').reset_index()
x['prob']=x.n/x.groupby(['window','sample','current']).n.transform('sum');save(x,'transition')
f=pd.read_csv(out/'predictions.csv.gz',dtype={'code':str,'string':str})
f['day']=old.cal.get_indexer(f.date)
d=f[f.complete&f.string.notna()].copy()
d['times']=d.string.str.count('1')
d=d[d.string.str.endswith('1')].copy()
d['shape']=np.where(d.string.str.fullmatch('0*1+'),'adjacent','interrupted')
for key in [['string'],['times','shape']]:
 g=['win','sample']+key
 a=d.groupby(g+['wave']).agg(obs=('gain','size'),gain=('gain','mean'),miss=('miss','mean')).reset_index()
 z=a.groupby(g).agg(waves=('wave','size'),obs=('obs','sum'),gain=('gain','mean'),miss=('miss','mean')).reset_index()
 save(z,'patterns' if len(key)==1 else 'spacing')
# Independent verification against archived R39
w=pd.read_csv(out/'waves.csv')
r=pd.read_csv(out.parent/'R39'/'waves.csv')
r=r[r.complete].merge(w,on=['wave','win'],suffixes=('_old','_new'),validate='1:1')
assert len(r)==334 and np.allclose(r.B_old,r.B_new)
for code,g in f.groupby('code'):
 for win,h in g.groupby('win'):
  event=set(old.cal.get_indexer(h[h.F_raw].date))
  for row in h[h.string.notna()].itertuples():
   assert row.string==''.join(str(int(i in event)) for i in range(row.day-4,row.day+1))
for _,b in f[f.complete].groupby('wave'):
 a=b[b.F_raw].sort_values('day')
 t=next((i for i in range(1,len(a)) if a.day.iloc[i]-a.day.iloc[i-1]<=3),None)
 assert np.isclose(w.loc[w.wave==b.wave.iloc[0],'restart'].item(),0 if t is None else a.gain.iloc[t])
print('verified',len(r),len(f))
# Post-hoc trade check: first qualifying occurrence per episode, never a later replacement
rows=[]
for (win,sample),b in f[f.complete].groupby(['win','sample']):
 for n in range(1,6):
  hits=b[b.string.fillna('').str.endswith('1'*n)].sort_values('day').drop_duplicates('wave')
  rows.append([win,sample,n,b.wave.nunique(),len(hits),hits.gain.mean(),hits.gain.sum()/b.wave.nunique(),hits.miss.sum(),(hits.gain<=-.05).sum()])
save(pd.DataFrame(rows,columns='win sample runLength waves sold perSale perWave misses heavy'.split()),'first_run')

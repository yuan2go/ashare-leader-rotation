from panel41 import *
f=pd.read_pickle('fit41.pkl')
ref=pd.read_csv(out.parent/'R39'/'predictions.csv.gz',dtype={'code':str})
f=f.merge(ref[['code','date','F_gain','F_miss','F_raw','cap']].rename(columns={'cap':'oldcap'}),on=['code','date'],validate='1:1')
f['margin']=f.oldcap-f.F_miss
# Count only known F alarms, never infer an alarm before a window or across missing data.
z=[];period=[]
for k,a in f.groupby('code'):
 s=old.A[old.A.code==k].set_index('dt').sort_index()
 rel=(s.amount/s.amount.shift().rolling(20).mean()).reindex(old.cal)
 md=old.cal.get_indexer(np.load('r34/'+k+'.npz')['dt'].astype(str))
 good=set(md[:-5][md[5:]-md[:-5]==5])
 for win,t in a.groupby('win'):
  first=old.cal.searchsorted('2023-01-03' if win=='main' else '2025-09-01')
  b=t[t.F_raw].sort_values('day').copy()
  b['gap']=b.day.diff();b['sameWave']=b.wave.eq(b.wave.shift())
  b['run']=(b.gap!=1).cumsum().groupby((b.gap!=1).cumsum()).cumcount()+1
  b['strengthChange']=b.F_gain.diff();b['marginChange']=b.margin.diff()
  b['rise']=b.price.pct_change(fill_method=None)
  b['extraVolume']=[rel.iloc[int(i-j+1):i+1].sum() if np.isfinite(j) else np.nan for i,j in zip(b.day,b.gap)]
  b['interval']=['unknown' if not all(j in good for j in range(max(first,i-10),i+1)) else ('new' if pd.isna(g) or g>10 else ('1' if g==1 else '2-3' if g<=3 else '4-5' if g<=5 else '6-10')) for i,g in zip(b.day,b.gap)]
  z.append(b)
a=pd.concat(z)
save(a['code date win sample wave complete interval gap run sameWave F_gain margin strengthChange marginChange rise extraVolume gain miss'.split()],'alerts')
f=f[f.complete].copy()
horizons=[1,3,5,10]
def describe(t,ids):
 rows=[]
 for h in horizons:
  b=t[t['ok'+str(h)]]
  c=b.groupby(ids+['wave']).agg(n=('gain','size'),gain=('gain'+str(h),'mean'),miss=('miss'+str(h),'mean'),up=('up'+str(h),'mean'),down=('down'+str(h),'mean')).reset_index()
  u=c.groupby(ids).agg(obs=('n','sum'),waves=('n','size'),gain=('gain','mean'),miss=('miss','mean'),up=('up','mean'),down=('down','mean')).reset_index()
  u['h']=h;rows.append(u)
 return pd.concat(rows)
a=a[a.complete]
save(describe(a,['sample','win','interval']),'intervals')
# Timing of maximum value of same feature during each day; ties excluded.
stack=[]
for col in sig:
 v=f[['today'+str(i)+col for i in range(4)]].values
 ok=np.isfinite(v).all(1)&((v==v.max(1)[:,None]).sum(1)==1)
 stack.append(f.loc[ok].assign(signal=col,slot=v[ok].argmax(1)+1))
s=pd.concat(stack)
save(describe(s,['sample','win','signal','slot']),'times')
save(describe(f,['sample','win']),'reference')
rows=[]
for (sample,win,w),b in f.groupby(['sample','win','wave']):
 r=a[(a.wave==w)&a.sameWave]
 for m,ls in [('adjacent',['1']),('pause',['2-3','4-5','6-10']),('short',['2-3']),('long',['4-5','6-10'])]:
  h=r[r.interval.isin(ls)].sort_values('day').head(1)
  rows.append([sample,win,w,m,len(h),h.gain.sum(),h.miss.sum(),h.date.iloc[0] if len(h) else ''])
events=pd.DataFrame(rows,columns='sample win wave pattern sold gain miss date'.split())
save(events,'restart')
summary=events.groupby(['sample','win','pattern']).agg(waves=('wave','size'),sold=('sold','sum'),gain=('gain','mean'),miss=('miss','sum')).reset_index()
summary['perSale']=summary.gain*summary.waves/summary.sold
save(summary,'restart_summary')
save(f[(f.code==T)&(f.date>='2026-07')]['date wave F_raw Halert Kalert Nalert Hgain Hmiss Kgain Kmiss gain miss'.split()],'cases')
# Recheck embargo and train/held-out disjointness for each stored neighbor.
n=pd.concat([pd.read_csv(out/('neighbors'+str(j)+'.csv.gz'),dtype={'code':str,'peer':str}) for j in [1,2]])
n['t']=old.cal.get_indexer(n.date);n['p']=old.cal.get_indexer(n.past)
assert (n.t-n.p>=10).all() and (n.code.map(old.U)!=n.peer.map(old.U)).all() and not (n.peer==T).any()
assert not n.duplicated(['code','date','wave']).any()
assert n.sort_values('p').groupby(['code','date','peer']).p.diff().dropna().min()>=10
assert n.groupby(['code','date']).size().min()==20
print(len(n),'pairs')

from features import *
p=pd.read_csv(out/'pred5.csv.gz',dtype={'code':str})
m=p[p.code==T]
mat=pd.read_csv(out/'matches.csv',dtype={'code':str})
rows=[]
for w,f in m.groupby('win'):
 assert (np.diff(f.day)==1).all()
 for model in ['D','ALL']:
  for side in [-1,1]:
   mm=mat[(mat.code==T)&(mat.model==model)&(mat.side==side)&(mat.window==w)]
   xx=cal.get_indexer(mm['pivot'])-f.day.min()
   alert=np.flatnonzero(f['alert'+model].values==side)
   counts=[]
   for shift in range(len(f)):
    flags=set((alert+shift)%len(f));used=set()
    for dist in range(4):
     for x in sorted(xx):
      if x in used:continue
      for y in (x-dist,x+dist):
       if y in flags:
        flags.remove(y);used.add(x);break
    counts.append(len(used))
   assert counts[0]==mm.signal.notna().sum()
   rows.append([w,model,side,len(xx),counts[0],np.mean(counts[1:]),*np.quantile(counts[1:],[.025,.975])])
save(pd.DataFrame(rows,columns='win model side n actual shiftedMean low high'.split()),'placebo')
# Independently replay every test-date barrier and repurchase using a scalar loop.
for k,f in p.groupby('code'):
 m,o,c=features(k);where={d:i for i,d in enumerate(m.date)}
 for row in f.itertuples():
  t=where[row.date];base=o[t+1,0];label=0;back=None
  for i in range(t+1,t+6):
   for j,price in enumerate([o[i,0],*c[i]]):
    if price>=base*(1.03-1e-12) and not label:label=1
    if price<=base*(.97+1e-12):
     if not label:label=-1
     if back is None:back=o[i,max(1,j)] if j<48 else (o[i+1,0] if i<t+5 else c[i,47])
  assert label==row.label and int(back is not None)==row.dip
  assert abs(base*.9985/(back or c[t+5,47])-1-row.gain)<1e-8
print(len(p),'events verified')

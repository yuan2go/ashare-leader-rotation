from features import *
p=pd.read_csv(out/'pred5.csv.gz',dtype={'code':str})
assert (p.label.isin([-1,0,1])).all()
p['sample']=np.where(p.code==T,'MY','peers')
events=[];trades=[];directions=[];matches=[];breakdown=[]
for (win,g),f in p.groupby(['win','sample']):
 for k in ('D','ALL'):
  score=f['up'+k]-f['down'+k];flat=1-f['up'+k]-f['down'+k]
  direction=.5*(score-f.label)**2;movement=1.5*(flat-(f.label==0))**2
  assert np.allclose(direction+movement,f['loss'+k],atol=1e-7)
  breakdown.append([win,g,k,*pd.DataFrame({'d':direction,'m':movement}).groupby(f.date).mean().mean()])
  for title,b in [('all',f),('pull',f[f.pull])]:
   for sign in [-1,0,1]:
    r=b[b['alert'+k]==sign]
    directions.append([win,g,k,title,sign,len(r),*(int(sum(r.label==i)) for i in [-1,0,1]),r.ret.mean()])
  for mode in ['each','spaced']:
   a=f[f['alert'+k]==1]
   if mode=='spaced':
    keep=[]
    for c,b in a.groupby('code'):
     last=-100
     for j,d in b.day.items():
      if d-last>=5:keep.append(j);last=d
    a=a.loc[keep]
   trades.append([win,g,k,mode,len(a),a.dip.mean(),a.miss.sum(),a.miss.mean(),a.gain.mean(),(a.gain>0).mean(),a.gain.quantile(.1)])
  for side in [-1,1]:
   lags=[];signals=0;total=0;clusters=0
   for c,b in f.groupby('code'):
    a=A[A.code==c].set_index('dt').reindex(cal);price=(a.c*a.f)*side
    peaks=(price>price.shift().rolling(5).max())&(price>price[::-1].shift().rolling(5).max()[::-1])
    # Require complete pivot +/-5 and alerts +/-3 in the evaluation window
    available=set(b.day)
    valid=[d for d in b.day if all(d+i in available for i in range(-3,4)) and peaks.iloc[d] and d-5>=b.day.min() and d+5<=b.day.max()+5]
    alerts=b.loc[b['alert'+k]==side,'day'].tolist()
    signals+=len(alerts);total+=len(valid);clusters+=sum(np.diff([-100]+alerts)>1)
    used=set();taken=set()
    for dist,x,y in sorted((abs(x-y),x,y) for x in valid for y in alerts if abs(x-y)<=3):
     if x in used or y in taken:continue
     used.add(x);taken.add(y);lags.append(y-x)
     matches.append([win,c,k,side,cal[x],cal[y],y-x])
    for x in set(valid)-used:matches.append([win,c,k,side,cal[x],None,None])
   events.append([win,g,k,side,total,signals,clusters,len(lags),len(lags)/total,len(lags)/signals,*[sum(np.sign(lags)==j) for j in [-1,0,1]]])
def put(rows,name,cols):save(pd.DataFrame(rows,columns=cols.split()),name)
put(events,'pivots','window sample model side pivots signals runs hits recall precision early same late')
put(matches,'matches','window code model side pivot signal lag')
put(trades,'reentry','window sample model mode n reached missed missRate meanShares winRate q10')
put(directions,'directions','window sample model setup alert n down neither up meanReturn')
put(breakdown,'decomposition','window sample model direction movement')
cases=p[(p.code==T)&p.date.isin(['2026-08-14','2026-09-10','2026-10-28','2026-11-19'])]
assert len(cases)==4
save(cases['date alertD alertALL downALL upALL label dip miss ret gain'.split()],'cases')

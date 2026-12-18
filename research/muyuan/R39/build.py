from pathlib import Path
import sys,numpy as np,pandas as pd
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/'R38'))
import panel as p
old=p.old
T=p.T
new='accel prevDist decay impulse repair breakHigh amountCh retest shiftCost'.split()
targets=['gain','miss','up','down','tail']
def save(x,name):
 x.to_csv(out/(name+'.csv'),index=False,float_format='%.12g')
def gz(x,name):
 x.to_csv(out/(name+'.csv.gz'),index=False,float_format='%.11g',compression={'method':'gzip','mtime':0})
def extra(k,cut='2026-12-10'):
 m,o,c=p.factors(k,cut)
 v=np.load('r34/'+k+'.npz')['v'][:len(m)].astype(float)
 u=v/np.maximum(1,pd.DataFrame(v).rolling(20).median().shift().values)
 r=10000*(c/o-1)
 x=old.A[old.A.code==k].set_index('dt').sort_index().loc[:cut]
 C=x.c*x.f;H=x.h*x.f
 m['accel']=C.pct_change(3).diff(3)
 m['prevDist']=C/C.shift().rolling(20).max()-1
 m['decay']=m.upBig.rolling(120,min_periods=60).rank(pct=True).shift()*m.carryCh
 j=np.where(r>0,u,-1).argmax(1);i=np.arange(len(m))
 m['impulse']=pd.Series(np.where(r[i,j]>0,old.div(r[i,j],u[i,j]),np.nan),index=m.index).diff()
 cond=(r<0)&(u>=1.5)&(np.arange(48)[None,:]>j[:,None])
 b=cond.argmax(1)
 m['repair']=np.where(cond.any(1)&(r[i,j]>0)&(b<=41),np.clip(old.div(c[i,np.minimum(b+6,47)]-c[i,b],o[i,b]-c[i,b]),-5,5),np.nan)
 m['breakHigh']=H/H.shift().rolling(5).max()-1
 idx=H.shift().rolling(5).apply(np.argmax,raw=True)
 prior=sum(x.amount.shift(5-a).where(idx==a,0.) for a in range(5))
 m['amountCh']=np.log(x.amount/prior.replace(0,np.nan));m['retest']=m.amountCh.where(m.breakHigh>=-.01,0)
 w=v*(v>=np.quantile(v,.75,axis=1)[:,None])
 m['shiftCost']=pd.Series(old.div((w*c).sum(1),w.sum(1)),index=m.index).pct_change(3,fill_method=None)
 m['hotVol']=m.vol>m.vol.shift().rolling(120).median()
 return m[["high","day"]+new+['hotVol']].replace([np.inf,-np.inf],np.nan)
def correct(k):
 m,o,c=old.features(k);n=len(m)-5;idx=np.arange(n)[:,None]+np.arange(1,6)
 a=np.column_stack([o[:,0],c])[idx].reshape(n,-1)
 rel=a/a[:,[0]]-1;touch=rel<=-.03+1e-12
 hit=np.where(touch.any(1),touch.argmax(1),999)
 row=np.arange(n);day,slot=divmod(np.minimum(hit,244),49)
 base=np.where(hit<244,o[np.minimum(row+1+day+(slot==48),n+4),np.where(slot==48,0,np.maximum(1,slot))],a[:,-1])
 outp=pd.DataFrame(dict(date=m.date.values[:n],base=.9985*a[:,0]/base-1))
 for name,days in [('fix',[1,2,3]),('fix1',[1]),('fix2',[2]),('fix3',[3])]:
  t=np.zeros(n,int);buy=base.copy()
  for d in days:
   ok=(hit>49*d-1)&(rel[:,49*d-1]>=.02-1e-12)&(t==0)
   t[ok]=d;buy[ok]=o[row[ok]+d+1,0]
  outp[name]=.9985*a[:,0]/buy-1;outp[name+'Day']=t
 return outp
def build():
 x=pd.read_pickle('r38.pkl')
 frames=[];allhigh=[]
 for k,b in x.groupby('code'):
  m=extra(k);short=extra(k,'2025-08-01')
  pd.testing.assert_frame_equal(short,m.loc[short.index])
  allhigh.append(m.loc[m.high,['day']].assign(code=k))
  a=b.join(m[new+['hotVol']],on='date').merge(correct(k),on='date',validate='1:1')
  assert len(a)==len(b) and np.allclose(a.base,a.gain)
  frames.append(a)
 x=pd.concat(frames,ignore_index=True)
 a=old.A[old.A.code!=T].copy();a['px']=a.c*a.f
 market=a.pivot(index='dt',columns='code',values='px').pct_change(20,fill_method=None).mean(axis=1)
 assert a.code.nunique()==20
 x['bull']=x.date.map(market)>0
 x['tail']=(-x.gain-.05).clip(lower=0)
 x=x[x.high].sort_values(['code','day']).copy()
 u=pd.concat(allhigh,ignore_index=True).sort_values(['code','day'])
 u['wave']=((u.code!=u.code.shift())|(u.day.diff()>5)).cumsum()
 u['first']=u.groupby('wave').day.transform('min');u['last']=u.groupby('wave').day.transform('max')
 u['waveCount']=u.groupby('wave').day.transform('size')
 x=x.merge(u,on=['code','day'],validate='1:1')
 calendar=old.cal
 lo=np.where(x.win=='main',calendar.searchsorted('2023-01-03'),calendar.searchsorted('2025-09-01'))
 hi=np.where(x.win=='main',calendar.searchsorted('2025-08-29'),np.where(x.code==T,calendar.searchsorted('2026-12-10'),calendar.searchsorted('2026-08-06')))
 x['complete']=(x.groupby('wave').day.transform('size')==x['waveCount'])&(x['first']>=lo+5)&(x['last']+5<=hi)&(x.win!='train_or_gap')
 x['sample']=np.where(x.code==T,'MY','peers')
 return x
def fit(x):
 audit=[];weights=[];pred=[]
 for group in sorted(x.group.unique()):
  for y in range(2023,2027):
   tr=x[(x.group!=group)&(x.code!=T)&(x.end<str(y))]
   te=x[(x.group==group)&x.date.str.startswith(str(y))&(x.win!='train_or_gap')].copy()
   if not len(te):continue
   assert tr.end.max()<te.date.min() and set(tr.code).isdisjoint(te.code)
   Y=tr[targets].values;avg=Y.mean(0);te['cap']=avg[1]
   audit.append([group,y,len(tr),tr.code.nunique(),tr.end.max(),len(te),te.date.min(),*avg])
   for k,cols in [('F',p.models['F']),('L',p.models['F']+new)]:
    a=tr[cols];med=a.median();a=a.fillna(med);mu=a.mean();sd=a.std(ddof=0).replace(0,1)
    X=((a-mu)/sd).clip(-5,5).values;offset=X.mean(0);X-=offset
    w=np.linalg.solve(X.T@X+.1*len(X)*np.eye(len(cols)),X.T@(Y-avg))
    b=((te[cols].fillna(med)-mu)/sd).clip(-5,5).values
    z=(b-offset)@w+avg;z[:,1]=z[:,1].clip(0,1);z[:,2:]=z[:,2:].clip(min=0)
    assert np.isfinite(z).all()
    for i,col in enumerate(cols):weights.append([group,y,k,col,med.iloc[i],mu.iloc[i],sd.iloc[i],offset[i],*w[i]])
    for i,col in enumerate(targets):te[k+'_'+col]=z[:,i]
    te[k+'_raw']=(z[:,0]>0)&(z[:,1]<=avg[1])
   pred.append(te)
 f=pd.concat(pred).sort_values(['code','day']).reset_index(drop=True)
 ref=pd.read_csv(out.parent/'R38'/'predictions.csv.gz',dtype={'code':str}).sort_values(['code','date']).reset_index(drop=True)
 assert len(f)==3661 and (f.date==ref.date).all() and (f.code==ref.code).all()
 for col in ['F_raw','F_gain','F_miss','F_up','F_down']:np.testing.assert_allclose(f[col],ref[col],atol=1e-9)
 f['orig']=ref.F_sell
 save(pd.DataFrame(audit,columns='holdout year n stocks lastLabel nTest firstDate gain miss up down tail'.split()),'audit')
 gz(pd.DataFrame(weights,columns='holdout year model feature median mean sd offset gain miss up down tail'.split()),'weights')
 gz(f['date code group win sample wave day end complete bull hotVol orig gain miss up down tail cap base fix fixDay fix1 fix2 fix3'.split()+new+[k+'_'+col for k in ['F','L'] for col in targets+['raw']]],'predictions')
 return f
if __name__=='__main__':
 f=fit(build());f.to_pickle('r39.pkl')
 print(f.groupby(['sample','win','complete']).wave.agg(['size','nunique']))

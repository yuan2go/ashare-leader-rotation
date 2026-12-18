"""Run from the directory with shsz.csv, tech.json and r34/ as in inputs.sha256."""
from pathlib import Path
import numpy as np,pandas as pd,json
out=Path(__file__).parent
m=pd.read_csv('shsz.csv',index_col='dt').sort_index()
tech=pd.Series({i[0]:i[1] for i in json.load(open('tech.json'))['sh000993']}).reindex(m.index)
assert tech.loc['2020-07-01':].notna().all() and m.index.is_unique
p=pd.read_csv('r34/scores.csv.gz',dtype={'code':str})
p=p[p.code!='002714'].copy()
p=p[p.groupby('date').code.transform('size')==20].sort_values(['date','code']).reset_index(drop=True)
a=pd.read_csv('r34/assets.csv.gz',dtype={'code':str})
a['adj']=a.c*a.f
r=a.pivot(index='dt',columns='code',values='adj').reindex(m.index).pct_change(fill_method=None)
vol=r.rolling(20).std()
cols=sorted(p.code.unique());v=vol[cols].shift().rank(axis=1,method='first')
style=(r[cols].where(v>15).mean(axis=1)-r[cols].where(v<=5).mean(axis=1)).rolling(5).sum()
m['v']=m.amt/m.amt.shift().rolling(20).median()-1;m['b']=m.ups/m.comparable-.5
m['style']=style;m['tech']=tech.pct_change(5);m['hs']=m.sh000300.pct_change()
a['daily']=a.groupby('code').adj.pct_change(fill_method=None)
p=p.merge(a[['code','dt','daily','amount']].rename(columns={'dt':'date','amount':'amountYuan'}),on=['code','date'],validate='1:1').join(m[['v','b','style','tech','hs','amt']],on='date')
grp=['date','sector'];p['positive']=(p.daily>0).where(p.daily.notna())
industry=p.groupby(grp).agg(r=('daily','mean'),pos=('positive','mean'),amtY=('amountYuan','sum'),amt=('amt','first'))
industry['share']=industry.amtY/1e8/industry.amt
industry['change']=industry.groupby(level=1).share.transform(lambda x:x/x.shift().rolling(20).median()-1)
industry['pastIndustry5']=industry.groupby(level=1).r.transform(lambda x:(1+x).rolling(5).apply(np.prod,raw=True)-1)
p=p.join(industry[['change','pastIndustry5','pos']],on=grp)
def residual(col):
 x=p[col].fillna(p.groupby('date')[col].transform('median'))
 x=x-x.groupby([p.date,p.sector]).transform('mean')
 y=p.vol-p.groupby(grp).vol.transform('mean')
 return x-y*(x*y).groupby(p.date).transform('sum')/(y*y).groupby(p.date).transform('sum')
P=['P%02d'%i for i in range(1,11)]
vals=[p.v*p.r5,p.b*p.r5,p['style']*p.groupby('date').vol.rank(pct=True),p.pastIndustry5-p.tech,p.change,p.pos*p.keep,residual('keep'),residual('sellCost'),p.center*p.change,(p.daily-p.hs).where(p.v<0,0)]
for h,t in zip(P,vals):p[h]=t
p['state']=np.where(p.v>0,'放量','缩量')+pd.Series(np.where(p.b>0,'多数涨','非多数涨'))
p['target']=p.ret20-p.groupby('date').ret20.transform('mean')
D=['r5','r20','r60','vol','amount','position'];models={'D':D,**{k:D+[k] for k in P},'C':D+P}
audit=[]
for year in range(2023,2027):
 tr=p[p.end20<str(year)];te=p[p.date.str.startswith(str(year))]
 assert tr.end20.max()<te.date.min()
 audit.append([year,tr.date.nunique(),tr.end20.max(),te.date.min(),len(te)])
 A=tr[D+P];med=A.median();A=A.fillna(med);B=te[D+P].fillna(med)
 sd=A.std().replace(0,1);B=((B-A.mean())/sd).clip(-5,5);A=((A-A.mean())/sd).clip(-5,5)
 for h,cs in models.items():
  Z=A[cs].values;w=np.linalg.solve(Z.T@Z+.1*len(Z)*np.eye(len(cs)),Z.T@tr.target.values)
  p.loc[te.index,'s'+h]=B[cs].values@w
p['sM']=p.AM_edge20;p['industryScore']=p.groupby(grp).sC.transform('mean')
p['sJ']=p.sC.where(p.industryScore==p.groupby('date').industryScore.transform('max'),-np.inf)
summary=[];tests=[];scores=[];regimes=[];daily=[];phases=[]
for win,lo,hi in [('主期','2023-01-03','2025-08-29'),('后段','2025-09-01','2026-08-06')]:
 q=p[(p.date>=lo)&(p.end20<=hi)].copy()
 dates=q.date.unique();n=len(dates);assert n==(625 if win=='主期' else 205)
 ids=np.random.default_rng(35).integers(n,size=(5000,(n+59)//60));lens=np.minimum(60,n-60*np.arange(ids.shape[1]))
 def test(name,x):
  if win!='主期':return
  cs=np.r_[0,np.cumsum(np.r_[x,x[:60]])];bt=(cs[ids+lens]-cs[ids]).sum(1)/n
  tests.append([name,x.mean(),*np.percentile(bt,[2.5,97.5]),(1+sum(bt>=2*x.mean()))/5001])
 def ar(h):return q[h].values.reshape(n,20)
 r=ar('ret20');down=ar('down20');ix=np.arange(n);idx={};ret={'EW':r.mean(1)};ic={}
 for h in list(models)+['M','J']:
  S=ar('s'+h);idx[h]=S.argmax(1);ret[h]=r[ix,idx[h]]
  if h!='J':
   ic[h]=pd.DataFrame(S).rank(axis=1).corrwith(pd.DataFrame(r).rank(axis=1),axis=1).values
   scores.append([win,h,ic[h].mean(),(ic[h]-ic['D']).mean(),(ic[h]>0).mean()])
   if h not in ('D','M'):test('IC_'+h,ic[h]-ic['D'])
 for h in ('C','J'):
  for ref in ('D','EW','M'):test(h+'-'+ref,ret[h]-ret[ref])
 state=ar('state')[:,0]
 for h in ('EW','D','M','C','J'):
  rr=ret[h];dd=down.mean(1) if h=='EW' else down[ix,idx[h]]
  summary.append([win,h,n,rr.mean(),np.median(rr),(rr-ret['EW']).mean(),dd.mean(),np.quantile(rr,.1),np.mean(rr>ret['EW'])])
  for st in sorted(set(state)):
   b=state==st;regimes.append([win,st,h,b.sum(),rr[b].mean(),(rr-ret['EW'])[b].mean(),dd[b].mean()])
  for t in range(20):
   v=rr[t::20];phases.append([win,h,t,len(v),np.prod((1+v)*.9985)-1])
 for i,d in enumerate(dates):
  daily.append([win,d,state[i],*[ar('name')[i,idx[h][i]] for h in ('D','M','C','J')],*[ret[h][i] for h in ('EW','D','M','C','J')]])
 if win=='主期':assert np.isclose(ret['M'].mean(),-.0085,atol=.00005)
def save(rows,name,cols):
 f=pd.DataFrame(rows,columns=cols.split());f.to_csv(out/(name+'.csv'),index=False);return f
print(save(summary,'summary','window rule n mean median excess downside p10 beat').round(5).to_string(index=False))
save(scores,'ic','window model IC delta positive')
save(regimes,'regimes','window state rule n mean excess downside')
save(phases,'phases','window model offset n net')
save(audit,'audit','year n lastLabel firstScore rows')
save(daily,'daily','window date state D M C J rEW rD rM rC rJ')
t=pd.DataFrame(tests,columns='test delta low high p'.split()).sort_values('p');assert len(t)==17
t['holm']=(t.p*np.arange(17,0,-1)).cummax().clip(upper=1);t.to_csv(out/'tests.csv',index=False)
print(t.head())
p.loc[p.sC.notna(),['date','code','name','sector','state','target','ret20','down20']+P+['sD','sM','sC','industryScore']].to_csv(out/'predictions.csv.gz',index=False,compression={'method':'gzip','mtime':0})

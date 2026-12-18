from pathlib import Path
import sys
import numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'R37'))
import features as old
out=Path(__file__).resolve().parent
T=old.T
V=['vol','rv','rv5'];D=list(dict.fromkeys(V+old.D))
B={'P11':[],'P04':[],'Rank':[]}
for key,cols in [('P11',['carry','recover']),('P04',['upBig','upSmall','dnBig','dnSmall']),('Rank',['buyRank','sellRank'])]:
 for col in cols:B[key].extend([col,col+'Ch'])
models={'V':V,'D':D,'original':D+['P04','P11'],**{k:D+v for k,v in B.items()},'F':D+sum(B.values(),[])}
models={k:list(dict.fromkeys(v)) for k,v in models.items()}
targets=['gain','miss','up','down']
def save(x,name):
 x.to_csv(out/(name+'.csv'),index=False,float_format='%.12g')
def gz(x,name):
 x.to_csv(out/(name+'.csv.gz'),index=False,float_format='%.10g',compression={'method':'gzip','mtime':0})
def factors(k,cut='2026-12-10'):
 m,o,c=old.features(k,cut)
 n=len(m);i=np.arange(n)
 v=np.load('r34/'+k+'.npz')['v'][:n].astype(float)
 u=v/np.maximum(1,pd.DataFrame(v).rolling(20).median().shift().values)
 r=(c/o-1)*10000
 a=old.A.query('code==@k').set_index('dt').sort_index().loc[:cut]
 price=a.c*a.f;ma=price.rolling(20).mean()
 m['dist']=price/price.rolling(20).max()-1
 m['above']=price/ma-1;m['cross']=ma/price.rolling(60).mean()-1
 m['high']=(m.r20>0)&(m.above>0)&(m.cross>0)&(m.dist>=-.03-1e-12)
 m['rv']=np.sqrt((r*r).sum(1));m['rv5']=m.rv.rolling(5).mean()
 def roll(x,w=3):return pd.Series(x,index=m.index).rolling(w).sum()
 def eff(mask,w):return roll((abs(r)*mask).sum(1),w)/roll((u*mask).sum(1),w).replace(0,np.nan)
 for side,tag,col in [(1,'up','carry'),(-1,'dn','recover')]:
  mask=r*side>0
  j=np.where(mask[:,:24],u[:,:24],-1).argmax(1)
  # down-side recovery is the negative of signed continuation
  m[col]=roll(np.where(mask[i,j],c[:,-1]/c[i,j]-1,np.nan))/3
  for name,b in [('Big',u>=1.5),('Small',u<1.5)]:m[tag+name]=eff(mask&b,3)
  rank=eff(mask,5).rolling(120,min_periods=60).rank(pct=True)
  if side==1:m['buyRank']=rank
  else:np.testing.assert_allclose(rank.iloc[120:],m.sellRank.iloc[120:],atol=1e-10,equal_nan=True)
 for col in sum(B.values(),[]):
  if col.endswith('Ch'):m[col]=m[col[:-2]].diff(3)
 return m,o,c
def build(k):
 m,o,c=factors(k)
 short=factors(k,'2025-08-01')[0]
 pd.testing.assert_frame_equal(short,m.loc[short.index])
 daily=old.A[old.A.code==k].set_index('dt').reindex(old.cal)
 p=daily.c*daily.f
 peak=(p>p.shift().rolling(5).max())&(p>p[::-1].shift().rolling(5).max()[::-1])
 m['top']=peak.rolling(7,center=True).max().where(p.rolling(17,center=True).count()==17)
 h=len(m)-5;idx=np.arange(h)[:,None]+np.arange(1,6)
 path=np.column_stack([o[:,0],c])[idx].reshape(h,-1)
 ret=path/path[:,[0]]-1
 dn=ret<=-.03+1e-12;touch=dn.any(1);first=dn.argmax(1)
 j,b=divmod(first,49);when=np.arange(h)+j+1
 buy=o[np.minimum(when+(b==48),len(m)-1),np.where(b==48,0,np.maximum(1,b))]
 back=np.where(touch&(first<244),buy,path[:,-1])
 valid=m.day.values[5:]-m.day.values[:-5]==5
 for name,val in [('up',ret.max(1)),('down',-ret.min(1)),('gain',.9985*path[:,0]/back-1),('miss',(~touch)&(ret[:,-1]>=.05-1e-12)),('touch',touch),('ret',ret[:,-1])]:
  m[name]=np.r_[np.where(valid,val,np.nan),np.full(5,np.nan)]
 m['end']=m.date.shift(-5)
 return m.iloc[120:]
if __name__=='__main__':
 x=pd.concat([build(k) for k in old.U],ignore_index=True)
 ref=pd.read_csv(out.parent/'R37'/'pred5.csv.gz',dtype={'code':str})
 j=x.merge(ref,on=['code','date'],validate='1:1')
 assert len(j)==len(ref)==18129
 for col in ['miss','gain','ret']:np.testing.assert_allclose(j[col+'_x'],j[col+'_y'],atol=1e-8)
 x['win']=np.select([(x.date>='2023-01-03')&(x.end<='2025-08-29'),(x.date>='2025-09-01')&(x.end<=np.where(x.code==T,'2026-12-10','2026-08-06'))],['main','late'],'train_or_gap')
 x=x[x.gain.notna()].copy()
 assert len(x[x.win!='train_or_gap'])==len(ref)
 save(x.groupby(['code','group','win']).agg(n=('date','size'),high=('high','sum'),start=('date','min'),last=('date','max')).reset_index(),'coverage')
 gz(x[['date','code','high','win']+sum(B.values(),[])],'factors')
 x.to_pickle('r38.pkl')
 print(x.groupby(['win','group']).high.agg(['size','sum']))

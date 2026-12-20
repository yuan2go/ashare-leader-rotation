"""Paths and aggregate helpers for the R42 addendum. No write to R42 baselines."""
import os, sys
from pathlib import Path
here=Path(__file__).resolve().parent
base=here.parent
sys.path.insert(0,str(base))
from book import *
from collections import Counter,defaultdict
from copy import copy
from multiprocessing import Pool

wins=['main','late','active']
arms=['A','D1','B']
def emit(z,name):
    zipped=name.endswith('.gz')
    z.to_csv(here/name,index=False,float_format='%.12g',
             compression=dict(method='gzip',mtime=0) if zipped else None)
def table(rows,keys,name):
    z=frame(rows,keys)
    emit(z,name)
    return z
def sample(k):return 'MY' if k==MY else 'peers'
def outputs(m,r,tag):
    s,marks,orders,c,dec=r
    nav=frame(marks,dailycols)
    stats=[]
    for win in ['history',*wins]:
        a,b=periods[win]
        v=measures(nav,a,b)
        g=[t[6] for t in c if m.date(t[2])>=a and m.date(t[3])<=b]
        stats.append([m.k,U[m.k],sample(m.k),tag,win,*v,len(g),sum(x<=-.05 for x in g),min(g,default=np.nan)])
    return stats
cols='code sector sample rule win '+scorecols+' closed heavy worst'
def summary(d):
    x=d.copy();x['ld']=np.log1p(x.ret)*10000/x.sessions
    q=x.groupby(['sample','win','rule']).agg(n=('ret','size'),ret=('ret','mean'),dd=('dd','mean'),
             logBP=('ld','mean'),sales=('sales','sum'),closed=('closed','sum'),heavy=('heavy','sum'),
             worst=('worst','min'),pending=('waiting','sum')).reset_index()
    return q
def check_reference(d):
    p=read(base/'performance.csv')
    a=d[d.rule.isin(['H','A','D1','B','A0','B0'])]
    z=a.merge(p[p['case']=='base'],on=['rule','code','win'],validate='1:1',suffixes=('','_ref'))
    assert len(z)==len(a)
    for col in 'opening closing dd ret units cash fees sales'.split():
        np.testing.assert_allclose(z[col],z[col+'_ref'],atol=1.e-6,rtol=1.e-10)

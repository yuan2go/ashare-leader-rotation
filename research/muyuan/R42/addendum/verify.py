"""Read-only independent checks using committed results. Requires numpy, pandas, no market files."""
from pathlib import Path
import numpy as np
import pandas as pd
import hashlib
root=Path(__file__).resolve().parent
def read(f):return pd.read_csv(root/f,dtype={'code':str,'held':str})
def close(a,b):np.testing.assert_allclose(a,b,atol=1e-8,rtol=1e-9)
if not __debug__:raise RuntimeError('enable assertions')
if (root/'SHA256SUMS').exists():
    for line in (root/'SHA256SUMS').read_text().splitlines():
        h,f=line.split()
        assert hashlib.sha256((root/f).read_bytes()).hexdigest()==h,f
check=read('recovery.csv')
orig=read('../performance.csv')
v=orig[(orig['case']=='base')&(orig.win=='history')]
j=check.merge(v,on=['code','rule'],validate='1:1')
assert len(j)==126 and j.restores.sum()==22733
for a,b in [('closing_x','closing_y'),('cash_x','cash_y'),('shares','units'),('unresolved','waiting')]:close(j[a],j[b])
pf=read('controlled.csv')
assert len(pf)==21*6*4
for k,v in pf.groupby(['code','rule']):
    q=v.set_index('win')
    close(q.loc['main','closing'],q.loc['late','opening'])
    close((1+q.loc['main','ret'])*(1+q.loc['late','ret']),1+q.loc['active','ret'])
leg=read('controlled_cycles.csv.gz')
for code,d in leg.groupby('code'):
    def origins(r):return sorted(d[d.rule==r].origin)
    assert origins('B')==origins('selectedA')==origins('selectedD1')
events=read('excursions.csv.gz')
assert len(leg)==len(events)==1124
a=events[events.closed]
for (g,r),t in a.groupby(['sample','rule']):
    d=read('pathrisk.csv')
    u=d[(d['sample']==g)&(d.rule==r)&(d.win=='active')].iloc[0]
    assert ((t.peak>=.05-1e-12).sum(),(t.gain<=-.05).sum(),len(t))==(u.peak5,u.heavy,u.closed)
    assert (t.first5.dropna()<=t[t.first5.notna()].cover).all()
draws=read('fixed_draws.csv.gz')
assert len(draws)==63000 and not draws.duplicated(['code','win','draw']).any()
ref=pf[(pf.rule=='B')&(pf.win!='history')].set_index(['code','win'])
p=draws.set_index(['code','win'])
assert p.sales.eq(ref.sales.reindex(p.index)).all()
dec=read('decomposition.csv')
for (g,w),t in pf[pf.win!='history'].groupby(['sample','win']):
    y=t.groupby('rule').ret.mean()
    d=dec[(dec['sample']==g)&(dec.win==w)&(dec.metric=='ret')].iloc[0]
    close(np.diff(y.loc[['A','selectedA','selectedD1','B']].values),[d['filter'],d.lag1,d.confirmation])
    close(d.total,y.B-y.A)
c=read('cash.csv')
for (begin,w),d in c.groupby(['begin','win']):
    h=d[(d.rule=='H')&(d['mode']=='all')].iloc[0]
    close(d.nav-h.nav,d.vsHnav);close(d.shares-h.shares,d.vsHshares)
ledger=read('cash_path.csv.gz')
assert len(ledger)==27776
for (begin,rule,mode),d in ledger.groupby(['begin','rule','mode']):
    last=d.iloc[-1]
    t=c[(c.begin==begin)&(c.rule==rule)&(c['mode']==mode)&c.win.isin(['history','reset'])].iloc[0]
    close([last.shares,last.value,last.cash],[t.shares,t.nav,t.cash])
tr=read('cash_fills.csv')
a=tr[(tr['mode']=='saleOnly')&(tr.action.isin(['cover','roundtrip']))]
assert ((a.beforeCash-a.afterCash)<=a.netSale+.0001).all()
e=read('annual.csv')
close(1-e.rawLoss/e.naiveLoss,e.rawSkill)
loo=read('loo_fit.csv')
assert len(loo)>0 and ((loo.held=='002714').astype(int)+19==loo.names).all()
assert (loo.lastEnd<loo.year.astype(str)).all()
f=read('loo_flags.csv.gz')
assert len(f)==3756 and not f.duplicated(['code','date']).any()
print('Verified 126 restored paths, 1124 sale paths, 63000 matched draws by window, 27776 wallet marks and LOO folds.')
print('20-stock daily-equivalent comparisons, cumulative returns by stock then mean')
print(pf[(pf['sample']=='peers')&(pf.win=='active')].groupby('rule')[['ret','dd']].mean())

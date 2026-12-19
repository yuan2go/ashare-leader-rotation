"""No private input required. Rebuild primary inference, accounting totals and randomized counts."""
from pathlib import Path
import hashlib, gzip, io
import numpy as np
import pandas as pd
D=Path(__file__).resolve().parent
def read(name):
    return pd.read_csv(D/name,dtype={'code':str})
def main():
    if not __debug__:raise RuntimeError('enable assertions')
    parts=sorted(D.glob('ledger.csv.gz.part-??'))
    assert len(parts)==5
    raw=b''.join(a.read_bytes() for a in parts)
    assert hashlib.sha256(raw).hexdigest()==(D/'ledger.sha256').read_text().split()[0]
    if (D/'ledger.csv.gz').exists():
        assert raw==(D/'ledger.csv.gz').read_bytes()
    d=pd.read_csv(io.BytesIO(raw),compression='gzip',dtype={'code':str})
    keys=['code','case','rule']
    assert len(d)==791693 and not d.duplicated(keys+['date']).any()
    sums=d.groupby(keys).log.sum()
    p=read('performance.csv')
    f=p[p.win=='history'].set_index(keys).sort_index()
    np.testing.assert_allclose(np.exp(sums)*400000,f.closing,rtol=1.e-9)
    active=p[p.win=='active'].set_index(keys).sort_index()
    last=p[p.win=='main'].set_index(keys).sort_index()
    new=p[p.win=='late'].set_index(keys).sort_index()
    assert np.array_equal(last.closing,new.opening)
    np.testing.assert_allclose((1+last.ret)*(1+new.ret),1+active.ret,rtol=1.e-9)
    t=d[(d['case']=='base')&(d.code!='002714')&d.rule.isin(['A','B'])&(d.date<='2025-08-29')]
    u=t.pivot(index='date',columns=['rule','code'],values='value')
    r=np.log(u).diff().loc['2023-01-03':]
    assert r.shape==(645,40) and r.notna().all().all()
    v=(r.B-r.A).mean(axis=1).values
    n=len(v)
    j=np.random.default_rng(42).integers(n,size=(10000,(n+59)//60))
    vals=v[(j[:,:,None]+np.arange(60)).reshape(10000,-1)[:,:n]%n].mean(1)
    pval=(1+sum(vals>=2*v.mean()-1.e-14))/10001
    expected=read('test.csv').iloc[0]
    np.testing.assert_allclose([v.mean(),*np.quantile(vals,[.025,.975]),pval],
        expected[['meanLogDiff','lower','upper','p']].values,rtol=0,atol=1.e-11)
    y=p[(p['case']=='base')&(p.rule=='B')].set_index(['code','win']).sales
    a=read('draws.csv.gz')
    for draw in [a[a.kind=='match'],read('state_draws.csv.gz')]:
        assert len(draw)==63000
        assert not draw.duplicated(['code','win','draw']).any()
        assert draw.set_index(['code','win']).sales.eq(y.reindex(draw.set_index(['code','win']).index)).all()
    cash=read('cash_summary.csv')
    assert (cash.actualShares-cash.startShares==cash.saleOnlyDelta+cash.extraLotsShares).all()
    print('Verified',len(d),'ledger rows,',len(f),'continuous books, block p',pval)
    print('Recomputed means in percent, model period')
    print(active.reset_index().query('case=="base" and code!="002714"').groupby('rule')[['ret','dd']].mean()*100)
if __name__=='__main__':main()

"""Remove size from design, use no sector to train an additional leave-one-stock-out diagnostic."""
from common import *
from signals import ridge,tape,attach,mark,targets

def make(k):
    m,o,c=tape(k,END[k])
    return attach(m,o,c).drop(columns=['size','group'])
def clean(x):
    pool=x[x.high].sort_values(['code','date']).copy()
    cols=[c for c in legacy.models['F'] if c!='size']
    assert 'size' not in pool and 'group' not in pool
    items=[];audit=[];coefs=[]
    for k in sorted(U):
        v=pool[(pool.code==k)&(pool.date>=FIRST)].copy()
        for y in range(2023,2027):
            before=str(y)
            t=pool[(pool.code!=MY)&(pool.code!=k)&(pool.end<before)]
            assert t.code.nunique()==(20 if k==MY else 19)
            q=v[v.date.str.startswith(before)].copy()
            if q.empty:continue
            z,b,p=ridge(t,q,cols)
            assert t.end.max()<before and not set(q.code)&set(t.code)
            q['F']=(z[:,0]>0)&(z[:,1]<=b[1])
            q['pgain']=z[:,0];q['pmiss']=z[:,1]
            items.append(q[['code','date','day','F','pgain','pmiss']])
            coefs.append(p.assign(held=k,year=y))
            audit.append([k,y,t.code.nunique(),len(t),t.end.max(),len(q),*b])
    table(audit,'held year names fit lastEnd score '+' '.join(targets),'loo_fit.csv')
    emit(pd.concat(coefs),'loo_weights.csv.gz')
    result=mark(pd.concat(items).sort_values(['code','date']),'F')
    original=read(base/'signals.csv.gz')
    assert list(zip(result.code,result.date))==list(zip(original.code,original.date))
    own=result[result.code==MY]
    assert list(own.F)==list(original[original.code==MY].F0)
    emit(result,'loo_flags.csv.gz')
    return result
def run(k):
    f=read(here/'loo_flags.csv.gz')
    m=Market(k)
    rows=[];legs=[]
    for r in ['A0','B0']:
        a=replay(m,r);rows.extend(outputs(m,a,r))
    mask=copy(m);mask.hot={t.day:t for t in f[f.code==k].itertuples()}
    for r in ['A','B']:
        a=replay(mask,r);rows.extend(outputs(mask,a,r+'19'))
        for t in convert(mask,a[3]):legs.append([k,r+'19',*t])
    return rows,legs
def main():
    with Pool(5) as pool:
        a=pool.map(make,sorted(U))
    f=clean(pd.concat(a,ignore_index=True))
    with Pool(5) as pool:
        runs=pool.map(run,sorted(U))
    x=table([v for p,q in runs for v in p],cols,'loo.csv')
    check_reference(x)
    emit(summary(x),'loo_summary.csv')
    table([v for p,q in runs for v in q],'code rule '+cyccols,'loo_cycles.csv.gz')
    print('recomputed',len(f),'price-only rows and',len(x),'windows')
if __name__=='__main__':main()

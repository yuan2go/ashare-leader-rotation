"""R42. Causal candidate tape. Forward labels never select test dates."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
out = Path(__file__).resolve().parent
sys.path.insert(0, str(out.parent / 'R38'))
import panel as legacy
old, U, MY, cal = legacy.old, legacy.old.U, legacy.T, legacy.old.cal
START, FIRST, CUT = '2016-12-09','2023-01-03','2025-09-01'
END = {k: '2026-12-10' if k == MY else '2026-08-06' for k in U}
targets = 'gain miss up down touch heavy tail'.split()
def save(a, name):
    a.to_csv(out/(name+'.csv'), index=False, float_format='%.12g')
def gz(a, name):
    a.to_csv(out/(name+'.csv.gz'), index=False, float_format='%.12g',
             compression=dict(method='gzip',mtime=0))
def frame(rows, cols):
    return pd.DataFrame(rows, columns=cols.split())
def read(p):
    return pd.read_csv(p, dtype={'code':str})
def tape(k, cutoff):
    m,o,c = legacy.factors(k,cutoff)
    # Index is a session date. Test eligibility comes exclusively from observed slots.
    m = m.iloc[120:].reset_index(drop=True)
    return m,o[120:],c[120:]
def attach(m,o,c):
    q=m.copy()
    n=len(q)-5
    ix=np.arange(n)[:,None]+np.arange(1,6)
    path=np.column_stack([o[:,0],c])[ix].reshape(n,-1)
    r=path/path[:,[0]]-1
    dn=r<=-.03+1e-12
    hit=dn.any(1)
    first=dn.argmax(1)
    d,b=divmod(first,49)
    buy=o[np.minimum(np.arange(n)+1+d+(b==48),len(o)-1),np.where(b==48,0,np.maximum(1,b))]
    cover=np.where(hit & (first<244),buy,path[:,-1])
    gain=.9985*path[:,0]/cover-1
    ok=q.day.values[5:]-q.day.values[:-5]==5
    q['end']=q.date.shift(-5).where(np.r_[ok,np.zeros(5,bool)])
    for col,v in zip(targets,[gain,(~hit)&(r[:,-1]>=.05-1e-12),r.max(1),-r.min(1),
                              hit,gain<=-.05,np.maximum(0,-gain-.05)]):
        q[col]=np.r_[np.where(ok,v,np.nan),np.full(5,np.nan)]
    return q
def inputs():
    parts=[]; cover=[]; slots=[]; floats=[]
    for k in U:
        m,o,c=tape(k,END[k])
        sub,*_=tape(k,'2025-08-01')
        pd.testing.assert_frame_equal(sub,m.iloc[:len(sub)])
        parts.append(attach(m,o,c))
        a=old.A[old.A.code==k].set_index('dt').sort_index().loc[START:END[k]]
        s=old.S[old.S.code==k].sort_values('date')
        idx=s.date.values.searchsorted(a.index.values)-1
        assert min(idx)>=0
        f=s.iloc[idx].reset_index(drop=True)
        assert (f.wan>0).all() and (f.date.values<a.index.values).all()
        lag=(pd.to_datetime(a.index)-pd.to_datetime(f.date.values)).days
        floats.append([k,U[k],len(s),len(a),min(lag),np.median(lag),max(lag),
                       np.median(a.c.values*f.wan.values),0,0])
        z=np.load('r34/'+k+'.npz')
        dt=z['dt'].astype(str); daily=a.loc[dt]
        ratio=daily.o.to_numpy() * z['c'][:,-1]/z['o'][:,0]/daily.c.to_numpy()-1
        # opening anchor is known at execution, no use of the day's future close
        assert np.max(np.abs(ratio[dt>=FIRST]))<1e-7
        days=cal[(cal>=START)&(cal<=END[k])]
        assert not set(a.loc[dt[0]:].index)-set(dt)
        cover.append([k,U[k],a.index.min(),a.index.max(),len(a),len(days)-len(a),dt[0],dt[-1],
                      len(dt),len(dt)*48,len(m),sum(abs(ratio)>1e-7),abs(ratio).max()])
        for d in days.difference(a.index): slots.append([k,d,'no_quote'])
    save(frame(cover,'code sector start stop quoted noQuote minStart minEnd sessions bars postWarm openMismatch maxAbsScaleError'),'coverage')
    save(frame(floats,'code sector records sessions lagMinDays lagMedianDays lagMaxDays medianEstimatedWan firstDisclosureVerified historicalSectorVerified'),'pit')
    save(frame(slots,'code date flag'),'gaps')
    return pd.concat(parts,ignore_index=True).sort_values(['code','date']).reset_index(drop=True)
def mark(a, name):
    """Locate the first and second hits using strictly past events only."""
    days=a.day.to_numpy()
    flag=a[name].to_numpy()
    codes=a.code.to_numpy()
    pin=np.full(len(days),-1); num=np.zeros(len(days),int); wave=np.zeros(len(days),int)
    for i,(k,d,b) in enumerate(zip(codes,days,flag)):
        if not i or k!=codes[i-1] or d-days[i-1]>5:
            first=-1; start=d; taken=False
        wave[i]=start
        if b:
            if first<0:
                first=d;num[i]=1
            elif d-first<=3 and not taken:
                num[i]=2;taken=True
        pin[i]=first
    a['waveDay']=wave
    a['first'+name]=pin
    a['mark'+name]=num
    return a
def ridge(t, v, cols):
    X=t[cols]; med=X.median().fillna(0); X=X.fillna(med); mu=X.mean(); sd=X.std(ddof=0).replace(0,1)
    R=((X-mu)/sd).clip(-5,5).values; off=R.mean(0);R-=off
    Y=t[targets].values; avg=Y.mean(0)
    w=np.linalg.solve(R.T@R+len(t)*.1*np.eye(len(cols)),R.T@(Y-avg))
    z=(((v[cols].fillna(med)-mu)/sd).clip(-5,5).values-off)@w+avg
    z[:,[1,4,5]]=z[:,[1,4,5]].clip(0,1);z[:,[2,3,6]]=z[:,[2,3,6]].clip(0)
    assert np.isfinite(z).all()
    coef=pd.DataFrame(dict(feature=cols,median=med.values,mean=mu.values,sd=sd.values,offset=off))
    coef[targets]=w
    return z,avg,coef
def predict(x, years=range(2023,2027), record=True):
    m=x[x.high].copy()
    rows=[]; audits=[]; params=[]; cals=[]
    for group in sorted(set(U.values())):
        # training pool and its past out-of-time predictions exclude the test group
        pool=(m.group!=group)&(m.code!=MY)
        history=[]; scored=[]
        for y in years:
            t=m[pool & (m.end<str(y))]
            v=m[m.date.str.startswith(str(y)) & (pool|(m.group==group))].copy()
            if not len(v): continue
            assert t.end.max()<str(y) and t.code.nunique()==(20 if group=='MY' else 15)
            for name in ('F','F0'):
                cols=[c for c in legacy.models['F'] if name=='F' or c!='size']
                z,avg,p=ridge(t,v,cols)
                v[name]=(z[:,0]>0)&(z[:,1]<=avg[1])
                params.append(p.assign(held=group,year=y,model=name))
                if name=='F':
                    for j,col in enumerate(targets):
                        v['p'+col]=z[:,j];v['base'+col]=avg[j]
            if history:
                h=mark(pd.concat(history).sort_values(['code','date']).copy(),'F')
                a=h[(h.markF==1)&(h.day+3<cal.searchsorted(str(y)))]
                b=h[h.markF==2].set_index(['code','firstF']).day
                dist=np.array([b.get((k,d),d)-d for k,d in zip(a.code,a.day)],int)
                freq=np.bincount(dist,minlength=4)/len(a) if len(a) else [.25]*4
            else:
                h=None;freq=[.25]*4
            for i,rate in enumerate(freq):v['q'+str(i)]=rate
            for markid in [1,2]:
                h1=h[(h.end<str(y))&(h.markF==markid)] if h is not None else None
                count=0 if h1 is None else len(h1)
                for col in targets:
                    adj=float((h1[col]-h1['p'+col]).mean()) if count>=30 else 0.
                    cals.append([group,y,markid,col,count,adj])
                    vv=v['p'+col]+adj
                    if col in ['miss','heavy','touch']: vv=vv.clip(0,1)
                    elif col!='gain': vv=vv.clip(lower=0)
                    v['c'+str(markid)+col]=vv
            history.append(v[v.group!=group].copy())
            test=v[v.group==group]
            assert not set(t.code)&set(test.code)
            audits.append([group,y,t.code.nunique(),len(t),t.end.max(),len(test),*freq,*avg])
            scored.append(test)
        panel=pd.concat(scored).sort_values(['code','date']).copy()
        rows.append(mark(mark(panel,'F'),'F0'))
    if record:
        save(frame(audits,'sector year stocks rows lastLabel scored skip lag1 lag2 lag3 '+' '.join(targets)),'training')
        save(frame(cals,'sector year mark target rows adjust'),'correction')
        gz(pd.concat(params),'weights')
    f=pd.concat(rows).sort_values(['code','date']).reset_index(drop=True)
    cols='code group date day waveDay F firstF markF F0 firstF0 markF0 q0 q1 q2 q3'.split()
    return f[cols+[prefix+y for prefix in ['p','base','c1','c2'] for y in targets]]
def main():
    x=inputs();f=predict(x)
    # Full pipeline forward-only check, including test rows that lose their future labels.
    cutoff='2025-08-01'
    prefix=x[x.date<=cutoff].copy()
    prefix.loc[prefix.end>cutoff,targets+['end']]=np.nan
    small=predict(prefix,range(2023,2026),False)
    pd.testing.assert_frame_equal(f[f.date<=cutoff].reset_index(drop=True),small,atol=1e-10,rtol=1e-10)
    test=x[(x.date>=FIRST)&x.high]
    assert len(test)==len(f)
    # Separate rendering of the prediction tape and the later outcome join.
    gz(f,'signals')
    gz(x[x.date>=FIRST][['code','date','day','high']],'eligibility')
    labs=test[['code','date','end']+targets]
    gz(labs,'labels')
    ref=read(out.parent/'R39'/'predictions.csv.gz')
    j=ref.merge(f,on=['code','date'],validate='1:1').merge(labs,on=['code','date'],validate='1:1',suffixes=('_old',''))
    assert len(j)==len(ref)==3661
    for k in ['gain','miss','up','down','tail']:
        np.testing.assert_allclose(j[k],j[k+'_old'],atol=1e-9)
        np.testing.assert_allclose(j['p'+k],j['F_'+k],atol=1e-9)
    assert (j.F_raw==j.F).all()
    r=read(out.parent/'R38'/'predictions.csv.gz')
    a=f.merge(r,on=['code','date'],validate='1:1')
    assert len(a)==len(ref) and (a.F==a.F_raw).all()
    print('restored',len(j),'scored',len(f),'prefix',len(small),'first',sum(f.markF==1),'second',sum(f.markF==2))
if __name__=='__main__':main()

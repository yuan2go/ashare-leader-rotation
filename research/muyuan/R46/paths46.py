"""Barrier order, sparse-observation audit and paired end-of-horizon units."""
from base46 import (np,pd,MY,DATES,CAL,FIRST,Book,Rules,lock,local,clone,universe,
                    panel,archive,check,save,read,TMP,OUT)
PATH="first hit_day hit_slot second_down second_up gap down up daily intrabar sold_gap pre_depth near".split()

def first(a):
    a=np.asarray(a)
    ix=np.flatnonzero(a)
    return int(ix[0]) if len(ix) else -1

def side(r):
    return np.where(r<=-.03+1e-12,-1,np.where(r>=.03-1e-12,1,0))

def ranges(o,h,l,anchor):
    gap=side(o/anchor-1)
    hi=side(h/anchor-1)==1
    lo=side(l/anchor-1)==-1
    j=first((gap!=0)|hi|lo)
    if j<0:return "NONE"
    if gap[j]:return "UP" if gap[j]>0 else "DOWN"
    if hi[j] and lo[j]:return "AMBIGUOUS"
    return "UP" if hi[j] else "DOWN"

def clock(m):
    a=read("r34/assets.csv.gz")
    for k,t in m.items():
        d=a[a.code==k].set_index("dt").reindex(CAL)
        t.hi=(d.h*d.f).to_numpy()
        t.lo=(d.l*d.f).to_numpy()
    x=read("input/bars.csv.gz")
    t=m[MY]
    assert x.day.is_unique and x.day.is_monotonic_increasing
    ix=np.array([t.idx[v] for v in x.day.str[:10].unique()])
    assert (x.day.str[:10].value_counts()==48).all()
    assert (x.high>=x[["open","close"]].max(1)).all() and (x.low<=x[["open","close"]].min(1)).all()
    t.detail=[]
    for k in ["open","high","low","close"]:
        p=np.full_like(t.mc,np.nan)
        p[ix]=x[k].to_numpy().reshape(-1,48)
        t.detail.append(p*t.factor[:,None])
    assert np.nanmax(abs(x.close.to_numpy().reshape(-1,48)-t.mc[ix]))<=.005
    return m

def observed(m,i):
    b=i+1;end=b+5
    missing=[np.nan]*len(PATH)
    if end>=m.end or b<m.min0 or m.black.intersection(range(b,end+1)):return missing
    d=slice(b,end+1)
    a=np.c_[m.ro[d],m.mc[d]]*m.factor[d,None]
    if not np.isfinite(a).all():return missing
    base=a[0,0]
    r=a/base-1
    y=side(r.ravel())
    j=first(y!=0)
    tag="NONE" if j<0 else ("DOWN" if y[j]<0 else "UP")
    daily=ranges(a[:,0],m.hi[d],m.lo[d],base) if np.isfinite(m.hi[d]+m.lo[d]).all() else "UNKNOWN"
    intra="UNAVAILABLE"
    if m.k==MY:
        bars=[x[d].ravel() for x in m.detail[:3]]
        intra=ranges(*bars,base) if np.isfinite(sum(bars)).all() else "UNKNOWN"
    # Signal to cover on days 1 through 5, relative to the actual base sell fill,
    # independent of whether a prior trigger has stopped the live parent order.
    depth=max(0.,1-a[:5].min()/(base*(1-.0002)))
    return [tag,j//49 if j>=0 else -1,j%49 if j>=0 else -1,first(y==-1),first(y==1),
            j>=0 and j%49==0,-r.min(),r.max(),daily,intra,base/(m.c[i]*m.mult[i])-1,
            depth,.025-1e-12<=depth<.03-1e-12]

def outcome(m,b,e):
    c,hv,w,y,status=local(m,b,e)
    if e.T==m.end and np.isfinite(y):status="AWAIT_MATURITY";y=np.nan
    loss=max(0.,1-w/hv) if np.isfinite(y) else np.nan
    K=timely=delta=np.nan
    if np.isfinite(y) and not c.e:
        h=clone(b,e)
        for j in range(e.decision//48+1,e.T+1):h.day(m,j)
        assert abs(h.state(m,e.T)[6]-hv)<1e-5 and h.q>0
        delta=c.q-h.q
        K=delta/h.q
        timely=int(c.reason in ("open97","close97") and c.sold>0 and c.q>0)
        if status=="ZERO":assert y==K==0
    return [e.key,status,y,loss,c.sold>0,c.reason,bool(c.e),K,timely,delta if m.raw else np.nan]

FIELDS="event status y loss filled reason live K timely raw_delta".split()
def run(ms,mode):
    rows=[]
    for k,m in ms.items():
        h=Book("H_R",Rules())
        for i in range(m.start,m.end+1):
            h.day(m,i)
            if not m.high[i]:continue
            e=lock(m,h,i,k+"s"+str(i))
            label=([e.key,"UNKNOWN_MINUTE",np.nan,np.nan,False,None,False,np.nan,np.nan,np.nan]
                if e.D<m.min0 else outcome(m,h,e))
            path=observed(m,i)
            valid=np.isfinite(label[7]) and isinstance(path[0],str)
            rows.append([k,m.g,i,CAL[i],e.T,e.T+1 if valid else -1,*label,*path])
    t=pd.DataFrame(rows,columns=["code","group","i","date","end","matured",*FIELDS,*PATH])
    prev=archive(mode,"predictions","targets.csv").set_index("event")
    assert set(prev.index)==set(t.event)
    prev=prev.loc[t.event]
    assert (prev.status.to_numpy()==t.status).all()
    for a in ["y","loss","end"]:
        np.testing.assert_allclose(t[a],prev[a],atol=1e-10,equal_nan=True)
    live=t.matured.ge(0)
    for key in ["up","down"]:np.testing.assert_allclose(t.loc[live,key],prev[key].values[live],atol=1e-10)
    save(TMP/(mode+"_targets.csv"),t)
    print(mode,len(t),int(live.sum()),t.loc[live,"first"].value_counts().to_dict(),flush=True)

if __name__=="__main__":
    check()
    ms=clock(universe())
    for mode in ["pool","raw"]:run(panel(ms,mode),mode)
    m=ms[MY].mode(True)
    h=Book("H_R",Rules());rows=[]
    for i in range(m.start,m.end+1):
        h.day(m,i)
        if CAL[i] not in DATES:continue
        label=outcome(m,h,lock(m,h,i,MY+"x"+str(i)))
        rows.append([CAL[i],i,m.high[i],m.F.get(i),m.alert.get(i,0),*label,*observed(m,i)])
    save(OUT/"dates.csv",rows," ".join(["date","i","high","F","mark",*FIELDS,*PATH]))

"""Single synchronized market-day resample for the three historical questions."""
from functools import lru_cache
from base45 import np,pd,FIRST
from stats import basic,worst

@lru_cache(maxsize=2)
def blocks(n,length):
    rng=np.random.default_rng(45)
    starts=rng.integers(0,n,(10000,(n+length-1)//length))
    w=np.empty((10000,n),dtype=np.uint16)
    for i in range(0,len(starts),250):
        days=((starts[i:i+250,:,None]+np.arange(length))%n).reshape(250,-1)[:,:n]
        w[i:i+250]=np.array([np.bincount(v,minlength=n) for v in days])
    assert (w.sum(1)==n).all()
    return w

def decomposition(e,a="D",groups=("code",),w=None):
    """Local alpha, within-stock contribution and residual, all in bp per mature intent."""
    y=e.y.to_numpy()*10000
    s=e[a+"_act"].eq("VETO").to_numpy()
    assert np.isfinite(y).all() and not e[a+"_act"].eq("BUSY").any()
    if w is None:w=np.ones((1,len(e)))
    between=np.zeros(len(w))
    for idx in e.groupby(list(groups)).indices.values():
        v=w[:,idx]
        k=v.sum(1)
        rate=(v@s[idx])/np.maximum(1,k)
        between-=rate*(v@y[idx])
    den=w.sum(1).astype(float)
    den[den==0]=np.nan
    effect=-(w@(s*y))
    return np.column_stack([effect,effect-between,between])/den[:,None]

def errors(f):
    q=f.pivot(index="event",columns="arm",values="ev")
    t=f.drop_duplicates("event").set_index("event").loc[q.index]
    assert q.notna().all().all() and t.y.notna().all()
    return ((q.sub(t.y,axis=0)*1e4)**2).assign(end=t.end)

def index(e,n):
    k=e.end.to_numpy(int)-FIRST
    assert (k>=0).all() and (k<n).all()
    return k

def samples(d,e,err,length):
    n=len(d)
    w=np.vstack([np.ones(n),blocks(n,length)])
    econ=w@d/n
    sel=decomposition(e,w=w[:,index(e,n)])[:,:2]
    ix=index(err,n)
    wsum=lambda y:w@np.bincount(ix,weights=y,minlength=n)
    den=wsum(np.ones(len(ix)))
    den[den==0]=np.nan
    mse=np.column_stack([wsum(.99*err[a]-err.DPV)/den for a in ("D","DP")])
    return np.column_stack([econ[:,:3],sel,econ[:,3:],mse])

def holm(p):
    order=np.argsort(p)
    out=np.empty(len(p))
    out[order]=np.minimum(1,np.maximum.accumulate(np.asarray(p)[order]*np.arange(len(p),0,-1)))
    return out

TESTS=["D_B","D_H","D_random","net","within","DPV_D","DPV_DP","err_D","err_DP"]
FAMILY=np.array([1,1,1,2,2,3,3,3,3])
THRESHOLD=np.array([.5,.5,.5,0,0,.5,.5,0,0])
def test(d,e,err,length):
    r=samples(d,e,err,length)
    x,s=r[0],r[1:]
    p=(1+((s-x)>=(x-THRESHOLD)).sum(0))/10001
    ok=np.isfinite(r).all(0)&(np.std(s,axis=0)>1e-12)
    p[~ok]=1
    joint=np.array([max(p[FAMILY==i]) for i in range(1,4)])
    adj=holm(joint)
    return [[length,"H"+str(i),TESTS[j],THRESHOLD[j],x[j],*basic(x[j],s[:,j]),bool(ok[j]),
             p[j],joint[i-1],adj[i-1]] for j,i in enumerate(FAMILY)]

def risk(e,n,dd_gap):
    before=e.loss.to_numpy()
    after=np.where(e.D_act.eq("VETO"),0.,before)
    w=np.vstack([np.ones(len(e)),blocks(n,60)[:,index(e,n)]])
    den=w.sum(1);den[den==0]=np.nan
    dif=(w@((after>=.05).astype(float)-(before>=.05)))/den
    es=worst(after,w)-worst(before,w)
    upper=lambda z:2*z[0]-np.quantile(z[1:],.05)
    tail=int(((before>=.05)|(after>=.05)).sum())
    gate="INCONCLUSIVE" if (len(e)<100 or tail<20 or not np.isfinite(dif+es).all()
        or np.std(dif)<1e-12 or np.std(es)<1e-12) else (
        "FAIL" if upper(dif)>.01 or upper(es)>.005 or dd_gap>.01 else "WITHIN_GUARD")
    return [len(e),tail,dif[0],upper(dif),es[0],upper(es),dd_gap,gate]

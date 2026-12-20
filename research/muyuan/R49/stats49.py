"""Joint calendar resampling. Events enter at maturity horizon, including zero differences."""
from functools import lru_cache
from base49 import C as CONFIG, SEED, FIRST, np, basic, worst
from stats47 import holm


@lru_cache(maxsize=2)
def blocks(n,length):
    rng=np.random.default_rng(SEED)
    draws=CONFIG["bootstrap"]
    starts=rng.integers(0,n,(draws,(n+length-1)//length))
    w=np.empty((draws,n),np.uint16)
    for i in range(0,draws,250):
        days=((starts[i:i+250,:,None]+np.arange(length))%n).reshape(-1,starts.shape[1]*length)[:,:n]
        w[i:i+250]=np.array([np.bincount(v,minlength=n) for v in days])
    assert (w.sum(1)==n).all()
    return w


COMPS=["H_R","B","Quarter","Repair","P25","random"]
DAILY=["P_"+s for s in COMPS]+["P_D","V_P"]


def brier(q,a):
    prob=q["null" if a=="null" else a+"_prob"]
    return (prob-q.loss.ge(CONFIG["severe"]).astype(float))**2


def test(d,q,high,length):
    n=len(d)
    w=np.vstack([np.ones(n),blocks(n,length)])

    def average(sub,v):
        k=sub.end.to_numpy(int)-FIRST
        assert (k>=0).all() and (k<n).all()
        if not np.isfinite(v).all():
            return np.full(len(w),np.nan)
        count=w@np.bincount(k,minlength=n)
        count[count==0]=np.nan
        return w@np.bincount(k,weights=v,minlength=n)/count

    cols={}
    for scope,z in [("high",high),("B",q)]:
        for a in ("null","S"):
            cols["H1",scope+"_P_"+a,0.]=average(z,.99*brier(z,a)-brier(z,"P"))
    for a in ("B","Quarter"):
        for y in ("y","K"):
            cols["H2","P_"+a+"_"+y,0.]=average(q,1e4*(q["P_"+y]-q[a+"_"+y]))
    for name,v in zip(DAILY,(w@d/n).T):
        cols["H3" if name in DAILY[:len(COMPS)] else "H4",name,CONFIG["daily_hurdle_bp"]]=v
    for a,b in (("P","D"),("V","P")):
        cols["H4","high_"+a+"_"+b,0.]=average(high,.99*brier(high,b)-brier(high,a))
    rows=[]
    for (family,name,hurdle),v in cols.items():
        x,s=v[0],v[1:]
        valid=bool(np.isfinite(v).all() and np.std(s)>1e-12)
        p=(1+np.sum((s-x)>=(x-hurdle)))/(len(s)+1) if valid else 1.
        rows.append([length,family,name,hurdle,x,*basic(x,s),valid,p])
    families=sorted({r[1] for r in rows})
    joint=[max(r[-1] for r in rows if r[1]==f) for f in families]
    adjusted=holm(joint)
    for row in rows:
        pos=families.index(row[1])
        row.extend([joint[pos],adjusted[pos]])
    return rows


def risk(q,n,dd):
    k=q.end.to_numpy(int)-FIRST
    before=q.loss.to_numpy()
    after=q.P_loss.to_numpy()
    assert (k>=0).all() and (k<n).all() and np.isfinite(before+after).all()
    w=np.vstack([np.ones(len(k)),blocks(n,60)[:,k]])
    count=w.sum(1)
    count[count==0]=np.nan
    rates=(w@((after>=.05).astype(float)-(before>=.05)))/count
    tail=worst(after,w)-worst(before,w)
    tail[~np.isfinite(count)]=np.nan
    def upper(v):
        return 2*v[0]-np.quantile(v[1:],.05)
    union=int(((before>=.05)|(after>=.05)).sum())
    positive=q.y.clip(lower=0)
    ratio=np.minimum(positive,q.P_y.clip(lower=0)).sum()/positive.sum() if positive.sum()>0 else np.nan
    if (len(q)<100 or union<20 or not np.isfinite(rates+tail+ratio).all()
            or np.std(rates)<1e-12 or np.std(tail)<1e-12):
        gate="INCONCLUSIVE"
    elif upper(rates)>.01 or upper(tail)>.005 or dd>.01 or ratio<.8:
        gate="FAIL"
    else:
        gate="WITHIN_GUARD"
    return [len(q),union,(before>=.05).sum(),(after>=.05).sum(),rates[0],upper(rates),
            tail[0],upper(tail),dd,ratio,gate]

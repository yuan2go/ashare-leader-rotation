"""Single synchronized market-day resample for the three historical questions."""
from functools import lru_cache
from base46 import np,pd,FIRST,ORDERED,TRADERS
from stats import basic,worst

@lru_cache(maxsize=2)
def blocks(n,length):
    rng=np.random.default_rng(46)
    starts=rng.integers(0,n,(10000,(n+length-1)//length))
    w=np.empty((10000,n),dtype=np.uint16)
    for i in range(0,len(starts),250):
        days=((starts[i:i+250,:,None]+np.arange(length))%n).reshape(250,-1)[:,:n]
        w[i:i+250]=np.array([np.bincount(v,minlength=n) for v in days])
    assert (w.sum(1)==n).all()
    return w

def decomposition(e,a="V",groups=("code",),w=None):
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

def index(e,n):
    k=e.end.to_numpy(int)-FIRST
    assert (k>=0).all() and (k<n).all()
    return k

def holm(p):
    order=np.argsort(p)
    out=np.empty(len(p))
    out[order]=np.minimum(1,np.maximum.accumulate(np.asarray(p)[order]*np.arange(len(p),0,-1)))
    return out

def test(d,e,f,length):
    r=samples(d,e,f,length)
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
    after=np.where(e.V_act.eq("VETO"),0.,before)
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

COMPS=TRADERS[:-1]
TESTS=[k+"_"+a for k in ["order","side","units"] for a in COMPS]+["within_K","V_B","V_H","V_random","V_R44","V_R45"]
FAMILY=np.array([1]*6+[2]*4+[3]*5)
THRESHOLD=np.array([0.]*10+[.5]*5)

def matched(t,f,e):
    z=f.merge(t,on=["code","group","date","i","event"],validate="many_to_one")
    assert len(z)==len(f) and z.groupby("event").size().eq(4).all()
    z=z[z.matured>0].copy()
    z["offered"]=z.event.isin(e.code+"s"+e.i.astype(str))
    z["year"]=z.date.str[:4]
    z["hit"]=z["first"]!="NONE"
    z["actual_dn"]=z["first"].eq("DOWN").astype(int)
    z["prob"]=z.p_dn/(z.p_dn+z.p_up)
    z["order"]=(z.p_dn-z.actual_dn)**2+(z.p_up-z["first"].eq("UP"))**2+(z.p_none-(~z.hit))**2
    z["side"]=np.where(z.hit,(z.prob-z.actual_dn)**2,np.nan)
    z["units"]=((z.ek-z.K)*1e4)**2
    z["cover"]=(z.timely_hat-z.timely)**2
    z["depth"]=((z.depth_hat-z.down)*1e4)**2
    z["correct"]=np.array(ORDERED)[np.argmax(z[["p_dn","p_up","p_none"]].to_numpy(),axis=1)]==z["first"]
    z["right"]=np.where(z.hit,(z.prob>.5)==z.actual_dn,np.nan)
    return z

def samples(d,e,f,length):
    n=len(d)
    w=np.vstack([np.ones(n),blocks(n,length)])
    cols=[]
    for k,z in [("order",f),("side",f[f.hit]),("units",f[f.offered])]:
        rows=z.pivot(index=["event","end"],columns="arm",values=k).reset_index()
        assert rows[TRADERS].notna().all().all()
        ix=index(rows,n)
        wsum=lambda y:w@np.bincount(ix,weights=y,minlength=n)
        den=wsum(np.ones(len(ix)))
        den[den==0]=np.nan
        for a in COMPS:cols.append(wsum(.99*rows[a]-rows.V)/den)
    q=e.dropna(subset=["K"])
    cols.append(decomposition(q.assign(y=q.K),w=w[:,index(q,n)])[:,1])
    return np.column_stack([*cols,w@d/n])

def evaluate_scores(f):
    rows=[]
    for scope,t in [("all",f),("offer",f[f.offered]),("outside",f[~f.offered])]:
        for partition,r in [("total",t),*t.groupby("year"),
                *(("vol"+str(v),b) for v,b in t.groupby("bucket")),*t.groupby("group")]:
            for a,z in r.groupby("arm"):
                hit=z[z.hit]
                rows.append([scope,partition,a,len(z),len(hit),z.order.mean(),z.side.mean(),z.units.mean(),
                    z.cover.mean(),z.depth.mean(),z.correct.mean(),z.right.mean(),hit.actual_dn.mean(),
                    hit.prob.mean(),z.timely.mean(),z.timely_hat.mean(),z.K.mean(),z.ek.mean()])
    return rows
SCORE="scope partition arm n touched order side units cover depth accuracy directional down_share p_cond cover_rate p_cover K EK"

"""Single synchronized market-day resample for the four historical questions."""
from functools import lru_cache
from base47 import np,pd,FIRST
from stats import basic,worst

@lru_cache(maxsize=2)
def blocks(n,length):
    rng=np.random.default_rng(47)
    starts=rng.integers(0,n,(10000,(n+length-1)//length))
    w=np.empty((10000,n),dtype=np.uint16)
    for i in range(0,len(starts),250):
        days=((starts[i:i+250,:,None]+np.arange(length))%n).reshape(250,-1)[:,:n]
        w[i:i+250]=np.array([np.bincount(v,minlength=n) for v in days])
    assert (w.sum(1)==n).all()
    return w
def index(e,n):
    k=e.end.to_numpy(int)-FIRST
    assert (k>=0).all() and (k<n).all()
    return k

def holm(p):
    order=np.argsort(p)
    out=np.empty(len(p))
    out[order]=np.minimum(1,np.maximum.accumulate(np.asarray(p)[order]*np.arange(len(p),0,-1)))
    return out


TESTS="P_S_A P_S_K A_wait A_always K_wait K_always P_B P_Always P_S P_random V_P_A V_P_K V_P".split()
FAMILY=np.array([1]*2+[2]*4+[3]*4+[4]*3)
THRESHOLD=np.array([0.]*6+[.5]*4+[0.,0.,.5])
def matched(t,f):
    z=t.merge(f,on="event",validate="one_to_one")
    assert set(z.event)==set(t.loc[t.legal&t.i.ge(FIRST),"event"])
    return z[z.matured>0].copy()

def error(q,a,y):
    return ((q[a+"_"+y]-q["A" if y=="A" else "dK"])*1e4)**2

def test(d,e,f,length):
    n=len(d)
    w=np.vstack([np.ones(n),blocks(n,length)])
    def weighted(q,values):
        k=index(q,n)
        den=w@np.bincount(k,minlength=n)
        den[den==0]=np.nan
        return [(w@np.bincount(k,weights=v,minlength=n))/den for v in values]
    def mse(a,b):return weighted(f,[.99*error(f,b,y)-error(f,a,y) for y in ["A","K"]])
    q=e[e.legal]
    action=q.P_act.astype(float)
    benefit=weighted(q,[10000*(action-j)*y for y in (q.A,q.dK) for j in (0,1)])
    delta=w@d/n
    r=np.column_stack([*mse("P","S"),*benefit,delta[:,:4],*mse("V","P"),delta[:,4]])
    x,s=r[0],r[1:]
    p=(1+((s-x)>=(x-THRESHOLD)).sum(0))/10001
    ok=np.isfinite(r).all(0)&(np.std(s,axis=0)>1e-12)
    p[~ok]=1
    joint=np.array([max(p[FAMILY==i]) for i in range(1,5)])
    adj=holm(joint)
    return [[length,"H"+str(i),TESTS[j],THRESHOLD[j],x[j],*basic(x[j],s[:,j]),bool(ok[j]),
             p[j],joint[i-1],adj[i-1]] for j,i in enumerate(FAMILY)]

def risk(e,n,dd_gap):
    before=e.loss.to_numpy()
    after=np.where(e.P_act,e.early_loss,before)
    w=np.vstack([np.ones(len(e)),blocks(n,60)[:,index(e,n)]])
    den=w.sum(1);den[den==0]=np.nan
    dif=(w@((after>=.05).astype(float)-(before>=.05)))/den
    es=worst(after,w)-worst(before,w)
    upper=lambda z:2*z[0]-np.quantile(z[1:],.05)
    tail=int(((before>=.05)|(after>=.05)).sum())
    pos=e.y.clip(lower=0)
    retained=np.minimum(pos,(e.y+e.P_act*e.A).clip(lower=0)).sum()/pos.sum() if pos.sum()>0 else np.nan
    gate="INCONCLUSIVE" if (len(e)<100 or tail<20 or not np.isfinite(dif+es+retained).all()
        or np.std(dif)<1e-12 or np.std(es)<1e-12) else (
        "FAIL" if upper(dif)>.01 or upper(es)>.005 or dd_gap>.01 or retained<.8 else "WITHIN_GUARD")
    return [len(e),tail,(before>=.05).sum(),(after>=.05).sum(),dif[0],upper(dif),es[0],
            upper(es),dd_gap,retained,gate]

def scores(z):
    for a in ["S","P","V"]:
        yield [a,len(z),error(z,a,"A").mean(),error(z,a,"K").mean(),
               ((z[a+"_fav"]-(z.A>0))**2).mean(),((z[a+"_fall"]-z.timely)**2).mean(),
               z[a+"_act"].sum(),(z[a+"_act"]*z.A).mean()*1e4,(z[a+"_act"]*z.dK).mean()*1e4]
def effect(e,a):
    q=e[e.legal].copy()
    s=q[a+"_act"] if a!="B" else pd.Series(False,index=q.index)
    loss=q.early_loss.where(s,q.loss)
    return [a,len(e),len(q),s.sum(),(s&(q.A>0)).sum(),(s&(q.A<0)).sum(),
            (~s&(q.A>0)).sum(),(s*q.A).mean()*1e4,(s*q.dK).mean()*1e4,
            ((q.loss>=.05)&(loss<.05)).sum(),((q.loss<.05)&(loss>=.05)).sum(),
            q.loc[s,"A"].clip(lower=0).sum(),-q.loc[s,"A"].clip(upper=0).sum()]

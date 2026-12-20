"""Causal daily predictors and yearly group hold-outs, including a multinomial mixture for K."""
from base46 import (np,pd,D,MY,FIRST,TRADERS,ORDERED,CAL,OUT,TMP,check,dump,read,save,
                    Transform,gate,ridge,sigmoid,logistic,universe,panel)
from scipy.optimize import minimize
from scipy.special import log_softmax,softmax

PRICE=["carry3","persist3","lag3","recover3","lag_change"]
VOL=["eff_up","eff_dn","eff_change","absorb3","absorb_change","heavy_recover","heavy_carry"]
L=D+["priorHigh5"]
COLUMNS={"S":["sigma20","priorHigh5"],"L":L,"P":L+PRICE,"V":L+PRICE+VOL}

def avg(x,n):
    return pd.Series(x).rolling(n,min_periods=n).mean().to_numpy()
def change(x):
    a=avg(x,3)
    return avg(x,2)-np.r_[np.nan,np.nan,a[:-2]]
def ratio(x,y):
    return x/np.where(y>0,y,np.nan)

def factors(o,c,v):
    """Arrays indexed by market day and bar, quarantined and missing days already masked."""
    r=1e4*(c/o-1.)
    hist=pd.DataFrame(v).shift(1).rolling(20,min_periods=20).median().to_numpy()
    u=v/np.maximum(1.,hist)
    ok=np.isfinite(u).all(1)&np.isfinite(r).all(1)
    valid=np.isfinite(r).all(1)
    rows=np.arange(len(o))
    def impulse(sign):
        z=sign*r[:,:42]
        j=np.argmax(z,axis=1)
        good=(z[rows,j]>0)&valid
        anchor=o[rows,j]
        follow=c[rows[:,None],j[:,None]+np.arange(1,7)]
        scale=c[rows,j]-anchor
        frac=(follow[:,-1]-anchor)/np.where(good,scale,np.nan)
        if sign>0:
            keep=np.where(good,(follow>anchor[:,None]).mean(1),np.nan)
            return [avg(frac,3),avg(keep,3)]
        back=follow>=anchor[:,None]
        lag=np.where(good,np.where(back.any(1),1+back.argmax(1),7),np.nan)
        return [avg(lag,3),avg(1-frac,3),change(lag)]
    def rolling(x):return avg(np.where(ok,x.sum(1),np.nan),3)
    eff=[]
    for side in [1,-1]:
        mask=r*side>0
        eff.append(ratio(rolling(abs(r)*mask),rolling(u*mask)))
    diff=eff[0]-eff[1]
    down=r<0
    absorb=ratio((u*down).sum(1),u.sum(1))-ratio((abs(r)*down).sum(1),abs(r).sum(1))
    absorb[~ok]=np.nan
    output=[*impulse(1),*impulse(-1),*eff,diff-np.r_[[np.nan]*3,diff[:-3]],avg(absorb,3),change(absorb)]
    for sign,base in [(-1,o),(1,c)]:
        mask=(sign*r[:,:42]>0)&(u[:,:42]>=1.5)
        passed=c[:,6:]>=base[:,:42] if sign<0 else c[:,6:]>base[:,:42]
        output.append(ratio(rolling(mask&passed),rolling(mask)))
    return np.column_stack(output)

def signal(m):
    a=pd.DataFrame(m.daily,columns=D)
    a["priorHigh5"]=pd.Series(m.high).shift(1).rolling(5).sum()
    tape=np.load("r34/"+m.k+".npz")
    v=np.full_like(m.mc,np.nan)
    v[[m.idx[s] for s in tape["dt"]]]=tape["v"]
    o,c=[t.copy() for t in (m.mo,m.mc)]
    for x in (o,c,v):x[list(m.black)]=np.nan
    a[PRICE+VOL]=factors(o,c,v)
    return a

def multi(x,y):
    z=np.c_[np.ones(len(x)),x]
    def fun(theta):
        w=theta.reshape(-1,3)
        log=log_softmax(z@w,axis=1)
        grad=z.T@(np.exp(log)-y)/len(y)
        grad[1:]+=.1*w[1:]
        return -(log*y).sum()/len(y)+.05*(w[1:]**2).sum(),grad.ravel()
    r=minimize(fun,np.zeros(3*z.shape[1]),method="L-BFGS-B",jac=True,
               options={"maxiter":400,"gtol":1e-10,"ftol":1e-14})
    if np.max(abs(r.jac))>1e-6:raise RuntimeError(r.message)
    return r.x.reshape(-1,3)

def fit(x,t):
    tr=Transform(x)
    z=tr.apply(x)
    labels=np.column_stack([t["first"].eq(a) for a in ORDERED])
    assert labels.sum()==len(t)
    k=t.K.to_numpy()
    by=np.column_stack([ridge(z[g],k[g]) for g in labels.T])
    return {"scale":{k:v.tolist() for k,v in vars(tr).items()},
        "mix":multi(z,labels).tolist(),"units":by.tolist(),
        "timely":logistic(z,t.timely.to_numpy()).tolist(),"depth":ridge(z,t.down.to_numpy()).tolist(),
        "null":[*labels.mean(0).tolist(),k.mean(),t.timely.mean(),t.down.mean()]}

def predict(md,x):
    tr=Transform.__new__(Transform)
    for k,v in md["scale"].items():setattr(tr,k,np.array(v))
    z=np.c_[np.ones(len(x)),tr.apply(x)]
    p=softmax(z@md["mix"],axis=1)
    k=z@md["units"]
    out=pd.DataFrame(np.c_[p,k],columns="p_dn p_up p_none k_dn k_up k_none".split())
    out["ek"]=(p*k).sum(1)
    out["timely_hat"]=sigmoid(z@md["timely"]) if len(md["timely"])>1 else md["timely"][0]
    out["depth_hat"]=np.maximum(0,z@md["depth"])
    for col,v in zip("dn up none k timely depth".split(),md["null"]):out["null_"+col]=v
    return out

def rank(q,ev):
    a=np.full(len(q),np.nan);n=np.zeros(len(q),int);s=np.zeros(len(q),bool)
    for idx in q.groupby("code").indices.values():
        n[idx],a[idx],s[idx]=gate(q.i.to_numpy()[idx],ev[idx])
    return n,a,s

def folds(x,t,mode):
    weights={};fits=[];parts=[];choices=[]
    for year in range(2023,2027):
        cut=np.searchsorted(CAL,str(year))
        end=np.searchsorted(CAL,str(year+1))
        for g in sorted(t.group.unique()):
            a=t.code.ne(MY)&t.group.ne(g)&t.matured.gt(0)&t.matured.lt(cut)&t.end.lt(cut)
            train=t[a]
            counts=[int(train["first"].eq(v).sum()) for v in ORDERED]
            span=train.i.max()-train.i.min()+1
            ok=len(train)>=60 and span>=252 and min(counts)>=10
            b=t.group.eq(g)&t.i.ge(cut-252)&t.i.lt(end)
            q=t.loc[b,["code","group","date","i","event"]].reset_index(drop=True)
            now=q.i.ge(cut)
            edges=np.nanquantile(x.loc[a,"sigma20"],[1/3,2/3]) if len(train) else [np.nan]*2
            q["bucket"]=np.searchsorted(edges,x.loc[b,"sigma20"])+1
            assert x.loc[b,"sigma20"].notna().all()
            fits.append([year,g,cut,train.matured.max(),len(train),span,*counts,now.sum(),ok,*edges])
            choice=q.copy()
            for arm in TRADERS:
                choice[arm]=False
                if not ok:continue
                arr=x[COLUMNS[arm]].to_numpy()
                name=f"{year}-{g}-{arm}"
                md=fit(arr[a],train)
                weights[name]=md
                r=predict(md,arr[b])
                r["n"],r["pct"],r["veto"]=rank(q,r.ek.to_numpy())
                choice[arm]=r.veto
                r["model"]=name;r["arm"]=arm
                parts.append(pd.concat([q,r],axis=1)[now].copy())
            choices.append(choice[now].copy())
    pred=pd.concat(parts,ignore_index=True)
    d=pd.concat(choices,ignore_index=True)
    assert not d.event.duplicated().any() and set(d.event)==set(t[t.i>=FIRST].event)
    assert pred.groupby("event").arm.nunique().eq(4).all()
    save(TMP/(mode+"_forecast.csv.gz"),pred)
    save(TMP/(mode+"_choices.csv"),d)
    dump(TMP/(mode+"_weights.json"),weights)
    save(OUT/(mode+"_fits.csv"),fits,"year group cut matured n span down up none scored ready lower upper")
    print(mode,len(weights),"models",len(d),"candidates",len(pred),"predictions",flush=True)

def prepare(ms,t):
    assert t.equals(t.sort_values(["code","i"]))
    return pd.concat([signal(ms[k]).iloc[q.i] for k,q in t.groupby("code",sort=False)],ignore_index=True)

if __name__=="__main__":
    check()
    dump(OUT/"schema.json",COLUMNS)
    ms=universe()
    for mode in ("pool","raw"):
        t=read(TMP/(mode+"_targets.csv"))
        x=prepare(panel(ms,mode),t)
        save(TMP/(mode+"_features.csv.gz"),x)
        folds(x,t,mode)

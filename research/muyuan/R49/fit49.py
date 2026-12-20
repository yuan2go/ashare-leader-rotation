"""Rebuild pre-sale scores. Labels and predictors are kept in different frames."""
from base49 import (guard, C, MODELS, R47, OUT, TMP, MY, FIRST, CAL, read, save, dump, np,
                    pd, Book, Rules, lock, panel, universe, package, Transform, logistic, ridge, sigmoid)
from paths46 import outcome, FIELDS
from fit46 import L, PRICE, VOL, factors, ratio
from data43 import D

DAY=[c for c in L if c!="amt20"]
PATH=DAY+PRICE+["last6","balance","draw","direction"]
VOLUME=PATH+VOL+["u6","stall"]
COLS=dict(S=["sigma20"],D=DAY,P=PATH,V=VOLUME)


def features(m,cut=None):
    o,c=m.mo.copy(),m.mc.copy()
    v=np.full_like(c,np.nan)
    with np.load("r34/"+m.k+".npz") as tape:
        v[[m.idx[s] for s in tape["dt"]]]=tape["v"]
    for x in (o,c,v):
        x[list(m.black)]=np.nan
    if cut is not None:
        o,c,v=[x[:cut+1] for x in (o,c,v)]
    a=pd.DataFrame(m.daily[:len(v)],columns=D).drop(columns="amt20")
    a["priorHigh5"]=pd.Series(m.high[:len(v)]).shift().rolling(5).sum()
    a[PRICE+VOL]=factors(o,c,v)
    r=c/o-1
    u=v/np.maximum(1.,pd.DataFrame(v).shift().rolling(20).median().to_numpy())
    a["last6"]=c[:,-1]/o[:,-6]-1
    a["balance"]=np.sign(r).mean(1)
    a["draw"]=c[:,-1]/c.max(1)-1
    a["direction"]=ratio(r.sum(1),abs(r).sum(1))
    a["u6"]=u[:,-6:].mean(1)
    a["stall"]=np.where(np.isfinite(r+u).all(1),((u>=1.5)&(r<=0)).mean(1),np.nan)
    assert set(a)==set(VOLUME)
    return a[VOLUME]


def labels(ms,mode):
    rows=[]
    for k,m in ms.items():
        h=Book("H_R",Rules())
        for i in range(m.start,m.end+1):
            h.day(m,i)
            if not m.high[i]:
                continue
            e=lock(m,h,i,k+"s"+str(i))
            row=outcome(m,h,e) if e.D>=m.min0 else [
                e.key,"UNKNOWN_MINUTE",np.nan,np.nan,False,None,False,np.nan,np.nan,np.nan]
            good=row[1] in ("MATURE","ZERO") and np.isfinite(row[7])
            if not good:
                row[2]=row[3]=row[7]=np.nan
            rows.append([k,m.g,i,CAL[i],e.T,e.T+1 if good else -1,*row])
    t=pd.DataFrame(rows,columns=["code","group","i","date","end","matured",*FIELDS])
    _,tab=package(R47/"report",mode,"predictions")
    ref=tab("targets").set_index("event")
    assert set(ref.index)==set(t.event)
    ref=ref.loc[t.event]
    assert ref.status.tolist()==t.status.tolist()
    for col in ("loss","y","K","end"):
        np.testing.assert_allclose(t[col],ref[col],atol=1e-10,equal_nan=True)
    save(TMP/(mode+"_targets.csv"),t)
    return t


def fit(x,loss):
    tr=Transform(x)
    z=tr.apply(x)
    return dict(scale={k:v.tolist() for k,v in vars(tr).items()},
                logit=logistic(z,(loss>=C["severe"]).astype(float)).tolist(),
                ridge=ridge(z,loss).tolist())


def predict(model,x):
    tr=Transform.__new__(Transform)
    for k,v in model["scale"].items():
        setattr(tr,k,np.asarray(v))
    z=np.c_[np.ones(len(x)),tr.apply(x)]
    return sigmoid(z@model["logit"]),z@model["ridge"]


def size(rank,n):
    if n<C["min_rank"] or not np.isfinite(rank):
        return 50
    return 0 if rank>=C["skip_at"] else 25 if rank>=C["reduce_at"] else 50


def rank_history(days,p):
    n=np.zeros(len(p),int)
    rank=np.full(len(p),np.nan)
    for i,s in enumerate(p):
        past=p[np.searchsorted(days,days[i]-C["window"]):i]
        past=past[np.isfinite(past)]
        n[i]=len(past)
        if len(past) and np.isfinite(s):
            rank[i]=((past<s).sum()+.5*(past==s).sum())/len(past)
    return n,rank


def folds(t,features_by_code,mode):
    x=pd.concat([features_by_code[k].iloc[v.i] for k,v in t.groupby("code",sort=False)],
                ignore_index=True)
    assert t.code.is_monotonic_increasing and len(x)==len(t)
    save(TMP/(mode+"_features.csv.gz"),x)
    scores,counts,weights=[],[],{}
    for year in range(2023,2027):
        cut,end=np.searchsorted(CAL,[str(year),str(year+1)])
        for g in sorted(t.group.unique()):
            use=t.code.ne(MY)&t.group.ne(g)&t.matured.between(1,cut-1)
            train=t[use]
            n=len(train)
            span=train.i.max()-train.i.min()+1
            tail=int(train.loss.ge(C["severe"]).sum())
            ready=n>=60 and span>=252 and min(tail,n-tail)>=10
            assert train.code.ne(MY).all() and train.group.ne(g).all() and train.end.lt(cut-1).all()
            ix=t.group.eq(g)&t.i.between(cut-C["window"],end-1)
            q=t.loc[ix,["code","group","i","event","date"]].copy().reset_index(drop=True)
            q["null"]=tail/n if n else np.nan
            q["ready"]=ready
            f=x[ix].reset_index(drop=True)
            q["pattern"]=np.select([f.u6.isna()|f.last6.isna(),f.u6<1.5,f.last6>0],
                                   ["MISSING","NORMAL","HEAVY_UP"],"HEAVY_STALL")
            for a in MODELS:
                key=f"{year}-{g}-{a}"
                cols=COLS[a]
                if ready:
                    weights[key]=fit(x.loc[use,cols].values,train.loss.values)
                    p,l=predict(weights[key],f[cols].values)
                else:
                    p=l=np.full(len(q),np.nan)
                num=np.zeros(len(q),int)
                rank=np.full(len(q),np.nan)
                for ids in q.groupby("code").indices.values():
                    num[ids],rank[ids]=rank_history(q.i.values[ids],p[ids])
                q[a+"_prob"]=p
                q[a+"_loss_hat"]=l
                q[a+"_n"]=num
                q[a+"_rank"]=rank
                q[a+"_size"]=[size(r,b) for r,b in zip(rank,num)]
            q["P25_size"]=q.P_size.clip(lower=25)
            current=q[q.i>=cut]
            scores.append(current)
            counts.append([year,g,cut,train.matured.max(),n,span,tail,ready,len(current)])
    pred=pd.concat(scores,ignore_index=True)
    assert set(pred.event)==set(t[t.i>=FIRST].event) and pred.event.is_unique
    save(TMP/(mode+"_scores.csv"),pred)
    dump(TMP/(mode+"_weights.json"),weights)
    save(OUT/(mode+"_fits.csv"),counts,"year group cut latest n span severe ready scored")
    print(mode,len(t),len(pred),len(weights),pred.ready.sum(),flush=True)


if __name__=="__main__":
    guard(True)
    stocks=universe()
    frames={k:features(m) for k,m in stocks.items()}
    dump(OUT/"schema.json",COLS)
    for mode in ("pool","raw"):
        folds(labels(panel(stocks,mode),mode),frames,mode)

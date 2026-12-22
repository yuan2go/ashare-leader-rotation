"""R54 restricted diagnostics only. Never issue a formal verdict here."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from audit import AMT, BUCKETS, CAL, END, LOCK, MY, POOL, START, digest, save

BASE = ("r1 r5 r10 r20 sigma floor clv money cap m m5 breadth idx300 idx500 "
        "prior e w sync sd5 amplitude turnover pv L S small medium extra").split()
MINUTE = [f"p{i}" for i in range(193)] + ["A"]
DEV = int(CAL.searchsorted(START)-1)
LIMIT = CAL.get_loc(END)
CASES = ("main","whole_day","delay","minute")


def atom(x):
    """Index is a single stock's full calendar. Units cancel in ratios."""
    t=x[AMT].sum(axis=1,min_count=8)
    g={b:x[f"buy_{b}_amount"]+x[f"sell_{b}_amount"] for b in BUCKETS}
    n={b:x[f"buy_{b}_amount"]-x[f"sell_{b}_amount"] for b in BUCKETS}
    large=n["elg"]+n["lg"]
    valid=x.eligible.eq(True)&(g["lg"]>0)&(g["elg"]>0)&(t>0)
    z=n["elg"]-g["elg"]/(g["elg"]+g["lg"])*large
    a=pd.DataFrame(dict(L=large,S=-n["sm"],small=g["sm"],medium=g["md"],extra=g["elg"],Z=z))
    return a.div(t,axis=0).where(valid,axis=0)


def rolling(a,lag,offset):
    assert lag>=1 and 21<=offset<=60
    q=a.rolling(20,min_periods=15).mean().shift(lag)
    # Count back on the series of past eligible observations. Never use a future wrap.
    z=q.Z.dropna()
    q["fake"]=z.shift(offset).reindex(q.index)
    return q


def prepare(ev,out):
    src=ev/"R53-diagnostic/features.parquet"
    checks=json.loads((out/"inputs.lock").read_bytes())
    assert digest(src)==checks["features"]==LOCK
    for name,sha in checks["files"].items():
        assert digest(out/name)==sha
    x=pd.read_parquet(out/"governed.parquet")
    orig=pd.read_parquet(src,columns=["layer","code","i","close","risk","sector","industry"]+BASE[:18]+MINUTE)
    assert not orig.duplicated(["layer","code","i"]).any()
    assert set(orig.layer)=={"FIXED_ONLY","REVISED_PROXY"}
    orig=orig[orig.i>=CAL.searchsorted("2016-01-01")].copy()
    daygap=x.gap.unstack().drop(columns=MY).eq(True).any(axis=1).reindex(CAL,fill_value=False)
    rng=np.random.default_rng(5401)
    data=[]
    audit={}
    for code in POOL:
        a=x.xs(code,level="code").reindex(CAL)
        # Recheck adjusted price alignment against the sealed study, including quarantines.
        c=a.c*a.f
        old=orig[(orig.code==code)&(orig.layer=="REVISED_PROXY")]
        assert np.allclose(c.iloc[old.i],old.close,equal_nan=True)
        r=np.log(c).diff()
        assert np.allclose(r.rolling(20).std().iloc[old.i[old.risk]],old.loc[old.risk,"sigma"],atol=1e-10)
        u=a.turnover_rate_f
        fixed=pd.DataFrame(dict(sd5=r.rolling(5).std(), amplitude=(a.h-a.l)/a.c,
                                turnover=u,pv=-c.rolling(20).corr(u)))
        z=atom(a)
        offset=int(rng.integers(21,61))
        bad=daygap | a.gap.eq(True)
        for kind,feat,lag in [("main",z,1),("whole_day",z.where(~bad,axis=0),1),("delay",z,2)]:
            q=rolling(feat,lag,offset)
            q.index=np.arange(len(CAL))
            for key in fixed:
                q[key]=fixed[key].to_numpy()
            q["code"],q["case"],q["i"]=code,kind,q.index
            data.append(q.reset_index(drop=True))
        audit[code]=[int(z.Z.count()),offset]
    data=pd.concat(data,ignore_index=True)
    dev=data[(data.case=="main") & (data.i<=DEV)&(data.code!=MY)].dropna()
    mat=np.c_[np.ones(len(dev)),dev[["L","S","small","medium","extra"]]]
    assert np.linalg.matrix_rank(np.c_[mat,dev.Z])>np.linalg.matrix_rank(mat)
    data.to_parquet(out/"extras.parquet",index=False)
    save(out/"features.lock",dict(inputs=digest(out/"inputs.lock"),extra=digest(out/"extras.parquet"),
                                  valid_and_lags=audit,dev_rank_check=len(dev)))


def load(ev,out,dev):
    info=json.loads((out/"features.lock").read_bytes())
    assert digest(out/"inputs.lock")==info["inputs"] and digest(out/"extras.parquet")==info["extra"]
    src=ev/"R53-diagnostic/features.parquet"
    assert digest(src)==LOCK
    f=pd.read_parquet(src,columns=["layer","code","i","close","risk","sector","industry"]+BASE[:18]+MINUTE)
    a=pd.read_parquet(out/"extras.parquet")
    if dev:
        f,a=f[f.i<=DEV],a[a.i<=DEV]
    return f,a


def labels(g,through):
    """Never read a close past the specified information boundary."""
    rows=[]
    for code,sub in g[g.i<=through].groupby("code"):
        stop=min(through,LIMIT) if code!=MY else through
        c=sub.set_index("i").close.reindex(range(stop+1)).to_numpy()
        t=sub.loc[sub.risk,"i"].to_numpy()
        b=.75*np.sqrt(10)*sub.loc[sub.risk,"sigma"].to_numpy()
        mature=t+11<=stop
        hit=np.full(len(t),np.nan)
        ix=np.flatnonzero(mature)
        v=np.log(c[t[ix,None]+np.arange(1,11)]/c[t[ix],None])
        ok=np.isfinite(v).all(axis=1)
        test=(v[:,-1]>=b[ix]/2)&(np.minimum(v[:,1:],v[:,:-1]).max(axis=1)>=b[ix])
        hit[ix[ok]]=test[ok]
        rows.append(pd.DataFrame(dict(i=t,code=code,y=hit,
            status=np.where(~mature,"PENDING",np.where(np.isnan(hit),"UNKNOWN","READY")))))
    return pd.concat(rows,ignore_index=True)


def logistic(train,y,test):
    mu,sd=train.mean(0),train.std(0)
    sd[sd<1e-14]=1.
    def matrix(a):
        return np.column_stack([np.ones(len(a)),np.clip((a-mu)/sd,-5,5)])
    x=matrix(train)
    w=np.zeros(x.shape[1])
    penalty=np.full(len(w),.1)
    penalty[0]=0
    for _ in range(80):
        p=1/(1+np.exp(-np.clip(x@w,-700,700)))
        grad=x.T@(p-y)/len(x)+penalty*w
        if np.max(np.abs(grad))<1e-9:
            break
        hess=(x.T*(p*(1-p)))@x/len(x)+np.diag(penalty)
        w-=np.linalg.solve(hess,grad)
    else:
        raise ArithmeticError("no convergence")
    return 1/(1+np.exp(-np.clip(matrix(test)@w,-700,700)))


def exclude(tr,history,sector,code):
    blocked=set(history.loc[history.sector==sector,"code"])|{code,MY}
    return tr[~tr.code.isin(blocked)&tr.sector.notna()&tr.sector.ne(sector)]


def train(ev,out,phase):
    dev=phase=="dev"
    if not dev:
        seal(out,"dev")
        assert json.loads((out/"power.lock").read_bytes())==[digest(out/"dev.lock"),digest(out/"power.json")]
    f,a=load(ev,out,dev)
    years=list(range(2020,2023) if dev else range(2023,2027))
    folds,records,coverage=[],[],[]
    for layer,full in f.groupby("layer"):
        risk=full.loc[full.risk].copy()
        risk["year"]=CAL[risk.i].year
        targets={}
        for yr in years:
            cut=CAL.searchsorted(pd.Timestamp(yr,1,1))
            targets[yr]=labels(full[full.code!=MY],cut-1)
        for case in CASES:
            cols=BASE+(MINUTE if case=="minute" else [])
            table=a[a.case==("main" if case=="minute" else case)].drop(columns="case")
            frame=risk.merge(table,on=["code","i"],how="left",validate="one_to_one")
            ok=np.isfinite(frame[cols+["Z","fake"]]).all(axis=1)&frame.sector.notna()&frame.industry.notna()
            for my in [False,True]:
                subset=frame.year.isin(years)&(frame.code.eq(MY)==my)
                coverage.append([layer,case,my,int(subset.sum()),int((subset&ok).sum())])
            use=frame[ok]
            for yr in years:
                cut=CAL.searchsorted(pd.Timestamp(yr,1,1))
                hist=full[(full.i<cut)&(full.code!=MY)]
                tr=use[use.i+11<cut].merge(targets[yr],on=["code","i"],validate="one_to_one").dropna(subset=["y"])
                for (sector,code),sub in use[use.year==yr].groupby(["sector","code"]):
                    tx=exclude(tr,hist,sector,code)
                    assert (tx.i+11<cut).all() and not tx.code.isin([MY,code]).any()
                    n,yes=len(tx),int(tx.y.sum())
                    enough=n>=1000 and min(yes,n-yes)>=50
                    folds.append([layer,case,yr,sector,code,n,yes,len(sub),enough])
                    if not enough:
                        continue
                    rows=sub[["code","i","sector","industry","year","sync"]].copy()
                    rows["layer"],rows["case"]=layer,case
                    for key,extra in [("base",[]),("plus",["Z"]),("placebo",["fake"])]:
                        rows[key]=logistic(tx[cols+extra].to_numpy(float),tx.y.to_numpy(float),
                                           sub[cols+extra].to_numpy(float))
                    records.append(rows)
            print(layer,case,len(records),flush=True)
    pred=pd.concat(records,ignore_index=True)
    assert not pred.duplicated(["layer","case","code","i"]).any()
    pred.to_parquet(out/(phase+".parquet"),index=False)
    pd.DataFrame(folds,columns="layer case year sector code train positive test eligible".split()).to_csv(
        out/(phase+"_folds.csv"),index=False)
    save(out/(phase+".lock"),dict(inputs=digest(out/"features.lock"),pred=digest(out/(phase+".parquet")),
                                  folds=digest(out/(phase+"_folds.csv")),coverage=coverage))


def seal(out,phase):
    info=json.loads((out/(phase+".lock")).read_bytes())
    assert info["inputs"]==digest(out/"features.lock") and info["pred"]==digest(out/(phase+".parquet"))
    assert info["folds"]==digest(out/(phase+"_folds.csv"))
    return info


if __name__=="__main__":
    stage,ev,out=sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3])
    if not __debug__:
        raise RuntimeError("Assertions required")
    if stage=="prepare":
        assert not (out/"features.lock").exists()
        prepare(ev,out)
    else:
        assert stage in ("dev","eval") and not (out/(stage+".lock")).exists()
        train(ev,out,stage)

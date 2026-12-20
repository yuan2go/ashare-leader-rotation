"""Post-selection check. Never generate a trade or alter the predeclared policy."""
import tarfile
from base46 import (pd,np,CAL,MY,read,save,check,universe,TMP,OUT,dump)
from fit46 import avg,ratio,prepare,fit,predict,L
from stats46 import matched,evaluate_scores,SCORE
SPECS={"L":L,"count":L+["C"],"as_is":L+["A"],"volume":L+["C","R"],"lagged":L+["C","Q"]}

def breakdown(m):
    tape=np.load("r34/"+m.k+".npz")
    v=np.full_like(m.mc,np.nan)
    v[[m.idx[s] for s in tape["dt"]]]=tape["v"]
    r=1e4*(m.mc/m.mo-1)
    for x in (r,v):x[list(m.black)]=np.nan
    u=v/np.maximum(1,pd.DataFrame(v).shift().rolling(20).median().to_numpy())
    lag=np.full_like(u,np.nan)
    lag[5:]=u[:-5]
    neg=r<0
    price=ratio((neg*abs(r)).sum(1),abs(r).sum(1))
    base=neg.mean(1)
    take=lambda a:ratio((neg*a).sum(1),a.sum(1))
    A=avg(take(u)-price,3)
    C=avg(base-price,3)
    Q=avg(take(lag)-base,3)
    valid=np.isfinite(A+C+Q)
    return np.where(valid[:,None],np.c_[A,C,A-C,Q],np.nan)

def explain(z):
    rows=[]
    for scope,q in [("all",z),("B",z[z.offered])]:
        for name,g in [("peers",q[q.code!=MY]),*q.groupby("group")]:
            for key in ["A","C","R","Q"]:
                a=g.dropna(subset=[key])
                b=a[[key,"actual_dn","K","timely"]]
                x=b-a.groupby(["code","year","bucket"])[b.columns.tolist()].transform("mean")
                rows.append([scope,name,key,len(g),len(b),*x.corr().iloc[0,1:]])
    save(OUT/"components.csv",rows,"scope group feature n valid corr_dn corr_K corr_cover")

def main():
    check()
    ms=universe()
    t=read(TMP/"pool_targets.csv")
    x=prepare(ms,t)
    x[["A","C","R","Q"]]=np.vstack([breakdown(ms[k])[q.i] for k,q in t.groupby("code")])
    ok=x.A.notna()
    np.testing.assert_allclose(x.A[ok],x.absorb3[ok],atol=1e-11)
    np.testing.assert_allclose(x.A[ok],x.C[ok]+x.R[ok],atol=1e-11)
    weights={};parts=[]
    for a in read(OUT/"pool_fits.csv").itertuples():
        train=t.code.ne(MY)&t.group.ne(a.group)&t.matured.gt(0)&t.matured.lt(a.cut)&t.end.lt(a.cut)
        b=t.date.str.startswith(str(a.year))&t.group.eq(a.group)
        assert train.sum()==a.n and a.ready
        q=t.loc[b,["code","group","date","i","event"]].reset_index(drop=True)
        q["bucket"]=np.searchsorted(np.quantile(x.loc[train,"sigma20"],[1/3,2/3]),x.loc[b,"sigma20"])+1
        for name,cols in SPECS.items():
            md=fit(x.loc[train,cols].to_numpy(),t[train])
            weights[str(a.year)+"-"+a.group+"-"+name]=md
            y=predict(md,x.loc[b,cols].to_numpy())
            y["arm"]=name
            parts.append(pd.concat([q,y],axis=1))
    pred=pd.concat(parts,ignore_index=True)
    primary=read(TMP/"pool_forecast.csv.gz")
    for k in ["ek","p_dn","p_up","p_none","depth_hat","timely_hat"]:
        np.testing.assert_allclose(pred[pred.arm=="L"][k],primary[primary.arm=="L"][k],atol=1.e-10)
    # matched() validates four arms at a time. Reuse it without changing the frozen verifier.
    e=read(TMP/"pool_base"/"events.csv")
    t[["A","C","R","Q"]]=x[["A","C","R","Q"]]
    z=matched(t,pred[pred.arm!="lagged"],e)
    zz=matched(t,pred[pred.arm!="volume"],e)
    z=pd.concat([z,zz[zz.arm=="lagged"]],ignore_index=True)
    explain(z[z.arm=="L"])
    results=[]
    for sample in ["peers","MY"]:
        sub=z[(z.code==MY)==(sample=="MY")]
        results.extend([sample,*r] for r in evaluate_scores(sub))
    save(OUT/"ablation.csv",results,"sample "+SCORE)
    import json
    with tarfile.open(OUT/"ablation.tar.xz","w:xz",preset=4) as tar:
        from bundle46 import add
        add(tar,"weights.json",json.dumps(weights,ensure_ascii=False,allow_nan=False).encode())
        add(tar,"forecast.csv",pred)
    print("Diagnostic only",len(pred),"forecasts",len(weights),"fits")

if __name__=="__main__":main()

"""Post-summary falsification only. No orders. Reuse the exact training rows of Level."""
from base45 import (OUT,TMP,D,MY,np,pd,read,save,json,universe,panel,check,dump)
from models import prepare,Transform,ridge
from bridge45 import correlation

def fit(x,t):
    tr=Transform(x)
    z=tr.apply(x)
    params={}
    for k in ("up","down"):
        ok=t[k].notna().to_numpy()
        params[k]=ridge(z[ok],t[k].to_numpy()[ok]).tolist()
    fit={"scale":{k:v.tolist() for k,v in vars(tr).items()},"coef":params}
    return fit

def calculate(ms,mode):
    t=read(TMP/(mode+"_targets.csv"))
    x=prepare(ms,t)[0][:,[D.index("sigma20")]]
    f=read(TMP/(mode+"_forecasts.csv.gz"))
    rows=[];weights={}
    for a in read(OUT/(mode+"_fits.csv")).itertuples():
        train=(t.group!=a.group)&(t.code!=MY)&(t.matured>0)&(t.matured<a.cutoff)&(t.end<a.cutoff)
        test=(t.group==a.group)&t.date.str.startswith(str(a.year))
        assert train.sum()==a.n and test.sum()==a.forecast_rows
        md=fit(x[train],t[train])
        weights[str(a.year)+"-"+a.group]=md
        v=Transform.__new__(Transform)
        for k,w in md["scale"].items():setattr(v,k,np.asarray(w))
        z=np.c_[np.ones(test.sum()),v.apply(x[test])]
        pred=t[test][["event"]].copy()
        for k,b in md["coef"].items():pred[k]=np.maximum(0,z@b)
        rows.append(pred)
    dump(OUT/(mode+"_sigma_models.json"),weights)
    sig=pd.concat(rows).sort_index()
    assert sig.event.is_unique and set(sig.event)==set(f.event)
    save(OUT/(mode+"_sigma.csv"),sig)

def compare(t,f,e,sig,mode):
    data=t[t.event.isin(sig.event)].set_index("event")
    data["offered"]=data.index.isin(e.code+"s"+e.i.astype(str))
    data["year"]=data.date.str[:4]
    for name,rows in f.groupby("arm"):
        z=rows.set_index("event")
        for k in ["up","down"]:
            data[name+k]=z[k];data["mean"+k]=z["null_"+k]
    for k in ["up","down"]:data["sigma"+k]=sig.set_index("event")[k]
    data=data.dropna(subset=["up","down"]).copy()
    models=["mean","sigma","Level","D","DP","DPV"]
    for a in ["",*models]:
        data[a+"span"]=data[a+"down"]+data[a+"up"]
        data[a+"skew"]=data[a+"down"]-data[a+"up"]
    results=[]
    for sample in ("peers","MY"):
        d=data[(data.code==MY)==(sample=="MY")]
        for scope,sub in [("high",d),("offered",d[d.offered])]:
            for year,r in [("all",sub),*sub.groupby("year")]:
                for k in ["down","up","span","skew"]:
                    loss={a:np.mean((r[a+k]-r[k])**2) for a in models}
                    for a in models:
                        results.append([mode,sample,scope,year,k,a,len(r),loss[a],1-loss[a]/loss["mean"],
                                     1-loss[a]/loss["sigma"],correlation(r,a+k,k,["code"])])
    return results

if __name__=="__main__":
    check()
    ms=universe()
    rows=[]
    for mode in ("pool","raw"):
        calculate(panel(ms,mode),mode)
        rows.extend(compare(read(TMP/(mode+"_targets.csv")),read(TMP/(mode+"_forecasts.csv.gz")),
                            read(TMP/(mode+"_base")/"decisions.csv"),read(OUT/(mode+"_sigma.csv")),mode))
    save(OUT/"volatility.csv",rows,"mode sample population year target model n mse vs_mean vs_sigma within_stock")
    print(len(rows),"diagnostic rows")

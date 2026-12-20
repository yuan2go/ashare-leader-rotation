"""All arms on the same tape. Every score and exposure survives reporting."""
from collections import defaultdict
from base45 import (read,save,OUT,TMP,MY,MODELS,TRADERS,FIRST,CAL,SCENES,ARMS,np,pd,check)
from stats import classify,mdd,growth,SCHEMA as R44
from inference import test,errors,risk,decomposition

def join(f,t):
    a=f.merge(t,on=["event","code","i"],validate="many_to_one",suffixes=("","_actual"))
    assert len(a)==len(f) and not a.duplicated(["arm","event"]).any()
    return a.dropna(subset=["y","loss_actual"])

def evaluate_prediction(f,e):
    # All rows and the pre-decision opportunity subset use the same H_R targets.
    # Scores for actual continuous B holdings are accounted for separately in classify().
    out=[]
    b=set(zip(e.code,e.i))
    for arm,q in f.groupby("arm"):
        q=q.copy()
        q["offer"]=[v in b for v in zip(q.code,q.i)]
        q["win"]=(q.y>0).astype(float)
        q["tail"]=(q.loss_actual>=.05).astype(float)
        q["year"]=q.date.str[:4]
        for pop,a in (("high",q),("offered",q[q.offer])):
            for year,t in [("all",a),*a.groupby("year")]:
                for x,y,z in [("ev","y","ev"),("direct","y","ev"),("p","win","p"),("severe","tail","severe"),
                              ("up","up_actual","up"),("down","down_actual","down")]:
                    r=t.dropna(subset=[x,y,"null_"+z])
                    if r.empty:continue
                    loss=(r[x]-r[y])**2
                    ref=(r["null_"+z]-r[y])**2
                    u=r[x]
                    lo,hi=u.quantile([.25,.75])
                    out.append([pop,year,arm,x,len(r),u.mean(),r[y].mean(),loss.mean(),ref.mean(),
                          1-loss.mean()/ref.mean() if ref.mean()>0 else np.nan,
                          r[y][u<=lo].mean(),r[y][u>=hi].mean()])
    return out

def diff(v,r):
    return np.column_stack([growth(v["D"])-growth(v["B"]),growth(v["D"])-growth(v["H_R"]),
          growth(v["D"])-growth(r).mean(1),growth(v["DPV"])-growth(v["D"]),
          growth(v["DPV"])-growth(v["DP"])])*1e4

def evaluate(mode,scene,rows,f):
    h=TMP/(mode+"_"+scene)
    events=read(h/"events.csv")
    l=read(h/"ledger.csv.gz")
    keys=sorted(set(l.code)-{MY})
    groups=events.set_index("code").group.to_dict()
    stock={k:d.pivot(index="i",columns="arm",values="nav") for k,d in l.groupby("code")}
    paths={k:np.load(h/"mc"/(k+".npy"),mmap_mode="r") for k in stock}
    for (k,a),b in l.groupby(["code","arm"]):
        end=b.iloc[-1]
        rows["accounts"].append([mode,scene,k,groups[k],a,end.shares,end.reserve+end.fresh+end.sale,end.nav,
              end.nav/400000-1,mdd(np.r_[400000,b.nav]),end.fees,end.tax,end.uncertain])
    for sample,subset in [("peers",keys),("MY",[MY])]:
        tag=[mode,scene,sample]
        e=events[events.code.isin(subset)].copy()
        q=e.dropna(subset=["y","loss"]).copy()
        q["year"]=q.date.str[:4]
        z=sum(stock[k] for k in subset)
        v={a:z[a].loc[FIRST-1:].to_numpy() for a in ARMS}
        rand=sum(paths[k] for k in subset)
        d=diff(v,rand)
        n=len(d)
        years=np.array([s[:4] for s in CAL[FIRST:FIRST+n]])
        np.save(h/(sample+"_mc.npy"),rand)
        save(h/(sample+"_daily.csv"),np.c_[np.arange(FIRST,FIRST+n),d,growth(rand).mean(1)],
             "i "+DIFF+" mean_random_log")
        with np.load(h/"draws.npz") as quota:
            skips=sum(quota[k].sum(1) for k in subset)
        rows["stress"].append([*tag,n,*d.mean(0),len(e),e.D_act.eq("VETO").sum(),skips.mean(),
                          *np.quantile(skips,[.05,.95]),np.mean(rand[-1]<v["D"][-1]-1e-6)])
        for a in ARMS:
            rows["summary"].append([*tag,a,len(subset),v[a][-1],v[a][-1]/(400000*len(subset))-1,
                mdd(np.r_[400000*len(subset),z[a]]),v[a][-1]/v[a][0]-1,mdd(v[a]),
                1e4*(growth(v[a])-growth(v["B"])).mean(),1e4*(growth(v[a])-growth(v["H_R"])).mean()])
        for a in ["R44",*TRADERS]:
            res=classify(e,a)
            rows["opportunity"].append([*tag,a,*res,res[11]-res[12]])
        if scene!="base":continue
        sub=f[f.code.isin(subset)]
        for r in evaluate_prediction(sub,e):rows["scores"].append([*tag,*r])
        err=errors(sub)
        for L in (60,20,120):
            rows["tests"].extend([*tag,*r] for r in test(d,q,err,L))
        rows["risk"].append([*tag,*risk(q,n,mdd(v["D"])-mdd(v["B"]))])
        for year in sorted(set(years)):
            b=years==year
            yy=e[e.date.str.startswith(year)]
            rows["years"].append([*tag,year,b.sum(),*d[b].mean(0),len(yy),yy.D_act.eq("VETO").sum()])
        for a in ["R44",*TRADERS]:
            for by in (["code"],["code","year"],["group"]):
                mixed=q.groupby(by)[a+"_act"].transform("nunique").gt(1)
                r=decomposition(q,a,by)[0]
                rows["selection"].append([*tag,a,"+".join(by),len(q),mixed.sum(),*r,
                    r[2]+q[a+"_act"].eq("VETO").mean()*q.y.mean()*1e4])
        for k,kk in e.groupby("code"):
            for a in ["R44",*TRADERS]:
                rows["stocks"].append([*tag,k,a,*classify(kk,a),
                    1e4*growth(stock[k][a].loc[FIRST-1:].values/stock[k].B.loc[FIRST-1:].values).mean()])
        if sample=="MY":continue
        def subdiff(kept):
            vv={a:sum(stock[k][a].loc[FIRST-1:].values for k in kept) for a in ARMS}
            return diff(vv,sum(paths[k] for k in kept)).mean(0)
        for g in sorted({groups[k] for k in subset}):
            members=[k for k in subset if groups[k]==g]
            gg=e[e.code.isin(members)]
            rows["groups"].append([*tag,g,len(members),*subdiff(members),*classify(gg,"D")[:9]])
        for rem in sorted({groups[k] for k in subset})+subset:
            kept=[k for k in subset if rem not in (k,groups[k])]
            if kept:rows["remove"].append([*tag,rem,*subdiff(kept)])

DIFF="bp_B bp_H bp_random bp_DPV_D bp_DPV_DP"
SCHEMA={**R44,
    "opportunity":R44["opportunity"]+" net_bp",
    "stocks":"code "+R44["opportunity"]+" bp_B",
    "selection":"arm stratification n mixed net_bp within_bp allocation_bp relative_between_bp",
    "stress":"sessions "+DIFF+" intents skip random_skip_mean skip_p05 skip_p95 share_beating_draws",
    "groups":"group stocks "+DIFF+" intents mature skip bad bad_saved good good_missed severe severe_left",
    "remove":"excluded "+DIFF,
    "years":"year sessions "+DIFF+" intents skip",
    "scores":"population year arm head n predicted observed mse null_mse skill actual_low actual_high",
    "risk":"mature n_tail severe_delta upper95 worst10_delta upper95_worst10 mdd_delta gate",
    "tests":"block family contrast hurdle observed lo hi identified p joint_p adjusted_p"}

if __name__=="__main__":
    check()
    rows=defaultdict(list)
    for mode in ["pool","raw"]:
        f=join(read(TMP/(mode+"_forecasts.csv.gz")),read(TMP/(mode+"_targets.csv")))
        for scene in SCENES:
            evaluate(mode,scene,rows,f)
            print(mode,scene,"statistics ready",flush=True)
    for name,table in rows.items():
        save(OUT/(name+".csv"),table,"mode scene "+("" if name=="accounts" else "sample ")+SCHEMA[name])

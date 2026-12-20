"""All arms on the same tape. Every score and exposure survives reporting."""
from collections import defaultdict
from base47 import (read,save,OUT,TMP,MY,TRADERS,FIRST,CAL,SCENES,ARMS,np,pd,check)
from stats import classify,mdd,growth,SCHEMA as R44
from stats47 import test,matched,risk,scores,effect

def diff(v,r):
    p=growth(v["P"])
    return np.column_stack([p-growth(v["B"]),p-growth(v["Always"]),p-growth(v["S"]),
            p-growth(r).mean(1),growth(v["V"])-p])*1e4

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
        q=e[e.matured>0].copy()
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
            skips=sum(quota[k][:,e[e.code==k].sort_values("i").legal.to_numpy()].sum(1) for k in subset)
        rows["stress"].append([*tag,n,*d.mean(0),len(e),e.legal.sum(),e.P_act.sum(),skips.mean(),
                          *np.quantile(skips,[.05,.95]),np.mean(rand[-1]<v["P"][-1]-1e-6)])
        for a in ARMS:
            rows["summary"].append([*tag,a,len(subset),v[a][-1],v[a][-1]/(400000*len(subset))-1,
                mdd(np.r_[400000*len(subset),z[a]]),v[a][-1]/v[a][0]-1,mdd(v[a]),
                1e4*(growth(v[a])-growth(v["B"])).mean(),1e4*(growth(v[a])-growth(v["H_R"])).mean()])
        for a in ARMS[1:]:rows["opportunity"].append([*tag,*effect(q,a)])
        if scene!="base":continue
        sub=f[f.code.isin(subset)]
        for scope,z in [("high",sub),("B",q[q.legal])]:
            for r in scores(z):rows["scores"].append([*tag,scope,*r])
        for L in (60,20,120):
            rows["tests"].extend([*tag,*r] for r in test(d,q,sub,L))
        rows["risk"].append([*tag,*risk(q,n,mdd(v["P"])-mdd(v["B"]))])
        for year in sorted(set(years)):
            b=years==year
            yy=e[e.date.str.startswith(year)]
            rows["years"].append([*tag,year,b.sum(),*d[b].mean(0),len(yy),yy.legal.sum(),yy.P_act.sum()])
        for k,kk in q.groupby("code"):
            rows["stocks"].append([*tag,k,*effect(kk,"P"),
                    1e4*growth(stock[k].P.loc[FIRST-1:].values/stock[k].B.loc[FIRST-1:].values).mean()])
        if sample=="MY":continue
        def subdiff(kept):
            vv={a:sum(stock[k][a].loc[FIRST-1:].values for k in kept) for a in ARMS}
            return diff(vv,sum(paths[k] for k in kept)).mean(0)
        for g in sorted({groups[k] for k in subset}):
            members=[k for k in subset if groups[k]==g]
            gg=e[e.code.isin(members)]
            rows["groups"].append([*tag,g,len(members),*subdiff(members),len(gg),gg.legal.sum(),gg.P_act.sum()])
        for rem in sorted({groups[k] for k in subset})+subset:
            kept=[k for k in subset if rem not in (k,groups[k])]
            if kept:rows["remove"].append([*tag,rem,*subdiff(kept)])

DIFF="bp_B bp_Always bp_S bp_random bp_V_minus_P"
EFF="arm mature legal acted wins mistakes missed A_bp dK_bp severe_saved severe_added sum_gains sum_cost"
SCHEMA={**R44,
    "opportunity":EFF,
    "stocks":"code "+EFF+" bp_B",
    "stress":"sessions "+DIFF+" intents legal early random_mean random_p05 random_p95 share_beating_draws",
    "groups":"group stocks "+DIFF+" intents legal early",
    "remove":"excluded "+DIFF,
    "years":"year sessions "+DIFF+" intents legal early",
    "scores":"scope arm n mse_A mse_K brier_fav brier_fall acted A_bp dK_bp",
    "risk":"mature n_tail before after severe_delta upper95 worst10_delta upper95_worst10 mdd_delta retained gate",
    "tests":"block family contrast hurdle observed lo hi identified p joint_p adjusted_p"}

if __name__=="__main__":
    check()
    rows=defaultdict(list)
    for mode in ["pool","raw"]:
        f=matched(read(TMP/(mode+"_targets.csv")),read(TMP/(mode+"_forecast.csv.gz")))
        for scene in SCENES:
            evaluate(mode,scene,rows,f)
            print(mode,scene,"statistics ready",flush=True)
    for name,table in rows.items():
        save(OUT/(name+".csv"),table,"mode scene "+("" if name=="accounts" else "sample ")+SCHEMA[name])

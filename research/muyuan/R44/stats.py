"""Research-only descriptive inference over synchronized calendar rows."""
from collections import defaultdict
from functools import lru_cache
from replay import (np,pd,MY,PRIVATE,REPORT,SCENES,ARMS,SETS,save,read,PREV,N)

def mdd(v):
    return (1-v/np.maximum.accumulate(v)).max()

def growth(v):
    return np.diff(np.log(v),axis=0)

def basic(x,s):
    if not np.isfinite(s).all():return [np.nan,np.nan]
    return 2*x-np.quantile(s,[.975,.025])

@lru_cache(maxsize=2)
def blocks(n,length):
    rng=np.random.default_rng(44)
    starts=rng.integers(0,n,(10000,(n+length-1)//length))
    w=np.empty((10000,n),dtype=np.uint16)
    for i in range(0,len(starts),250):
        idx=((starts[i:i+250,:,None]+np.arange(length))%n).reshape(250,-1)[:,:n]
        w[i:i+250]=np.array([np.bincount(v,minlength=n) for v in idx])
    assert (w.sum(1)==n).all()
    return w

def bootstrap(d,L):
    w=blocks(len(d),L)
    val=d.mean(0)
    sim=w@d/len(d)
    p=(1+((sim-val)>=(val-.5)).sum(0))/10001
    return [[L,name,val[j],*basic(val[j],sim[:,j]),p[j],max(p)]
            for j,name in enumerate(["B","H_R","random"])]

def worst(x,w):
    order=np.argsort(-x)
    a=w[:,order].astype(float)
    k=np.maximum(1,np.ceil(.1*a.sum(1)))
    return np.minimum(a,np.maximum(0,k[:,None]-a.cumsum(1)+a))@x[order]/k

def paired(q,start,n,dd_gap):
    # Use the same half-lot counterfactual under B on both sides.
    y=q.y.to_numpy()
    s=q.D_act.eq("VETO").to_numpy()
    before=q.loss.to_numpy()
    after=np.where(s,0.,before)
    idx=q.end.to_numpy(int)-start
    assert (idx>=0).all() and (idx<n).all() and not q.D_act.eq("BUSY").any()
    w=np.vstack([np.ones(len(idx)),blocks(n,60)[:,idx]])
    den=w.sum(1);den[den==0]=np.nan
    effect=((w@s)/den*(w@y)/den-(w@(s*y))/den)*1e4
    cb=basic(effect[0],effect[1:])
    dif=(w@((after>=.05).astype(float)-(before>=.05)))/den
    es=worst(after,w)-worst(before,w)
    upper=lambda x:2*x[0]-np.quantile(x[1:],.05)
    tail=int(((before>=.05)|(after>=.05)).sum())
    gate="INCONCLUSIVE" if (len(q)<100 or tail<20 or not np.isfinite(dif).all()
          or np.std(dif)<1e-12 or np.std(es)<1e-12) else (
          "FAIL" if upper(dif)>.01 or upper(es)>.005 or dd_gap>.01 else "WITHIN_GUARD")
    return [len(q),effect[0],*cb,tail,dif[0],upper(dif),es[0],upper(es),dd_gap,gate]

def classify(d,arm):
    known=d.dropna(subset=["y","loss"])
    veto=known[arm+"_act"].eq("VETO").to_numpy()
    assert not known[arm+"_act"].eq("BUSY").any()
    y=known.y.to_numpy()
    bad=y<0;good=y>0;heavy=known.loss.to_numpy()>=.05
    ups=y[good].sum();downs=-y[bad].sum()
    rescued=-y[bad&veto].sum();missed=y[good&veto].sum()
    return [len(d),len(y),int(veto.sum()),int(bad.sum()),int((bad&veto).sum()),
          int(good.sum()),int((good&veto).sum()),int(heavy.sum()),int((heavy&~veto).sum()),
          rescued/downs if downs else np.nan,1-missed/ups if ups else np.nan,
          rescued*1e4/len(y),missed*1e4/len(y),((veto.mean()-veto)*y).mean()*1e4,
          y[veto].mean()*1e4 if veto.any() else np.nan,y[~veto].mean()*1e4 if (~veto).any() else np.nan]

def diff(v,random):
    return np.column_stack([growth(v["D"])-x for x in
                           [growth(v["B"]),growth(v["H_R"]),growth(random).mean(1)]])*1e4

def evaluate(mode,scene,tables):
    h=PRIVATE/(mode+"_"+scene)
    events=read(h/"events.csv")
    l=read(h/"ledger.csv.gz")
    cal=read(PREV/"report/calendar.csv").market_date
    first=int(cal.searchsorted("2023-01-03"))
    keys=sorted(set(l.code)-{MY})
    groups=events.set_index("code").group.to_dict()
    stock={k:d.pivot(index="i",columns="arm",values="nav") for k,d in l.groupby("code")}
    paths={k:np.load(h/"mc"/(k+".npy"),mmap_mode="r") for k in stock}
    for (k,a),b in l.groupby(["code","arm"]):
        end=b.iloc[-1]
        tables["accounts"].append([mode,scene,k,groups[k],a,end.shares,end.reserve+end.fresh+end.sale,end.nav,
              end.nav/400000-1,mdd(np.r_[400000,b.nav]),end.fees,end.tax,end.uncertain])
    for sample,subset in [("peers",keys),("MY",[MY])]:
        tag=[mode,scene,sample]
        e=events[events.code.isin(subset)].copy()
        z=sum(stock[k] for k in subset)
        v={a:z[a].loc[first-1:].to_numpy() for a in ARMS}
        rand=sum(paths[k] for k in subset)
        d=diff(v,rand)
        n=len(d)
        assert len(rand)==n+1
        active=cal.iloc[first:first+n].str[:4].to_numpy()
        np.save(h/(sample+"_mc.npy"),rand)
        save(h/(sample+"_daily.csv"),np.c_[np.arange(first,first+n),d,growth(rand).mean(1)],
             "i D_minus_B D_minus_H D_minus_random mean_random_log")
        quota=np.load(h/"draws.npz")
        skips=sum(quota[k].sum(1) for k in subset)
        tables["stress"].append([*tag,n,*d.mean(0),len(e),e.D_act.eq("VETO").sum(),skips.mean(),
                                 *np.quantile(skips,[.05,.95]),np.mean(rand[-1]<v["D"][-1])])
        for a in ARMS:
            tables["summary"].append([*tag,a,len(subset),v[a][-1],v[a][-1]/(400000*len(subset))-1,
                mdd(np.r_[400000*len(subset),z[a]]),v[a][-1]/v[a][0]-1,mdd(v[a]),
                1e4*(growth(v[a])-growth(v["B"])).mean(),1e4*(growth(v[a])-growth(v["H_R"])).mean()])
        for a in SETS:tables["opportunity"].append([*tag,a,*classify(e,a)])
        if scene!="base":continue
        for length in [60,20,120]:
            tables["tests"].extend([*tag,*r] for r in bootstrap(d,length))
        tables["risk"].append([*tag,*paired(e.dropna(subset=["y","loss"]),first,n,mdd(v["D"])-mdd(v["B"]))])
        for year in sorted(set(active)):
            b=active==year
            yy=e[e.date.str.startswith(year)]
            tables["years"].append([*tag,year,b.sum(),*d[b].mean(0),len(yy),yy.D_act.eq("VETO").sum()])
        if sample=="MY":continue
        for g in sorted({groups[k] for k in subset}):
            members=[k for k in subset if groups[k]==g]
            gg=e[e.code.isin(members)]
            vv={a:sum(stock[k][a].loc[first-1:].values for k in members) for a in ARMS}
            tables["groups"].append([*tag,g,len(members),*diff(vv,sum(paths[k] for k in members)).mean(0),
                            *classify(gg,"D")[:9]])
        for rem in sorted({groups[k] for k in subset})+subset:
            dropped=[k for k in subset if rem in (k,groups[k])]
            kept=[k for k in subset if k not in dropped]
            if not kept:continue
            vv={a:sum(stock[k][a].loc[first-1:].values for k in kept) for a in ARMS}
            tables["remove"].append([*tag,rem,*diff(vv,rand-sum(paths[k] for k in dropped)).mean(0)])

OCC="intents mature skip bad bad_saved good good_missed severe severe_left"
SCHEMA={"accounts":"code group arm units cash nav total_return mdd fees dividend_tax uncertain",
    "summary":"arm stocks terminal total_return mdd active_return active_mdd bp_B bp_H",
    "stress":"sessions bp_B bp_H bp_random intents skip random_skip_mean skip_p05 skip_p95 share_beating_draws",
    "opportunity":"arm "+OCC+" avoided_fraction upside_retained avoid_bp miss_bp selection_bp skipped_y_bp sold_y_bp",
    "risk":"mature selection_bp lo hi n_tail severe_delta upper95 worst10_delta upper95_worst10 mdd_delta gate",
    "tests":"block benchmark bp lo hi p joint_p","years":"year sessions bp_B bp_H bp_random intents skip",
    "groups":"group stocks bp_B bp_H bp_random "+OCC,"remove":"excluded bp_B bp_H bp_random"}

def main():
    rows=defaultdict(list)
    for mode in ["pool","raw"]:
        for scene in SCENES:
            evaluate(mode,scene,rows)
            print(mode,scene,"statistics ready",flush=True)
        for name,table in rows.items():
            save(REPORT/(name+".csv"),table,"mode scene "+("" if name=="accounts" else "sample ")+SCHEMA[name])
if __name__=="__main__":main()

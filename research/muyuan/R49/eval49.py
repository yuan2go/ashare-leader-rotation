"""Score prediction, decision and portfolio on separate, fixed denominators."""
from collections import defaultdict
from base49 import (guard, ARMS, MODELS, C, TMP, OUT, MY, FIRST, SCENES, CAL, N,
                    np, pd, growth, mdd, read, save)
from stats49 import test, risk, DAILY, COMPS, brier

FIELDS={
 "summary":"arm stocks sessions terminal active_return active_mdd bp_B bp_H",
 "accounts":"code group arm shares cash nav fees tax uncertain live",
 "stress":"sessions "+" ".join(DAILY)+" intents n0 n25 n50 draws0 draws25 draws50 actual_size random_size p05_size p95_size fraction_beat",
 "tests":"block family contrast hurdle observed lo hi identified p joint_p adjusted_p",
 "risk":"mature union before after rate_delta upper95 worst10_delta upper95_worst10 dd_delta retained gate",
 "scores":"scope model n severe rate predicted brier skill_null auc mse_loss_bp2 flagged tp precision recall support",
 "bands":"scope partition level n severe rate predicted y_bp K_bp P_y_bp P_K_bp",
 "effects":"arm mature scored n0 n25 n50 severe prevented new y_bp K_bp gain_B_bp gain_K_bp missed_positive avoided_negative",
 "decomposition":"metric total_bp size_bp timing_bp",
 "sensitivity":"kind label stocks intents n0 n25 "+" ".join(DAILY),
 "checks":"ledger journal intents mature unresolved unknown paths",
 "calibration":"scope model lower n predicted realized",
}


def high_set(t,p):
    assert t.event.is_unique and p.event.is_unique and set(p.event)==set(t[t.i>=FIRST].event)
    z=t.merge(p,on=["event","code","group","i","date"],validate="one_to_one")
    assert len(z)==len(p)
    return z[z.matured>0].copy()


def diagnostics(q,scope,emit):
    y=q.loss.ge(C["severe"])
    for a in ["null",*MODELS]:
        p=q["null" if a=="null" else a+"_prob"]
        ok=p.notna()
        z=y[ok]
        n=len(z)
        hits=z.sum()
        auc=((p[ok].rank()[z].sum()-hits*(hits+1)/2)/(hits*(n-hits))
             if 0<hits<n else np.nan)
        b=brier(q,a)[ok].mean()
        denom=brier(q,"null")[ok].mean()
        flag=q[a+"_size"].lt(50) if a!="null" else pd.Series(False,index=q.index)
        tp=(flag&y).sum()
        mse=(((q[a+"_loss_hat"]-q.loss)*1e4)**2).mean() if a!="null" else np.nan
        support=(ok&q[a+"_n"].ge(C["min_rank"])).sum() if a!="null" else n
        emit("scores",scope,a,n,hits,z.mean(),p[ok].mean(),b,1-b/denom if denom else np.nan,
             auc,mse,flag.sum(),tp,tp/flag.sum() if flag.any() else np.nan,tp/hits if hits else np.nan,support)
        for k,g in q[ok].groupby(np.floor(p[ok]*10).astype(int)):
            emit("calibration",scope,a,k/10,len(g),p[g.index].mean(),y[g.index].mean())
    for col in ("P_size","V_size","pattern","group"):
        for key,g in q.groupby(col):
            emit("bands",scope,col,key,len(g),y[g.index].sum(),y[g.index].mean(),g.P_prob.mean(),
                 g.y.mean()*1e4,g.K.mean()*1e4,g.P_y.mean()*1e4 if scope=="B" else np.nan,
                 g.P_K.mean()*1e4 if scope=="B" else np.nan)


def effects(q,emit):
    for a in ARMS:
        z=q[q[a+"_loss"].notna()]
        y=z[a+"_y"]
        k=z[a+"_K"]
        loss=z[a+"_loss"]>=C["severe"]
        tail=z.loss>=C["severe"]
        emit("effects",a,len(q),len(z),*[z[a+"_size"].eq(s).sum() for s in (0,25,50)],loss.sum(),
             (tail&~loss).sum(),(~tail&loss).sum(),y.mean()*1e4,k.mean()*1e4,
             (y-z.y).mean()*1e4,(k-z.K).mean()*1e4,((z.y>0)&(z[a+"_size"]<50)).sum(),
             ((z.y<0)&(z[a+"_size"]<50)).sum())


def decompose(q,emit):
    # Post-hoc only: per-stock empirical mixture on each identical FIFO event.
    for metric in ("y","K"):
        avg=0
        for s,a in [(0,"H_R"),(25,"Quarter"),(50,"B")]:
            w=q.P_size.eq(s).groupby(q.code).transform("mean")
            avg=avg+w*q[a+"_"+metric]
        base=q["B_"+metric]
        policy=q["P_"+metric]
        emit("decomposition",metric,(policy-base).mean()*1e4,(avg-base).mean()*1e4,
             (policy-avg).mean()*1e4)


def difference(z,rand):
    g={a:growth(z[a].values) for a in ARMS}
    g["random"]=growth(rand).mean(1)
    return np.column_stack([*[g["P"]-g[a] for a in COMPS],g["P"]-g["D"],g["V"]-g["P"]])*1e4


def evaluate(rows,mode,scene,high):
    h=TMP/(mode+"_"+scene)
    events=read(h/"events.csv")
    l=read(h/"ledger.csv.gz")
    o=read(h/"orders.csv.gz")
    assert l.groupby(["code","i"]).size().eq(len(ARMS)).all()
    assert (events.end==events.due//48+5).all()
    assert events.key.tolist()==read(h/"rates.csv").key.tolist()
    for a in ARMS:
        j=o[o.arm==a]
        sent=j[j.kind=="intent"]
        eligible=events[events[a+"_size"]>0]
        assert sent.event.tolist()==eligible.key.tolist()
        assert sent.eligible_at.tolist()==eligible.due.tolist()
        assert not j[j.kind=="sell"].event.duplicated().any()
    for kind in ("dividend","residual","commit","intent"):
        t=o[o.kind==kind]
        assert (t.eligible_at>t.t).all()
        if kind in ("dividend","residual"):
            assert (t.eligible_at==(t.t//48+1)*48).all()
    if mode=="raw":
        assert o[o.kind.isin(["sell","cover","reinvest","initial"])].quantity.mod(100).eq(0).all()
    groups=events.set_index("code").group.to_dict()
    stock={k:v.pivot(index="i",columns="arm",values="nav").loc[FIRST-1:] for k,v in l.groupby("code")}
    mc={k:np.load(h/"mc"/(k+".npy"),mmap_mode="r") for k in stock}
    for (k,a),v in l.groupby(["code","arm"]):
        u=v.iloc[-1]
        rows["accounts"].append([mode,scene,"MY" if k==MY else "peers",k,groups[k],a,u.shares,
                                 u.reserve+u.fresh+u.sale,u.nav,u.fees,u.tax,u.uncertain,u.live])
    for sample in ("peers","MY"):
        def emit(name,*args):
            rows[name].append([mode,scene,sample,*args])
        keys=sorted(k for k in stock if (k==MY)==(sample=="MY"))
        e=events[events.code.isin(keys)]
        q=e[e.matured>0].copy()
        q["loss"],q["y"],q["K"]=q.B_loss,q.B_y,q.B_K
        emit("checks",l.code.isin(keys).sum(),o.code.isin(keys).sum(),len(e),len(q),len(e)-len(q),
             e.B_status.eq("UNKNOWN").sum(),len(keys)*N)
        z=sum(stock[k] for k in keys)
        rand=sum(mc[k] for k in keys)
        n=len(z)-1
        d=difference(z,rand)
        np.save(h/(sample+"_mc.npy"),rand)
        save(h/(sample+"_daily.csv"),np.c_[np.arange(FIRST,FIRST+n),d,growth(rand).mean(1)],
             "i "+" ".join(DAILY)+" mean_random_log")
        with np.load(h/"draws.npz") as f:
            mixes=np.hstack([f[k] for k in keys])
        emit("stress",n,*d.mean(0),len(e),*[e.P_size.eq(s).sum() for s in (0,25,50)],
             *[(mixes==s).sum(1).mean() for s in (0,25,50)],e.P_size.mean(),mixes.mean(),
             *np.quantile(mixes.mean(1),[.05,.95]),np.mean(rand[-1]<z.P.iloc[-1]-1e-6))
        for a in ARMS:
            v=z[a].values
            emit("summary",a,len(keys),n,v[-1],v[-1]/v[0]-1,mdd(v),
                 (growth(v)-growth(z.B.values)).mean()*1e4,(growth(v)-growth(z.H_R.values)).mean()*1e4)
        effects(q,emit)
        if scene!="base":
            continue
        f=high[high.code.isin(keys)]
        for scope,sub in [("high",f),("B",q)]:
            diagnostics(sub,scope,emit)
        decompose(q,emit)
        for length in C["blocks"]:
            for row in test(d,q,f,length):
                emit("tests",*row)
        emit("risk",*risk(q,n,mdd(z.P.values)-mdd(z.B.values)))
        years=np.array([s[:4] for s in CAL[FIRST:FIRST+n]])
        def sensitivity(kind,label,count,g,delta):
            emit("sensitivity",kind,label,count,len(g),g.P_size.eq(0).sum(),g.P_size.eq(25).sum(),
                 *delta.mean(0))
        for year in sorted(set(years)):
            sensitivity("year",year,len(keys),e[e.date.str.startswith(year)],d[years==year])
        if sample=="MY":
            continue
        def contrast(kind,label,kept):
            delta=difference(sum(stock[k] for k in kept),sum(mc[k] for k in kept))
            sensitivity(kind,label,len(kept),e[e.code.isin(kept)],delta)
        for g in sorted({groups[k] for k in keys}):
            contrast("group",g,[k for k in keys if groups[k]==g])
        for k in keys:
            contrast("stock",k,[k])
            contrast("omit",k,[v for v in keys if v!=k])


if __name__=="__main__":
    guard(True)
    rows=defaultdict(list)
    for mode in ("pool","raw"):
        high=high_set(read(TMP/(mode+"_targets.csv")),read(TMP/(mode+"_scores.csv")))
        for scene in SCENES:
            evaluate(rows,mode,scene,high)
            print(mode,scene,"evaluated",flush=True)
    for name,table in rows.items():
        save(OUT/(name+".csv"),table,"mode scene sample "+FIELDS[name])

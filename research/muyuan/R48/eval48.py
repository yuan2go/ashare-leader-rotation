"""Complete joint reporting, all arms, all execution assumptions, no refit."""
from collections import defaultdict
from base48 import (guard, R47, OUT, TMP, ARMS, FIRST, MY, SCENES, CAL, CONFIG,
                    np, pd, read, save, growth, mdd, package)
from stats47 import matched
from stats48 import test, risk, DAILY

FIELDS={
    "summary":"arm stocks sessions terminal active_return active_mdd bp_B bp_H",
    "accounts":"code group arm shares cash nav fees tax uncertain live",
    "stress":"sessions "+" ".join(DAILY)+" intents legal P L Q QV random_mean p05 p95 fraction_beat",
    "tests":"block family contrast hurdle observed lo hi identified p joint_p adjusted_p",
    "risk":"mature union before after rate_delta upper95 worst10_delta upper95_worst10 dd_delta retained gate",
    "opportunity":"scope arm n actions wins flat losses gain_bp dk_bp severe",
    "routes":"status route n fall P_bp L_bp Q_bp P_dk_bp Q_dk_bp",
    "sensitivity":"kind label stocks intents actions "+" ".join(DAILY),
    "checks":"ledger journal intents pending unknown random_paths",
}


def difference(z,mc):
    g={a:growth(z[a].values) for a in ARMS}
    return 1e4*np.column_stack([g["Q"]-g["H_R"],g["Q"]-g["B"],g["Q"]-g["P"],
                               g["Q"]-g["L"],g["Q"]-growth(mc).mean(1),g["QV"]-g["Q"]])


def evaluate(rows,mode,scene,high):
    h=TMP/(mode+"_"+scene)
    e=read(h/"events.csv")
    l=read(h/"ledger.csv.gz")
    o=read(h/"orders.csv.gz")
    assert not l.duplicated(["code","arm","i"]).any() and l.external.eq(0).all()
    assert l.groupby(["code","i"]).size().eq(len(ARMS)).all()
    assert e.key.is_unique and (e.due//48+5==e.end).all()
    assert (e.Q<=e.L).all() and (e.L<=e.P).all() and (e.QV<=e.V).all()
    for a in ARMS[1:]:
        j=o[o.arm==a]
        ids=j[j.kind=="intent"].event
        assert set(ids)==set(e.key) and len(ids)==len(e)
        assert not j[j.kind=="sell"].duplicated("event").any()
        if a in ("L","Q","QV"):
            delayed=j[(j.kind=="commit")&(j.reason=="overnight")].set_index("event")
            exp=e[e[a]].set_index("key")
            assert set(delayed.index)==set(exp.index)
            assert delayed.loc[exp.index].t.eq(exp.review*48).all()
            assert delayed.loc[exp.index].eligible_at.eq(exp.delayed_slot).all()
    for kind in ("dividend","residual","commit","intent"):
        z=o[o.kind==kind]
        assert (z.eligible_at>z.t).all()
        if kind in ("dividend","residual"):
            assert (z.eligible_at==(z.t//48+1)*48).all()
    if mode=="raw":
        assert o[o.kind.isin(["sell","initial","cover","reinvest"])].quantity.mod(100).eq(0).all()
    groups=e.set_index("code").group.to_dict()
    stock={k:t.pivot(index="i",columns="arm",values="nav").loc[FIRST-1:] for k,t in l.groupby("code")}
    mc={k:np.load(h/"mc"/(k+".npy"),mmap_mode="r") for k in stock}
    for (k,a),t in l.groupby(["code","arm"]):
        u=t.iloc[-1]
        rows["accounts"].append([mode,scene,"MY" if k==MY else "peers",k,groups[k],a,u.shares,
                                 u.reserve+u.fresh+u.sale,u.nav,u.fees,u.tax,u.uncertain,u.live])
    for sample in ("peers","MY"):
        keys=sorted(k for k in stock if (k==MY)==(sample=="MY"))
        tag=[mode,scene,sample]
        sub=e[e.code.isin(keys)]
        q=sub[sub.matured>0]
        rows["checks"].append([*tag,l.code.isin(keys).sum(),o.code.isin(keys).sum(),len(sub),
                               sub.status.isin(["PENDING_END","AWAIT_MATURITY","OPEN"]).sum(),
                               sub.status.str.startswith("UNKNOWN").sum(),len(keys)*CONFIG["random_paths"]])
        z=sum(stock[k] for k in keys)
        rand=sum(mc[k] for k in keys)
        d=difference(z,rand)
        n=len(d)
        np.save(h/(sample+"_mc.npy"),rand)
        save(h/(sample+"_daily.csv"),np.c_[np.arange(FIRST,FIRST+n),d,growth(rand).mean(1)],
             "i "+" ".join(DAILY)+" mean_random_log")
        with np.load(h/"draws.npz") as draws:
            count=sum(draws[k][:,sub[sub.code==k].sort_values("i").L.to_numpy()].sum(1) for k in keys)
        rows["stress"].append([*tag,n,*d.mean(0),len(sub),sub.legal.sum(),sub.P.sum(),sub.L.sum(),
                               sub.Q.sum(),sub.QV.sum(),count.mean(),*np.quantile(count,[.05,.95]),
                               np.mean(rand[-1]<z.Q.iloc[-1]-1e-6)])
        for a in ARMS:
            v=z[a].values
            rows["summary"].append([*tag,a,len(keys),n,v[-1],v[-1]/v[0]-1,mdd(v),
                                    (growth(v)-growth(z.B.values)).mean()*1e4,
                                    (growth(v)-growth(z.H_R.values)).mean()*1e4])
        for scope,t in [("all",q),("legal",q[q.legal]),("requested",q[q.P])]:
            for a in ARMS[1:]:
                y=t[a+"_gain"]
                rows["opportunity"].append([*tag,scope,a,len(t),0 if a=="B" else t[a].sum(),
                                            (y>0).sum(),(y==0).sum(),(y<0).sum(),y.mean()*1e4,
                                            t[a+"_dk"].mean()*1e4,(t[a+"_loss"]>=.05).sum()])
        for (s,path),t in sub[sub.P].groupby(["status","route"]):
            rows["routes"].append([*tag,s,path,len(t),t.timely.sum(min_count=1),
                                   *[t[a].mean()*1e4 for a in ("P_gain","L_gain","Q_gain","P_dk","Q_dk")]])
        if scene!="base":
            continue
        f=high[high.code.isin(keys)]
        for length in CONFIG["blocks"]:
            rows["tests"].extend([*tag,*r] for r in test(d,q,f,length))
        rows["risk"].append([*tag,*risk(q,n,mdd(z.Q.values)-mdd(z.B.values))])
        years=np.array([s[:4] for s in CAL[FIRST:FIRST+n]])
        for year in sorted(set(years)):
            s=sub[sub.date.str.startswith(year)]
            rows["sensitivity"].append([*tag,"year",year,len(keys),len(s),s.Q.sum(),*d[years==year].mean(0)])
        if sample=="MY":
            save(OUT/(mode+"_muyuan.csv"),sub)
            continue
        def contrast(kind,label,kept):
            s=sub[sub.code.isin(kept)]
            delta=difference(sum(stock[k] for k in kept),sum(mc[k] for k in kept))
            rows["sensitivity"].append([*tag,kind,label,len(kept),len(s),s.Q.sum(),*delta.mean(0)])
        for g in sorted({groups[k] for k in keys}):
            contrast("group",g,[k for k in keys if groups[k]==g])
        for k in keys:
            contrast("omit",k,[v for v in keys if v!=k])


if __name__=="__main__":
    guard(True)
    rows=defaultdict(list)
    for mode in ("pool","raw"):
        _,tab=package(R47/"report",mode,"predictions")
        high=matched(tab("targets"),tab("forecast"))
        for scene in SCENES:
            evaluate(rows,mode,scene,high)
            print(mode,scene,"evaluated",flush=True)
    for name,table in rows.items():
        save(OUT/(name+".csv"),table,"mode scene sample "+FIELDS[name])

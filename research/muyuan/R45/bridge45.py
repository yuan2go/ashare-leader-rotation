"""Post-summary audit only. Never invoked by the prediction or account workflow."""
from base45 import (pd,np,TMP,OUT,OLD,MY,Book,Rules,read,save,panel,universe,old,check)
from evaluate45 import join

def replay(m,by,skipped):
    b=Book("bridge",Rules("base"))
    for i in range(m.start,m.end+1):
        b.day(m,i)
        if i in by:
            key=by[i]
            assert old.authorize(b,m,i,key,key in skipped)==("VETO" if key in skipped else "SEND")
    return b.q,b.state(m,m.end)[6]

def bridge(mode,ms,e,steps,stocks):
    a=read(OUT/"accounts.csv")
    a=a[(a["mode"]==mode)&(a.scene=="base")].set_index(["code","arm"])
    for k,m in ms.items():
        sec=e[e.code==k].sort_values("i")
        by=sec.set_index("i").key.to_dict()
        skipped=set()
        start_q,start=replay(m,by,skipped)
        before,q=start,start_q
        assert abs(start-a.loc[(k,"B"),"nav"])<1.e-4
        for z in sec[sec.D_act=="VETO"].itertuples():
            skipped.add(z.key)
            units,nav=replay(m,by,skipped)
            steps.append([mode,k,m.g,z.key,z.date,z.status,-z.y*10000,nav-before,units-q])
            before,q=nav,units
        assert abs(before-a.loc[(k,"D"),"nav"])<1.e-4
        assert abs(q-a.loc[(k,"D"),"units"])<1.e-5
        y=sec.dropna(subset=["y"])
        stocks.append([mode,k,m.g,len(skipped),len(y),-y[y.D_act=="VETO"].y.sum()*1e4,
                      start,before,before-start,before/start-1,q-start_q])

def correlation(r,x,y,by):
    u,v=r[x],r[y]
    if by:
        u=u-r.groupby(by)[x].transform("mean")
        v=v-r.groupby(by)[y].transform("mean")
    if min(u.std(),v.std())<1e-12 or len(r)<3:return np.nan
    return u.corr(v)

def main():
    check()
    ms=universe()
    steps,stocks,ranks,corr=[],[],[],[]
    offers={}
    for mode in ["pool","raw"]:
        e=read(TMP/(mode+"_base")/"events.csv")
        offers[mode]=e
        bridge(mode,panel(ms,mode),e,steps,stocks)
        forecasts=read(TMP/(mode+"_forecasts.csv.gz"))
        labels=read(TMP/(mode+"_targets.csv"))
        f=forecasts.merge(labels[["event","group","date"]],on="event",validate="many_to_one")
        data=join(forecasts,labels)
        for d in [data,f]:
            d["year"]=d.date.str[:4]
            d["offered"]=d.event.isin(e.code+"s"+e.i.astype(str))
        data["win"]=(data.y>0).astype(float)
        data["tail"]=(data.loss_actual>=.05).astype(float)
        for sample in ("peers","MY"):
            for pop in ("high","offered"):
                def sub(t):
                    return t[((t.code==MY)==(sample=="MY"))&((pop=="high")|t.offered)]
                for arm,q in sub(f).groupby("arm"):
                    ranks.append([mode,sample,pop,arm,len(q),q.ev_rank.notna().sum(),
                               q.ev.le(0).sum(),q.ev_veto.sum(),q.ev_veto.mean()])
                for arm,q in sub(data).groupby("arm"):
                    for x,y in [("ev","y"),("direct","y"),("p","win"),("severe","tail"),
                                ("up","up_actual"),("down","down_actual")]:
                        r=q.dropna(subset=[x,y])
                        corr.append([mode,sample,pop,arm,x,len(r),*(correlation(r,x,y,z)
                                    for z in ([],["code"],["code","year"]))])
        if mode=="raw":
            d=read(OLD/"report/dates.csv").drop(columns=["raw_decision"])
            z=e[e.code==MY].merge(f[f.arm=="D"][["code","i","p","gain","loss","ev","ev_rank"]],
                on=["code","i"],how="left",validate="one_to_one",suffixes=("","_estimate"))
            save(OUT/"muyuan.csv",z)
            save(OUT/"dates.csv",d.merge(z[["date","D_act","R44_act","y"]],how="left",on="date"))
    both=offers["raw"].merge(offers["pool"],on=["code","key","i","date"],suffixes=("_raw","_pool"),validate="one_to_one")
    cols=["code","key","date"]+[a+"_act_"+m for m in ["raw","pool"] for a in ["R44","D","DP","DPV"]]
    save(OUT/"common.csv",both[cols])
    save(OUT/"bridge.csv",steps,"mode code group key date status local_bp terminal_delta units_delta")
    save(OUT/"terminal.csv",stocks,"mode code group veto n summed_local_bp B D terminal_delta relative units_delta")
    save(OUT/"rank.csv",ranks,"mode sample population arm n ranked nonpositive veto rate")
    save(OUT/"correlation.csv",corr,"mode sample population arm head n overall within_stock within_stock_year")

if __name__=="__main__":main()

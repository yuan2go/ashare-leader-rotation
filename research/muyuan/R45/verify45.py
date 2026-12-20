"""Public checks from the checkout only. No quote access and no unpacking onto disk."""
from base45 import (OUT,HERE,OLD,R43,sha,read,ARMS,TRADERS,SCENES,MY,WIDTH,FIRST,np,pd,
                    json,tarfile,io,high_labels,previous)
from accounts45 import plans
from evaluate45 import join,evaluate_prediction
from inference import test,errors,risk,decomposition
from stats import growth,classify

def same(a,b,tol=1.e-7):
    np.testing.assert_allclose(np.asarray(a,float),np.asarray(b,float),atol=tol,rtol=1e-7,equal_nan=True)

def package(name):
    with tarfile.open(OUT/(name+".tar.xz"),"r:xz") as tar:
        items={a.name:tar.extractfile(a).read() for a in tar}
    def table(k):return read(io.BytesIO(items[k+".csv"]))
    return items,table

def forecasts(mode):
    items,table=package(mode+"_predictions")
    f,t,g=table("forecasts"),table("targets"),table("choices")
    assert t.event.is_unique and g.event.is_unique
    assert set(t[t.i>=FIRST].event)==set(g.event)==set(f.event)
    assert f.groupby("event").arm.nunique().eq(4).all() and len(f)==4*len(g)
    anchor=high_labels(mode).set_index("event").loc[t.event]
    same(t.y,anchor.y)
    assert (anchor.status.to_numpy()==t.status).all()
    assert t[t.y.isna()].matured.eq(-1).all()
    assert (t.loc[t.y.notna(),"matured"]==t.loc[t.y.notna(),"end"]+1).all()
    same(f.ev,f.p*f.gain-(1-f.p)*f.loss,1e-10)
    assert f.p.between(0,1).all() and f.severe.between(0,1).all()
    assert (f[["up","down","gain","loss"]]>=0).all().all()
    for arm,q in f.groupby("arm"):
        rule=g.set_index("event").loc[q.event]
        for task,a in ([("ev",arm),("direct","Ridge")] if arm=="D" else [("ev",arm)]):
            assert q[task+"_rank"].notna().eq(q[task+"_n"]>=20).all()
            flag=q[task].le(0)&q[task+"_rank"].le(.2)
            same(flag,q[task+"_veto"])
            same(flag,rule[a])
        if arm=="D":same(rule.D0,q.ev.le(0))
    models=json.loads(items["models.json"])
    assert set(models)==set(f.model)
    for a in read(OUT/(mode+"_fits.csv")).itertuples():
        allowed=t[(t.code!=MY)&(t.group!=a.group)&(t.matured>0)&(t.matured<a.cutoff)]
        assert len(allowed)==a.n and allowed.matured.max()==a.last_matured<a.cutoff
        assert allowed.end.max()<a.cutoff and a.ready and (allowed.y>0).sum()==a.wins
        for arm,n in WIDTH.items():
            name=f"{a.year}-{a.group}-{arm}"
            md=models[name]
            assert len(md["coef"]["direct"])==1+2*n
            assert len(f[f.model==name])==a.forecast_rows
            same(md["null"]["ev"],allowed.y.mean())
    return join(f,t),g.set_index(["code","i"])

def main():
    if not __debug__:raise SystemExit("Assertions required")
    for base,want in [(R43,"1f34c99306b9b6919a040001db207d4b4a5062dd66b38df102733d509cee20d0"),
                      (OLD,"e38c9ded06e72e8d434dd5221020061408b58d30aa39331cbbf3d221e84d5bfb"),(HERE,None)]:
        if want:assert sha(base/"SHA256SUMS")==want
        for line in (base/"SHA256SUMS").read_text().splitlines():
            h,n=line.split()
            assert sha(base/n)==h,n
    conf=json.loads((HERE/"design.json").read_text())
    assert not conf["formal_start_allowed"] and not conf["new_oos"] and conf["T_lock"] is None
    tables={k:read(OUT/(k+".csv")) for k in ("tests","risk","stress","summary","opportunity","scores","selection")}
    steps=read(OUT/"bridge.csv")
    terminal=read(OUT/"terminal.csv")
    for mode in ("pool","raw"):
        f,choices=forecasts(mode)
        for scene in SCENES:
            items,table=package(mode+"_"+scene)
            d=table("events")
            assert d.key.is_unique and (d.end==d.due//48+5).all()
            assert d[d.status.isin(["UNKNOWN","PENDING_END","AWAIT_MATURITY"])].y.isna().all()
            old=previous(mode,scene,"events.csv").set_index("key").loc[d.key]
            same(old.y,d.y)
            same(old.loss,d.loss)
            same(d.R44_act.eq("VETO"),old.D_act.eq("VETO"))
            z=choices.loc[list(zip(d.code,d.i))]
            o=table("journal")
            assert "px" not in o and "nav" not in table("balances")
            assert o[o.kind.isin(["commit","ex"])].quantity.isna().all()
            for a in TRADERS:
                same(d[a+"_act"].eq("VETO"),z[a])
            for a in ARMS[1:]:
                assert set(o[(o.arm==a)&(o.kind=="intent")].event)==set(d[d[a+"_act"]=="SEND"].key)
                assert not set(o[(o.arm==a)&(o.kind=="sell")].event)&set(d[d[a+"_act"]=="VETO"].key)
            draws=np.load(io.BytesIO(items["draws.npz"]))
            for k,g in d.groupby("code"):
                schedule,tape=plans(d[["code","group","i","date","key","D_act"]],k,g.group.iloc[0])
                np.testing.assert_array_equal(tape,draws[k])
                same([v[-1] for v in schedule],table("rates").query("code==@k").p)
            for sample in ("peers","MY"):
                def result(key):
                    b=tables[key]
                    return b[(b["mode"]==mode)&(b.scene==scene)&(b["sample"]==sample)]
                e=d[(d.code==MY)==(sample=="MY")]
                day=table(sample+"_daily")
                mat=day.iloc[:,1:6].to_numpy()
                same(mat.mean(0),result("stress").iloc[0,4:9])
                s=result("summary").set_index("arm")
                if sample=="peers":
                    v=table("basket").tail(len(day)+1)
                    for j,(a,b) in enumerate([("D","B"),("D","H_R"),("D",None),("DPV","D"),("DPV","DP")]):
                        same(growth(v[a])-(growth(v[b]) if b else day.mean_random_log),mat[:,j]*1e-4)
                else:
                    y=np.log1p(s.active_return)
                    same(mat.sum(0)*1e-4,[y.D-y.B,y.D-y.H_R,y.D-day.mean_random_log.sum(),y.DPV-y.D,y.DPV-y.DP])
                ends=table("random_ends")[sample]
                start=s.terminal.D/(1+s.active_return.D)
                same(np.log(ends/start).mean(),day.mean_random_log.sum())
                win=result("stress").iloc[0].share_beating_draws
                assert (ends<s.terminal.D-.001).mean()<=win<=(ends<s.terminal.D+.001).mean()
                for a in ["R44",*TRADERS]:
                    v=classify(e,a)
                    same([*v,v[11]-v[12]],result("opportunity").set_index("arm").loc[a].iloc[3:])
                if scene!="base":continue
                q=e.dropna(subset=["y","loss"])
                inputs=f[(f.code==MY)==(sample=="MY")]
                same([r[4:] for r in evaluate_prediction(inputs,e)],result("scores").iloc[:,7:])
                err=errors(inputs)
                for L in [60,20,120]:
                    b=result("tests")
                    same([r[3:] for r in test(mat,q,err,L)],b[b.block==L].iloc[:,6:])
                rs=risk(q,len(day),s.active_mdd.D-s.active_mdd.B)
                same(rs[:-1],result("risk").iloc[0,3:-1])
                assert rs[-1]==result("risk").iloc[0,-1]
                sel=result("selection")
                same(decomposition(q)[0],sel[(sel.arm=="D")&(sel.stratification=="code")].iloc[0,7:10])
                ix=(terminal["mode"]==mode)&((terminal.code==MY)==(sample=="MY"))
                total=terminal[ix]
                increments=steps[steps["mode"]==mode].groupby("code").terminal_delta.sum()
                same(increments.reindex(total.code,fill_value=0),total.terminal_delta)
                same(total.terminal_delta.sum(),s.terminal.D-s.terminal.B,.001)
            print(mode,scene,"checked",flush=True)
    print("DRAFT_NOT_LOCKED. Public indicators, decisions, random draws, tests, risk and attribution verified.")

if __name__=="__main__":main()

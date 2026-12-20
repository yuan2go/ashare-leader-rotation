"""Public, checkout-only recomputation of R46 scores, tests, decisions and endpoints."""
from base46 import (HERE,OUT,SCENES,FIRST,ARMS,TRADERS,MY,ORDERED,guard,sha,read,
                    archive,tarfile,io,json,np,pd)
from stats46 import (matched,evaluate_scores,decomposition,risk,test)
from stats import (classify,growth)
from accounts46 import plans
from fit46 import COLUMNS

def same(a,b,tol=1.e-7):
    np.testing.assert_allclose(np.asarray(a,float),np.asarray(b,float),atol=tol,rtol=1e-7,equal_nan=True)

def package(name):
    with tarfile.open(OUT/(name+".tar.xz"),"r:xz") as tar:
        items={a.name:tar.extractfile(a).read() for a in tar}
    def table(k):return read(io.BytesIO(items[k+".csv"]))
    return items,table

def forecasts(mode):
    items,table=package(mode+"_predictions")
    t,f,g=table("targets"),table("forecast"),table("choices")
    base=archive(mode,"predictions","targets.csv").set_index("event").loc[t.event]
    same(base.y,t.y)
    assert base.status.tolist()==t.status.tolist()
    eligible=t.matured>0
    assert (t.loc[eligible,"matured"]==t.loc[eligible,"end"]+1).all()
    assert t.loc[eligible,["y","K","timely","first"]].notna().all().all()
    assert t[t.status.isin(["PENDING_END","UNKNOWN","UNKNOWN_MINUTE","AWAIT_MATURITY"])].K.isna().all()
    assert (t[t.status=="ZERO"].K==0).all()
    q=t[eligible]
    a,b=q.second_down,q.second_up
    expected=np.where((a<0)&(b<0),"NONE",np.where((b<0)|((a>=0)&(a<b)),"DOWN","UP"))
    assert np.array_equal(q["first"],expected)
    assert np.array_equal(q.down.ge(.03-1e-11),a.ge(0)) and np.array_equal(q.up.ge(.03-1e-11),b.ge(0))
    assert set(g.event)==set(t.loc[t.i>=FIRST,"event"])==set(f.event)
    assert not g.event.duplicated().any() and not f.duplicated(["event","arm"]).any()
    same(f.p_up+f.p_dn+f.p_none,1)
    same(f.ek,f.p_dn*f.k_dn+f.p_up*f.k_up+f.p_none*f.k_none,1e-10)
    for arm,r in f.groupby("arm"):
        assert r.pct.notna().eq(r.n>=20).all()
        same(r.ek.le(0)&r.pct.le(.20),r.veto)
        same(g.set_index("event").loc[r.event,arm],r.veto)
    weights=json.loads(items["weights.json"])
    assert set(weights)==set(f.model)
    for z in read(OUT/(mode+"_fits.csv")).itertuples():
        train=t[eligible&(t.matured<z.cut)&t.group.ne(z.group)&t.code.ne(MY)]
        assert len(train)==z.n and train.matured.max()==z.matured<z.cut and z.ready
        same([train["first"].eq(v).sum() for v in ORDERED],[z.down,z.up,z.none])
        for arm in TRADERS:
            key=f"{z.year}-{z.group}-{arm}"
            assert len(weights[key]["mix"])==1+2*len(COLUMNS[arm])
            assert len(f[f.model==key])==z.scored
            same(weights[key]["null"][3],train.K.mean())
    _,ev=package(mode+"_base")
    e=ev("events")
    if mode=="pool":
        files,diag=package("ablation")
        rows=diag("forecast")
        assert len(json.loads(files["weights.json"]))==100
        v=matched(t,rows[rows.arm!="lagged"],e)
        w=matched(t,rows[rows.arm!="volume"],e)
        allrows=pd.concat([v,w[w.arm=="lagged"]],ignore_index=True)
        ref=read(OUT/"ablation.csv")
        for sample in ["peers","MY"]:
            calc=evaluate_scores(allrows[(allrows.code==MY)==(sample=="MY")])
            same([r[3:] for r in calc],ref[ref["sample"]==sample].iloc[:,4:])
    return matched(t,f,e),g.set_index(["code","i"])

def main():
    guard()
    for line in (HERE/"SHA256SUMS").read_text().splitlines():
        h,n=line.split()
        assert sha(HERE/n)==h,n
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
            old=archive(mode,scene,"events.csv").set_index("key").loc[d.key]
            same(old.y,d.y)
            same(old.loss,d.loss)
            same(d.R45_act.eq("VETO"),old.D_act.eq("VETO"))
            same(d.R44_act.eq("VETO"),old.R44_act.eq("VETO"))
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
                schedule,tape=plans(d[["code","group","i","date","key","V_act"]],k,g.group.iloc[0])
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
                    for j,(a,b) in enumerate([("V","B"),("V","H_R"),("V",None),("V","R44"),("V","R45")]):
                        same(growth(v[a])-(growth(v[b]) if b else day.mean_random_log),mat[:,j]*1e-4)
                else:
                    y=np.log1p(s.active_return)
                    same(mat.sum(0)*1e-4,[y.V-y.B,y.V-y.H_R,y.V-day.mean_random_log.sum(),y.V-y.R44,y.V-y.R45])
                ends=table("random_ends")[sample]
                start=s.terminal.V/(1+s.active_return.V)
                same(np.log(ends/start).mean(),day.mean_random_log.sum())
                win=result("stress").iloc[0].share_beating_draws
                assert (ends<s.terminal.V-.001).mean()<=win<=(ends<s.terminal.V+.001).mean()
                for a in ["R44","R45",*TRADERS]:
                    v=classify(e,a)
                    same([*v,v[11]-v[12]],result("opportunity").set_index("arm").loc[a].iloc[3:])
                if scene!="base":continue
                q=e.dropna(subset=["y","loss"])
                inputs=f[(f.code==MY)==(sample=="MY")]
                same([r[3:] for r in evaluate_scores(inputs)],result("scores").iloc[:,6:])
                for L in [60,20,120]:
                    b=result("tests")
                    same([r[3:] for r in test(mat,q,inputs,L)],b[b.block==L].iloc[:,6:])
                rs=risk(q,len(day),s.active_mdd.V-s.active_mdd.B)
                same(rs[:-1],result("risk").iloc[0,3:-1])
                assert rs[-1]==result("risk").iloc[0,-1]
                sel=result("selection")
                same(decomposition(q)[0],sel[(sel.arm=="V")&(sel.stratification=="code")].iloc[0,7:10])
                ix=(terminal["mode"]==mode)&((terminal.code==MY)==(sample=="MY"))
                total=terminal[ix]
                increments=steps[steps["mode"]==mode].groupby("code").terminal_delta.sum()
                same(increments.reindex(total.code,fill_value=0),total.terminal_delta)
                same(total.terminal_delta.sum(),s.terminal.V-s.terminal.B,.001)
            print(mode,scene,"checked",flush=True)
    print("DRAFT_NOT_LOCKED. Public indicators, decisions, random draws, tests, risk and attribution verified.")

if __name__=="__main__":main()

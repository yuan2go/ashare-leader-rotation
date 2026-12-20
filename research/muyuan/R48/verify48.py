"""Read-only, no private bars needed. Recompute the registered family and random schedule."""
from base48 import (HERE, R47, OUT, MY, ARMS, SCENES, CONFIG, np, pd, io, read, sha, guard,
                    plans, package, FIRST, Rules, growth, mdd)
from stats47 import matched
from stats48 import test, risk, DAILY


def same(x,y,tol=1e-7):
    np.testing.assert_allclose(np.asarray(x,float),np.asarray(y,float),rtol=1e-8,atol=tol,equal_nan=True)


def check_events(mode,scene,items,tab):
    e=tab("events")
    _,previous=package(R47/"report",mode,scene)
    ref=previous("events").set_index("key")
    assert e.key.is_unique and set(ref.index)==set(e.key)
    ref=ref.loc[e.key].reset_index()
    for field in ("code","i","due","end","legal","slot","phase","t","status"):
        assert ref[field].equals(e[field]),field
    same(ref.y,e.y)
    same(ref.P_act,e.P)
    same(ref.V_act,e.V)
    assert e.P.eq(e.legal & e.P_A.gt(.001)).all()
    assert e.V.eq(e.legal & e.V_A.gt(.001)).all()
    any_request=e.P|e.V
    same(e.review,np.where(any_request,e.t//48+1,-1))
    assert e.L.eq(e.P & e.route.isin(["BELOW","CONFIRMED"])).all()
    assert e.Q.eq(e.P & e.route.eq("CONFIRMED")).all()
    assert e.QV.eq(e.V & e.route.eq("CONFIRMED")).all()
    delayed=e[e.L|e.QV]
    same(delayed.delayed_slot,delayed.review*48+1+Rules(scene).delay)
    assert (delayed.delayed_slot<delayed.end*48+Rules(scene).delay).all()
    good=e.matured>0
    same(e.loc[good,"matured"],e.loc[good,"end"]+1)
    same(e.loc[good,"P_gain"],ref.loc[good,"A"]*e.loc[good,"P"])
    same(e.loc[good,"P_dk"],ref.loc[good,"dK"]*e.loc[good,"P"])
    j=tab("journal")
    assert "px" not in j and "nav" not in tab("balances")
    assert j.loc[j.kind.isin(["ex","commit"]),"quantity"].isna().all()
    for a in ARMS[1:]:
        orders=j[j.arm==a]
        assert orders[orders.kind=="intent"].event.tolist()==e.key.tolist()
        for y in ("_gain","_dk","_extra"):
            assert e.loc[e[a+"_live"]|e[a+"_unknown"]|e.end.gt(e.matured),a+y].isna().all()
        if a!="B":
            same(e.loc[good & ~e[a],a+"_gain"],0)
        if a in ("Q","L","QV"):
            issued=orders[(orders.kind=="commit")&(orders.reason=="overnight")]
            assert issued.event.tolist()==e[e[a]].key.tolist()
            same(issued.eligible_at,e[e[a]].delayed_slot)
            same(issued.t,e[e[a]].review*48)
    rates=tab("rates")
    with np.load(io.BytesIO(items["draws.npz"])) as draws:
        for k,s in e.groupby("code"):
            g=s.group.iloc[0]
            plan,tape=plans(e,k,g)
            same([r[2:] for r in plan],rates[rates.code==k].iloc[:,2:])
            np.testing.assert_array_equal(tape,draws[k])
            cut=int(s.i.median())
            partial=e[e.i<=cut].copy()
            partial.loc[partial.review>cut,["L","Q"]]=False
            _,short=plans(partial,k,g)
            np.testing.assert_array_equal(short,tape[:,:short.shape[1]])
    return e


def validate(mode,scene,sample,e,tab,high):
    def report(name):
        t=read(OUT/(name+".csv"))
        return t[(t["mode"]==mode)&(t.scene==scene)&(t["sample"]==sample)]
    s=report("summary").set_index("arm")
    acct=report("accounts")
    daily=tab(sample+"_daily")
    d=daily[DAILY].values
    n=len(d)
    same(daily.i,np.arange(FIRST,FIRST+n))
    same(acct.groupby("arm").nav.sum().loc[ARMS],s.loc[ARMS,"terminal"],.001)
    same(d.mean(0),report("stress").iloc[0][DAILY])
    same(d[:,1].mean(),s.loc["Q","bp_B"])
    ends=tab("random_ends")[sample]
    assert len(ends)==CONFIG["random_paths"]
    base=s.loc["Q","terminal"]/(1+s.loc["Q","active_return"])
    same(daily.mean_random_log.sum(),np.log(ends/base).mean())
    if sample=="peers":
        basket=tab("basket").set_index("i").loc[FIRST-1:]
        g={a:growth(basket[a].values) for a in ARMS}
        for a in ARMS:
            v=basket[a].values
            same([v[-1],v[-1]/v[0]-1,mdd(v)],
                 s.loc[a,["terminal","active_return","active_mdd"]])
        recalc=[g["Q"]-g[a] for a in ("H_R","B","P","L")]
        recalc.extend([g["Q"]-daily.mean_random_log.values,g["QV"]-g["Q"]])
        same(d,np.column_stack(recalc)*1e4,1e-6)
    if scene!="base":
        return
    bridge=read(OUT/(mode+"_bridge.csv"))
    for k,t in acct.groupby("code"):
        v=t.set_index("arm")[["nav","shares","cash"]]
        b=bridge[bridge.code==k]
        assert b.key.tolist()==e[(e.code==k)&e.P].key.tolist()
        same(v.loc["Q"]-v.loc["P"],b[["nav","shares","cash"]].sum(),.001)
    q=e[(e.matured>0)&(e.code.eq(MY)==(sample=="MY"))]
    h=high[high.code.eq(MY)==(sample=="MY")]
    for length in CONFIG["blocks"]:
        rows=test(d,q,h,length)
        tests=report("tests")
        tests=tests[tests.block==length]
        assert [r[2] for r in rows]==tests.contrast.tolist()
        same([r[3:] for r in rows],tests.iloc[:,6:])
    r=risk(q,n,s.loc["Q","active_mdd"]-s.loc["B","active_mdd"])
    same(r[:-1],report("risk").iloc[0,3:-1])
    assert r[-1]==report("risk").iloc[0,-1]


def main():
    guard()
    if (HERE/"SHA256SUMS").exists():
        for row in (HERE/"SHA256SUMS").read_text().splitlines():
            digest,name=row.split()
            assert sha(HERE/name)==digest,name
    for mode in ("pool","raw"):
        _,pred=package(R47/"report",mode,"predictions")
        high=matched(pred("targets"),pred("forecast"))
        for scene in SCENES:
            items,tab=package(OUT,mode,scene)
            e=check_events(mode,scene,items,tab)
            for sample in ("peers","MY"):
                validate(mode,scene,sample,e,tab,high)
            print(mode,scene,"verified",flush=True)


if __name__=="__main__":
    main()

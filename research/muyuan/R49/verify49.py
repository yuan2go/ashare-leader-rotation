"""Read only redacted evidence and recompute the historical comparisons."""
from base49 import (guard, HERE, OUT, MY, R48, R47, C, N, CAL, FIRST, ARMS, MODELS, SCENES,
                    np, read, json, io, sha, growth, mdd, package, plans)
from stats49 import test, risk, DAILY
from eval49 import high_set, diagnostics, effects, decompose
from fit49 import COLS


def same(x,y,tol=1e-7):
    np.testing.assert_allclose(np.asarray(x,float),np.asarray(y,float),atol=tol,rtol=1e-8,equal_nan=True)


def forecasts(mode):
    files,tab=package(OUT,mode,"models")
    t,p=tab("targets"),tab("scores")
    h=high_set(t,p)
    _,prior=package(R47/"report",mode,"predictions")
    ref=prior("targets").set_index("event").loc[t.event]
    assert ref.status.tolist()==t.status.tolist()
    for c in ("y","K","loss","end"):
        same(t[c],ref[c])
    assert t.loc[t.matured<0,["loss","K","y"]].isna().all().all()
    good=t[t.matured>0]
    assert (good.matured==good.end+1).all()
    weights=json.loads(files["weights.json"])
    expected=set()
    for r in read(OUT/(mode+"_fits.csv")).itertuples():
        cut=int(np.searchsorted(CAL,str(r.year)))
        z=good[(good.matured<cut)&(good.group!=r.group)&(good.code!=MY)]
        tail=int(z.loss.ge(.05).sum())
        assert r.cut==cut and r.latest==z.matured.max()<cut and r.n==len(z) and r.severe==tail
        assert r.span==z.i.max()-z.i.min()+1 and r.ready==(len(z)>=60 and r.span>=252 and min(tail,len(z)-tail)>=10)
        current=p[p.date.str.startswith(str(r.year))&p.group.eq(r.group)]
        assert len(current)==r.scored
        same(current["null"],tail/len(z))
        for a in MODELS:
            key=f"{r.year}-{r.group}-{a}"
            if r.ready:
                expected.add(key)
                assert len(weights[key]["logit"])==len(weights[key]["ridge"])==1+2*len(COLS[a])
    assert expected==set(weights)
    for a in MODELS:
        v=p[a+"_rank"]
        size=np.where((p[a+"_n"]>=20)&(v>=.8),np.where(v>=.9,0,25),50)
        same(size,p[a+"_size"])
    same(p.P25_size,p.P_size.clip(lower=25))
    return h,p.set_index("event")


def events(mode,scene,items,tab,p):
    e=tab("events")
    _,prev=package(R48/"report",mode,scene)
    old=prev("events")
    assert e.key.is_unique and e.key.tolist()==old.key.tolist() and e.B_status.tolist()==old.status.tolist()
    for name in ("i","due","end"):
        same(e[name],old[name])
    same(e.due//48+5,e.end)
    same(e.Repair_loss.where(e.matured>0),old.P_loss)
    good=e.matured>0
    same(e.loc[good,"matured"],e.loc[good,"end"]+1)
    for c in ("y","K","loss"):
        same(e.loc[good,"B_"+c],old.loc[good,c])
        assert e.loc[~good,"B_"+c].isna().all()
    journal=tab("journal")
    assert "px" not in journal and "nav" not in tab("balances")
    assert journal.loc[journal.kind.isin(["ex","commit"]),"quantity"].isna().all()
    for a in ARMS:
        sent=journal[(journal.arm==a)&journal.kind.eq("intent")]
        assert sent.event.tolist()==e.loc[e[a+"_size"]>0,"key"].tolist()
        same(sent.eligible_at,e.loc[e[a+"_size"]>0,"due"])
        if a in MODELS:
            for c in ("_prob","_rank","_n","_size","_loss_hat"):
                same(e[a+c],p.loc[e.event,a+c])
        if a in MODELS or a=="P25":
            for c in ("_y","_loss","_K","_extra"):
                s=e[a+"_size"]
                want=np.where(s==0,e["H_R"+c],np.where(s==25,e["Quarter"+c],e["B"+c]))
                same(e[a+c],want)
    rates=tab("rates")
    with np.load(io.BytesIO(items["draws.npz"])) as f:
        for k,t in e.groupby("code"):
            group=t.group.iloc[0]
            rows,mask=plans(e,k,group)
            same([r[2:] for r in rows],rates[rates.code==k].iloc[:,2:])
            np.testing.assert_array_equal(f[k],mask)
            _,short=plans(e[e.i<=int(t.i.median())],k,group)
            np.testing.assert_array_equal(short,mask[:,:short.shape[1]])
    return e


def check_panel(mode,scene,sample,e,tab,h):
    def report(name):
        z=read(OUT/(name+".csv"),keep_default_na=False,na_values=[""])
        return z[(z["mode"]==mode)&(z.scene==scene)&(z["sample"]==sample)]
    acc=report("accounts")
    summary=report("summary").set_index("arm")
    same(acc.groupby("arm").nav.sum().loc[ARMS],summary.loc[ARMS,"terminal"],.001)
    daily=tab(sample+"_daily")
    d=daily[DAILY].values
    same(daily.i,np.arange(FIRST,FIRST+len(d)))
    same(d.mean(0),report("stress").iloc[0][DAILY])
    same(d[:,1].mean(),summary.loc["P","bp_B"])
    ends=tab("random_ends")[sample]
    assert len(ends)==N
    start=summary.loc["B","terminal"]/(1+summary.loc["B","active_return"])
    same(daily.mean_random_log.sum(),np.log(ends/start).mean())
    if sample=="peers":
        v=tab("basket").set_index("i").loc[FIRST-1:]
        g={a:growth(v[a].values) for a in ARMS}
        g["random"]=daily.mean_random_log.to_numpy()
        for a in ARMS:
            x=v[a].values
            same([x[-1],x[-1]/x[0]-1,mdd(x)],summary.loc[a,["terminal","active_return","active_mdd"]])
        for col in DAILY:
            a,b=col.split("_",1)
            same((g[a]-g[b])*1e4,daily[col],1e-6)
    q=e[(e.code.eq(MY)==(sample=="MY"))&(e.matured>0)].copy()
    q["y"],q["loss"],q["K"]=q.B_y,q.B_loss,q.B_K
    computed={}
    def emit(name,*row):
        computed.setdefault(name,[]).append(row)
    effects(q,emit)
    if scene=="base":
        sub=h[h.code.eq(MY)==(sample=="MY")]
        diagnostics(q,"B",emit)
        diagnostics(sub,"high",emit)
        decompose(q,emit)
        for length in C["blocks"]:
            rows=test(d,q,sub,length)
            t=report("tests")
            t=t[t.block==length]
            assert t.contrast.tolist()==[r[2] for r in rows]
            same([r[3:] for r in rows],t.iloc[:,6:])
        rr=risk(q,len(d),summary.loc["P","active_mdd"]-summary.loc["B","active_mdd"])
        same(rr[:-1],report("risk").iloc[0,3:-1])
        assert rr[-1]==report("risk").iloc[0,-1]
        extra=read(OUT/"posthoc.csv")
        for src,dst in [("B","P"),("P","V"),("B","V"),("B","D")]:
            steps=(read(OUT/(mode+"_bridge.csv")) if dst=="P" else
                   extra[(extra["mode"]==mode)&(extra.src==src)&(extra.dst==dst)])
            for k,u in acc.groupby("code"):
                a=u.set_index("arm")[["nav","shares","cash"]]
                b=steps[steps.code==k]
                assert b.key.tolist()==e.loc[(e.code==k)&(e[src+"_size"]!=e[dst+"_size"]),"key"].tolist()
                same(a.loc[dst]-a.loc[src],b[["nav","shares","cash"]].sum(),.001)
    for name,n in [("effects",1),("scores",2),("decomposition",1)]:
        if name not in computed:
            continue
        keys={tuple(r[:n]):r[n:] for r in computed[name]}
        t=report(name)
        assert len(t)==len(keys)
        for row in t.iloc[:,3:].itertuples(index=False,name=None):
            same(keys[row[:n]],row[n:])


if __name__=="__main__":
    guard()
    if (HERE/"SHA256SUMS").exists():
        for line in (HERE/"SHA256SUMS").read_text().splitlines():
            digest,path=line.split()
            assert sha(HERE/path)==digest,path
    for mode in ("pool","raw"):
        h,p=forecasts(mode)
        for scene in SCENES:
            data,tab=package(OUT,mode,scene)
            e=events(mode,scene,data,tab,p)
            for sample in ("peers","MY"):
                check_panel(mode,scene,sample,e,tab,h)
            print(mode,scene,"verified",flush=True)

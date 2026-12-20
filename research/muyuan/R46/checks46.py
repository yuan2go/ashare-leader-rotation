"""Offline regression and independent clock checks. Never authorizes an order."""
import copy
from base46 import (np,pd,MY,TMP,OUT,SCENES,TRADERS,ARMS,json,universe,panel,CAL,check,
                    archive,save,read)
from paths46 import clock,observed,side,ranges
from fit46 import signal,factors,COLUMNS,predict,rank
from accounts46 import simulate,plans

def cases():
    np.testing.assert_array_equal(side(np.array([-.031,-.03,-.029,.029,.03,.031])),[-1,-1,0,0,1,1])
    for o,h,l,expected in [([100],[104],[96],"AMBIGUOUS"),([103],[104],[96],"UP"),
            ([97],[104],[96],"DOWN"),([100],[102],[98],"NONE"),
            ([100,100],[101,103],[97,99],"DOWN")]:
        assert ranges(*(np.array(a) for a in (o,h,l)),100)==expected
    rng=np.random.default_rng(4601)
    o=np.full((80,48),100.)
    c=o+rng.normal(0,1,o.shape)
    v=rng.uniform(1,8,o.shape)
    z=factors(o,c,v)
    np.testing.assert_allclose(z,factors(o*.5,c*.5,v*100),equal_nan=True,atol=1e-10)
    for cut in (25,33,59):
        np.testing.assert_allclose(z[:cut],factors(o[:cut],c[:cut],v[:cut]),equal_nan=True)
    assert np.isnan(factors(o,o.copy(),v)[-1,[0,1,2,3,5,6,8,10,11]]).all()

def direct(m,t):
    # Slow independent day-by-day oracle. Evaluate mature rows on the common clock.
    for a in t[t.matured>0].itertuples():
        price=m.ro[a.i+1]*m.factor[a.i+1]
        dn=up=-1
        for offset,j in enumerate(range(a.i+1,a.i+7)):
            for slot,p in enumerate([m.ro[j],*m.mc[j]]):
                z=p*m.factor[j]/price
                if dn<0 and z<=.97+1.e-12:dn=49*offset+slot
                if up<0 and z>=1.03-1.e-12:up=49*offset+slot
        assert dn==a.second_down and up==a.second_up
        name="NONE" if max(dn,up)<0 else ("UP" if dn<0 or 0<=up<dn else "DOWN")
        assert name==a.first and a.matured==a.end+1
    # Truncation and missing-day behavior.
    i=int(t[t.matured>0].i.iloc[-1])
    z=copy.copy(m)
    z.end=i+6
    assert pd.isna(observed(z,i)[0])
    z.end=m.end
    z.black=m.black|{i+3}
    assert pd.isna(observed(z,i)[0])

def causal(m,mode):
    d=read(TMP/(mode+"_base")/"decisions.csv")
    rule=read(TMP/(mode+"_choices.csv")).set_index(["code","i"])[TRADERS].to_dict("index")
    old=d.set_index("key")[["R44_act","R45_act"]].rename(columns=lambda s:s[:-4]).eq("VETO").to_dict("index")
    allrows=simulate(m,"base",rule,old)
    scores=signal(m)
    models=json.loads((TMP/(mode+"_weights.json")).read_text())
    offers=d[d.code==m.k].sort_values("i")
    day=int(offers.i.iloc[-2])
    for cut in [day,day+1,day+5,m.idx["2024-12-31"],m.end-1]:
        x=copy.deepcopy(m)
        x.end=cut
        for a in (x.c,x.o,x.mo,x.mc,x.close,x.bar,x.daily):a[cut+1:]=np.nan
        x.high[cut+1:]=False
        x.F={j:v for j,v in x.F.items() if j<=cut}
        x.alert={j:v for j,v in x.alert.items() if j<=cut}
        prefix=signal(x)
        np.testing.assert_allclose(prefix.iloc[:cut+1],scores.iloc[:cut+1],equal_nan=True)
        idx=np.flatnonzero(x.high&(np.arange(len(CAL))>=cut-252))
        for a in TRADERS:
            md=models[CAL[cut][:4]+"-"+m.g+"-"+a]
            p,q=[predict(md,z[COLUMNS[a]].iloc[idx].to_numpy()) for z in (scores,prefix)]
            np.testing.assert_array_equal(p,q)
        l,r,_,_,books=simulate(x,"base",{k:v for k,v in rule.items() if k[1]<=cut},old)
        assert l==[v for v in allrows[0] if v[2]<=cut]
        assert r==[v for v in allrows[1] if v[3]<=cut]
        for a,b in books.items():assert b.orders==[o for o in allrows[-1][a].orders if o[1]//48<=cut]

def main():
    check();cases()
    ms=clock(universe())
    checks=[]
    for mode in ["pool","raw"]:
        sub=panel(ms,mode)
        t=read(TMP/(mode+"_targets.csv"))
        for k,m in sub.items():direct(m,t[t.code==k])
        for k in [MY,"600428"]:causal(sub[k],mode)
        for scene in SCENES:
            home=TMP/(mode+"_"+scene)
            z=read(home/"ledger.csv.gz")
            o=read(home/"orders.csv.gz")
            d=read(home/"decisions.csv")
            assert not z.duplicated(["code","arm","i"]).any()
            assert z.groupby(["code","i"]).arm.size().eq(len(ARMS)).all()
            assert z.external.eq(0).all() and z[["sale","reserve","fresh"]].min().min()>=0
            if mode=="raw":
                assert o[o.kind.isin(["cover","reinvest","initial","sell"])].quantity.mod(100).eq(0).all()
            for kind in ["commit","intent","dividend","residual"]:
                r=o[o.kind==kind]
                assert (r.eligible_at>r.t).all()
                if kind in ["dividend","residual"]:assert (r.eligible_at==(r.t//48+1)*48).all()
            stream=np.load(home/"draws.npz")
            for k,p in d.groupby("code"):
                rows,mask=plans(d[d.i<=int(p.i.median())],k,p.group.iloc[0])
                np.testing.assert_array_equal(mask,stream[k][:,:len(rows)])
            checks.append([mode,scene,len(z),len(o),len(d),d.V_act.eq("VETO").sum(),len(sub)*1000])
    save(OUT/"checks.csv",checks,"mode scene ledger journal common veto draws")
    print("Two full barrier checks, 20 suffix perturbations, clock cases, eight ledgers and random prefixes verified.")

if __name__=="__main__":main()

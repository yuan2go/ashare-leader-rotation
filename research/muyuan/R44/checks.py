"""Gate tests over the sealed historical inputs."""
from replay import (np,pd,universe,inputs,simulate,copy,PRIVATE,REPORT,ARMS,MY,
                    guard,save,read,SCENES,authorize,Rules,Book,lock)
from control import plans

def unchanged(m,models,refs):
    """Suffix perturbation and signal-prefix truncation. No label columns required."""
    full=simulate(m,"base",models,refs)
    dd=pd.DataFrame(full[1])
    assert not dd.empty
    t=int(dd.iloc[-2,3])
    for cut in (t,t+1,t+5,m.idx["2024-12-31"],m.end-1):
        x=copy.deepcopy(m)
        for arr in (x.o,x.c,x.close,x.bar,x.daily,x.x):
            arr[cut+1:]=np.nan
        x.F={k:v for k,v in x.F.items() if k<=cut}
        x.alert={k:v for k,v in x.alert.items() if k<=cut}
        visible={k:v for k,v in refs.items() if k[0]==m.k and k[1]//48<=cut}
        prefix=simulate(x,"base",models,visible,stop=cut)
        assert prefix[0]==[r for r in full[0] if r[2]<=cut]
        assert prefix[1]==[r for r in full[1] if r[3]<=cut]
        assert prefix[3]==[r for r in full[3] if r[3]//48<=cut]
    return len(dd)

def main():
    guard("historical")
    ms=universe()
    receipts=[]
    for mode in ("pool","raw"):
        models,ref=inputs(mode)
        for k in (MY,"600428"):
            unchanged(ms[k].mode(mode=="raw"),models,ref)
        for scene in SCENES:
            h=PRIVATE/(mode+"_"+scene)
            z=read(h/"ledger.csv.gz")
            o=read(h/"orders.csv.gz")
            e=read(h/"events.csv")
            rates=read(h/"rates.csv")
            d=read(h/"decisions.csv")
            skip=e[e.D_act=="VETO"]
            assert not set(skip.key)&set(o.loc[(o.arm=="D")&(o.kind=="sell"),"event"])
            assert ((e.D<=0)==e.D_act.eq("VETO")).all()
            assert not len(e[e.status.isin(["PENDING_END","UNKNOWN"])].dropna(subset=["y"]))
            assert not z.duplicated(["code","arm","i"]).any()
            assert z.groupby(["code","i"]).arm.size().eq(len(ARMS)).all()
            if mode=="raw":
                q=o[o.kind.isin(["cover","reinvest","initial","sell"])].quantity
                assert q.mod(100).eq(0).all()
            assert o[o.kind=="commit"].eval("eligible_at>t").all()
            assert o[o.kind=="intent"].eval("eligible_at>t").all()
            stream=np.load(h/"draws.npz")
            for k,p in d.groupby("code"):
                bound=int(p.i.median())
                truncated=d[d.i<=bound]
                a,b=plans(truncated,k,p.group.iloc[0])
                assert np.array_equal(b,stream[k][:,:len(a)])
                assert np.allclose([r[-1] for r in a],rates[rates.code==k].p.values[:len(a)])
                assert stream[k].shape==(1000,len(p))
            receipts.append([mode,scene,len(z),len(o),len(d),len(skip),d.code.nunique()*1000])
    save(REPORT/"checks.csv",receipts,"mode scene ledger journal common veto draws")
    print("20 real prefix cuts x 7 arms. 8 complete ledgers and all random prefixes verified.")

if __name__=="__main__":main()

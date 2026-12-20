"""Private historical acceptance checks, including unit counterexamples and suffix perturbation."""
import copy
from base45 import (np,pd,OLD,TMP,OUT,ARMS,TRADERS,SCENES,Book,Rules,lock,old,MY,WIDTH,read,save,
                    json,universe,check,FIRST)
from models import signals,gate,predict
from state_contract import scale_free
from accounts45 import simulate,plans
from inference import holm,decomposition

def scaling(ms):
    models,_=old.inputs("pool")
    prev=read(OLD/"report/units.csv").set_index("key")
    new=json.loads((TMP/"pool_models.json").read_text())
    f=read(TMP/"pool_forecasts.csv.gz")
    forecasts=f[f.arm=="D"].set_index(["code","i"])
    e=read(TMP/"pool_base"/"decisions.csv")
    out=[]
    for k,sec in e.groupby("code"):
        m=ms[k].mode(False)
        h=Book("H_R",Rules())
        start=m.start
        for a in sec.itertuples():
            for i in range(start,a.i+1):h.day(m,i)
            start=a.i+1
            s=old.sell_pre(m,h,lock(m,h,a.i,"H"))
            md=models["sell-"+a.date[:4]+"-"+m.g+"-D"]
            result=[];scores=[];actions=[];err=[]
            for factor in (1.,2.,.5):
                u=[s[0]/factor,*(v*factor for v in s[1:4]),*s[4:]]
                err.append(np.max(abs(scale_free(u)-scale_free(s))))
                vec=m.vec("sell",a.i*48+47,u)
                result.append(float(md.predict(vec[:len(md.med)]))*10000)
                x=copy.copy(m)
                for field in ("o","c","bar","close"):setattr(x,field,getattr(m,field)/factor)
                # Freeze the raw volume and monetary feed. Verify the transformed price
                # return series is identical; no balance, money or scale can enter X.
                z=slice(a.i-252,a.i+1)
                np.testing.assert_allclose(x.c[z][1:]/x.c[z][:-1],m.c[z][1:]/m.c[z][:-1])
                days=np.flatnonzero(m.high & (np.arange(len(m.c))<=a.i)&(np.arange(len(m.c))>=a.i-252))
                assert days[-1]==a.i
                mat=signals(x)[1][days,:WIDTH["D"]]
                pred=predict(new[a.date[:4]+"-"+m.g+"-D"],mat)["ev"]
                scores.append(pred[-1])
                actions.append(gate(days,pred)[-1][-1])
            np.testing.assert_allclose(result,prev.loc[a.key,["score_bp","twice_bp","half_bp"]].values.astype(float))
            assert np.ptp(scores)==0 and len(set(actions))==1 and actions[0]==(a.D_act=="VETO")
            assert abs(scores[0]-forecasts.loc[k,a.i].ev)<1e-10 and max(err)<1e-12
            out.append([k,a.key,len(set(v<=0 for v in result))>1,max(err),np.ptp(scores),len(set(actions))>1])
    assert len(out)==len(prev)
    save(OUT/"units.csv",out,"code key R44_flip ratio_error ev_range D_flip")

def causal(m,mode):
    e=read(TMP/(mode+"_base")/"decisions.csv")
    rule=read(TMP/(mode+"_choices.csv")).set_index(["code","i"])[TRADERS].to_dict("index")
    prev=e.set_index("key").R44_act.to_dict()
    full=simulate(m,"base",rule,prev)
    scores=signals(m)
    years=json.loads((TMP/(mode+"_models.json")).read_text())
    t=int(e[e.code==m.k].i.iloc[-2])
    for cut in (t,t+1,t+5,m.idx["2024-12-31"],m.end-1):
        x=copy.deepcopy(m)
        x.end=cut
        for arr in (x.o,x.c,x.close,x.bar,x.daily,x.x):arr[cut+1:]=np.nan
        x.F={k:v for k,v in x.F.items() if k<=cut}
        x.alert={k:v for k,v in x.alert.items() if k<=cut}
        x.high[cut+1:]=False
        obs=signals(x)
        days=np.flatnonzero(x.high & (np.arange(len(x.c))>=cut-252))
        for a in WIDTH:
            j=int(a!="Level")
            md=years[m.dates[cut][:4]+"-"+m.g+"-"+a]
            base,visible=[predict(md,q[j][days,:WIDTH[a]])["ev"] for q in (scores,obs)]
            np.testing.assert_array_equal(base,visible)
            np.testing.assert_array_equal(gate(days,base)[2],gate(days,visible)[2])
        rows,actions,_,_,books=simulate(x,"base",{k:v for k,v in rule.items() if k[1]<=cut},prev)
        assert rows==[r for r in full[0] if r[2]<=cut]
        assert actions==[r for r in full[1] if r[3]<=cut]
        for a,b in books.items():assert b.orders==[r for r in full[-1][a].orders if r[1]//48<=cut]

def main():
    check()
    np.testing.assert_allclose(holm(np.array([.02,.007,.12])),[.04,.021,.12])
    e=pd.DataFrame({"code":["a","a","b"],"D_act":["SEND","VETO","SEND"],"y":[.02,-.01,-.05]})
    np.testing.assert_allclose(decomposition(e)[0],[100/3,50,-50/3])
    days=np.arange(21);x=np.array([-1.]*4+[1.]*16+[-.1])
    assert gate(days,x)[2][-1] and not gate(days[:20],x[:20])[2].any()
    assert not gate(days,np.full(21,-.1))[2][-1]
    ms=universe()
    scaling(ms)
    receipts=[]
    for mode in ("pool","raw"):
        for k in (MY,"600428"):causal(ms[k].mode(mode=="raw"),mode)
        for scene in SCENES:
            h=TMP/(mode+"_"+scene)
            z=read(h/"ledger.csv.gz")
            o=read(h/"orders.csv.gz")
            d=read(h/"decisions.csv")
            assert not z.duplicated(["code","arm","i"]).any()
            assert z.groupby(["code","i"]).arm.size().eq(len(ARMS)).all()
            assert z.external.eq(0).all() and z[["sale","reserve","fresh"]].min().min()>=0
            if mode=="raw":
                assert o[o.kind.isin(["cover","reinvest","initial","sell"])].quantity.mod(100).eq(0).all()
            for kind in ["commit","intent","dividend","residual"]:
                r=o[o.kind==kind]
                assert (r.eligible_at>r.t).all()
                if kind in ["dividend","residual"]:assert (r.eligible_at==(r.t//48+1)*48).all()
            stream=np.load(h/"draws.npz")
            for k,p in d.groupby("code"):
                bound=int(p.i.median())
                rows,mask=plans(d[d.i<=bound],k,p.group.iloc[0])
                np.testing.assert_array_equal(mask,stream[k][:,:len(rows)])
            receipts.append([mode,scene,len(z),len(o),len(d),d.D_act.eq("VETO").sum(),d.code.nunique()*1000])
    save(OUT/"checks.csv",receipts,"mode scene ledger journal common veto draws")
    print("188 rescalings in both directions, 20 account and score prefix cuts, eight ledgers, random prefixes verified.")

if __name__=="__main__":main()

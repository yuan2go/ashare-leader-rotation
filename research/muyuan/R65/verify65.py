"""Recalculate budget accounting, schedule, alerts and matched effects independently."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from signals65 import (LAYERS,ROOT,PROTOCOL,PREV,NAMES,ARMS,CORE,BASE,POOL,MY,BEGIN,LIMIT,
                       read,save,sealed,digest,check_files,check_dev)
from book65 import MAIN,CAPITAL
from verify63 import inspect_cash
from diagnostics65 import DATES,compute
from journal65 import audit
from score65 import holm

REPORT = PROTOCOL.parent/"report"


def public():
    meta = read(REPORT/"manifest.json")
    check_files(REPORT,meta["public"])
    check_files(REPORT.parent,meta["methods"])
    assert digest(PROTOCOL)==meta["inputs"]["protocol"] and digest(PREV)==meta["inputs"]["previous"]
    power = read(REPORT/"power.json")
    diag = read(REPORT/"diagnostics.json")
    for l,r in read(REPORT/"results.json").items():
        tests = r["tests"]
        before = {k:t.copy() for k,t in tests.items()}
        holm(tests,l)
        assert tests==before and len(tests)==12
        for k,t in tests.items():
            arm,_,ref,metric = k.split("_")
            assert t["verdict"]=="INCONCLUSIVE" and t["formal_p"]==1
            assert t["power"]==power[l]["tests"][k]["power"]
            for source,key in [("matched","effect"),("actual","actual")]:
                x = r["replay"]["2"][source]
                v = x[arm]["annual"]-x[ref]["annual"] if metric=="return" else x[ref]["dd"]-x[arm]["dd"]
                assert abs(v-t[key])<1e-12
            events = r["crisis"]["events"]
            assert t["crisis_wins"]==sum(e["whole"][k]>0 for e in events)
            assert t["minimum_leave_one_out"]==min(e["drop"][k] for e in events)
        for tag,name,capital in [("main","replay",450000),("muyuan","muyuan",22500)]:
            for s in ("2","7"):
                a = r[name][s]["actual"]
                for k,x in diag[l][tag][s].items():
                    arm,ref = k.split("_vs_")
                    assert abs(x["net"]-capital*(a[arm]["net"]-a[ref]["net"]))<1e-7
                    assert abs(x["net"]-(x["down"]-x["lost"]+x["other"]-x["fees"]-x["impact"]))<1e-7
    print("Public hashes, matched effects, Holm, power, events and cash identities OK")


def projection(p,pred,b,x,raw):
    prev = np.roll(b[...,0],1,axis=0)
    prev[0] = CAPITAL
    costs = (b[...,:7,2:4].sum(-1)/prev[...,:7]).mean(2)
    errors = []
    for j,c in enumerate(POOL):
        g = p[p.code==c].sort_values("i")
        sig = pred[pred.code==c].set_index("i")[ARMS]
        w = np.full((len(g),len(ARMS)),.8)
        for i in range(1,len(g)):
            w[i] = w[i-1]
            if (i-1)%5==0 and BEGIN+i-1 in sig.index:
                a = sig.loc[BEGIN+i-1].to_numpy()
                w[i,np.isfinite(a)] = a[np.isfinite(a)]
        t = np.flatnonzero(g.can_buy&g.can_sell)
        w = w[t]
        X = np.c_[np.ones(len(t)),g.lag_hv.to_numpy()[t]]
        d = np.diff(np.r_[t,len(g)])[:,None]
        beta = np.linalg.lstsq(X*np.sqrt(d),w*np.sqrt(d),rcond=None)[0]
        e = w-X@beta
        scale = abs(e).max(0)
        z = .8+.15*e/np.where(scale>1e-12,scale,np.inf)
        errors.append(abs(X.T@((z-.8)*d)/d.sum()).max())
        op = (g.open*g.adj_factor).to_numpy()[t]
        gain = np.r_[op[1:],g.mark.iloc[-1]]/op-1
        for weight,ref in [(z,x),(w,raw)]:
            expected = np.zeros_like(ref[:,j])
            for day,v in zip(np.r_[t[1:],len(g)-1],gain[:,None]*weight):
                expected[day] += v
            np.testing.assert_allclose(expected-costs[:,j,None],ref[:,j],atol=1e-12,rtol=0)
    assert max(errors)<1e-10
    return float(max(errors))



def warning_check(w,r,stats):
    starts = [DATES.get_loc(e["start"]) for e in r["crisis"]["events"]]
    for key,summary in stats.items():
        values = w[:,:,CORE.index(key)].mean(1)
        transitions = [i-1 for i in range(1,len(w)) if values[i]<=.75+1e-12<values[i-1]]
        leads = [max([d-i for i in transitions if 1<=d-i<=10]+[0]) for d in starts]
        assert leads==[e["lead"] for e in summary["events"]]
        assert len(transitions)==summary["alarms"]
        assert summary["false"]==sum(i+10<len(w) and not any(i<d<=i+10 for d in starts) for i in transitions)


def verify(ev,out):
    check_dev(out)
    check_files(out,read(out/"score.lock"))
    check_files(ev/"R64/v1",read(PREV)["private"])
    assert digest(ev/"R63/v1/prices.parquet")==read(out/"inputs.lock")["prices"]
    diag = compute(ev,out)
    assert read(out/"diagnostics.json")==diag
    pred,m = sealed(out,"eval")
    price = pd.read_parquet(ev/"R63/v1/prices.parquet",filters=[("i",">=",BEGIN)])
    results = read(out/"results.json")
    report = {}
    for layer in LAYERS:
        q = pred[pred.layer==layer]
        plan = q[(q.i-BEGIN)%5==0].sort_values(["code","i"])
        last = plan.groupby("code").P.shift().fillna(.8)
        np.testing.assert_allclose(plan["T"],np.where(plan.P>last,last,plan.P))
        np.testing.assert_allclose(plan.S,plan.P-(plan.P-last).clip(lower=0)/2)
        total = plan[plan.code!=MY].groupby("i")[["P","U"]].sum()
        np.testing.assert_allclose(total.P,total.U,atol=1e-11,rtol=0)
        for s in (2,7):
            with np.load(out/f"{layer}_{s}.npz") as z:
                b,x,u,w = z["ledger"],z["matched"],z["unmatched"],z["targets"]
            assert b.shape==(len(DATES),len(POOL),len(NAMES),7)
            n = inspect_cash(price,b,s)
            err = projection(price,q,b,x,u)
            with np.load(ev/f"R64/v1/{layer}_{s}.npz") as old:
                np.testing.assert_array_equal(b[:,:,[0,1,2,4,7,8,-1]],old["ledger"][:,:,[0,5,1,2,4,9,-1]])
            for tag,sel in [("replay",MAIN),("muyuan",~MAIN)]:
                for j,k in enumerate(NAMES):
                    calc = b[-1,sel,j,0].sum()/(CAPITAL*sel.sum())-1
                    assert abs(results[layer][tag][str(s)]["actual"][k]["net"]-calc)<1e-12
            warning_check(w[:,MAIN],results[layer],diag[layer]["main"]["warning"])
            report[layer+str(s)] = dict(rows=int(b[...,0].size),trades=n,match_error=err)
    chain,parent,rows,h = audit(ev/"R62/v3",ev/"R64/v1",out)
    assert len(chain)==len(parent)==len(rows)==1
    return dict(ledgers=report,head=h,forecasts=0,common_arms_reconciled=7)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    public()
    if len(sys.argv)>1:
        out = Path(sys.argv[2])
        x = verify(Path(sys.argv[1]),out)
        assert x==read(REPORT/"crosscheck.json")
        assert read(REPORT/"manifest.json")["private"]==read(out/"score.lock")
        for k in ("results","diagnostics","power","genesis"):
            assert read(REPORT/(k+".json"))==read(out/(k+".json"))
        print(x)

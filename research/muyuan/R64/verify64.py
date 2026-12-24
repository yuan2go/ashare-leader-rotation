"""Public checks and optional private re-accounting. Additional descriptive P/F diagnostics only."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

from signals64 import (ROOT,PROTOCOL,PREV,ARMS,BASE,NAMES,POOL,LAYERS,CAL,BEGIN,LIMIT,
                       check_files,read,save,digest,sealed,check_dev)
from verify63 import inspect_cash,projection,schedule,ARMS as OLD
from book64 import MAIN,CAPITAL
from journal64 import audit
from score64 import holm,DATES,LEFT,RIGHT,DAY
from measure63 import draw

REPORT = PROTOCOL.parent/"report"


def public():
    meta = read(REPORT/"manifest.json")
    check_files(REPORT,meta["public"])
    check_files(REPORT.parent,meta["methods"])
    assert digest(PROTOCOL)==meta["inputs"]["protocol"] and digest(PREV)==meta["inputs"]["previous"]
    power = read(REPORT/"power.json")
    for layer,r in read(REPORT/"results.json").items():
        tests = r["tests"]
        before = {k:t.copy() for k,t in tests.items()}
        holm(tests,layer)
        assert tests==before and len(tests)==8
        for k,t in tests.items():
            arm,metric = k.split("_")[-2:]
            assert t["verdict"]=="INCONCLUSIVE" and t["formal_p"]==1
            assert t["power"]==power[layer]["tests"][k]["power"]
            for source,key in [("matched","effect"),("actual","actual")]:
                x = r["replay"]["2"][source]
                v = x["J"]["annual"]-x[arm]["annual"] if metric=="return" else x[arm]["dd"]-x["J"]["dd"]
                assert abs(v-t[key])<1e-12
            events = r["crisis"]["events"]
            assert t["crisis_wins"]==sum(e["whole"][k]>0 for e in events)
            assert t["minimum_leave_one_out"]==min(e["drop"][k] for e in events)
    assert read(REPORT/"genesis.json")["forecasts"]==0
    print("Verified public R64 effects, events, power, Holm and file hashes")


def check_events(r,x,b,m):
    # Dilation over the next ten sessions, counting starts, without the cluster builder.
    days = m.index.to_numpy()
    shocks = (m.q>=.95)&(m.market_negative>=.8)
    intervals = []
    for i in days[shocks]:
        if not shocks.loc[i-10:i-1].any():
            intervals.append([i])
        if not shocks.loc[i+1:i+10].any():
            intervals[-1].append(i+10)
    intervals = [(l,h) for l,h in intervals if l>=BEGIN and h<=LIMIT]
    assert len(intervals)==r["crisis"]["n"]
    eq = b[...,0][:,MAIN,:5].sum(1)
    prev = np.roll(eq,1,axis=0)
    prev[0] = CAPITAL*MAIN.sum()
    actual = eq/prev-1
    onset = []
    for (l,h),e in zip(intervals,r["crisis"]["events"]):
        assert str(CAL[l].date())==e["start"] and str(CAL[h].date())==e["end"]
        window = (DAY>=l)&(DAY<=h)
        d = draw(x[window].T)
        y = np.prod(1+actual[window],axis=0)-1
        for j,k in enumerate(BASE):
            assert abs(d[j]-d[4]-e["whole"]["J_vs_"+k+"_dd"])<1e-12
        onset.append(dict(start=e["start"],prior_cut=e["below_F"],
            first_close_diff=float(actual[l-BEGIN,4]-actual[l-BEGIN,0]),
            episode_net_diff=float(y[4]-y[0]),episode_P_minus_F=float(y[2]-y[0])))
    def compare(mask):
        a = x[mask]
        return dict(annual=float(242*(a[:,2]-a[:,0]).mean()),dd=float(draw(a[:,0])-draw(a[:,2])))
    return dict(onset=onset,posthoc_P_vs_F=dict(full=compare(DAY>=BEGIN),
        without_overlap=compare((DAY+10<LEFT)|(DAY>=RIGHT)),
        years={str(y):compare(DATES.year==y) for y in DATES.year.unique()}))


def verify(ev,out,stamp):
    check_dev(out)
    check_files(out,read(out/"score.lock"))
    check_files(ev/"R63/v1",read(PREV)["private"])
    assert digest(ev/"R63/v1/prices.parquet")==read(out/"inputs.lock")["prices"]
    p = pd.read_parquet(ev/"R63/v1/prices.parquet",filters=[("i",">=",BEGIN)])
    pred,m = sealed(out,"eval")
    a = pd.read_parquet(ev/"R63/v1/eval.parquet")
    assert a[["i","layer","code"]].equals(pred[["i","layer","code"]])
    history = pd.read_parquet(ev/"R62/v3/FIXED_ONLY.parquet",columns=["i","market_rms"])
    rms = history.groupby("i").market_rms.first()
    rank = [np.count_nonzero(rms.loc[i-252:i-1]<=rms.loc[i])/252 for i in m.index]
    np.testing.assert_array_equal(rank,m.q)
    active = m.q.reindex(a.i).to_numpy()>=.8
    assert np.isfinite(m.q).all()
    joint = np.minimum(.8,np.minimum(a.P,a.EW))
    np.testing.assert_allclose(pred.J,np.where(active,joint,.8),rtol=0,atol=1e-13)
    np.testing.assert_allclose(pred.A,joint)
    assert np.array_equal(np.minimum(pred.E,pred.P),pred.J)
    ledgers,extra = {},{}
    results = read(out/"results.json")
    for layer in LAYERS:
        r = results[layer]
        # Relabel the 13 numeric columns positionally for R63's independent least-squares check.
        q = pred.loc[pred.layer==layer,["i","code",*ARMS]].copy()
        q.columns = ["i","code",*OLD]
        for s in (2,7):
            with np.load(out/f"{layer}_{s}.npz") as z:
                b,x,u = z["ledger"],z["matched"],z["unmatched"]
            assert b.shape==(len(DAY),len(POOL),len(NAMES),7)
            n = inspect_cash(p,b,s)
            err = projection(p,q,b,x,u)
            with np.load(ev/f"R63/v1/{layer}_{s}.npz") as old:
                np.testing.assert_array_equal(b[:,:,[0,-1]],old["ledger"][:,:,[0,-1]])
            for tag,sel in [("replay",MAIN),("muyuan",~MAIN)]:
                for j,k in enumerate(NAMES):
                    calc = b[-1,sel,j,0].sum()/(CAPITAL*sel.sum())-1
                    assert abs(r[tag][str(s)]["actual"][k]["net"]-calc)<1e-12
            if s==2:
                extra[layer] = check_events(r,x[:,MAIN,:5].mean(1),b,m)
            ledgers[layer+str(s)] = dict(rows=int(b[...,0].size),trades=n,match_error=err)
    probe = out/"checks"/stamp
    bridge = out/"packet"/stamp
    raw = out/"raw"/stamp[:8]
    state = read(bridge/"audit.json")
    assert digest(bridge/"audit.json")==read(out/"genesis.json")["bridge"]
    assert digest(probe/"check.lock")==state["probe_sha256"] and digest(raw/"capture.lock")==state["capture_sha256"]
    check_files(raw,read(raw/"capture.lock")["files"])
    check_files(probe,read(probe/"check.lock"))
    check_files(bridge,state["evidence"])
    assert not pd.read_parquet(bridge/"eligibility.parquet").common.any()
    chain,rows,head = audit(ev/"R62/v3",out)
    assert len(rows)==len(chain)==1 and head==read(out/"genesis.json")["head"]
    return dict(ledgers=ledgers,diagnostics=extra,schedule=schedule(probe),head=head)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if REPORT.exists():
        public()
    if len(sys.argv)>1:
        out = Path(sys.argv[2])
        x = verify(Path(sys.argv[1]),out,sys.argv[3])
        if REPORT.exists():
            assert x==read(REPORT/"crosscheck.json")
            assert read(REPORT/"manifest.json")["private"]==read(out/"score.lock")
            for name in ["results","power","genesis"]:
                assert read(REPORT/(name+".json"))==read(out/(name+".json"))
            assert read(REPORT/"bridge.json")==read(out/"packet"/sys.argv[3]/"audit.json")
        else:
            save(out/"crosscheck.json",x)
        print(x["ledgers"])
        print(x["diagnostics"][LAYERS[0]]["posthoc_P_vs_F"])

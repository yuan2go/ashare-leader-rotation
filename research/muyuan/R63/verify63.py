"""Independently recover the cash and equivalent shares, projection and calendar."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from signals63 import (PROTOCOL,PREV,CAL,BEGIN,LIMIT,POOL,MY,ARMS,LAYERS,read,save,digest,
                       check_dev,seal,check_journal)
from packet63 import check_files,table
from account63 import CAPITAL,MAIN,NAMES
from measure63 import effect,mapping

REPORT = PROTOCOL.parent/"report"


def round_cents(x):
    return np.floor(x+.500000001).astype("int64")


def field(p,k):
    return p.pivot(index="i",columns="code",values=k).reindex(
        index=np.arange(BEGIN,LIMIT+1),columns=POOL).to_numpy()[:,:,None]


def inspect_cash(p,b,s):
    equity,stock,fees,slip,value,block,odd = np.moveaxis(b,-1,0)
    op = np.nan_to_num(field(p,"open"))
    buy,sell = value>0,value<0
    assert not ((buy&~field(p,"can_buy"))|(sell&~field(p,"can_sell"))).any()
    qty = np.rint(value/np.where(op==0,1,op*100)).astype("int64")
    assert (qty%100==0).all() and np.array_equal(value,round_cents(qty*op*100))
    assert not ((block+odd>0)&(value!=0)).any()
    units = (qty/field(p,"adj_factor")).cumsum(0)
    assert np.min(units)>-1e-8
    mark = round_cents(units*field(p,"mark")*100)
    np.testing.assert_array_equal(mark,stock)
    fill = round_cents(abs(qty)*op*100*(1+np.sign(qty)*s/10000))
    tax_rate = np.where(CAL[BEGIN:LIMIT+1]<pd.Timestamp("2023-08-28"),.001,.0005)
    cost = np.maximum(500,round_cents(fill*.00025))*(qty!=0)+sell*round_cents(fill*tax_rate[:,None,None])
    np.testing.assert_array_equal(cost,fees)
    np.testing.assert_array_equal(abs(fill-abs(value)),slip)
    cash = CAPITAL-(np.sign(qty)*fill+cost).cumsum(0)
    assert cash.min()>=0
    np.testing.assert_array_equal(cash+mark,equity)
    return int((qty!=0).sum())


def projection(p,pred,b,x,raw):
    prev = np.roll(b[...,0],1,axis=0)
    prev[0] = CAPITAL
    costs = (b[...,:5,2:4].sum(-1)/prev[...,:5]).mean(2)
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


def schedule(probe):
    # SSE notice 2026-12-23 and SZSE notice 492. This is an announced schedule only.
    future = pd.bdate_range("20270101","20271231")
    for first,last in [("0101","0103"),("0205","0213"),("0403","0405"),("0501","0505"),
                       ("0609","0609"),("0915","0915"),("1001","1007")]:
        future = future.difference(pd.date_range("2027"+first,"2027"+last))
    for s in ("SSE","SZSE"):
        a = table(probe,s+"_trade_cal")
        opens = a[(a.cal_date>="20270101")&a.is_open.astype(int).eq(1)]
        assert sorted(opens.cal_date)==future.strftime("%Y%m%d").tolist()
    return dict(announced_days=len(future),first=str(future[0].date()),last=str(future[-1].date()),
                first_maturity=str(future[11].date()),earliest_60_prior=str(future[60].date()))


def verify(ev,out,end,stamp):
    check_files(out,read(out/"score.lock"))
    check_dev(out)
    seal(out,"eval")
    assert digest(PROTOCOL)==read(out/"inputs.lock")["protocol"] and digest(PREV)==read(out/"inputs.lock")["previous"]
    bridge = out/"packet"/stamp
    raw,probe = out/"raw"/end,out/"checks"/stamp
    audit = read(bridge/"audit.json")
    assert audit["journal_head"]==check_journal(ev/"R62/v3")[1]
    assert digest(probe/"check.lock")==audit["probe_sha256"] and digest(raw/"capture.lock")==audit["capture_sha256"]
    check_files(raw,read(raw/"capture.lock")["files"])
    check_files(probe,read(probe/"check.lock"))
    check_files(bridge,audit["evidence"])
    assert not pd.read_parquet(bridge/"eligibility.parquet").common.any()
    assert not any(audit[k] for k in ("activated","forecasts","eligible","natural_oos"))
    results = read(out/"results.json")
    p = pd.read_parquet(out/"prices.parquet",filters=[("i",">=",BEGIN)])
    pred = pd.read_parquet(out/"eval.parquet")
    report = dict(schedule=schedule(probe),ledgers={},principal=len(POOL)-1,holdout=1)
    for layer in LAYERS:
        tests = results[layer]["tests"]
        assert len(tests)==8 and all(t["formal_p"]==1 and t["verdict"]=="INCONCLUSIVE" for t in tests.values())
        paths = []
        for s in [2,7]:
            with np.load(out/f"{layer}_{s}.npz") as store:
                b,x,raw_returns = [store[k] for k in ("ledger","matched","unmatched")]
            assert b.shape==(len(CAL[BEGIN:LIMIT+1]),len(POOL),len(NAMES),7)
            trades = inspect_cash(p,b,s)
            error = projection(p,pred[pred.layer==layer],b,x,raw_returns)
            report["ledgers"][layer+str(s)] = dict(rows=int(b[...,0].size),trades=trades,match_error=error)
            paths.append(b[:,MAIN,0,4])
            if s==2:
                for k,v in mapping(effect(x[:,MAIN,:5].mean(1))).items():
                    assert abs(tests[k]["effect"]-v)<1e-12
            for name,mask in [("replay",MAIN),("muyuan",~MAIN)]:
                for j,k in enumerate(NAMES):
                    target = results[layer][name][str(s)]["actual"][k]
                    assert abs(b[-1,mask,j,0].sum()/(CAPITAL*mask.sum())-1-target["net"])<1e-12
        diff = paths[0]!=paths[1]
        report[layer] = dict(first_change=str(CAL[BEGIN+np.where(diff)[0][0]].date()),
                             changed_stock_days=int(diff.sum()),stocks=int(diff.any(0).sum()))
    return report


def public():
    from score63 import holm
    manifest = read(REPORT/"manifest.json")
    check_files(REPORT,manifest["public"])
    check_files(REPORT.parent,manifest["methods"])
    assert digest(PROTOCOL)==manifest["input"]["protocol"]
    assert digest(PREV)==manifest["input"]["previous"]
    for layer,r in read(REPORT/"results.json").items():
        tests = r["tests"]
        assert len(tests)==8
        old = {k:dict(t) for k,t in tests.items()}
        holm(tests,layer)
        assert tests==old
        for k,t in tests.items():
            a,metric = k.split("_")
            assert t["formal_p"]==1 and t["verdict"]=="INCONCLUSIVE"
            assert t["power"]==read(REPORT/"power.json")[layer]["tests"][k]["power"]
            for source,target in [("matched","effect"),("actual","actual")]:
                x = r["replay"]["2"][source]
                v = x[a]["annual"]-x["F"]["annual"] if metric=="return" else x["F"]["dd"]-x[a]["dd"]
                assert abs(v-t[target])<1e-12
    print("Public hashes, effects and Holm OK")


def main(ev,out,end,stamp):
    data = verify(ev,out,end,stamp)
    print(data)
    if (REPORT/"manifest.json").exists():
        manifest = read(REPORT/"manifest.json")
        check_files(REPORT,manifest["public"])
        check_files(REPORT.parent,manifest["methods"])
        assert read(REPORT/"crosscheck.json")==data
        assert read(REPORT/"results.json")==read(out/"results.json")
        assert read(REPORT/"power.json")==read(out/"power.json")
        assert read(REPORT/"bridge.json")==read(out/"packet"/stamp/"audit.json")
        assert manifest["private"]==read(out/"score.lock")
    else:
        save(out/"crosscheck.json",data)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    public()
    if len(sys.argv)>1:
        main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])

"""Independent path and paired-score checks using the R34 adjusted closes."""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd

from panel import BAD, CAL, END, LIMIT, MY, START, digest, save
from forecast import power_seal, seal


def truth(raw):
    a = pd.read_csv(raw/"assets.csv.gz",parse_dates=["dt"],dtype={"code":str})
    c = a.assign(adj=a.c*a.f).pivot(index="dt",columns="code",values="adj").reindex(CAL)
    for row in BAD[BAD.close_mismatch].itertuples():
        c.loc[row.date,row.code] = np.nan
    r = np.log(c/c.shift())
    v = np.sqrt((r*r).rolling(10).mean().shift(-10))
    cut = 1.5*np.sqrt(10)*r.rolling(20).std()
    high = c.rolling(10).max().shift(-10)/c
    low = c.rolling(10).min().shift(-10)/c
    up,down = high.ge(np.exp(cut)),low.le(np.exp(-cut))
    f = high.ge(np.exp(.05)) | low.le(np.exp(-.05))
    u = c.shift(-10).gt(c)
    k = ((c-c.shift(20))*(c.shift(-10)-c)).gt(0)
    masks = {}
    for name,z in dict(V=v,E=up|down,U=u,K=k,F=f).items():
        a = z.astype(float).where(v.notna())
        a.index = range(len(CAL))
        masks[name] = a.rename_axis(index="i",columns="code").stack()
    labels = pd.DataFrame(masks).reset_index()
    return labels[labels.i+11<=np.where(labels.code.eq(MY),len(CAL)-1,LIMIT)]


def bootstrap(q,k,item):
    # Modular gather. No prefix sums, same stream of synchronized block origins.
    arr = q.groupby("i").agg(n=("i","size"),b=("b","sum"),p=("p","sum"))
    arr = arr.reindex(range(CAL.get_loc(START),LIMIT+1),fill_value=0).to_numpy()
    days = len(arr)
    assert days==870
    origins = np.random.default_rng(5301).integers(days,size=(10000,(days+k-1)//k))
    draws = []
    for sub in np.split(origins,50):
        ix = ((sub[:,:,None]+np.arange(k))%days).reshape(len(sub),-1)[:,:days]
        draws.append(arr[ix].sum(axis=1))
    n,b,p = np.vstack(draws).T
    s = 1-q.p.sum()/q.b.sum()
    ci = 2*s-np.quantile(1-p/b,[.975,.025])
    raw = (1+np.count_nonzero((.99*b-p)/n>=2*(.99*q.b-q.p).mean()))/10001
    np.testing.assert_allclose(ci,item["interval"],rtol=0,atol=1e-10)
    assert abs(raw-item["diagnostic_p"])<1e-12


def check(out,ev):
    power_seal(out)
    seal(out,"eval")
    lock = json.loads((out/"panel.lock").read_bytes())
    assert lock["panel"]==digest(out/"panel.parquet")
    result = json.loads((out/"results.json").read_bytes())
    pred = pd.read_parquet(out/"eval.parquet")
    assert not pred.duplicated(["layer","block","i","code"]).any()
    y = truth(ev/"R34-verified")
    table = pred.merge(y,on=["code","i"],validate="many_to_one")
    checks,intervals = 0,0
    for (layer,group,my),q in table.groupby(["layer","block",table.code.eq(MY)]):
        item = result[layer][group]["MY" if my else "peer"]
        assert len(q)==item["ready"] and q.E.sum()==item["events"]
        for task in ["V","E","U","K","F"]:
            report = item[task]
            q = q.copy()
            q["b"] = (q[task+"_base"]-q[task])**2
            q["p"] = (q[task+"_plus"]-q[task])**2
            for key,arm in [("skill","plus"),("delay","delay"),("fake","fake")]:
                actual = 1-((q[task+"_"+arm]-q[task])**2).mean()/q.b.mean()
                assert abs(actual-report[key])<1e-10
            assert abs(q[task].mean()-report["mean"])<1e-10
            checks+=1
            if not my and task in ["V","E"]:
                for k in [60,20,120]:
                    bootstrap(q,k,report[str(k)])
                    intervals+=1
    assert (checks,intervals)==(40,24)
    summary = dict(outcomes_checked=checks,skills_checked=checks*3,intervals_and_p=intervals,
                   matched_rows=len(table),max_tolerance=1e-10)
    save(out/"crosscheck.json",summary)
    print(summary)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check(*map(Path,sys.argv[1:]))

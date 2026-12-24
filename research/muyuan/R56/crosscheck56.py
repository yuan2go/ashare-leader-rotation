"""Second computation from unaggregated (private) R34 bars, no fitted targets read."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from data56 import BAD, BINARY, CAL, KEY, LIMIT, MY, START, TASKS, digest, save
from train56 import check_dev,seal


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


def independent_truth(ev):
    a = pd.read_csv(ev/"R34-verified/assets.csv.gz",dtype={"code":str},parse_dates=["dt"])
    c,h,l = [a.assign(price=a[k]*a.f).pivot(index="dt",columns="code",values="price").reindex(CAL)
             for k in ["c","h","l"]]
    for r in BAD[BAD.close_mismatch].itertuples():
        if r.close_mismatch:
            for p in (c,h,l):
                p.loc[r.date,r.code] = np.nan
    hi,lo,close = np.log(h),np.log(l),np.log(c)
    hh = hi.rolling(10).max().shift(-10)
    ll = lo.rolling(10).min().shift(-10)
    valid = hh.notna()&ll.notna()&close.rolling(11).count().shift(-10).eq(11)
    p,q = (hh-close).clip(lower=0),(close-ll).clip(lower=0)
    labels = dict(A=hh-ll,U=p,D=q,T=(p>=.05)|(q>=.05),up=close.shift(-10)>close)
    masks = {}
    for name,v in labels.items():
        z = v.astype(float).where(valid)
        z.index = range(len(CAL))
        masks[name] = z.rename_axis(index="i",columns="code").stack()
    truths = pd.DataFrame(masks).reset_index()
    return truths[truths.i+11<=np.where(truths.code.eq(MY),len(CAL)-1,LIMIT)]


def check(out,ev):
    check_dev(out)
    seal(out,"eval")
    assert json.loads((out/"inputs.lock").read_bytes())["features"]==digest(out/"features.parquet")
    result = json.loads((out/"results.json").read_bytes())
    pred = pd.read_parquet(out/"eval.parquet")
    actual = independent_truth(ev)
    path = pred.merge(actual,on=KEY,validate="many_to_one")
    assert (path.A<=path.U+path.D+1e-12).all()
    cells,skills,intervals = 0,0,0
    for (layer,block,my),q in path.groupby(["layer","block",path.code.eq(MY)]):
        r = result[layer][block]["MY" if my else "peer"]
        assert len(q)==r["ready"]
        q = q.copy()
        for t in TASKS+BINARY:
            item = r[t]
            cells+=1
            assert abs(q[t].mean()-item["mean"])<1e-10
            q["b"] = (q[t]-q[t+"_base"])**2
            q["p"] = (q[t]-q[t+"_plus"])**2
            assert abs(q.b.mean()-item["base"])<1e-10
            for name in (["plus","fake","delay"] if t in TASKS else ["plus"]):
                val = 1-((q[t]-q[t+"_"+name])**2).mean()/q.b.mean()
                assert abs(val-item["skill" if name=="plus" else name])<1e-10
                skills+=1
            if not my:
                for width in ([60,20,120] if t in TASKS else [60]):
                    bootstrap(q,width,item[str(width)])
                    intervals+=1
        if block=="C":
            for name,part in [("compressed",q[q.compressed==1]),("normal",q[q.compressed==0])]:
                assert len(part)==r["regime"][name]["n"]
                assert abs(((part.A-part.span10)>1e-12).mean()-r["regime"][name]["expands"])<1e-10
    assert (cells,skills,intervals)==(40,88,44)
    report = dict(cells=cells,skills=skills,intervals_and_p=intervals,tolerance=1e-10,rows=len(path))
    save(out/"crosscheck.json",report)
    print(report)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check(*map(Path,sys.argv[1:]))

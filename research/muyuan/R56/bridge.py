"""Attribution on identical rows. Never feeds the six primary tests."""
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from data56 import (B,CAL,FIXED,G,INSIDE,KEY,LAYERS,LIMIT,MY,OUTSIDE,PREV,
                    REVISED,TASKS,digest,fold_groups,labels,load,locked,old_outcomes,save)
from train56 import candidates,check_dev,predict,seal,trainable
from peers import NAMES

BITS = ["baseline","holdout","inside","outside"]
COMBOS = ["".join(bits) for bits in itertools.product("01",repeat=4)]
TARGETS = ["V"]+TASKS


def eligible(f):
    names = B+G+["fake_"+k for k in G]+["delay_"+k for k in G]
    a,ok = candidates(f[f.code!=MY],names)
    return a[ok].copy()


def truth(f,stop):
    a = f[(f.layer==FIXED)&(f.code!=MY)]
    v = old_outcomes(a,stop)[KEY+["V","E","status"]]
    x = labels(a,stop)[KEY+TASKS]
    return v[v.status=="READY"].merge(x,on=KEY,validate="one_to_one")


def mixcols(keys,bit):
    return [k+bit for k in keys]


def paired(a,b):
    x = a.merge(b,on=KEY,suffixes=("0","1"),validate="one_to_one")
    assert (x.year0==x.year1).all()
    x["year"] = x.year0
    return x


def groups(frame,hold,cut,history):
    test = frame.assign(sector=frame["sector"+hold])
    h = history[(history.layer==LAYERS[int(hold)])&(history.i<cut)&(history.code!=MY)]
    yield from fold_groups(test,h)


def fit_bridge(f,controls):
    native = [eligible(f[f.layer==layer]) for layer in LAYERS]
    common = paired(*native)
    matched = common.merge(controls,on=KEY,validate="one_to_one")
    annual,roster = [],[]
    for yr in range(2023,2027):
        cut = CAL.searchsorted(pd.Timestamp(yr,1,1))
        y = truth(f,cut-1)
        for size,rows in [(False,common),(True,matched)]:
            tr = rows[rows.i+11<cut].merge(y,on=KEY,validate="one_to_one")
            test = rows[rows.year==yr]
            if size:
                tr = tr.dropna(subset=TARGETS)
            for hold in ("0","1"):
                for ban,sub in groups(test,hold,cut,f):
                    tx = tr[~tr.code.isin(ban)]
                    assert (tx.i+11<cut).all() and not tx.code.isin(set(sub.code)|{MY}).any()
                    assert not tx["sector"+hold].isin(sub.sector).any() and trainable(tx)
                    if not size:
                        a = sub[KEY+["year"]].copy()
                        for b in ("0","1"):
                            cols = mixcols(B,b)
                            a["base"+b+hold] = predict(tx,sub,cols,["V"])[:,0]
                            for pin,pout in itertools.product("01",repeat=2):
                                extra = mixcols(INSIDE,pin)+mixcols(OUTSIDE,pout)
                                a["v"+b+hold+pin+pout] = predict(tx,sub,cols+extra,["V"])[:,0]
                            for t,name in [(INSIDE,"inside"),(OUTSIDE,"outside")]:
                                a[name+b+hold] = predict(tx,sub,cols+mixcols(t,b),["V"])[:,0]
                        a["hold"] = hold
                        annual.append(a)
                    else:
                        base = mixcols(B+OUTSIDE,hold)
                        addons = dict(base=[],fixed=mixcols(INSIDE,"0"),full=mixcols(INSIDE,"1"))
                        addons.update({k:[k+"_"+str(i) for i in range(6)] for k in NAMES})
                        results = {}
                        for name,extra in addons.items():
                            z = predict(tx,sub,base+extra,TARGETS)
                            for j,t in enumerate(TARGETS):
                                results[t+"_"+name] = z[:,j]
                        a = pd.concat([sub[KEY+["count","sw_n","year"]],pd.DataFrame(results,index=sub.index)],axis=1)
                        a["hold"] = hold
                        roster.append(a)
        print("bridge",yr,flush=True)
    return [pd.concat(rows,ignore_index=True) for rows in [annual,roster]]


def prepare(out,ev):
    locked(ev)
    seal(out,"eval")
    check_dev(out)
    assert not (out/"bridge.lock").exists()
    assert json.loads((out/"controls.lock").read_bytes())["controls"]==digest(out/"controls.parquet")
    control = pd.read_parquet(out/"controls.parquet")
    assert not control.code.eq(MY).any()
    frames = fit_bridge(load(out),control)
    lock = {}
    for key,a in zip(["bridge","baskets"],frames):
        assert not a.duplicated(KEY+["hold"]).any()
        assert not set(a)&set(TARGETS+["E","status","close"])
        a.to_parquet(out/(key+".parquet"),index=False)
        lock[key] = digest(out/(key+".parquet"))
    save(out/"bridge.lock",lock)


def value(y,b,p):
    b0 = float(((b-y)**2).mean())
    b1 = float(((p-y)**2).mean())
    return dict(n=len(y),base=b0,plus=b1,skill=1-b1/b0)


def shapley(scores):
    result = dict.fromkeys(BITS,0.)
    orders = list(itertools.permutations(range(len(BITS))))
    for order in orders:
        key = "0000"
        for i in order:
            nxt = key[:i]+"1"+key[i+1:]
            result[BITS[i]] += (scores[nxt]-scores[key])/len(orders)
            key = nxt
    assert abs(sum(result.values())-scores["1111"]+scores["0000"])<1e-12
    return result


def decompose(a,old):
    endpoints = {}
    keys = a[a.hold=="0"][KEY]
    assert len(keys)==len(a)/2
    for layer in LAYERS:
        native = old[old.layer==layer]
        common = native.merge(keys,on=KEY,validate="one_to_one")
        assert len(common)==len(keys)
        endpoints[layer] = {k:value(x.V,x.V_base,x.V_plus) for k,x in [("native",native),("common",common)]}
    factorial,partial = {},{}
    for bits in COMBOS:
        z = a[a.hold==bits[1]]
        base = z["base"+bits[:2]]
        factorial[bits] = value(z.V,base,z["v"+bits])
        if bits in ("0000","1111"):
            partial[bits] = {k:value(z.V,base,z[k+bits[:2]]) for k in ("inside","outside")}
    scores = {k:v["skill"] for k,v in factorial.items()}
    left,right = endpoints[FIXED],endpoints[REVISED]
    test = (right["native"]["skill"]-right["common"]["skill"]+
            left["common"]["skill"]-left["native"]["skill"])
    training = (right["common"]["skill"]-scores["1111"]+
                scores["0000"]-left["common"]["skill"])
    change = dict(test_keys=test,training_keys=training,**shapley(scores))
    gap = right["native"]["skill"]-left["native"]["skill"]
    assert abs(sum(change.values())-gap)<1e-12
    return dict(endpoints=endpoints,factorial=factorial,ablation=partial,gap=gap,contributions=change)


def baskets(a):
    out = {}
    for hold,g in a.groupby("hold"):
        assert (g["count"]>=3).all() and (g.sw_n>=5).all()
        r = dict(n=len(g),mean_k=float(g["count"].mean()),mean_sw=float(g.sw_n.mean()))
        for t in TARGETS:
            base = g[t+"_base"]
            stats = {k:value(g[t],base,g[t+"_"+k])["skill"] for k in ["fixed","full",*NAMES]}
            for prefix in ["rand","sw"]:
                scores = [stats[prefix+str(i)] for i in range(10)]
                stats[prefix+"_median"] = float(np.median(scores))
            r[t] = stats
        out[LAYERS[int(hold)]] = r
    return out


def score(out,ev):
    lock = json.loads((out/"bridge.lock").read_bytes())
    for key,sha in lock.items():
        assert digest(out/(key+".parquet"))==sha
    locked(ev)
    y = truth(load(out),LIMIT)
    original = pd.read_parquet(ev/"R55/v1/eval.parquet")
    old = original[(original.block=="G")&(original.code!=MY)].merge(y,on=KEY,validate="many_to_one")
    a = pd.read_parquet(out/"bridge.parquet").merge(y,on=KEY,validate="many_to_one")
    main = decompose(a,old)
    previous = json.loads((PREV/"report/results.json").read_bytes())
    for layer in LAYERS:
        assert abs(main["endpoints"][layer]["native"]["skill"]-previous[layer]["G"]["peer"]["V"]["skill"])<1e-12
    assert main["endpoints"][FIXED]["common"]["n"]==16734
    yearly = {str(yr):decompose(g,old[old.year==yr]) for yr,g in a.groupby("year")}
    print("R55",main["gap"],main["contributions"],flush=True)
    b = pd.read_parquet(out/"baskets.parquet").merge(y.dropna(subset=TARGETS),on=KEY,validate="many_to_one")
    save(out/"attribution.json",dict(overall=main,yearly=yearly,baskets=baskets(b)))


if __name__=="__main__":
    if not __debug__ or sys.argv[2] not in ("prepare","score"):
        raise RuntimeError("invalid phase")
    (prepare if sys.argv[2]=="prepare" else score)(Path(sys.argv[1]),Path(sys.argv[3]))

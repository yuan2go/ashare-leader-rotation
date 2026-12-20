"""Rebuild public statistics, verify consistency, test asymmetric synthetic paths."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import numpy as np
import pandas as pd
from trend50 import (guard, OUT, H, CAL, START, D, TASKS, KINDS, GROUP, MY, features, targets, rank, save)
from evaluate50 import load, evaluate, holm
from diagnose50 import episodes


def synthetic():
    f = pd.DataFrame({"status":["OK"]*15,"d":[1]*15,"sigma":[.02]*15})
    def one(xs,side):
        a = np.exp(side*np.array([0.]+xs+[0.]*4))
        p = pd.DataFrame(dict(c=a,o=a))
        q = f.assign(d=side)
        y = targets(p,q,10)
        assert (y.iloc[-11:].label=="PENDING").all() and y.iloc[-11:].R.isna().all()
        p.loc[1,"c"] = np.nan
        bad = targets(p,q,10)
        assert bad.label[0]=="UNKNOWN" and np.isnan(bad.F[0])
        return y.loc[0,["F","P","R","recovery"]].tolist()
    for side in [-1,1]:
        assert one([.01]*10,side)==[1,1,0,0]
        assert one([-.06]*2+[.01]*8,side)==[1,1,0,1]
        assert one([-.06]*2+[-.01]*7+[-.03],side)==[0,0,1,0]
        assert one([-.06]+[-.01]*8+[-.03],side)==[0,0,0,0]
        assert one([-.06]*2+[-.01]*8,side)==[0,0,0,0]
        assert one([-.01]*4+[.01]*6,side)==[1,0,0,0]
    np.testing.assert_allclose(holm([.02,.001,.9]),[.04,.003,.9])
    assert rank(np.ones(270))[-1]==.5
    a = np.exp(np.cumsum(np.random.default_rng(50).normal(0,.01,500)))
    p = pd.DataFrame({"c":a,"h":a*1.01,"l":a*.99,"o":a})
    x = features(p)
    assert x.status.iloc[-1]=="OK"
    p.loc[450:,"c"] = np.nan
    pd.testing.assert_frame_equal(features(p).iloc[:450],x.iloc[:450])
    assert features(p).status.iloc[-1]=="MISSING"


def public():
    guard()
    synthetic()
    folds = pd.read_csv(OUT/"folds.csv")
    models = json.loads((OUT/"models.json").read_text())
    assert len(models)==180 and len(folds)==60
    assert len({(m["h"],m["year"],m["group"],m["model"]) for m in models})==180
    for m in models:
        assert all(len(m[k])==len(m["columns"])+1 for k in TASKS)
        assert min(m["sd"])>0 and np.isfinite([m[k] for k in TASKS]).all()
    cut = pd.read_csv(OUT/"cuts.csv",dtype={"code":str})
    checks = pd.read_csv(OUT/"prefix.csv.xz",dtype={"code":str})
    assert len(cut)*27==len(checks) and cut.feature_error.max()<1e-10
    assert checks.probability_error.max()<1e-10
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for h in H:
            t = load(h)
            assert t.code.tolist()==np.repeat(sorted(GROUP),len(CAL)-START).tolist()
            assert t.i.tolist()==list(range(START,len(CAL)))*len(GROUP)
            assert (t.group==t.code.map(GROUP)).all() and (t.date==CAL[t.i]).all()
            ok = t.status=="OK"
            ready = t.label=="READY"
            assert (t.label.eq("NO_SIGNAL")==~ok).all()
            assert (t.label.eq("PENDING")==((t.i+h+1>=len(CAL))&ok)).all()
            assert (t.loc[ready,"maturity"]==t.i[ready]+h+1).all()
            assert (t.maturity[~ready]==-1).all()
            assert t.loc[~ready,["F","P","R","days","nextOpen","recovery"]].isna().all().all()
            a = t[ok]
            assert set(a.d)=={-1,1} and a.S.between(0,100).all()
            assert np.allclose(a[KINDS].mean(axis=1)*100,a.S,atol=1e-6,rtol=0)
            assert (a.band==np.select([a.S<30,a.S>=70],["weak","strong"],default="mid")).all()
            q = t[ready]
            assert (q.P==((q.F==1)&(q.days>=D["hold_fraction"]))).all()
            assert ((q.R+q.F<=1)&(q.recovery<=q.F)).all()
            for task in TASKS:
                assert q[task].isin([0,1]).all()
                for m in "NBTC":
                    p = t[task+"_"+m]
                    assert p[ok].between(0,1).all() and p[~ok].isna().all()
            for r in folds[folds.h==h].itertuples():
                training = set(r.codes.split())
                omit = "养殖" if r.group=="MY" else r.group
                assert training=={k for k,v in GROUP.items() if k!=MY and v!=omit}
                assert r.last_matured[:4]<str(r.year)
                s = a[(a.group==r.group)&a.date.str.startswith(str(r.year))]
                assert len(s)==r.n_forecast
                for task in TASKS:
                    assert np.allclose(s[task+"_N"],getattr(r,task)/r.n_train,rtol=0,atol=5.1e-9)
            if h==10:
                for name,frame in zip(["episodes","my_strong"],episodes(t)):
                    save(frame,name+".csv",tmp)
            print("events",h,len(t),len(q),"ready")
        evaluate(OUT,tmp)
        for path in tmp.iterdir():
            assert path.read_bytes()==(OUT/path.name).read_bytes(),path
        print("verified",len(list(tmp.iterdir())),"tables, including all tests")


if __name__=="__main__":
    public()

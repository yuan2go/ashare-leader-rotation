"""Public validation, independent of private raw input and training panels."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import pandas as pd
from paths51 import (H,TASKS,MODELS,PRED,CAL,GROUP,START,MY,COLS,OLD,OUT,guard,
                     read,features,labels,match,sha)
from evaluate51 import evaluate


def synthetic():
    x = np.exp(np.cumsum(np.random.default_rng(51).normal(0,.015,520)))
    a = pd.DataFrame(dict(c=x,h=x*1.01,l=x*.99,o=x))
    f = features(a)
    assert f.status.iloc[-1]=="OK"
    changed = a.copy()
    changed.loc[440:,:] *= 1.6
    pd.testing.assert_frame_equal(f.iloc[:440],features(changed).iloc[:440])
    for side in [-1,1]:
        for change,expected in [([-.06,-.061]+[-.03]*8,1),([-.06]+[-.03]*9,0),
                                ([-.06]*2+[.01]*8,0)]:
            p = a.copy()
            p.loc[431:440,"c"] = p.c[430]*np.exp(side*np.array(change))
            test = f.assign(d=side,sigma=.02)
            y = labels(p,test,10)
            assert y.K[430]==expected and y.R[430]==expected
            p.loc[434,"c"] = np.nan
            missing = labels(p,test,10)
            assert np.isnan(missing.K[430]) and np.isnan(missing.safe_days[430])
            assert missing.K.tail(11).isna().all()
    t = pd.DataFrame([["s",i,1,50,.04,.02,1,v,0,0] for i,v in
                      [(0,11),(5,-11),(11,-12),(23,-14),(33,12)]],
                     columns="code i d S abs20 sigma stable v exhaust first".split())
    assert match(t,"speed")[["pos","neg"]].values.tolist()==[[0,11],[33,23]]


def verify():
    guard()
    synthetic()
    cuts = read(OUT/"cuts.csv")
    checks = read(OUT/"prefix.csv")
    assert len(cuts)*60==checks.n.sum() and max(cuts.error)<1e-10 and max(checks.max_error)<1e-10
    folds = read(OUT/"folds.csv")
    model = json.loads((OUT/"models.json").read_text())
    assert len(folds)==60 and len(model)==300
    assert len({(m["h"],m["year"],m["group"],m["model"]) for m in model})==300
    for m in model:
        assert m["columns"]==COLS[m["model"]] and min(m["sd"])>0
        assert all(len(m[k])==len(m["columns"])+1 and np.isfinite(m[k]).all() for k in TASKS)
    for h in H:
        t = read(OUT/f"events{h}.csv.xz")
        before = read(OLD/"report"/f"events{h}.csv.xz")
        for col in "code group i date label status d F P R recovery maturity".split():
            pd.testing.assert_series_equal(t[col],before[col],check_dtype=False)
        for col in "S F_T P_T R_T".split():
            np.testing.assert_allclose(t[col],before[col],atol=1e-7,rtol=0,equal_nan=True)
        ready = t.label=="READY"
        ok = t.status=="OK"
        assert t.loc[~ready,TASKS+["recovery","safe_days"]].isna().all().all()
        assert t.loc[ready,TASKS].isin([0,1]).all().all()
        assert t.loc[ready,"safe_days"].between(1,h).all()
        assert t.loc[t.R==1,"safe_days"].lt(h).all()
        assert t.loc[t.K==1,"F"].eq(0).all()
        assert t.loc[~ok,PRED].isna().all().all()
        assert t.loc[ok,PRED].apply(lambda p:p.between(0,1)).all().all()
        for r in folds[folds.h==h].itertuples():
            assert r.last_mature[:4]<str(r.year)
            omit = "养殖" if r.group=="MY" else r.group
            assert set(r.codes.split())=={k for k,v in GROUP.items() if v!=omit and k!=MY}
            assert r.forecasts==sum(ok&t.date.str.startswith(str(r.year))&(t.group==r.group))
            assert min(min(getattr(r,k),r.train-getattr(r,k)) for k in TASKS)>=50
        for _,q in t.groupby("code"):
            s = q.S.rolling(11).count()
            full = s==11
            np.testing.assert_allclose(q.v[full],q.S.diff(5)[full],atol=1e-8)
            np.testing.assert_allclose(q.acc[full],q.S.diff(5).diff(5)[full],atol=1e-8)
            assert (q.stable[full]==(q.d.rolling(11).sum().abs()[full]==11)).all()
            assert (q.exhaust.eq(1)<=q.stable.eq(1)).all()
        print(h,ready.sum(),"ready")
    with TemporaryDirectory() as tmp:
        evaluate(Path(tmp))
        files = list(Path(tmp).iterdir())
        for file in files:
            assert sha(file)==sha(OUT/file.name),file.name
        print(len(files),"rebuilt tables verified")


if __name__=="__main__":
    verify()

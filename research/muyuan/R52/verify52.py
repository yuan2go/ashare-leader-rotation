"""Public verification without the private archive. Run without -O."""
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import pandas as pd
from factors52 import (OUT, SRC, CAL, MY, GROUP, END, START, H, COLS, PRED, TASKS,
                       features, guard, read, sha)
import metrics52
import institutions52
import decompose52


def synthetic():
    rng = np.random.default_rng(52)
    n = 425
    o = np.exp(rng.normal(0,.01,n).cumsum())
    c = o*np.exp(rng.normal(0,.01,n))
    v = rng.uniform(1,100,(n,48))
    a = pd.DataFrame(dict(o=o,c=c,h=np.maximum(o,c)*1.01,l=np.minimum(o,c)*.99,
                          volume=v.sum(1),amount=v.sum(1)*c))
    m = np.stack([np.tile(o[:,None],(1,48)),np.tile(c[:,None],(1,48)),v],axis=-1)
    t = features(a,m)
    assert t.status.iloc[400]=="OK"
    m[401:] *= 30
    a.loc[401:,"c"] *= 2
    changed = features(a,m)
    pd.testing.assert_frame_equal(t.iloc[:401],changed.iloc[:401])
    m[400] = np.nan
    assert features(a,m).status.iloc[400:405].eq("BAR_GAP").all()


def main():
    guard()
    synthetic()
    cuts = read(OUT/"cuts.csv")
    pref = read(OUT/"prefix.csv")
    eq = read(OUT/"equations.csv")
    assert len(pref)==len(eq)==1200 and pref.n.sum()==len(cuts)*60
    assert cuts.error.max()<1e-8 and pref.error.max()<1e-9
    assert eq.grad.max()<1e-6 and eq.err.max()<5.2e-9
    folds = read(OUT/"folds.csv")
    assert len(folds)==60
    for h in H:
        t = read(OUT/f"events{h}.csv.xz")
        assert set(t.code)==set(GROUP)
        for code,g in t.groupby("code"):
            assert list(g.i)==list(range(START,END[code]+1))
            assert (g.date==CAL[g.i]).all() and g.group.eq(GROUP[code]).all()
        ok,ready = t.status=="OK",t.label=="READY"
        assert (ok==(t.label!="NO_SIGNAL")).all()
        assert ((ok & (t.i+h+1>t.code.map(END)))==(t.label=="PENDING")).all()
        assert t.loc[~ready,TASKS].isna().all().all()
        assert t.loc[ready,TASKS].isin([0,1]).all().all()
        assert t.loc[~ok,PRED].isna().all().all()
        p = t.loc[ok,PRED].values
        assert np.all((p>=0)&(p<=1))
        ref = read(SRC/"R51/report"/f"events{h}.csv.xz").set_index(["code","i"])
        q = t[ready].set_index(["code","i"])
        for key in ["F","P","R","K","maturity","d"]:
            np.testing.assert_array_equal(q[key],ref.loc[q.index,key])
        assert q.maturity.eq(q.index.get_level_values("i")+h+1).all()
        for r in folds[folds.h==h].itertuples():
            omit = "养殖" if r.group=="MY" else r.group
            assert set(r.codes.split())=={k for k,v in GROUP.items() if k!=MY and v!=omit}
            assert r.last_mature<str(r.year)
            assert r.test==sum(ok&t.date.str.startswith(str(r.year))&t.group.eq(r.group))
        print("verified",h,len(t),len(q))
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)
        metrics52.evaluate(dest)
        institutions52.report(dest)
        decompose52.report(dest)
        for p in dest.iterdir():
            assert sha(p)==sha(OUT/p.name),p.name
        print("public tables verified",len(list(dest.iterdir())))


if __name__=="__main__":
    main()

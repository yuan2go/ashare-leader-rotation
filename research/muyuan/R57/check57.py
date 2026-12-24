"""Second calculation with R34 returns, direct block indices and restricted refits."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from inputs57 import CAL, FIXED, KEY, LAYERS, LIMIT, MY, ROOT, TYPES, digest, load, raw_prices, save
from data56 import old_outcomes, ridge
from crosscheck56 import bootstrap
from fit57 import H, candidates, fold_groups, in_window, spec
from score57 import read


def validate_fit(f, pred, phase, yr):
    # Single-target ridge for every arm on one held group, independent of the Gram cache.
    cols = spec(f.layer.iloc[0],phase)
    inputs = set(k for v in cols.values() for k in v)
    inputs.update(k for v in spec(f.layer.iloc[0],"eval").values() for k in v)
    scope,ok = candidates(f,sorted(inputs))
    cut = CAL.searchsorted(str(yr)+"-01-01")
    hist = f[(f.code!=MY)&(f.i<cut)]
    tr = scope[ok&(scope.i<cut)&(scope.code!=MY)].merge(old_outcomes(hist,cut-1),on=KEY)
    tr = tr[tr.status=="READY"]
    if phase=="purged":
        tr = tr[~in_window(tr.i,10)]
    ban,sub = next(fold_groups(scope[ok&(scope.year==yr)],hist))
    tx = tr[~tr.code.isin(ban)]
    assert (tx.i+11<cut).all() and not set(tx.sector)&set(sub.sector)
    ref = pred.set_index(KEY).loc[sub.set_index(KEY).index]
    count = 0
    for k,v in cols.items():
        if k in pred:
            z = ridge(tx[v].to_numpy(float),tx.V.to_numpy(float),sub[v].to_numpy(float))
            np.testing.assert_allclose(z,ref[k],rtol=0,atol=1e-10)
            count += 1
    return count


def check(ev,out):
    result,aux = [json.loads((out/(k+".json")).read_bytes()) for k in ["results","controls"]]
    data = load(out)
    c = raw_prices(ev).c.unstack().reindex(CAL)
    v = (c/c.shift()).apply(np.log).pow(2).rolling(10).mean().pow(.5).shift(-10)
    v.index = range(len(v))
    targets = v.rename_axis(index="i",columns="code").stack().rename("actual").reset_index()
    targets = targets[targets.i+11<=np.where(targets.code.eq(MY),len(CAL)-1,LIMIT)]
    checks = dict(primary=0,controls=0,intervals_and_p=0,refits=0,tolerance=1e-10)
    for phase in ["eval","paired","purged"]:
        pred = read(out,phase)
        for layer in LAYERS:
            p = pred[pred.layer==layer]
            x = p.merge(targets,on=KEY,validate="one_to_one")
            checks["refits"] += validate_fit(data[data.layer==layer],p,phase,2025)
            q = x[x.code!=MY].copy()
            m = x[x.code==MY]
            def score(a,h,k="plus"):
                return 1-np.mean((a.actual-a[h+"_"+k])**2)/np.mean((a.actual-a[h+"_base"])**2)
            if phase=="eval":
                assert len(q)==result[layer]["peer"]["ready"] and len(m)==result[layer]["MY"]["ready"]
                for h in H:
                    z = result[layer][h]
                    for k in ["plus","fake","delay"]:
                        assert abs(score(q,h,k)-z["skill" if k=="plus" else k])<1e-10
                    assert abs(score(m,h)-z["my"])<1e-10
                    checks["primary"] += 4
                    q["b"] = (q.actual-q[h+"_base"])**2
                    q["p"] = (q.actual-q[h+"_plus"])**2
                    for w in [20,60,120]:
                        bootstrap(q,w,z[str(w)])
                        checks["intervals_and_p"] += 1
                    assert abs(sum(row[2] for row in z["months"].values())-z["skill"])<1e-12
            elif phase=="paired":
                assert len(q)==aux[layer]["paired"]["ready"]
                for h in H[:3]:
                    for pool in TYPES+["both"]:
                        assert abs(score(q,pool+"_"+h)-aux[layer][h][pool]["skill"])<1e-10
                        checks["controls"] += 1
            else:
                clean = q[~in_window(q.i,10)]
                for h in H:
                    assert abs(score(clean,h)-aux[layer]["purged"][h]["skill"])<1e-10
                    checks["controls"] += 1
            print(phase,layer,checks,flush=True)
    assert list(checks.values())[:4]==[48,90,36,228]
    save(out/"crosscheck.json",checks)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check(*map(Path,sys.argv[1:]))

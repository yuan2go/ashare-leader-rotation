"""Post-hoc error accounting. No new model, test, window selection or refit."""
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from inputs57 import CAL, FIXED, KEY, LAYERS, LIMIT, MY, REVISED, ROOT, digest, load, save
from fit57 import in_window, old_outcomes
from score57 import scored


def breakdown(a,b,denom):
    # a,b are signed forecast errors. Components use the full-sample denominator.
    bias = len(a)*(a.mean()**2-b.mean()**2)/denom
    spread = len(a)*(np.var(a)-np.var(b))/denom
    np.testing.assert_allclose(bias+spread,(a@a-b@b)/denom,atol=1e-12,rtol=0)
    return np.array([bias,spread])


def summarize(ev,out):
    f = load(out)
    primary = scored(out,"eval")
    primary = primary[(primary.code!=MY)&(primary.status=="READY")]
    trace = json.loads((out/"trace.json").read_bytes())
    locked = json.loads((ROOT/"R56/report/manifest.json").read_bytes())
    d = ev/"R56/v1"
    for name in ["detail.parquet","bridge.parquet"]:
        assert digest(d/name)==locked["artifacts"][name]
    a = pd.read_parquet(d/"detail.parquet").merge(pd.read_parquet(d/"bridge.parquet"),
        on=["hold",*KEY],validate="one_to_one").merge(old_outcomes(f[f.layer==FIXED],LIMIT),
        on=KEY,validate="many_to_one")
    a = a[a.status=="READY"]
    keys = a[a.hold=="0"][KEY]
    x = keys.merge(f[f.layer==FIXED][KEY+["orig_D","orig_X","orig_W"]],on=KEY,validate="one_to_one")
    x = x.merge(f[f.layer==REVISED][KEY+["g4"]],on=KEY,validate="one_to_one")
    assert len(x)==trace["n"] and not x.isna().any().any()
    report = {}
    def select(i):
        if period=="outside":
            return ~in_window(i)
        if period=="window":
            return in_window(i)
        return CAL[i].strftime("%Y-%m")==period
    for period in ["2024-10","2024-11","window","outside"]:
        pair = np.zeros(2)
        for context in itertools.product("01",repeat=3):
            b,h,p = context
            q = a[a.hold==h]
            y = q[select(q.i)]
            denom = ((q["base"+b+h]-q.V)**2).sum()
            for r,t in itertools.product("01",repeat=2):
                name = "v"+b+h+p+r
                f0,f1 = [(y[name+i+t]-y.V).to_numpy() for i in "01"]
                pair += breakdown(f0,f1,denom)/(4*math.comb(3,context.count("1"))*
                                               3*math.comb(2,(r+t).count("1")))
        if period=="outside":
            expected = trace["all"]["dispersion"]-trace["window"]["dispersion"]
        elif period=="window":
            expected = trace["window"]["dispersion"]
        else:
            expected = trace["months"][period]["dispersion"]
        assert abs(pair.sum()-expected)<1e-12
        sub = x[select(x.i)]
        r = dict(n=len(sub),old_dispersion=pair.tolist(),
                 between_share=float((sub.orig_X**2).sum()/(sub.orig_D**2).sum()),
                 averages=sub[["orig_D","orig_X","orig_W","g4"]].mean().to_dict())
        for layer in LAYERS:
            q = primary[primary.layer==layer]
            y = q[select(q.i)]
            z = {"n":len(y)}
            for h in ("H1","H2","H5"):
                base,plus = [(y[h+k]-y.V).to_numpy() for k in ("_base","_plus")]
                z[h] = breakdown(base,plus,((q[h+"_base"]-q.V)**2).sum()).tolist()
            r[layer] = z
        report[period] = r
        print(period,r)
    save(out/"explain.json",report)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    summarize(*map(Path,sys.argv[1:]))

"""Explanatory diagnostics after seeing R58. Does not change the primary tests."""
import sys
from pathlib import Path

import numpy as np

from score58 import KEY, LAYERS, MY, join, save, side


def gain(x,b,k,j):
    return float(1-side(x[k]-x.V,j).sum()/side(x[b]-x.V,j).sum())


def summarize(out):
    a,_ = join(out,"eval")
    b,_ = join(out,"ablation")
    key = ["layer",*KEY]
    b = b.set_index(key).loc[a.set_index(key).index].reset_index()
    assert len(a)==len(b)
    for k in ("Z","RDC"):
        np.testing.assert_allclose(a[k],b[k],rtol=0,atol=1e-12)
    a[["ZC","RC"]] = b[["ZC","RC"]].to_numpy()
    summary = {}
    for l in LAYERS:
        f = a[(a.layer==l)&(a.status=="READY")&(a.code!=MY)]
        q = f[f.rankM>=.8]
        table = {}
        for name,x in [("all",f),("stress",q),("before26",q[q.year<2026]),("partial26",q[q.year==2026])]:
            table[name] = {k+"_vs_"+base:[gain(x,base,k,j) for j in [3,4,5]]
                           for base,k in [("Z","ZC"),("R","RC"),("Z","RC"),("Z","RDC"),("ZC","RDC")]}
        table["year"] = {}
        for yr,y in q.groupby("year"):
            entry = dict(n=len(y),days=y.i.nunique(),actual=float(y.V.mean()),
                         bias={k:float((y[k]-y.V).mean()) for k in ("Z","RDC")})
            for j,name in zip([3,4,5],["total","over","under"]):
                denom = side(q.Z-q.V,j).sum()
                old = side(y.Z-y.V,j).sum()
                new = side(y.RDC-y.V,j).sum()
                entry[name] = dict(share=float(old/denom),contribution=float((old-new)/denom))
            table["year"][str(yr)] = entry
        summary[l] = table
        print(l,table["all"],table["stress"],table["year"]["2026"])
    save(out/"attribution.json",summary)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    summarize(Path(sys.argv[1]))

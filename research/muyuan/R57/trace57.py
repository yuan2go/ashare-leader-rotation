"""Reconcile the original R56 outside attribution before interpreting the new tests."""
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from inputs57 import CAL, GROUP, KEY, LIMIT, ROOT, digest, load, save
from fit57 import in_window
from data56 import FIXED, old_outcomes


def recover(ev,out):
    folder = ev/"R56/v1"
    m = json.loads((ROOT/"R56/report/manifest.json").read_bytes())
    for name in ("detail.parquet","bridge.parquet","outside.json"):
        assert digest(folder/name)==m["artifacts"][name]
    old = json.loads((folder/"outside.json").read_bytes())
    detail = pd.read_parquet(folder/"detail.parquet")
    bridge = pd.read_parquet(folder/"bridge.parquet")
    both = detail.merge(bridge,on=["hold",*KEY],validate="one_to_one")
    f = load(out)
    a = both.merge(old_outcomes(f[f.layer==FIXED],LIMIT),on=KEY,validate="many_to_one")
    assert len(a)==len(both)==len(detail)==len(bridge)
    a = a[a.status=="READY"]
    assert len(a)==2*16734
    idx = a[a.hold=="0"].set_index(KEY).index
    parts = ["rms","dispersion","tail_fraction"]
    delta = pd.DataFrame(0.,index=idx,columns=parts)
    direct = pd.Series(0.,index=idx)
    masks = ["".join(z) for z in itertools.product("01",repeat=3)]
    for context in masks:
        b,h,_ = context
        q = a[a.hold==h].set_index(KEY).loc[idx]
        weight = 1/(4*math.comb(3,context.count("1")))
        denom = ((q.V-q["base"+b+h])**2).sum()
        err = {s:(q.V-q["v"+context+s])**2 for s in masks}
        direct += (err["000"]-err["111"])*weight/denom
        for j,k in enumerate(parts):
            for s in masks:
                if s[j]=="0":
                    new = s[:j]+"1"+s[j+1:]
                    delta[k] += (err[s]-err[new])*weight/(3*math.comb(2,s.count("1"))*denom)
    np.testing.assert_allclose(direct,delta.sum(1),atol=1e-14,rtol=0)
    delta["outside"] = direct
    q = delta.reset_index()
    q["sector"] = q.code.map(GROUP)
    q["month"] = CAL[q.i].strftime("%Y-%m")
    cols = parts+["outside"]
    mth = q.groupby("month")[cols].sum()
    for k,v in old["months"].items():
        assert abs(mth.loc[k,"outside"]-v)<1e-12
    for k,v in old["components"].items():
        assert abs(q[k].sum()-v)<1e-12
    assert abs(q.outside.sum()-old["outside"])<1e-12
    period = q[in_window(q.i)]
    days = period.groupby("i")[cols].sum()
    days.index = CAL[days.index].strftime("%Y-%m-%d")
    report = dict(n=len(q),inside=len(period),all=q[cols].sum().to_dict(),
                  window=period[cols].sum().to_dict(),months=mth.to_dict("index"),
                  sectors=period.groupby("sector")[cols].sum().to_dict("index"),
                  days=days.to_dict("index"))
    save(out/"trace.json",report)
    print(report["n"],report["all"],report["window"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    recover(*map(Path,sys.argv[1:]))

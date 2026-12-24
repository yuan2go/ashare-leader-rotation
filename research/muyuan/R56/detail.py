"""Post-hoc attribution detail only. No changes to R55 or R56 primary tests."""
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from bridge import eligible, groups, mixcols, paired, predict, trainable, truth
from data56 import (B,CAL,INSIDE,KEY,LAYERS,LIMIT,OUTSIDE,digest,load,save)


SUB = ("rms","dispersion","tail_fraction")
MASKS = ["".join(z) for z in itertools.product("01",repeat=3)]


def prepare(out):
    assert not (out/"detail.lock").exists()
    f = load(out)
    both = paired(*(eligible(f[f.layer==layer]) for layer in LAYERS))
    forecasts = []
    for yr in range(2023,2027):
        cut = CAL.searchsorted(pd.Timestamp(yr,1,1))
        y = truth(f,cut-1)
        tr = both[both.i+11<cut].merge(y,on=KEY,validate="one_to_one")
        for hold in "01":
            for ban,sub in groups(both[both.year==yr],hold,cut,f):
                tx = tr[~tr.code.isin(ban)]
                assert trainable(tx) and (tx.i+11<cut).all()
                a = sub[KEY].copy()
                a["hold"] = hold
                for b,p in itertools.product("01",repeat=2):
                    cols = mixcols(B,b)+mixcols(INSIDE,p)
                    for mask in MASKS:
                        outside = [k+mask[j%3] for j,k in enumerate(OUTSIDE)]
                        name = "v"+b+hold+p+mask
                        a[name] = predict(tx,sub,cols+outside,["V"])[:,0]
                forecasts.append(a)
        print("outside",yr,flush=True)
    pd.concat(forecasts,ignore_index=True).to_parquet(out/"detail.parquet",index=False)
    save(out/"detail.lock",dict(file=digest(out/"detail.parquet"),bridge=digest(out/"bridge.parquet")))


def score(out):
    chk = json.loads((out/"detail.lock").read_bytes())
    assert digest(out/"detail.parquet")==chk["file"] and digest(out/"bridge.parquet")==chk["bridge"]
    x = pd.read_parquet(out/"detail.parquet")
    y = truth(load(out),LIMIT)
    bridge = pd.read_parquet(out/"bridge.parquet")
    predictions = x.merge(bridge,on=["hold",*KEY],validate="one_to_one").merge(y,on=KEY,validate="many_to_one")
    earlier = json.loads((out/"attribution.json").read_bytes())["overall"]
    dates = pd.Series(0.,index=pd.Index(predictions.i.unique()))
    shares = dict.fromkeys(SUB,0.)
    for context in MASKS:
        b,h,p = context
        a = predictions[predictions.hold==h]
        # Probability that exactly these other blocks precede the outside block.
        k = context.count("1")
        weight = 1/(4*math.comb(3,k))
        denom = ((a.V-a["base"+b+h])**2).sum()
        losses = {m:(a.V-a["v"+context+m])**2 for m in MASKS}
        for bit in "01":
            np.testing.assert_allclose(a["v"+context+bit*3],a["v"+context+bit],rtol=0,atol=1e-12)
        dates += ((losses["000"]-losses["111"])*weight/denom).groupby(a.i).sum().reindex(dates.index,fill_value=0)
        for order in itertools.permutations(range(3)):
            m = "000"
            for j in order:
                nxt = m[:j]+"1"+m[j+1:]
                shares[SUB[j]] += float((losses[m]-losses[nxt]).sum()*weight/denom/6)
                m = nxt
    outside = earlier["contributions"]["outside"]
    assert abs(sum(shares.values())-outside)<1e-11 and abs(dates.sum()-outside)<1e-11
    by_month = dates.groupby(CAL[dates.index].strftime("%Y-%m")).sum()
    report = dict(outside=outside,components=shares,months=by_month.sort_index().to_dict())
    print(shares,by_month.nsmallest(4).to_dict())
    save(out/"outside.json",report)


if __name__=="__main__":
    if not __debug__ or sys.argv[2] not in ("prepare","score"):
        raise RuntimeError("expected prepare or score")
    (prepare if sys.argv[2]=="prepare" else score)(Path(sys.argv[1]))

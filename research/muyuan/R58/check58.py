"""Second calculation via raw price ratios, direct indices and per-arm ridge refits."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from fit58 import (BENCH, CAL, H, KEY, LAYERS, MINUTE, MY, STARTS, STEPS,
                   candidates, fold_groups, load, old_outcomes, plans, save)
from inputs57 import LIMIT, POOL, raw_prices
from data56 import ridge
from score58 import check_dev, seal
from crosscheck56 import bootstrap


def near(a,b):
    np.testing.assert_allclose(a,b,atol=1e-10,rtol=0,equal_nan=True)


def independent(ev,out,frame):
    price = raw_prices(ev).c.unstack().reindex(index=CAL,columns=POOL)
    ret = np.log(price/price.shift())
    actual = ret.pow(2).rolling(10).mean().pow(.5).shift(-10)
    actual.index = range(len(actual))
    market = pd.read_parquet(out/"market.parquet")
    m = np.sqrt(np.mean(np.stack([market.sq.shift(j) for j in range(5)]),axis=0))
    rank = np.full(len(m),np.nan)
    for i in np.flatnonzero(np.isfinite(m)):
        x = m[max(0,i-252):i]
        if np.isfinite(x).sum()>=200:
            rank[i] = (x<=m[i]).sum()/np.isfinite(x).sum()
    near(rank,market.rankM)
    for (layer,code),g in frame.groupby(["layer","code"]):
        g = g.sort_values("i").reset_index(drop=True)
        near(g.rankM,rank[:len(g)])
        # Explicit 60 forecasts, most recent t-11. Match original log-price subtraction
        # for strict sign ties in the empirical frequency.
        whole = np.log(g.close).diff().pow(2).rolling(10).mean().pow(.5).shift(-10)
        for k in ["ew","rv20"]:
            residual = g[k]-whole
            past = np.stack([residual.shift(j) for j in range(11,71)])
            n = np.isfinite(past).sum(0)
            for name,x in [("over",np.maximum(past,0)),("under",np.maximum(-past,0)),("freq",past>0)]:
                expected = np.nansum(x,axis=0)/np.maximum(n,1)
                expected[n<45] = np.nan
                near(expected,g[k+"_"+name])
    a = actual.rename_axis(index="i",columns="code").stack().rename("y").reset_index()
    return a[a.i+11<=np.where(a.code.eq(MY),len(CAL)-1,LIMIT)]


def refit(frame,pred,minute):
    count = 0
    for layer in LAYERS:
        f = frame[frame.layer==layer]
        spec = plans(layer,minute)
        allcols = sorted({k for plan in [plans(layer),spec] for v in plan.values() for k in v})
        rows,ok = candidates(f,allcols)
        cut = CAL.searchsorted("2025-01-01")
        hist = f[(f.i<cut)&(f.code!=MY)]
        tx = rows[ok&(rows.i<cut)&(rows.code!=MY)].merge(old_outcomes(hist,cut-1),on=KEY)
        ban,z = next(fold_groups(rows[ok&(rows.year==2025)],hist))
        tr = tx[(tx.status=="READY")&(~tx.code.isin(ban))]
        assert (tr.i+11<cut).all() and not set(tr.sector)&set(z.sector)
        sub = pred[pred.layer==layer].set_index(KEY).loc[z.set_index(KEY).index]
        for k,v in spec.items():
            near(ridge(tr[v].to_numpy(float),tr.V.to_numpy(),z[v].to_numpy(float)),sub[k])
            count += 1
    return count


def error(x,j):
    if j==4:
        return np.maximum(x,0)**2
    if j==5:
        return np.minimum(x,0)**2
    return x*x


def check(ev,out):
    def get(k):
        return json.loads((out/(k+".json")).read_bytes())
    check_dev(out)
    frame = load(out)
    y = independent(ev,out,frame)
    checks = dict(skill=0,intervals_p=0,benchmark_losses=0,refits=0,calibration_series=6*len(LAYERS)*len(POOL))
    for phase in ("eval","minute"):
        seal(out,phase)
        pred = pd.read_parquet(out/(phase+".parquet"))
        checks["refits"] += refit(frame,pred,phase=="minute")
        a = pred.merge(y,on=KEY,validate="many_to_one")
        for layer in LAYERS:
            t = get("results")[layer]
            diag = get("diagnostics")[layer]
            q = a[(a.layer==layer)&(a.code!=MY)]
            m = a[(a.layer==layer)&(a.code==MY)]
            for label,rows in [("all",q),("stress",q[q.rankM>=.8])]:
                info = diag[("minute_" if phase=="minute" else "")+label]
                assert len(rows)==info["n"]
                for k in (MINUTE if phase=="minute" else BENCH):
                    for j,side in enumerate(["mse","high","low"],3):
                        near(error(rows[k]-rows.y,j).mean(),info[k][side])
                        checks["benchmark_losses"] += 1
            if phase=="minute":
                continue
            for j,h in enumerate(H):
                for my,g in [(False,q),(True,m)]:
                    b = (g if j<3 else g[g.rankM>=.8]).copy()
                    b["b"] = error(b[STARTS[j]]-b.y,j)
                    b["p"] = error(b[STEPS[j]]-b.y,j)
                    near(1-b.p.sum()/b.b.sum(),t[h]["my" if my else "skill"])
                    checks["skill"] += 1
                    if my:
                        continue
                    for arm in ("fake","delay"):
                        loss = error(b[arm+str(min(j,3))]-b.y,j)
                        near(1-loss.sum()/b.b.sum(),t[h][arm])
                        checks["skill"] += 1
                    for width in (20,60,120):
                        bootstrap(b,width,t[h][str(width)])
                        checks["intervals_p"] += 1
            print(layer,phase,checks,flush=True)
    assert checks==dict(skill=48,intervals_p=36,benchmark_losses=180,refits=38,calibration_series=252)
    save(out/"crosscheck.json",checks)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check(*map(Path,sys.argv[1:]))

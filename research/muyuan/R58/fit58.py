"""Rolling, sector-held-out fits. Each forecast ledger is sealed before scoring."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from features58 import ALL, CAL, GROUPS, HAR, INTRA, KEY, LAYERS, MARKET, digest, load, save
from fit57 import (H, MY, candidates, check_dev, fits, fold_groups, old_outcomes, seal,
                   spec as prior_spec, trainable)

STEPS = ["R","RD","RDC","RDC","RDC","RDC"]
STARTS = ["Z","R","RD","Z","Z","Z"]
BENCH = ["hv","ew","har","Z","R","RD","RDC"]
MINUTE = ["hv","ew","har","harRV","Z","RDC","Zrv","ZrvAll"]


def plans(layer,minute=False):
    z = prior_spec(layer,"eval")["H4_plus"]+["orig_X","orig_X5","orig_W","orig_W5"]
    z += ["ew"]+HAR+MARKET
    specs = {"har":HAR,"Z":z,"RDC":z+ALL}
    if minute:
        specs.update(harRV=INTRA,Zrv=z+INTRA,ZrvAll=z+INTRA+ALL)
        return specs
    specs.update(R=z+GROUPS[0],RD=z+GROUPS[0]+GROUPS[1])
    for j,cols in enumerate(GROUPS+[ALL]):
        base = specs[STARTS[j]]
        specs["fake"+str(j)] = base+[f"fake{j}_"+k for k in cols]
        specs["delay"+str(j)] = base+["delay_"+k for k in cols]
    return specs


def run(out,phase):
    dev = phase=="dev"
    minute = phase=="minute"
    assert phase in ("dev","eval","minute","ablation") and not (out/(phase+".lock")).exists()
    if not dev:
        check_dev(out)
    if phase in ("minute","ablation"):
        seal(out,"eval")
    f = load(out,dev)
    years = range(2020,2023) if dev else range(2023,2027)
    records,folds,coverage = [],[],[]
    for layer in LAYERS:
        full = f[f.layer==layer]
        cols = plans(layer,minute)
        required = sorted({k for plan in [plans(layer),cols] for v in plan.values() for k in v})
        if phase=="ablation":
            # Post-hoc attribution only. Preserve the original common eligibility set.
            cols = {"Z":cols["Z"],"RDC":cols["RDC"],"ZC":cols["Z"]+GROUPS[2],
                    "RC":cols["R"]+GROUPS[2]}
        scope,ok = candidates(full,required)
        for my in (False,True):
            test = scope.year.isin(years)&(scope.code.eq(MY)==my)
            coverage.append([layer,my,int(test.sum()),int((test&ok).sum())])
        use = scope[ok]
        for yr in years:
            cut = CAL.searchsorted(pd.Timestamp(yr,1,1))
            hist = full[(full.code!=MY)&(full.i<cut)]
            y = old_outcomes(hist,cut-1)
            tr = use[(use.code!=MY)&(use.i+11<cut)].merge(y[KEY+["V","E"]],on=KEY,
                                                          validate="one_to_one").dropna(subset=["V","E"])
            for ban,sub in fold_groups(use[use.year==yr],hist):
                tx = tr[~tr.code.isin(ban)]
                assert (tx.i+11<cut).all() and not set(tx.code)&(set(sub.code)|{MY})
                assert not set(tx.sector)&set(sub.sector)
                valid = trainable(tx)
                for (sector,code),g in sub.groupby(["sector","code"]):
                    folds.append([layer,yr,sector,code,len(tx),int(tx.E.sum()),len(g),valid])
                if not valid:
                    continue
                # Use the R57 multi-design Gram solver with every explicitly listed arm.
                a = fits(tx,sub,cols,"eval")
                a[["hv","ew","rankM","market_sum","rv5","rv60"]] = sub[
                    ["rv20","ew","rankM","market_sum","rv5","rv60"]].to_numpy()
                records.append(a)
            print(phase,layer,yr,flush=True)
    pred = pd.concat(records,ignore_index=True)
    assert not pred.duplicated(["layer",*KEY]).any()
    assert not set(pred)&{"V","E","close","status"} and not pred.isna().any().any()
    pred.to_parquet(out/(phase+".parquet"),index=False)
    pd.DataFrame(folds,columns="layer year sector code train positive test eligible".split()).to_csv(
        out/(phase+".csv"),index=False)
    lock = {k:digest(out/(phase+"."+k)) for k in ["csv","parquet"]}
    lock.update(coverage=coverage,input=digest(out/"inputs.lock"))
    if not dev:
        lock["power"] = digest(out/"power.lock")
    save(out/(phase+".lock"),lock)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(Path(sys.argv[1]),sys.argv[2])

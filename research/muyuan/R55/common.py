"""Post-score checks. No refit, sample or model selection."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from forecast import CAL, MY, load, outcomes, seal
from panel import FIXED, REVISED, save


def describe(out):
    seal(out,"eval")
    pred = pd.read_parquet(out/"eval.parquet")
    panel = load(out,"eval")
    pop = panel[(panel.layer==FIXED)&(panel.code!=MY)]
    keys = ["code","i"]
    labels = outcomes(pop,len(CAL)-1)
    labels = labels[labels.status=="READY"].merge(pop[keys+["sigma"]],on=keys,validate="one_to_one")
    idx = pred[(pred.code!=MY)&(pred.block=="G")].copy()
    common = idx.groupby(keys).size()
    common = common[common==2].reset_index()[keys]
    result = {}
    for name,layer in idx.groupby("layer"):
        z = layer.merge(labels,on=keys,validate="one_to_one")
        q = z.merge(common,on=keys,validate="one_to_one")
        a = dict(n=len(q))
        for task in ("V","E"):
            base = ((q[task]-q[task+"_base"])**2).mean()
            plus = ((q[task]-q[task+"_plus"])**2).mean()
            a[task] = dict(base=float(base),plus=float(plus),skill=float(1-plus/base))
        ordered = z.sort_values(["code","year","i"])
        groups = ordered.groupby(["code","year"]).E_plus
        high = ordered[groups.rank(method="first",ascending=False)<=np.ceil(groups.transform("size")/5)]
        for key,s in [("all",ordered),("high_E",high)]:
            a[key] = dict(n=len(s),barrier=float((1.5*np.sqrt(10)*s.sigma).mean()),
                          relative=float(s.E.mean()),fixed5=float(s.F.mean()),V=float(s.V.mean()),
                          up=float(s.U.mean()))
        result[name] = a
    assert result[FIXED]["n"]==result[REVISED]["n"]
    save(out/"common.json",result)
    print(result)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    describe(Path(sys.argv[1]))

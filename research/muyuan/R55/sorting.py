"""Descriptive only. Annual quotas use future ranks, never forecast inputs."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from forecast import load, outcomes, seal
from panel import CAL, MY, save


def describe(out):
    seal(out,"eval")
    pred = pd.read_parquet(out/"eval.parquet")
    f = load(out,"eval")
    rows = []
    for layer,g in f.groupby("layer"):
        y = outcomes(g,len(CAL)-1)
        z = pred[pred.layer==layer].merge(y,on=["i","code"],validate="many_to_one")
        z = z[z.status=="READY"].sort_values(["code","year","i"])
        z["expanded"] = z.V>z.V_naive
        for (block,my),q in z.groupby(["block",z.code.eq(MY)]):
            for task in ["V","E"]:
                flags = {}
                for arm in ["base","plus"]:
                    col = q.groupby(["code","year"])[task+"_"+arm]
                    flags[arm] = col.rank(ascending=False,method="first")<=np.ceil(col.transform("size")/5)
                assert flags["base"].sum()==flags["plus"].sum()
                for name,group in [("all",q),("base",q[flags["base"]]),("plus",q[flags["plus"]])]:
                    means = group[["V","expanded","E","up","down","U","K"]].mean().to_dict()
                    rows.append(dict(layer=layer,block=block,sample="MY" if my else "peer",
                                     target=task,quota=name,n=len(group),**means))
    save(out/"sorting.json",rows)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    describe(Path(sys.argv[1]))

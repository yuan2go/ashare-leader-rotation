"""Synchronized circular blocks. Include the initial unit of wealth in every drawdown."""
from statistics import NormalDist
import sys
from pathlib import Path
import numpy as np

from signals64 import BASE,LAYERS,LIMIT,BEGIN,save,digest,check_dev
from book64 import MAIN,compute,effect


def resample(a,w,dev=False):
    n = len(a)
    length = LIMIT-BEGIN+1 if dev else n
    rng = np.random.default_rng(5303 if dev else 5301)
    start = rng.integers(n,size=(10000,(length+w-1)//w))
    result = []
    for j in range(0,len(start),200):
        i = (start[j:j+200,:,None]+np.arange(w)).reshape(-1,start.shape[1]*w)[:,:length]%n
        result.append(effect(a[i]))
    return np.concatenate(result)-effect(a)


def mapping(data):
    return {"J_vs_"+arm+"_"+metric:data[i][j] for i,arm in enumerate(BASE)
            for j,metric in enumerate(("return","dd"))}


def power(ev,out):
    assert not (out/"power.lock").exists() and not (out/"eval.lock").exists()
    results = {}
    for layer in LAYERS:
        books,*_ = compute(ev,out,"dev",layer)
        a = books[2][1][:,MAIN,:5].mean(1)
        assert len(a)>=600
        noise = resample(a,60,True)
        tests = {}
        alpha = .05/48
        for k,x in mapping(noise.transpose(1,2,0)).items():
            se = float(x.std(ddof=1))
            normal = NormalDist().cdf(.02/se-NormalDist().inv_cdf(1-alpha)) if se else 0.
            sim = float((.03+x>.01+np.quantile(x,1-alpha)).mean())
            tests[k] = dict(se=se,normal=normal,simulation=sim,power=min(normal,sim))
        results[layer] = dict(days=len(a),tests=tests)
        print(layer,len(a),[round(t["power"],3) for t in tests.values()],flush=True)
    save(out/"power.json",results)
    save(out/"power.lock",[digest(out/"dev.lock"),digest(out/"power.json")])
    check_dev(out)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    power(*map(Path,sys.argv[1:]))

"""Coverage, assignment balance, common-key controls and refitted window exclusion."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from score57 import H, KEY, LAYERS, MY, coverage, digest, in_window, loss, save, scored, skill
from inputs57 import GROUPS, LIMIT, MEMBER, POOL, TYPES


def balance(pairs, q):
    j = pd.Index(POOL).get_indexer(q.code)
    assert j.min()>=0
    selected = np.isin(pairs[:,0]*len(POOL)+pairs[:,1],q.i.to_numpy()*len(POOL)+j)
    rows = pairs[selected]
    ix, target = rows[:,2].astype(int), rows[:,1].astype(int)
    assert MEMBER[ix].all() and (GROUPS[ix]!=GROUPS[target]).all()
    assert not np.isin(rows[:,3:14],np.array(POOL,int)).any()
    sizes = pd.DataFrame(rows[:,:2]).groupby([0,1]).size()
    assert len(sizes)==len(q)
    report = dict(members=len(rows),mean_K=float(sizes.mean()),min_K=int(sizes.min()),max_K=int(sizes.max()))
    for k,t in enumerate(TYPES[1:]):
        size = rows[:,16+k]-rows[:,14]
        rho = rows[:,27+k]-rows[:,15]
        def stats(x,src):
            return dict(mean=float(x.mean()),mad=float(np.abs(x).mean()),median_abs=float(np.median(abs(x))),
                        p90_abs=float(np.quantile(abs(x),.9)),smd=float(x.mean()/src.std()))
        report[t] = dict(logcap=stats(size,rows[:,14]),rho=stats(rho,rows[:,15]),
                         close_fraction=float(np.mean((abs(size)<=.5)&(abs(rho)<=.1))))
    return report


def metric(a):
    return dict(skill=skill(a),years={str(y):skill(g) for y,g in a.groupby("year")},
                outside=skill(a[~in_window(a.i)]),no_overlap=skill(a[~in_window(a.i,10)]),
                post=skill(a[a.year>=2025]))


def compare(out):
    main,paired,purged = [scored(out,k) for k in ["eval","paired","purged"]]
    assert digest(out/"pairs.npy")==json.loads((out/"inputs.lock").read_bytes())["pairs"]
    pairs = np.load(out/"pairs.npy",mmap_mode="r")
    summary = {}
    for layer in LAYERS:
        def peers(q):
            return q[(q.layer==layer)&(q.code!=MY)]
        def ready(q):
            return peers(q)[peers(q).status=="READY"].sort_values(KEY).reset_index(drop=True)
        a,q,u = map(ready,[main,paired,purged])
        assert len(a.merge(q[KEY],on=KEY,validate="one_to_one"))==len(q)
        pd.testing.assert_frame_equal(a[KEY],u[KEY])
        audit = dict(paired=coverage(peers(paired)),main=coverage(peers(main)),balance=balance(pairs,q))
        u = u[~in_window(u.i,10)]
        audit["purged"] = {h:metric(loss(u,h)) for h in H}
        for h in H[:3]:
            d = {k:metric(loss(q,k+"_"+h)) for k in TYPES+["both"]}
            rnd = [d[k]["skill"] for k in TYPES[2:]]
            d["random_summary"] = [float(z) for z in (min(rnd),np.median(rnd),max(rnd))]
            audit[h] = d
        print(layer,len(q),audit["balance"]["match"],flush=True)
        summary[layer] = audit
    save(out/"controls.json",summary)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    compare(Path(sys.argv[1]))

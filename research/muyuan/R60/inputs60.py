"""Verify the R59 evidence chain and create common prediction keys."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("research/muyuan")
sys.path.insert(0,str((ROOT/"R59").resolve()))
from lake59 import BRIDGE, CAL, DEV, EXT, FIXED, KEY, LAYERS, LIMIT, MY, POOL, REVISED, START, digest, save
from features59 import OWN, design, load, truth

PROTOCOL = ROOT/"R60/protocol.md"
TARGETS = ["dd","crash"]


def blocks(layer):
    plan = design(layer)
    own = [c for c in OWN if c!="rv20"]
    b = {1:["rv20"],2:own,6:plan["plus"][len(plan["base"]):]}
    if layer in (FIXED,REVISED):
        own.extend("floor clv sd5 amplitude range5 range20 span10 top10 low10 span20 top20 low20".split())
        b[3] = "money turnover pv cap".split()
        b[5] = "L S small medium extra".split()
        b[4] = [c for c in plan["base"] if c not in sum(b.values(),[])]
    assert sorted(sum(b.values(),[]))==sorted(plan["plus"])
    return dict(sorted(b.items()))


def verify(ev,out):
    src = ev/"R59/v2"
    report = ROOT/"R59/report/manifest.json"
    prior = json.loads(report.read_bytes())
    for k,v in prior["artifacts"].items():
        assert digest(src/k)==v,k
    for k in ["selection.parquet","raw_external.parquet","lake.lock"]:
        assert digest(out/"recheck"/k)==digest(src/k),k
    return dict(protocol=digest(PROTOCOL),manifest=digest(report),lake=digest(src/"lake.lock"),
                source=digest(src/"inputs.lock"),files=prior["files"])


def shift_group(x,lag):
    clean = x.replace([np.inf,-np.inf],np.nan)
    return (clean.dropna().shift(lag).reindex(x.index).add_prefix("f_"),
            clean.shift().add_prefix("d_"))


def build(ev,out):
    meta = verify(ev,out)
    rng = np.random.default_rng(6001)
    for layer in LAYERS:
        src = load(ev/"R59/v2",layer)
        b = blocks(layer)
        cols = sum(b.values(),[])
        rows,offset = [],{}
        for code,g in src.groupby("code",sort=True):
            a = g.sort_values("i")[["i","code","risk","close","layer","sector","rankM",*cols]]
            a = a.loc[:,~a.columns.duplicated()]
            assert np.array_equal(a.i,np.arange(len(a)))
            offset[code] = rng.integers(21,61,size=len(b)).tolist()
            parts = [a]
            for names,lag in zip(b.values(),offset[code]):
                parts.extend(shift_group(a[names],lag))
            rows.append(pd.concat(parts,axis=1))
        f = pd.concat(rows,ignore_index=True)
        required = [p+c for p in ("","f_","d_") for c in cols]
        f["ok"] = f.risk&np.isfinite(f[required]).all(axis=1)&f.sector.notna()&(f.rv20>0)
        f["year"] = CAL[f.i].year
        assert not f.duplicated(KEY).any() and set(f.code).isdisjoint(POOL)==(layer==EXT)
        path = out/(layer+".parquet")
        assert not path.exists()
        f.to_parquet(path,index=False)
        meta[layer] = dict(digest=digest(path),columns=b,offset=offset)
        print(layer,len(f),int(f.ok.sum()),flush=True)
    save(out/"inputs.lock",meta)


def panel(out,layer,dev=False):
    meta = json.loads((out/"inputs.lock").read_bytes())
    path = out/(layer+".parquet")
    assert meta["protocol"]==digest(PROTOCOL) and meta[layer]["digest"]==digest(path)
    f = pd.read_parquet(path)
    return f[f.i<=DEV].copy() if dev else f


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path,sys.argv[1:]))

"""Freeze R65 using the sealed R64 joint eligibility panel. No refitting, no use of outcomes."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT = Path("research/muyuan")
sys.path.insert(0,str((ROOT/"R64").resolve()))
from signals64 import (BEGIN,LIMIT,CAL,POOL,MY,LAYERS,span,digest,read,save,seal,check_dev,
                       upstream,check_files,sealed as prior_panel,market)
from verify64 import public as public64,verify as verify64

PROTOCOL = ROOT/"R65/protocol.md"
PREV = ROOT/"R64/report/manifest.json"
CORE = ["F","H","E","U","P","T","S"]
ARMS = CORE+["J","alwaysP","lateP","fakeP","lateH","fakeH"]
NAMES = ARMS+["HOLD"]
PAIRS = [("P",k) for k in CORE[:4]]+[("T","P"),("S","P")]
BASE = [x+"_vs_"+y for x,y in PAIRS]
STAMP = "20261224T160525"


def initialize(ev,lake,alr,out):
    out.mkdir(parents=True,exist_ok=True)
    assert not (out/"inputs.lock").exists()
    upstream(ev,lake,alr)
    public64()
    root = ev/"R64/v1"
    assert verify64(ev,root,STAMP)==read(PREV.parent/"crosscheck.json")
    for name,h in read(ROOT/"R62/report/manifest.json")["files_private"].items():
        assert digest(ev/"R62/v3"/name)==h
    save(out/"inputs.lock",dict(protocol=digest(PROTOCOL),previous=digest(PREV),
        parent=read(root/"genesis.json")["head"],sources=read(PREV)["inputs"]["sources"],
        prices=digest(ev/"R63/v1/prices.parquet")))


def restore(p,b):
    timer = np.minimum(p,b)
    return timer,(timer+p)/2


def verify_input(out):
    info = read(out/"inputs.lock")
    assert info["protocol"]==digest(PROTOCOL) and info["previous"]==digest(PREV)
    return info


def freeze(ev,out,phase):
    verify_input(out)
    if phase=="eval":
        check_dev(out)
    root = ev/"R64/v1"
    assert not (out/(phase+".lock")).exists()
    p,m = prior_panel(root,phase)
    assert m.equals(market(ev,phase))
    for name in (phase+".csv",phase+".parquet",phase+"_market.parquet"):
        assert read(PREV)["private"][name]==digest(root/name)
    folds = pd.read_csv(root/(phase+".csv"))
    for k in ("E","dd","crash"):
        assert (folds.n>=1000).all() and (folds[k]>=50).all() and (folds.n-folds[k]>=50).all()
    x = p[["i","code","layer","sector","year","fold","F","E","P","J","alwaysP","half"]].rename(
        columns={"half":"H"}).sort_values(["layer","code","i"]).reset_index(drop=True)
    x["U"] = x.P.where(x.code!=MY).groupby([x.layer,x.i]).transform("mean")
    a = x[x.code!=MY].groupby(["layer","i"])[["P","U"]].sum()
    np.testing.assert_allclose(a.P,a.U,rtol=0,atol=1e-11)
    lo,hi = span(phase)
    planned = (x.i-lo)%5==0
    b = x.P.where(planned).groupby([x.layer,x.code]).transform(lambda s:s.ffill().shift()).fillna(.8)
    x["T"],x["S"] = restore(x.P,b)
    lag = int(np.random.default_rng(6501).integers(21,61))
    keys = ["layer","code","i"]
    indexed = x.set_index(keys,verify_integrity=True)
    for length,tag in [(1,"late"),(lag,"fake")]:
        past = pd.MultiIndex.from_frame(x[keys].assign(i=x.i-length))
        x[[tag+"P",tag+"H"]] = indexed[["P","H"]].reindex(past).to_numpy()
    assert x.i.between(lo,hi).all() and np.isfinite(x[CORE]).all().all()
    assert not set(x)&{"dd","crash","V","close","status"}
    x.to_parquet(out/(phase+".parquet"),index=False)
    folds.to_csv(out/(phase+".csv"),index=False)
    m.to_parquet(out/(phase+"_market.parquet"))
    info = dict(input=digest(out/"inputs.lock"),lag=lag,rows=len(x),folds=len(folds),
                market=digest(out/(phase+"_market.parquet")))
    for ext in ("csv","parquet"):
        info[ext] = digest(out/(phase+"."+ext))
    if phase=="eval":
        info["power"] = digest(out/"power.lock")
    save(out/(phase+".lock"),info)
    print(phase,len(x),len(folds),lag,flush=True)


def sealed(out,phase):
    verify_input(out)
    info = seal(out,phase)
    assert info["market"]==digest(out/(phase+"_market.parquet"))
    return pd.read_parquet(out/(phase+".parquet")),pd.read_parquet(out/(phase+"_market.parquet"))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if sys.argv[1]=="prepare":
        initialize(*map(Path,sys.argv[2:]))
    else:
        freeze(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[1])

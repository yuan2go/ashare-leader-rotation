"""Seal gated targets from existing outcome-free R63 forecasts and R62 ex-pool market vectors."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT = Path("research/muyuan")
sys.path.insert(0,str((ROOT/"R63").resolve()))
from signals63 import (BEGIN,LIMIT,CAL,POOL,MY,KEY,LAYERS,span,digest,read,save,load,seal,
                       check_dev,upstream,check_journal)
from packet63 import check_files
from verify63 import public as public63

PROTOCOL = ROOT/"R64/protocol.md"
PREV = ROOT/"R63/report/manifest.json"
BASE = ["F","E","P","A"]
CORE = BASE+["J"]
ARMS = CORE+["half","lateJ","fakeJ","alwaysE","alwaysP","lateE","lateP","lateA"]
NAMES = ARMS+["HOLD"]


def initialize(ev,lake,alr,out):
    out.mkdir(parents=True,exist_ok=True)
    assert not (out/"inputs.lock").exists()
    upstream(ev,lake,alr)
    public63()
    root = ev/"R63/v1"
    check_files(root,read(PREV)["private"])
    check_dev(root)
    seal(root,"eval")
    for name,h in read(ROOT/"R62/report/manifest.json")["files_private"].items():
        assert digest(ev/"R62/v3"/name)==h
    chain,head = check_journal(ev/"R62/v3")
    assert len(chain)==1
    save(out/"inputs.lock",dict(protocol=digest(PROTOCOL),previous=digest(PREV),parent=head,
        sources=read(PREV)["input"]["source"],prices=digest(root/"prices.parquet")))


def pressure(values):
    x = np.asarray(values,float)
    assert x.size>=253
    a = np.lib.stride_tricks.sliding_window_view(x,253)
    q = (a[:,:-1]<=a[:,[-1]]).mean(axis=1)
    q[~np.isfinite(a).all(1)] = np.nan
    return np.r_[np.full(252,np.nan),q]


def market(ev,phase):
    lo,hi = span(phase)
    paths = []
    for layer in LAYERS:
        f = load(ev/"R62/v3",layer,phase=="dev")
        g = f[f.i.between(lo-262,hi)].groupby("i")[["market_rms","market_negative"]]
        assert g.size().eq(len(POOL)).all() and (g.nunique(dropna=False)==1).all().all()
        paths.append(g.first().reindex(range(lo-262,hi+1)))
    assert paths[0].equals(paths[1])
    x = paths[0]
    x["q"] = pressure(x.market_rms)
    x = x.iloc[252:].copy()
    x["shock"] = (x.q>=.95)&(x.market_negative>=.8)
    return x


def budgets(ew,prob,prior,q):
    e = np.clip(.25/np.maximum(np.sqrt(242)*ew,1e-10),.2,.8)
    p = np.clip(.8*prior/np.maximum(prob,1e-10),.2,.8)
    a = np.minimum(e,p)
    w = np.where(np.asarray(q)[:,None]>=.8,np.column_stack((e,p,a)),.8)
    return np.column_stack((w,a,e,p))


def verify_input(out):
    info = read(out/"inputs.lock")
    assert info["protocol"]==digest(PROTOCOL) and info["previous"]==digest(PREV)
    return info


def freeze(ev,out,phase):
    verify_input(out)
    if phase=="eval":
        check_dev(out)
    root = ev/"R63/v1"
    assert not (out/(phase+".lock")).exists()
    seal(root,phase)
    prior = read(PREV)["private"]
    for ext in (".parquet",".csv"):
        assert digest(root/(phase+ext))==prior[phase+ext]
    folds = pd.read_csv(root/(phase+".csv"))
    for k in ("E","dd","crash"):
        assert (folds.n>=1000).all() and (folds[k]>=50).all() and (folds.n-folds[k]>=50).all()
    p = pd.read_parquet(root/(phase+".parquet"))
    m = market(ev,phase)
    x = p[["layer","i","code","fold","sector","year"]].copy()
    q = m.q.reindex(p.i).to_numpy()
    x["F"] = .8
    x[["E","P","J","A","alwaysE","alwaysP"]] = budgets(p.ew,p.B_crash,p.prior,q)
    np.testing.assert_allclose(x.alwaysE,np.minimum(.8,p.EW))
    np.testing.assert_allclose(x.alwaysP,np.minimum(.8,p.P))
    x["half"] = np.where(q>=.8,.5,.8)
    x.loc[~np.isfinite(q),CORE+["half","alwaysE","alwaysP"]] = np.nan
    lag = int(np.random.default_rng(6401).integers(21,61))
    keys = ["layer","code","i"]
    indexed = x.set_index(keys,verify_integrity=True)
    for length,cols,tag in [(1,["J","E","P","A"],"late"),(lag,["J"],"fake")]:
        past = pd.MultiIndex.from_frame(x[keys].assign(i=x.i-length))
        x[[tag+c for c in cols]] = indexed[cols].reindex(past).to_numpy()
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

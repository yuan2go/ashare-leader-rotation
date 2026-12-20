"""Research-only configuration and immutable prior-round adapters."""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
R48=HERE.parent/"R48"
sys.path.insert(0,str(R48))
from base48 import (R47, np, pd, read, save, sha, json, MY, FIRST, CAL, SCENES, Book, Rules,
                    clone, lock, old, STATE, ORDER, panel, universe, guard as prior_guard,
                    package, mdd, growth, basic, worst, io, tarfile)
from base47 import Transform, ridge, logistic, sigmoid, dump

OUT=HERE/"report"
TMP=Path("prior49")
C=json.loads((HERE/"design.json").read_text())
ARMS=C["arms"]
MODELS=C["models"]
N=C["random_paths"]
SEED=C["seed"]


def guard(private=False):
    if not __debug__ or len(sys.argv)!=1 or C["T_lock"] is not None or C["new_oos"] or (
        C["formal_start_allowed"] or C["scope"]!="HISTORICAL_ONLY" or C["status"]!="DRAFT_NOT_LOCKED"):
        raise SystemExit("Offline historical research only")
    assert sha(HERE/"design.json")=="33bdf0aedeb72be4d356c99a9fb5840ba25c093b1f4e576f0f2cda7a343ffda1"
    assert sha(HERE/"protocol.md")=="f271dbd0f12f9facdee8b566296157d3e959f027237b655809b3835f497f7da6"
    assert sha(R48/"SHA256SUMS")=="3422b77a6abb1f2b22550babd292d294ec542ef43aac3f53b24310c94d85f8de"
    for line in (R48/"SHA256SUMS").read_text().splitlines():
        h, name=line.split()
        assert sha(R48/name)==h,name
    prior_guard()
    if private:
        from admission import guard as validate
        validate("historical")
        TMP.mkdir(exist_ok=True)
        OUT.mkdir(exist_ok=True)


def plans(events,code,group):
    other=events[events.code.ne(MY)&events.group.ne(group)]
    rows=[]
    for r in events[events.code.eq(code)].sort_values("i").itertuples():
        prior=other.loc[other.i<np.searchsorted(CAL,r.date[:4]),"P_size"]
        n=np.array([prior.eq(s).sum() for s in (0,25,50)])
        assert sum(n)==len(prior)
        rows.append([code,r.key,r.i,*n,*((n+1)/(len(prior)+3))])
    p=np.array([r[-3:] for r in rows]).cumsum(1)
    u=np.stack([np.random.default_rng(np.random.SeedSequence([SEED,int(code),j,1]))
                .random(len(rows)) for j in range(N)])
    return rows,(25*((u>=p[:,0]).astype(np.int8)+(u>=p[:,1]).astype(np.int8)))

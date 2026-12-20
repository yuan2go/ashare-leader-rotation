"""Historical replay only. R47 models are read from immutable artifacts."""
from pathlib import Path
import sys
import io
import json
import tarfile

HERE = Path(__file__).resolve().parent
R47 = HERE.parent/"R47"
OUT = HERE/"report"
TMP = Path("prior48")
sys.path.insert(0, str(R47))
from base47 import (np, pd, sha, read, save, MY, FIRST, CAL, SCENES, Book, Rules,
                    clone, lock, old, STATE, ORDER, panel, universe, guard as guard47)
from stats import mdd, growth, basic, worst

CONFIG = json.loads((HERE/"design.json").read_text())
ARMS = CONFIG["arms"]
N = CONFIG["random_paths"]
SEED = CONFIG["seed"]


def guard(private=False):
    if not __debug__ or len(sys.argv)!=1 or CONFIG["T_lock"] is not None or (
        CONFIG["new_oos"] or CONFIG["formal_start_allowed"] or CONFIG["scope"]!="HISTORICAL_ONLY"
        or CONFIG["status"]!="DRAFT_NOT_LOCKED"):
        raise SystemExit("Only historical diagnostics")
    guard47()
    assert sha(R47/"SHA256SUMS")=="31caf39526ab478b84a03700573677fdb8596ff861cf3e394bb9ba0afb95c123"
    for line in (R47/"SHA256SUMS").read_text().splitlines():
        h, name = line.split()
        assert sha(R47/name)==h, name
    if private:
        from admission import guard as validate
        validate("historical")
        TMP.mkdir(exist_ok=True)
        OUT.mkdir(exist_ok=True)


def package(root, mode, scene):
    with tarfile.open(root/(mode+"_"+scene+".tar.xz"),"r:xz") as tar:
        blobs = {a.name:tar.extractfile(a).read() for a in tar if a.isfile()}
    return blobs, lambda n: read(io.BytesIO(blobs[n+".csv"]))


def plans(events, code, group):
    # Use only decisions strictly before the original sale-decision year.
    other = events[(events.group!=group)&(events.code!=MY)&events.L]
    rows = []
    for r in events[events.code==code].sort_values("i").itertuples():
        prior = other[other.review < np.searchsorted(CAL,r.date[:4])]
        count = int(prior.Q.sum())
        rows.append([code,r.key,r.i,len(prior),count,(count+1)/(len(prior)+2)])
    prob = np.array([r[-1] for r in rows])
    masks = np.array([np.random.default_rng(np.random.SeedSequence([SEED,int(code),j,1]))
                      .random(len(rows))<prob for j in range(N)])
    return rows, masks

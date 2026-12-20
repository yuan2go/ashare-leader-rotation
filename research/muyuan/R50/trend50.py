"""R50 | Historical daily features. This module never accepts a live feed."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as windows

ROOT = Path(__file__).resolve().parent
SRC = ROOT.parent
OUT = ROOT / "report"
TMP = Path("prior50")
D = json.loads((ROOT / "design.json").read_text())
MY = D["exclude"]
H = D["horizons"]
TASKS = "FPR"
KINDS = ["slope", "r2", "efficiency", "structure", "adx"]
CAL = pd.read_csv(SRC/"R43/report/calendar.csv").market_date
CAL = CAL[CAL <= D["end"]].to_numpy()
COV = pd.read_csv(SRC/"R43/report/coverage.csv", dtype={"code":str})
GROUP = dict(zip(COV.code, COV.group))
START = int(CAL.searchsorted(D["start"]))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def guard():
    if not __debug__ or D["T_lock"] is not None or D["new_oos"] or D["formal_start_allowed"]:
        raise RuntimeError("historical only")
    for file, digest in [
        ("R50/design.json","d4fcaeb66a457d8f5838d6959d2d3be7d3680783c44342c570bf338f4c156b06"),
        ("R50/protocol.md","d811904d0c12314bfdfaf02facbba69eb4219f02fdb0c561c7a472b7058814f1"),
        ("R49/SHA256SUMS","ed788e8f80142c9eb2588b29f861678eacd07cd798ea571307785f0fb774f683"),
        ("R43/report/coverage.csv","3bdd2cc3c486ef7c495eaaef1736c9453e0488d9c671064c965df2226d8b0f92"),
        ("R43/report/calendar.csv","347f398ebded8b261cfaa8cb084dd452d0d8c019c914381cf52b602acd8b37a3"),
        ("R44/report/bar_review.csv","7e66d47e7e3319bdf095883d8c754ea3616f48833b4f654916ad51a0310ed19d")]:
        assert sha(SRC/file) == digest, file
    assert len(CAL)==2887 and len(GROUP)==21 and CAL[-1]==D["end"]
    assert np.array_equal(CAL,pd.read_csv(SRC.parent.parent/"data/calendar.csv").date)


def save(df, name, folder=OUT):
    df.to_csv(folder/name, index=False, float_format="%.12g", lineterminator="\n")


def inputs():
    guard()
    path = Path("r34/assets.csv.gz")
    expected = {line.split()[1]:line.split()[0] for line in
                (SRC/"R42/inputs.sha256").read_text().splitlines()}
    assert sha(path)==expected[str(path)]
    raw = pd.read_csv(path,dtype={"code":str})
    raw = raw.loc[raw.dt<=D["end"]]
    assert set(raw.code)==set(GROUP) and set(raw.dt)==set(CAL)
    assert not raw.duplicated(["code","dt"]).any()
    assert (raw[["o","h","l","c","f"]]>0).all().all()
    assert (raw.h>=raw[["o","c"]].max(axis=1)).all()
    assert (raw.l<=raw[["o","c"]].min(axis=1)).all()
    bad = pd.read_csv(SRC/"R44/report/bar_review.csv",dtype={"code":str})
    bad = bad.loc[bad.close_mismatch]
    assert len(bad)==3
    for code,g in raw.groupby("code"):
        idx = bad.loc[bad.code==code,"date"].tolist()
        a = g.set_index("dt").reindex(CAL)
        adj = a[["o","h","l","c"]].mul(a.f,axis=0)
        assert adj.loc[idx].notna().all().all()
        adj.loc[idx] = np.nan
        yield code, adj.reset_index(drop=True), len(g), len(idx)


def ratio(x,y):
    return np.divide(x,y,out=np.zeros_like(x,dtype=float),where=y!=0)


def trailing(x,n):
    return windows(np.pad(np.asarray(x,dtype=float),(n-1,0),constant_values=np.nan),n)


def rank(a):
    # Reference distribution excludes today even for tied / missing observations.
    old = trailing(np.r_[np.nan,a[:-1]],D["rank"])
    n = np.isfinite(old).sum(1)
    val = ratio((old<a[:,None]).sum(1)+0.5*(old==a[:,None]).sum(1),n)
    return np.where((n>=D["rank_min"]) & np.isfinite(a),val,np.nan)


def features(a):
    x = np.log(a.c.to_numpy())
    hi,lo = a.h.diff().to_numpy(),a.l.diff().to_numpy()
    valid = np.isfinite(hi+lo)
    structure = np.where(valid, ((hi>0)&(lo>0)).astype(int)-((hi<0)&(lo<0)).astype(int),np.nan)
    components = {k:[] for k in KINDS}
    f = pd.DataFrame(index=a.index)
    f["d"] = np.sign(np.log(a.c).diff(20))
    for n in D["windows"]:
        xx = trailing(x,n+1)
        r = np.diff(xx,axis=1)
        u = np.arange(n+1)-n/2
        y = xx-xx.mean(1,keepdims=True)
        xy = (y*u).sum(1)
        ss = (u*u).sum()
        net = xx[:,-1]-xx[:,0]
        sigma = r.std(1,ddof=1)
        if n==20:
            f["sigma"] = sigma
        # Fixed numerical convention for machine-zero dispersion.
        components["slope"].append(rank(ratio(abs(xy)*np.sqrt(n)/ss,np.where(sigma<1e-14,0,sigma))))
        components["r2"].append(rank(ratio(xy**2,ss*(y*y).sum(1))))
        components["efficiency"].append(rank(ratio(abs(net),abs(r).sum(1))))
        components["structure"].append(rank(abs(trailing(structure,n).mean(1))))
        f["net"+str(n)] = f.d*net
        f["abs"+str(n)] = abs(net)
    def dm(u,v):
        return trailing(np.where(valid,np.where((u>0)&(u>v),u,0.),np.nan),14).sum(1)
    plus,minus = dm(hi,-lo),dm(-lo,hi)
    dx = ratio(abs(plus-minus),plus+minus)
    components["adx"].append(rank(trailing(dx,14).mean(1)))
    for k,cols in components.items():
        f[k] = np.mean(cols,axis=0)
        f["d_"+k] = f.d*f[k]
    f["S"] = (100*f[KINDS].mean(axis=1,skipna=False)).round(10)
    f["d_S"] = f.d*f.S
    f["status"] = np.select([~np.isfinite(x),~np.isfinite(trailing(x,61)).all(1),
                             f.sigma<=1e-14, f.d==0, f.S.isna()],
                            ["MISSING","HISTORY_GAP","FLAT","TIE","RANK_SHORT"],default="OK")
    f["band"] = np.select([f.status!="OK", f.S>=70, f.S<30],["NA","strong","weak"],default="mid")
    assert np.isfinite(f.loc[f.status=="OK",["S","d","sigma"]]).all().all()
    return f


def targets(a,f,h):
    # No model code here. Missing paths, including right-censoring, stay missing.
    x = np.log(a.c.to_numpy())
    path = windows(np.r_[x,np.full(h,np.nan)],h+1)
    d = f.d.to_numpy()
    z = d[:,None]*(path[:,1:]-x[:,None])
    b = D["barrier"]*np.sqrt(h)*f.sigma.to_numpy()[:,None]
    adverse = z<=-b
    run = (adverse[:,:-1]&adverse[:,1:]).any(1)
    count = (z>0).sum(1)
    end = z[:,-1]
    nxt = np.log(a.o.shift(-1).to_numpy())
    y = pd.DataFrame(dict(F=end>0, P=(end>0)&(count>=np.ceil(D["hold_fraction"]*h)),
                          R=run&(end<=-b[:,0]/2), recovery=adverse.any(1)&(end>0),
                          nextOpen=d*(path[:,-1]-nxt)>0, days=count/h, signed=end,
                          adverse=np.maximum(0,-z.min(1)),
                          drawdown=(1-np.exp(path-np.maximum.accumulate(path,axis=1))).max(1)))
    maturity = np.arange(len(x))+h+1
    status = np.select([f.status!="OK",maturity>=len(a),~np.isfinite(path).all(1)],
                       ["NO_SIGNAL","PENDING","UNKNOWN"],default="READY")
    y = y.astype(float).where(np.broadcast_to((status=="READY")[:,None],y.shape))
    y["label"] = status
    y["maturity"] = np.where(status=="READY",maturity,-1)
    return y

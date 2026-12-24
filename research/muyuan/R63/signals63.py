"""Freeze annual, outcome-blind risk targets on the R62 common keys."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path("research/muyuan")
sys.path.insert(0,str((ROOT/"R62").resolve()))
from inputs62 import (BEGIN,CAL,DEV,KEY,LAYERS,LIMIT,MY,POOL,files,fold_groups,
                      load,read,save,digest,truth,upstream)
from fit62 import check_dev,seal,training,isolate
from train56 import predict as ridge
from forward62 import check as check_journal
from decision62 import bars
from inputs57 import BAD

PROTOCOL = ROOT/"R63/protocol.md"
PREV = ROOT/"R62/report/manifest.json"
DYNAMIC = ["HV","EW","HAR","P"]
ARMS = ["F",*DYNAMIC]+[k+a for k in ("fake","late") for a in DYNAMIC]
HAR = ["sq1","sq5","sq22"]
FIRST = CAL.searchsorted("2020-01-01")


def span(phase):
    assert phase in ("dev","eval")
    return (FIRST,DEV) if phase=="dev" else (BEGIN,LIMIT)


def history(lake):
    _,fetch,_ = files(lake,"is")
    rows = []
    for year in range(2020,2023):
        for month in range(1,13):
            parts = []
            for name,cols in [("raw_daily_bars","open high low close adj_factor is_suspended"),
                              ("daily_stk_limit","up_limit down_limit"),
                              ("pit_st_status","is_suspended_at_open is_st")]:
                path = f"{name}/year={year}/month={month:02d}/part-000.parquet"
                x = fetch(path,"trade_date ts_code "+cols)
                x = x[x.ts_code.str[:6].isin(POOL)]
                parts.append(x.set_index(["trade_date","ts_code"],verify_integrity=True))
            rows.append(pd.concat(parts,axis=1))
    df = pd.concat(rows).reset_index()
    df["code"] = df.ts_code.str[:6]
    df["i"] = CAL.get_indexer(df.trade_date)
    assert df.i.between(FIRST,DEV).all()
    assert not df.duplicated(KEY).any()
    return df


def prepare(ev,lake,alr,out):
    out.mkdir(parents=True,exist_ok=True)
    assert not (out/"inputs.lock").exists()
    root = ev/"R62/v3"
    upstream(ev,lake,alr)
    prior = read(PREV)
    for name,h in prior["files_private"].items():
        assert digest(root/name)==h,name
    for name,h in prior["public"].items():
        assert digest(PREV.parent/name)==h
    check_journal(root)
    check_dev(root)
    seal(root,"eval")
    p,info = bars(ev,root)
    d = history(lake)
    full = pd.concat([d,p],ignore_index=True)
    assert not full.duplicated(KEY).any()
    full = full.set_index(KEY).reindex(pd.MultiIndex.from_product(
        [range(FIRST,LIMIT+1),POOL],names=KEY)).reset_index()
    raw = pd.read_csv(ev/"R34-verified/assets.csv.gz",dtype={"code":str},parse_dates=["dt"])
    raw["i"] = CAL.get_indexer(raw.dt)
    raw = raw[raw.i.between(FIRST,LIMIT)]
    a = full.merge(raw[["i","code","o","c"]],on=KEY,how="left",validate="one_to_one")
    bad = np.zeros(len(a),bool)
    for row in BAD[BAD.close_mismatch].itertuples():
        bad |= ((a.code==row.code)&(a.i==CAL.get_loc(row.date))).to_numpy()
    for k,v in [("open","o"),("close","c")]:
        conflict = a[k].notna()&a[v].notna()&((a[k]-a[v]).abs()>.005)
        bad |= conflict.to_numpy()
    a["quarantine"] = bad
    a.loc[bad,["open","close"]] = np.nan
    assert not bad[a.i>=BEGIN].any()
    a["can_buy"] = (a.is_suspended_at_open.eq(False)&a.open.notna()&a.adj_factor.gt(0)&
                    a.open.ge(a.down_limit-.005)&a.open.lt(a.up_limit-.005)).fillna(False)
    a["can_sell"] = (a.is_suspended_at_open.eq(False)&a.open.notna()&a.adj_factor.gt(0)&
                     a.open.le(a.up_limit+.005)&a.open.gt(a.down_limit+.005)).fillna(False)
    a["mark"] = (a.close*a.adj_factor).groupby(a.code).ffill()
    source = load(root,LAYERS[0])
    hv = source.pivot(index="i",columns="code",values="rv60").ffill().shift()
    a["lag_hv"] = hv.stack().reindex(pd.MultiIndex.from_frame(a[KEY])).to_numpy()
    assert a.lag_hv.notna().all()
    audit = dict(eval=info,dev=dict(n=len(d),quarantined=int(bad.sum()),
                  no_open=int(a[a.i<=DEV].open.isna().sum())))
    a.to_parquet(out/"prices.parquet",index=False)
    save(out/"inputs.lock",dict(previous=digest(PREV),protocol=digest(PROTOCOL),
         prices=digest(out/"prices.parquet"),audit=audit,source=prior["sources"]))
    print(audit,flush=True)


def targets(hv,ew,har,p,rate):
    vol = np.array([hv,ew,har]).T
    return np.clip(np.c_[.25/np.maximum(np.sqrt(242)*vol,1e-10),
                        .8*rate/np.maximum(p,1e-10)],.20,1.)


def run(ev,out,phase):
    info = read(out/"inputs.lock")
    assert digest(PREV)==info["previous"] and digest(PROTOCOL)==info["protocol"]
    assert not (out/(phase+".lock")).exists()
    if phase=="eval":
        check_dev(out)
    root = ev/"R62/v3"
    seal(root,phase)
    assert digest(root/(phase+".parquet"))==read(PREV)["files_private"][phase+".parquet"]
    pred = pd.read_parquet(root/(phase+".parquet"))
    folds,rows,offsets = [],[],{}
    rng = np.random.default_rng(6301)
    lo,hi = span(phase)
    for layer in LAYERS:
        f = load(root,layer,phase=="dev")
        parts = []
        for y in sorted(pred.year.unique()):
            cutoff = CAL.searchsorted(pd.Timestamp(y,1,1))
            hist,pool = training(f,cutoff)
            test = f[f.common&(f.year==y)]
            for ban,q in fold_groups(test,hist):
                tr,n = isolate(pool,q,ban)
                x = q[KEY+["layer","year","sector","rankM","rv20","ew"]].merge(
                    pred[pred.layer==layer][KEY+["B_crash","fold"]],on=KEY,validate="one_to_one")
                assert len(x)==len(q) and x.fold.nunique()==1
                x["vol"] = np.maximum(1e-6,ridge(tr,q,HAR,["V"]).ravel())
                x["prior"] = tr.crash.mean()
                x[DYNAMIC] = targets(x.rv20,x.ew,x.vol,x.B_crash,x.prior)
                folds.append([layer,y,x.fold.iloc[0],len(tr),*n,len(x)])
                parts.append(x)
        full = pd.concat(parts,ignore_index=True)
        for code,g in full.groupby("code",sort=True):
            a = g.sort_values("i").copy()
            a["F"] = .8
            lags = rng.integers(21,61,size=len(DYNAMIC)).tolist()
            offsets[layer+code] = lags
            for k,lag in zip(DYNAMIC,lags):
                a["fake"+k] = a[k].shift(lag)
                a["late"+k] = a[k].shift().where(a.i.diff()==1)
            rows.append(a)
    a = pd.concat(rows,ignore_index=True)
    assert len(a)==len(pred) and not a.duplicated(["layer",*KEY]).any()
    assert a.i.between(lo,hi).all() and np.isfinite(a[DYNAMIC]).all().all()
    assert not set(a)&{"dd","crash","V","close","status","E"}
    a.to_parquet(out/(phase+".parquet"),index=False)
    pd.DataFrame(folds,columns="layer year fold n E dd crash test".split()).to_csv(out/(phase+".csv"),index=False)
    lock = {k:digest(out/(phase+"."+k)) for k in ("parquet","csv")}
    lock.update(input=digest(out/"inputs.lock"),offsets=offsets,n=len(a),folds=len(folds))
    if phase=="eval":
        lock["power"] = digest(out/"power.lock")
    save(out/(phase+".lock"),lock)
    print(phase,len(folds),len(a),flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if sys.argv[1]=="prepare":
        prepare(*map(Path,sys.argv[2:]))
    else:
        run(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[1])

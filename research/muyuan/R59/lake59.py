"""Seal an ex ante universe and audit raw Alpha Lake sources. No model labels."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path("research/muyuan")
sys.path.insert(0,str((ROOT/"R58").resolve()))
from market58 import CAL, LIMIT, POOL, audit, daily_inputs, digest, market_point, regimes, save
from inputs57 import FIXED, REVISED
from data56 import DEV, KEY, MY, START

PROTOCOL = ROOT/"R59/protocol.md"
FRAME = pd.Timestamp("2019-12-31")
BRIDGE, EXT = "BRIDGE", "EXTERNAL"
LAYERS = [FIXED,REVISED,BRIDGE,EXT]


def verify(ev,lake,alr):
    m = audit(ev,lake,alr)
    for rnd,tag in [("R57","v2"),("R58","v1")]:
        manifest = json.loads((ROOT/rnd/"report/manifest.json").read_bytes())
        assert m["sources"]==manifest["sources"]
        for k,v in manifest["artifacts"].items():
            assert digest(ev/rnd/tag/k)==v,k
    assert manifest["protocol"]==digest(ROOT/"R58/protocol.md")
    m.update(protocol=digest(PROTOCOL),r58=manifest["features"])
    return m


def reader(folder):
    m = json.loads((folder/"snapshot_manifest.json").read_bytes())
    specs = {x["path"]:x for x in m["files"]}

    def read(file,cols):
        path = folder/file
        assert digest(path)==specs[file]["sha256"]
        pf = pq.ParquetFile(path)
        assert pf.metadata.num_rows==specs[file]["rows"]
        return pf.read(columns=cols.split(),use_threads=False).to_pandas(date_as_object=False)
    return read


def files(lake,split):
    suffix = "0c4932fcbede084b" if split=="is" else "8ba027d4663de16e"
    base = next((lake/"step1b_catalogs").glob("*-"+suffix))
    sw = lake/"sidecars"/("sw2021_industry_"+split)
    return base,reader(base),reader(sw)


def draw(candidates):
    rng = np.random.default_rng(5902)
    pieces = []
    for sector,a in candidates.groupby("l1_code",sort=True):
        a = a.sort_values(["circ_mv","ts_code"]).copy()
        assert len(a)>=5
        a["bucket"] = (5*np.arange(len(a)))//len(a)
        for _,g in a.groupby("bucket",sort=True):
            pieces.append(g.iloc[[rng.integers(len(g))]])
    return pd.concat(pieces,ignore_index=True)


def select(lake):
    base,read,sw = files(lake,"is")
    manifest = json.loads((base/"snapshot_manifest.json").read_bytes())
    inst = pd.concat([read(x["path"],"ts_code list_date delist_date") for x in manifest["files"]
                      if x["path"].startswith("instruments_all/")])
    z = inst[inst.ts_code.str.startswith(("00","30","60","68"))]
    for name,cols in [("raw_daily_bars","is_suspended"),("daily_basic","circ_mv"),
                      ("pit_st_status","is_st is_suspended_at_open"),("sw","l1_code l1_name")]:
        file = "year=2019/part-000.parquet" if name=="sw" else name+"/year=2019/month=12/part-000.parquet"
        t = (sw if name=="sw" else read)(file,"ts_code trade_date "+cols)
        z = z.merge(t[t.trade_date==FRAME].drop(columns="trade_date"),on="ts_code",how="left",
                    validate="one_to_one")
    z["code"] = z.ts_code.str[:6]
    held = z[z.code.isin(POOL)]
    assert len(held)==len(POOL) and held.l1_code.notna().all()
    use = (~z.code.isin(POOL)&~z.l1_code.isin(held.l1_code)&z.l1_code.notna()&
           (z.circ_mv>0)&np.isfinite(z.circ_mv)&z.is_st.eq(False)&z.is_suspended_at_open.eq(False)&
           z.is_suspended.eq(False)&(CAL.searchsorted(z.list_date)+119<=CAL.get_loc(FRAME))&
           (z.delist_date.isna()|(z.delist_date>FRAME)))
    pool = z[use]
    selected = draw(pool)
    assert selected.code.is_unique and not set(selected.code)&set(POOL)
    return selected,dict(date=str(FRAME.date()),universe=len(pool),sectors=pool.l1_code.nunique(),
                         held=held.l1_code.nunique(),n=len(selected),
                         candidates=pool.groupby("l1_name").size().to_dict())


def paths(lake,selected):
    rows = []
    names = {}
    for split,years in [("is",range(2016,2023)),("oos",range(2023,2027))]:
        _,read,sw = files(lake,split)
        for yr in years:
            a = sw(f"year={yr}/part-000.parquet","trade_date ts_code l1_code l1_name")
            a = a[a.ts_code.isin(selected.ts_code)]
            names.update(a.dropna().set_index("l1_code").l1_name.to_dict())
            for mo in CAL[CAL.year==yr].month.unique():
                x = read(f"raw_daily_bars/year={yr}/month={mo:02d}/part-000.parquet",
                         "trade_date ts_code close adj_factor is_suspended")
                x = x[x.ts_code.isin(selected.ts_code)]
                rows.append(x.merge(a,on=["trade_date","ts_code"],how="left",validate="one_to_one"))
    df = pd.concat(rows,ignore_index=True)
    df["i"] = CAL.get_indexer(df.trade_date)
    df["code"] = df.ts_code.str[:6]
    df["close"] = (df.close*df.adj_factor).where(df.is_suspended.eq(False))
    df = df[df.i.between(0,LIMIT)]
    assert (df.close.dropna()>0).all()
    return df[KEY+["close","l1_code"]].rename(columns={"l1_code":"sector"}),names


def build(ev,lake,alr,out):
    out.mkdir(parents=True,exist_ok=False)
    meta = verify(ev,lake,alr)
    chosen,sampling = select(lake)
    chosen.to_parquet(out/"selection.parquet",index=False)
    meta["selection"] = digest(out/"selection.parquet")
    print("selection",sampling,flush=True)
    shape = (LIMIT+1,len(chosen))
    eligible = np.zeros(shape,bool)
    mat = np.full((LIMIT+1,4),np.nan)
    for i,codes,pos,valid,sector,cap,hist,r in daily_inputs(lake,meta):
        selected = codes.get_indexer(chosen.code)
        known = selected>=0
        eligible[i,known] = valid[selected[known]]
        keep = valid&~codes.isin(POOL)&~codes.isin(chosen.code)
        assert not keep[pos].any() and not keep[selected[known]].any()
        v = market_point(keep,hist,r)
        if v is not None:
            mat[i] = v
    assert meta["files"]==408 and meta["sw_clock"]==["sw2021_backfilled_interval"]
    raw,names = paths(lake,chosen)
    market = regimes(pd.DataFrame(mat,columns=["eligible","usable","market_ret","sq"]))
    index = pd.MultiIndex.from_product([range(LIMIT+1),chosen.code],names=KEY)
    df = raw.set_index(KEY,verify_integrity=True).reindex(index).reset_index()
    df["eligible"] = eligible.ravel()
    df["rankM"] = market.rankM.to_numpy()[df.i]
    assert df[df.i==CAL.get_loc(FRAME)].eligible.all()
    df.to_parquet(out/"raw_external.parquet",index=False)
    meta.update(sector_names=names,min_members=int(market.usable.min()),
                min_coverage=float((market.usable/market.eligible).min()))
    meta["external"] = digest(out/"raw_external.parquet")
    save(out/"lake.lock",meta)
    print("lake",len(df),meta["files"],flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path,sys.argv[1:]))

"""R55 private input adapter. Run from the ALR repository root."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path("research/muyuan")
sys.path.insert(0, str((ROOT / "R54").resolve()))
from audit import CAL, END, MY, POOL, START, digest, save, verify_sources
from fit import BASE, DEV, LIMIT, exclude, logistic
from score import contrast, metrics, power

FIXED, REVISED = "FIXED_ONLY", "REVISED_PROXY"
LAYERS = [FIXED, REVISED]
GROUP = pd.read_csv(ROOT / "R50/report/coverage.csv", dtype={"code": str}).set_index("code").group
GROUP.loc[MY] = "养殖"
BAD = pd.read_csv(ROOT / "R44/report/bar_review.csv", dtype={"code": str}, parse_dates=["date"])
BEGIN = CAL.get_loc(pd.Timestamp("2016-12-09"))
B = BASE + "abs1 rv5 rv10 rv20 rv60 range5 range20 max20 downside p5 p20 o5 o20".split()
G = [f"g{i}" for i in range(12)]
M = [f"u{i}" for i in range(10)]


def rms(r, length):
    return r.pow(2).rolling(length).mean().pow(.5)


def cross(r, scale, eligible, sector, target, fixed):
    key = sector[target]
    if pd.isna(key):
        return np.full(6, np.nan)
    normal = eligible & pd.notna(sector)
    normal[target] = False
    good = np.isfinite(r) & np.isfinite(scale) & (scale > 0)
    result = []
    for same in (True, False):
        cand = normal & ((sector == key) if same else (sector != key))
        use = cand & good
        minimum = 3 if fixed else (5 if same else 100)
        if use.sum() < max(minimum, .8*cand.sum()):
            return np.full(6, np.nan)
        if fixed and not same and len(set(sector[use])) != 3:
            return np.full(6, np.nan)
        a = r[use]
        result.extend([np.sqrt(np.mean(a*a)), a.std(), np.mean(np.abs(a) >= 2*scale[use])])
    return result


def lake_panel(lake, prices, lock):
    """Read only locked daily snapshots. Retain 21 closes for the lagged volatility."""
    out = {name: np.full((len(CAL),len(POOL),6),np.nan) for name in LAYERS}
    r34 = np.log(prices.c.unstack().reindex(index=CAL, columns=POOL)).diff()
    lag34 = r34.rolling(20).std().shift()
    group = GROUP.reindex(POOL).to_numpy()
    history = pd.DataFrame()
    checks = {"files":0, "vintages":[], "sw_clock":set()}
    for split, suffix in [("is","0c4932fcbede084b"),("oos","8ba027d4663de16e")]:
        base = next((lake/"step1b_catalogs").glob("*-"+suffix))
        sw = lake/"sidecars"/("sw2021_industry_"+split)
        manifests = {}
        for folder in [base,sw]:
            path = folder/"snapshot_manifest.json"
            assert digest(path)==lock["sources"][folder.name]
            manifest = json.loads(path.read_bytes())
            if folder == base:
                checks["vintages"].append(str(manifest["created_at"])[:10])
            manifests[folder] = {m["path"]:m for m in manifest["files"]}

        def read(folder, name, columns):
            file = folder/name
            meta = manifests[folder][name]
            assert digest(file)==meta["sha256"]
            pf = pq.ParquetFile(file)
            assert pf.metadata.num_rows==meta["rows"]
            checks["files"] += 1
            return pf.read(columns=columns.split(),use_threads=False).to_pandas(date_as_object=False)

        inst = pd.concat([read(base,k,"ts_code list_date delist_date") for k in manifests[base]
                          if k.startswith("instruments_all/")]).set_index("ts_code").sort_index()
        inst = inst.loc[inst.index.str.startswith(("00","30","60","68"))]
        ids = inst.index
        codes = ids.str[:6]
        assert ids.is_unique and codes.is_unique and set(POOL)<=set(codes)
        pos = codes.get_indexer(POOL)
        first = CAL.searchsorted(inst.list_date)+119
        last = CAL.searchsorted(inst.delist_date.fillna(pd.Timestamp("2100")))
        years = range(2016,2023) if split=="is" else range(2023,2027)
        for y in years:
            print("checking",y,flush=True)
            mem = read(sw,f"year={y}/part-000.parquet","trade_date ts_code l2_code ts_precision")
            checks["sw_clock"].update(mem.ts_precision.unique())
            mem = mem.set_index(["trade_date","ts_code"]).l2_code
            assert mem.index.is_unique
            for mo in CAL[CAL.year==y].month.unique():
                days = CAL[(CAL.year==y)&(CAL.month==mo)]
                grid = pd.MultiIndex.from_product([days,ids],names=["trade_date","ts_code"])

                def get(table, cols):
                    path = f"{table}/year={y}/month={mo:02d}/part-000.parquet"
                    data = read(base,path,"trade_date ts_code "+cols)
                    return data.set_index(grid.names, verify_integrity=True).reindex(grid)

                bars = get("raw_daily_bars","close adj_factor is_suspended")
                st = get("pit_st_status","is_st is_suspended_at_open")
                ok = st.is_st.eq(False) & st.is_suspended_at_open.eq(False) & bars.is_suspended.eq(False)
                ok = ok.to_numpy(bool,na_value=False).reshape(len(days),-1)
                groups = mem.reindex(grid).to_numpy(dtype=object,na_value=None).reshape(len(days),-1)
                adj = (bars.close*bars.adj_factor).where(bars.is_suspended.eq(False)).unstack()
                adj = adj.reindex(index=days,columns=ids)
                for row in BAD[BAD.close_mismatch].itertuples():
                    if row.date in days:
                        adj.loc[row.date,ids[codes.get_loc(row.code)]] = np.nan
                hist = pd.concat([history.reindex(columns=ids),adj])
                history = hist.tail(21)
                ret = np.log(hist).diff()
                sd = ret.rolling(20).std().shift().loc[days].to_numpy()
                daily = ret.loc[days].to_numpy()
                for t,day in enumerate(days):
                    i = CAL.get_loc(day)
                    eligible = ok[t] & (first<=i) & (last>i) & (codes!=MY)
                    for j,k in enumerate(pos):
                        out[REVISED][i,j] = cross(daily[t],sd[t],eligible,groups[t],k,False)
                        if i<=LIMIT:
                            out[FIXED][i,j] = cross(r34.iloc[i].values,lag34.iloc[i].values,
                                                     eligible[pos],group,j,True)
    checks["sw_clock"] = sorted(checks["sw_clock"])
    return out, checks


def minute(raw, code):
    with np.load(raw/(code+".npz"),allow_pickle=False) as bars:
        date = pd.DatetimeIndex(bars["dt"].astype(str))
        o,c = bars["o"].astype(float),bars["c"].astype(float)
    assert date.is_unique and c.shape==o.shape==(len(date),48)
    assert (o>0).all() and (c>0).all() and np.isfinite(o+c).all()
    u = np.log(c/np.column_stack([o[:,0],c[:,:-1]]))
    ss = (u*u).sum(1)
    denom = np.where(ss>0,ss,np.nan)
    z = np.c_[np.sqrt(ss),np.abs(u).max(1),(np.minimum(u,0)**2).sum(1)/denom,
              (u[:,-12:]**2).sum(1)/denom,np.abs(u.sum(1))/np.sqrt(denom)]
    df = pd.DataFrame(z,index=date).reindex(CAL)
    df.loc[CAL.isin(BAD.loc[BAD.code==code,"date"])] = np.nan
    return df


def augment(data, keys, rng):
    a = np.column_stack([data,data.rolling(5).mean()])
    q = pd.DataFrame(a, columns=keys)
    lag = int(rng.integers(21,61))
    d = q.dropna().shift(lag).reindex(q.index).add_prefix("fake_")
    return pd.concat([q,d,q.shift().add_prefix("delay_")],axis=1), lag


def prepare(ev, lake, alr, out):
    out.mkdir(parents=True,exist_ok=False)
    verify_sources(ev,lake,alr)
    raw = ev/"R34-verified"
    from audit import LOCK
    manifest = json.loads((ROOT/"R54/report/manifest.json").read_bytes())
    for k in ["governed.parquet","extras.parquet","features.lock","inputs.lock"]:
        assert digest(ev/"R54/v1"/k)==manifest["artifacts"][k]
    assert LOCK==manifest["features"]
    prices = pd.read_csv(raw/"assets.csv.gz",dtype={"code":str},parse_dates=["dt"])
    prices[["c","h","l"]] = prices[["c","h","l"]].mul(prices.f,axis=0)
    prices = prices.set_index(["dt","code"],verify_integrity=True).sort_index()
    for row in BAD[BAD.close_mismatch].itertuples():
        prices.loc[(row.date,row.code),:] = np.nan
    arrays, audit = lake_panel(lake,prices,manifest)
    assert audit["sw_clock"]==["sw2021_backfilled_interval"]
    old = pd.read_parquet(ev/"R53-diagnostic/features.parquet",
                          columns=["layer","i","code","ok","sector","industry","close"]+BASE[:18])
    flows = pd.read_parquet(ev/"R54/v1/extras.parquet")
    old = old.merge(flows.loc[flows.case=="main",["code","i"]+BASE[18:]],on=["code","i"],
                    how="left",validate="many_to_one")
    rng = np.random.default_rng(5501)
    allrows, offsets = [], {}
    for layer in LAYERS:
        for j,code in enumerate(POOL):
            a = prices.xs(code,level=1).reindex(CAL)
            f = old[(old.layer==layer)&(old.code==code)].sort_values("i").reset_index(drop=True)
            assert np.array_equal(f.i,np.arange(len(f)))
            assert np.allclose(a.c.iloc[:len(f)],f.close,equal_nan=True)
            assert len(f)==(len(CAL) if code==MY else LIMIT+1)
            logc = np.log(f.close)
            r = logc.diff()
            assert np.allclose(r.rolling(20).std(),f.sigma,equal_nan=True)
            f["abs1"] = r.abs()
            for k in [5,10,20,60]:
                f[f"rv{k}"] = rms(r,k)
            for k in [5,20]:
                f[f"range{k}"] = np.log(a.h/a.l).rolling(k).mean().to_numpy()[:len(f)]
                f[f"p{k}"] = rms(f.m+f.e,k)
                f[f"o{k}"] = rms(f.m,k)
            f["max20"] = r.abs().rolling(20).max()
            f["downside"] = rms(r.clip(upper=0),20)
            f["risk"] = f.ok.eq(True)&(f.sigma>0)&(f.i>=BEGIN)&np.isfinite(f.r20)
            gg, glag = augment(pd.DataFrame(arrays[layer][:,j,:]),G,rng)
            mm, mlag = augment(minute(raw,code),M,rng)
            offsets[layer+"_"+code] = [glag,mlag]
            allrows.append(pd.concat([f,gg.iloc[:len(f)],mm.iloc[:len(f)]],axis=1))
    frame = pd.concat(allrows,ignore_index=True)
    assert not frame.duplicated(["layer","i","code"]).any()
    frame.to_parquet(out/"panel.parquet",index=False)
    audit.update(offsets=offsets,strict="INCONCLUSIVE",public_reconstruction="NOT_RUN",
                 rows=len(frame),sources=manifest["sources"],r53=LOCK,r54=manifest["artifacts"]["extras.parquet"],
                 protocol=digest(ROOT/"R55/protocol.md"),panel=digest(out/"panel.parquet"))
    save(out/"panel.lock",audit)
    print("panel",len(frame),audit["files"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    prepare(*map(Path,sys.argv[1:]))

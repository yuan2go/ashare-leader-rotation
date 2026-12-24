"""Re-read locked daily snapshots to compare matched-size peer assignments."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from data56 import (CAL, BAD, GROUP, LIMIT, MY, POOL, REVISED, FIXED, digest,
                    load, locked, raw_prices, save)

NAMES = ["corr"]+[f"rand{i}" for i in range(10)]+[f"sw{i}" for i in range(10)]


def measure(r,s,ix):
    a = r[ix]
    return np.stack([(a**2).mean(-1)**.5,a.std(-1),(np.abs(a)>=2*s[ix]).mean(-1)],axis=-1)


def select(names,priority,n):
    sub = priority[names]
    return names[np.argpartition(sub,n-1,axis=0)[:n].T]


def corr_table(r):
    # Rank using only preceding returns, never current returns or future membership.
    return np.stack([r.rolling(120,min_periods=100).corr(r[c]).shift().to_numpy() for c in POOL],axis=1)


def generate(lake,prices,lock):
    r34 = np.log(prices.c.unstack().reindex(index=CAL,columns=POOL)).diff()
    lag34 = r34.rolling(20).std().shift().to_numpy()
    corr = corr_table(r34)
    r34 = r34.to_numpy()
    group = GROUP.reindex(POOL).to_numpy()
    priority = np.random.default_rng(5602).random((1000000,10))
    fixed_order = priority[np.array(POOL,dtype=int)]
    history = pd.DataFrame()
    checks = {"files":0, "vintages":[], "sw_clock":set()}
    out = np.full((len(CAL),len(POOL),len(NAMES)+2,3),np.nan)
    sizes = np.zeros((len(CAL),len(POOL),2),dtype=int)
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
        sw_order = priority[codes.astype(int)]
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
                hist = pd.concat([history.reindex(columns=ids),adj]) if len(history) else adj
                history = hist.tail(21)
                ret = np.log(hist).diff()
                sd = ret.rolling(20).std().shift().loc[days].to_numpy()
                daily = ret.loc[days].to_numpy()
                for t,day in enumerate(days):
                    i = CAL.get_loc(day)
                    eligible = ok[t] & (first<=i) & (last>i) & (codes!=MY)
                    if i>LIMIT:
                        continue
                    usable = eligible[pos]&np.isfinite(r34[i])&(lag34[i]>0)
                    for j,k in enumerate(pos):
                        if codes[k]==MY or pd.isna(groups[t,k]):
                            continue
                        use = usable.copy()
                        use[j] = False
                        fixed = np.flatnonzero(use&(group==group[j]))
                        count = len(fixed)
                        if count<3:
                            continue
                        allsw = eligible&(groups[t]==groups[t,k])
                        allsw[k] = False
                        same = np.flatnonzero(allsw&np.isfinite(daily[t])&(sd[t]>0))
                        if len(same)<max(5,.8*allsw.sum(),count):
                            continue
                        valid = np.flatnonzero(use&np.isfinite(corr[i,j]))
                        if len(valid)<count:
                            continue
                        best = valid[np.argsort(-corr[i,j,valid],kind="stable")[:count]]
                        rand = select(np.flatnonzero(use),fixed_order,count)
                        sub = select(same,sw_order,count)
                        assert k not in same and j not in best and j not in rand
                        assert not np.any((np.array(POOL)[np.r_[fixed,best,rand.ravel()]])==MY)
                        out[i,j,:11] = measure(r34[i],lag34[i],np.vstack([best,rand]))
                        out[i,j,11:21] = measure(daily[t],sd[t],sub)
                        out[i,j,21] = measure(r34[i],lag34[i],fixed)
                        out[i,j,22] = measure(daily[t],sd[t],same)
                        sizes[i,j] = [count,len(same)]
    checks["sw_clock"] = sorted(checks["sw_clock"])
    return out,sizes,checks


def build(ev,lake,out):
    source = locked(ev)
    old = load(out)
    raw,sizes,checks = generate(lake,raw_prices(ev),source)
    assert checks["files"]==277 and checks["sw_clock"]==source["sw_clock"]
    rows = []
    for j,code in enumerate(POOL):
        if code==MY:
            continue
        for k,layer in enumerate([FIXED,REVISED]):
            g = old[(old.code==code)&(old.layer==layer)].sort_values("i")
            first = g[["g0","g1","g2"]].to_numpy()
            values = raw[:len(first),j,21+k]
            mask = np.isfinite(first).all(1)&np.isfinite(values).all(1)
            np.testing.assert_allclose(first[mask],values[mask],rtol=0,atol=1e-10)
        data = pd.DataFrame(raw[:,j,:21].reshape(len(CAL),-1))
        a = np.concatenate([data.values.reshape(len(CAL),21,3),
                            data.rolling(5).mean().values.reshape(len(CAL),21,3)],axis=2)
        df = pd.DataFrame(a.reshape(len(CAL),-1),columns=[s+"_"+str(k) for s in NAMES for k in range(6)])
        df["i"],df["code"] = np.arange(len(CAL)),code
        df["count"],df["sw_n"] = sizes[:,j,0],sizes[:,j,1]
        rows.append(df.dropna())
    full = pd.concat(rows,ignore_index=True)
    full.to_parquet(out/"controls.parquet",index=False)
    checks.update(controls=digest(out/"controls.parquet"),rows=len(full))
    save(out/"controls.lock",checks)
    print(checks)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path,sys.argv[1:]))

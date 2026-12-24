"""End-to-end raw adapter used by historical bridge and prospective input packets."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from inputs62 import (B,M,I,CAL,FIXED,REVISED,GROUP,LIMIT,LAYERS,POOL,MASKS,
                      digest,files,load,raw_prices,read,save,vector)
from features58 import ewma


def own(p):
    c,h,l = p.c,p.h,p.l
    z = np.log(c)
    r = z.diff()
    a = pd.DataFrame(index=p.index)
    for k in (1,5,10,20):
        a["r"+str(k)] = z.diff(k)
    for k in (5,10,20,60):
        a["rv"+str(k)] = np.sqrt(r.pow(2).rolling(k).mean())
    a["sigma"],a["sd5"] = r.rolling(20).std(),r.rolling(5).std()
    a["abs1"] = r.abs()
    a["max20"] = r.abs().rolling(20).max()
    a["downside"] = r.clip(upper=0).pow(2).rolling(20).mean().pow(.5)
    a["ew"] = ewma(r.to_numpy())
    for k in (1,5,22):
        a["sq"+str(k)] = r.pow(2).rolling(k).mean()
    a["floor"] = z-z.rolling(20).min()
    a["clv"] = ((c-l)/(h-l)).mask(h==l,.5)
    a["amplitude"] = (h-l)/c
    for k in (5,20):
        a["range"+str(k)] = np.log(h/l).rolling(k).mean()
    for k in (10,20):
        high,low = np.log(h.rolling(k).max()),np.log(l.rolling(k).min())
        a["span"+str(k)],a["top"+str(k)],a["low"+str(k)] = high-low,high-z,z-low
    return a[B]


def external(lake):
    base,fetch,sw = files(lake,"oos")
    inst = pd.concat([fetch(v["path"],"ts_code list_date delist_date")
                      for v in read(base/"snapshot_manifest.json")["files"]
                      if v["path"].startswith("instruments_all/")]).set_index("ts_code",verify_integrity=True)
    member = sw("year=2026/part-000.parquet","trade_date ts_code l1_code")
    member = member.set_index(["trade_date","ts_code"],verify_integrity=True)
    data = []
    for month in range(5,12):
        def table(k,cols):
            path = f"{k}/year=2026/month={month:02d}/part-000.parquet"
            return fetch(path,"trade_date ts_code "+cols).set_index(["trade_date","ts_code"],verify_integrity=True)
        t = table("raw_daily_bars","close adj_factor is_suspended")
        u = table("pit_st_status","is_st is_suspended_at_open")
        data.append(t.join(u).join(member).join(inst,on="ts_code"))
    return pd.concat(data).reset_index()


def context(lake_rows,stocks,cal):
    """All daily derivatives are backward-looking. Never borrow a suspended close."""
    raw = lake_rows[lake_rows.ts_code.str.startswith(("00","30","60","68"))].copy()
    raw["trade_date"] = raw.trade_date.astype("datetime64[ns]")
    raw["code"] = raw.ts_code.str[:6]
    raw = raw.set_index(["trade_date","code"],verify_integrity=True)
    close = (raw.close*raw.adj_factor).where(raw.is_suspended.eq(False)).unstack().sort_index()
    assert close.index.equals(cal[(cal>=close.index[0])&(cal<=close.index[-1])])
    ret = np.log(close).diff()
    sd = ret.rolling(20).std().shift()
    own_ret = np.log(stocks.c.unstack().reindex(index=cal,columns=POOL)).diff()
    own_sd = own_ret.rolling(20).std().shift()
    market,group,sector = [],{k:[] for k in LAYERS},[]
    donors = ~close.columns.isin(POOL)
    for day,g in raw.groupby(level=0):
        frame = g.droplevel(0).reindex(close.columns)
        i = cal.get_loc(day)
        valid = ((frame.is_st.eq(False)&frame.is_suspended_at_open.eq(False)&frame.is_suspended.eq(False))
                 .fillna(False).to_numpy(bool)&(cal.searchsorted(frame.list_date)+119<=i)
                 &(cal.searchsorted(frame.delist_date.fillna(pd.Timestamp("2100-01-01")))>i))
        sel = frame.l1_code.reindex(POOL)
        sector.append(sel.to_list())
        names = frame.l1_code.fillna("").to_numpy()
        x,v = ret.loc[day].to_numpy(),sd.loc[day].to_numpy()
        m = vector(valid&donors,x,v,100)
        market.append(m)
        own_x,own_v = own_ret.loc[day].to_numpy(),own_sd.loc[day].to_numpy()
        group[FIXED].append([vector(mask,own_x,own_v,3)-m for mask in MASKS])
        basket = {s:vector(valid&donors&(names==s),x,v,20)-m for s in sel.dropna().unique()}
        group[REVISED].append([basket.get(s,np.full(6,np.nan)) for s in sel])
    return close.index,np.array(market),{k:np.array(x) for k,x in group.items()},pd.DataFrame(
        sector,index=close.index,columns=POOL)


def features(lake_rows,stocks,cal):
    dates,market,group,sw = context(lake_rows,stocks,cal)
    def mult(x,names):
        return pd.DataFrame(np.c_[x,pd.DataFrame(x).rolling(5).mean()],index=dates,columns=names)
    environment = mult(market,M)
    tables = []
    for j,code in enumerate(POOL):
        stock = own(stocks.xs(code,level=1).reindex(cal)).reindex(dates)
        for layer in LAYERS:
            rows = pd.concat([stock,environment,mult(group[layer][:,j],I)],axis=1)
            rows["sector"] = GROUP[code] if layer==FIXED else sw[code]
            rows["layer"],rows["code"] = layer,code
            tables.append(rows.rename_axis("date").reset_index())
    return pd.concat(tables,ignore_index=True)


def stage(ev,lake,out):
    p = raw_prices(ev)
    lake_rows = external(lake)
    execbars = pd.read_parquet(out/"lake.parquet")
    dates = pd.DatetimeIndex(sorted(execbars.trade_date.unique()))
    assert dates[dates<=CAL[-1]].equals(CAL[CAL>=dates[0]])
    cal = CAL.union(dates).sort_values()
    frame = features(lake_rows,p,cal)
    recent = p[p.index.get_level_values(0)>CAL[LIMIT]].copy()
    recent.to_parquet(out/"tail.parquet")
    lake_rows[lake_rows.trade_date>=cal[-26]].to_parquet(out/"market_seed.parquet",index=False)
    rows = {}
    for layer in LAYERS:
        f = load(out,layer)
        f["date"] = CAL[f.i]
        baseline = f[f.common&(f.date>=pd.Timestamp("2026-07-01"))]
        check = frame[frame.layer==layer].merge(baseline,on=["date","code"],suffixes=("_raw","_ref"),
                                               validate="one_to_one")
        assert len(check)==len(baseline)>0 and check.sector_raw.equals(check.sector_ref)
        error = {}
        for k in B+M+I:
            diff = (check[k+"_raw"]-check[k+"_ref"]).abs()
            assert diff.notna().all(),k
            error[k] = float(diff.max())
        print(layer,sorted(error.items(),key=lambda x:-x[1])[:5],flush=True)
        assert max(error.values())<1e-8
        tail = frame[(frame.date>CAL[LIMIT])&(frame.layer==layer)]
        ok = tail[B+M+I].notna().all(1)&tail.sector.notna()
        rows[layer] = dict(matched=len(check),max_error=max(error.values()),available=int(ok.sum()),
                           missing=int((~ok).sum()),days=tail.date.nunique(),codes=tail.code.nunique())
    frame[frame.date>CAL[LIMIT]].to_parquet(out/"bridge.parquet",index=False)
    last = cal.max()
    report = dict(stock_last=str(p.index.get_level_values(0).max().date()),lake_last=str(last.date()),
                  stock_days=len(recent),after_lake=int((recent.index.get_level_values(0)>last).sum()),
                  layers=rows,mode="RECONSTRUCTION_ONLY",forecasts=0)
    save(out/"bridge.json",report)
    print(report)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    stage(*map(Path,sys.argv[1:]))

"""Prepare raw historical packet components. Do not create a PIT receipt or certify eligibility."""
import re
import sys
from datetime import datetime,timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from inputs62 import B,I,M,CAL,LAYERS,LIMIT,POOL,digest,read,save
from bridge62 import external
from forward62 import raw_bundle
from ledger61 import CN

sys.path.insert(0,str(Path.cwd()))
from tushare_client import TushareClient,TushareError,DAILY_FIELDS,ts_code


def stage(ev,lake,out):
    folder = out/"staging"
    folder.mkdir()
    market = external(lake)
    market.to_parquet(folder/"market.parquet",index=False)
    stocks = pd.read_csv(ev/"R34-verified/assets.csv.gz",parse_dates=["dt"],dtype={"code":str})
    stocks = stocks[stocks.dt>=CAL[LIMIT]].rename(columns={"dt":"date"})
    stocks["suspended"] = False
    stocks = stocks[["date","code","h","l","c","f","suspended"]]
    assert set(stocks.code)==set(POOL) and not stocks.duplicated(["date","code"]).any()
    end = market.trade_date.max()
    stocks[stocks.date>end].to_parquet(folder/"stock_only.parquet",index=False)
    stocks = stocks[stocks.date<=end]
    stocks.to_parquet(folder/"stocks.parquet",index=False)
    days = sorted(stocks.date.unique())
    assert len(stocks)==len(days)*len(POOL)
    cal = [str(pd.Timestamp(d).date()) for d in days if d>=CAL[-1]]
    keys = pd.MultiIndex.from_product([days[1:],POOL,LAYERS],names=["date","code","layer"])
    template = keys.to_frame(index=False)
    # Only exercise the raw adapter and key coverage. All rows blocked. Never infer consent or timing.
    template["common"] = False
    template.to_parquet(folder/"eligibility.parquet",index=False)
    hashes = {v.name:digest(v) for v in folder.glob("*.parquet")}
    packet = dict(sessions=cal,kind="RECONSTRUCTION_ONLY")
    rebuilt,_ = raw_bundle(ev,folder/"offline.json",packet,hashes)
    ref = pd.read_parquet(out/"bridge.parquet")
    keep = ["date","code","layer"]
    a = rebuilt.set_index(keep).sort_index()
    b = ref.set_index(keep).sort_index()
    assert a.index.equals(b.index) and a.sector.equals(b.sector) and not a.common.any()
    gap = float(abs(a[B+M+I]-b[B+M+I]).max().max())
    assert gap<1e-8
    save(folder/"offline.json",packet)
    state = dict(sha=hashes,mode=packet["kind"],common=0,rows=len(a),max_error=gap)
    save(out/"supply.json",state)
    print("offline packet checked",len(a),gap)


def probe(alr,aq,out):
    # Native transport, configured HTTPS only. API response text and settings stay private.
    today = datetime.now(CN)
    end = (today.date()-timedelta(days=1)).strftime("%Y%m%d")
    directory = out/"inbound"/today.strftime("%Y%m%dT%H%M%S")
    directory.mkdir(parents=True)
    statuses = {}
    for source,root in [("ALR",alr),("AlphaLake",aq)]:
        client = TushareClient(root)
        if not client.configured:
            statuses[source] = {"status":"NOT_CONFIGURED"}
            continue
        stats = {}
        def query(api,code=None):
            fields = {"daily":DAILY_FIELDS,"adj_factor":["ts_code","trade_date","adj_factor"],
                      "trade_cal":["cal_date","is_open"]}[api]
            params = dict(start_date="20261201",end_date=end)
            if code:
                params["ts_code"] = ts_code(code)
            else:
                params["exchange"] = "SSE"
            try:
                z = client._frame(api,params,fields,api,retry=False)
                rows = z["rows"]
                assert len(rows)<5000
                dest = directory/(source+"_"+api+"_"+(code or "cal")+".json")
                save(dest,z)
                return dict(state="FETCHED" if rows else "EMPTY",rows=len(rows),sha=digest(dest))
            except TushareError as ex:
                match = re.search(r"代码 (\d+)",str(ex))
                return dict(state="REJECTED" if match else "UNAVAILABLE",
                            code=match.group(1) if match else None)
        stats["trade_cal"] = query("trade_cal")
        for api in ("daily","adj_factor"):
            stats[api] = query(api,POOL[0])
        statuses[source] = stats
        if all(r["state"]=="FETCHED" for r in stats.values()):
            # All returned files are quarantined and never promoted to an observed forecast.
            for code in POOL[1:]:
                for api in ("daily","adj_factor"):
                    stats[api+"_"+code] = query(api,code)
            break
    report = dict(retrieved=datetime.now(CN).isoformat(),start="20261201",end=end,
                  sources=statuses,promoted=0)
    save(directory/"status.json",report)
    print("raw receipts retained outside Git",directory.name)
    for k,v in statuses.items():
        print(k,{name:x.get("code") or x.get("state") for name,x in v.items() if isinstance(x,dict)})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    action = sys.argv[1]
    assert action in ("stage","probe")
    (stage if action=="stage" else probe)(*map(Path,sys.argv[2:]))

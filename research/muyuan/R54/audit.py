"""Read only private snapshots. Only aggregate JSON can leave the evidence directory."""
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path("research/muyuan")
CAL = pd.DatetimeIndex(pd.read_csv("data/calendar.csv").date)
POOL = sorted(pd.read_csv(ROOT/"R50/report/coverage.csv", dtype={"code":str}).code)
START, END = pd.Timestamp("2023-01-03"), pd.Timestamp("2026-08-06")
MY = "002714"
KEY = ["trade_date","ts_code"]
BUCKETS = ["sm","md","lg","elg"]
AMT = [f"{side}_{k}_amount" for side in ("buy","sell") for k in BUCKETS]
VOL = [k.replace("amount","vol") for k in AMT]
LOCK = "cfafd57f1453b8ac4e055afe48ad13f73638152d9adcbfad083471caa96dca8c"


def digest(p):
    with p.open("rb") as h:
        return hashlib.file_digest(h,"sha256").hexdigest()


def save(p,obj):
    with p.open("x",encoding="utf8") as f:
        json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write("\n")


def verify_sources(ev, lake, alr):
    prev, raw = ev/"R53-diagnostic", ev/"R34-verified"
    assert digest(prev/"features.parquet")==LOCK
    assert digest(prev/"sources.json")=="f78986b849c1b3e4282c9d64e5d1605732c47604745d89de0e6b6c2856b2a963"
    src = json.loads((prev/"sources.json").read_bytes())
    for p in [prev/"panel.parquet", Path("data/calendar.csv"), ROOT/"R44/report/bar_review.csv",
              ROOT/"R50/report/coverage.csv", alr/"data/pit_csi300/compiled/pit_membership_monthly.csv"]:
        assert digest(p)==src[p.name]
    n=0
    for line in (ROOT/"R42/inputs.sha256").read_text().splitlines():
        sha,path=line.split()
        if path.startswith("r34/"):
            p=raw/Path(path).name
            assert digest(p)==src[p.name]==sha
            n+=1
    assert n==23
    assert len(POOL)==len(set(POOL))==21 and CAL.is_unique and CAL.is_monotonic_increasing
    return src


def raw_audit(folder, dates, panel):
    # Local Alpha Lake collector JSON, not a new provider call.
    wanted={d.strftime("%Y%m%d") for d in dates}
    found={}
    for path in sorted(folder.glob("*.json")):
        with path.open("rb") as f:
            f.seek(max(0,path.stat().st_size-512))
            tag=re.search(rb'"params":\{[^{}]*"trade_date":"(\d{8})"',f.read())
        if not tag or tag[1].decode() not in wanted:
            continue
        day=tag[1].decode()
        a=json.loads(path.read_bytes())
        hdr=json.loads(path.with_suffix(".index").read_bytes())["header"]
        assert digest(path)==hdr["file_sha256"]
        assert a["code"]==0 and a["http_status"]==200 and not a["data"]["has_more"]
        assert a["request"]["api_name"]=="moneyflow" and day not in found
        b=pd.DataFrame(a["data"]["items"],columns=a["data"]["fields"])
        assert b.trade_date.eq(day).all() and len(b)==a["rows"]==hdr["rows"]
        b=b.set_index("ts_code")
        d=panel.loc[pd.Timestamp(day)]
        assert b.index.is_unique and d.index.is_unique and set(d.index)<=set(b.index)
        x=b.reindex(d.index)
        equal=np.array_equal(x[AMT+VOL].to_numpy(float),d[AMT+VOL].to_numpy(float),equal_nan=True)
        assert equal, day
        found[day]=dict(hash=hdr["file_sha256"],rows=len(b),compared=len(x),fetched=a["fetched_at_utc"])
    assert set(found)==wanted
    return found


def amount_ratio(df):
    return df[AMT].sum(axis=1,min_count=8)*5000/df.amount.where(df.amount>0)


def read_lake(lake,src,dates):
    frames=[]
    wide=[]
    locks={}
    count=0
    for key,tag in [("is","0c4932fcbede084b"),("oos","8ba027d4663de16e")]:
        base=next((lake/"step1b_catalogs").glob("*-"+tag))
        flow=lake/"sidecars"/("moneyflow_"+key)
        sw=lake/"sidecars"/("sw2021_industry_"+key)
        groups={}
        for folder,types in [(flow,None),(sw,None),(base,["raw_daily_bars","daily_basic","pit_st_status",
                                                              "pit_index_members","instruments_all"])]:
            manifest=folder/"snapshot_manifest.json"
            locks[folder.name]=digest(manifest)
            if folder!=flow:
                assert locks[folder.name]==src[folder.name]
            for item in json.loads(manifest.read_bytes())["files"]:
                name=item["path"]
                typ=name.split("/")[0] if types else ("flow" if folder==flow else "sw")
                if types and typ not in types:
                    continue
                p=folder/name
                assert digest(p)==item["sha256"],name
                pf=pq.ParquetFile(p)
                assert pf.metadata.num_rows==item["rows"]
                count+=1
                cols={"flow":AMT+VOL+["first_tradable_session","first_tradable_at","ts_precision"],
                      "raw_daily_bars":["amount","vol","is_suspended"],"daily_basic":["turnover_rate_f"],
                      "sw":["l1_code","l2_code","ts_precision"]}
                if typ not in cols:
                    continue
                q=pf.read(columns=KEY+cols[typ],use_threads=False).to_pandas(date_as_object=False)
                use=q.ts_code.str[:6].isin(POOL)
                if typ in ("flow","raw_daily_bars"):
                    use |= q.trade_date.isin(dates)
                groups.setdefault(typ,[]).append(q[use].copy())
        parts={k:pd.concat(v).set_index(KEY).sort_index() for k,v in groups.items()}
        assert all(a.index.is_unique for a in parts.values())
        broad=parts["raw_daily_bars"]
        broad=broad[broad.index.get_level_values(0).isin(dates)&broad.amount.gt(0)]
        wide.append(broad.join(parts["flow"]))
        x=parts["flow"].join(parts["raw_daily_bars"]).join(parts["daily_basic"]).join(
            parts["sw"].rename(columns={"ts_precision":"sw_precision"})).reset_index()
        x["code"]=x.ts_code.str[:6]
        frames.append(x[x.code.isin(POOL)])
        print(key,count,flush=True)
    w=pd.concat(wide).sort_index()
    x=pd.concat(frames).rename(columns={"trade_date":"dt","amount":"lake_amount","vol":"lake_vol"})
    return x.set_index(["dt","code"]).sort_index(),w,locks,count


def bars(raw):
    b=[]
    for code in POOL:
        with np.load(raw/(code+".npz"),allow_pickle=False) as a:
            idx=pd.MultiIndex.from_product([pd.to_datetime(a["dt"].astype(str)),[code]],names=["dt","code"])
            b.append(pd.DataFrame(a["v"].astype(float),index=idx))
    vol=pd.concat(b)
    assert vol.index.is_unique and vol.shape[1]==48
    return vol


def governance(ev,lake,alr,out):
    out.mkdir(parents=True,exist_ok=False)
    src=verify_sources(ev,lake,alr)
    raw=ev/"R34-verified"
    old=ev/"ALR-R01-R53-review-20261222/amount-audit.csv"
    ref=pd.read_csv(old,dtype={"code":str},parse_dates=["dt"]).set_index(["dt","code"]).sort_index()
    dates=ref.index.get_level_values(0).unique()
    a,w,locks,count=read_lake(lake,src,dates)
    prices=pd.read_csv(raw/"assets.csv.gz",parse_dates=["dt"],dtype={"code":str}).set_index(["dt","code"])
    bad=pd.read_csv(ROOT/"R44/report/bar_review.csv",parse_dates=["date"],dtype={"code":str})
    for k in bad.itertuples():
        if k.close_mismatch:
            prices.loc[(k.date,k.code),:]=np.nan
    assert prices.index.is_unique and a.index.is_unique
    x=prices.sort_index().join(a)
    days=x.index.get_level_values(0)
    x=x[(days>=pd.Timestamp("2016-01-01"))&(days<=CAL[-1])&x.amount.gt(0)].copy()
    days=x.index.get_level_values(0)
    x["ratio"]=amount_ratio(x)
    x["gap"]=(x.ratio-1).abs()>.01
    i=CAL.get_indexer(days)
    assert (i>=0).all()
    nxt=CAL.take(np.minimum(i+1,len(CAL)-1))
    t=pd.to_datetime(x.first_tradable_at).dt.tz_convert("Asia/Shanghai").dt.tz_localize(None)
    x["clock"]=(x.first_tradable_session==nxt)&(t==nxt+pd.Timedelta(hours=9,minutes=30))&x.ts_precision.eq("post_close_1730")
    x["eligible"]=x.clock & x[AMT].ge(0).all(axis=1) & x.ratio.gt(0) & ~x.gap
    main=x.loc[(days>=START)&(days<=END)]
    q=main[main.gap].copy()
    assert len(main)==18260 and len(q)==110 and q.index.equals(ref.index)
    assert np.allclose(q.ratio,ref.ratio_half,atol=1e-12,rtol=0)
    b=bars(raw).reindex(q.index)
    b.loc[b.index.isin(list(zip(bad.date,bad.code)))]=np.nan
    q["bars_minus_day"]=b.sum(axis=1,min_count=48)-q.volume
    q["missing_shares"]=q.volume-q[VOL].sum(axis=1,min_count=8)*50
    q["implied"]=(1-q.ratio)*q.amount/q.missing_shares
    q["in_range"]=q.implied.between(q.l-.01,q.h+.01)
    q["nearest_slot_error"]=b.sub(q.missing_shares,axis=0).abs().min(axis=1)
    q["buy_pct"]=q[AMT[:4]].sum(axis=1)*10000/q.amount
    q["sell_pct"]=q[AMT[4:]].sum(axis=1)*10000/q.amount
    q.to_parquet(out/"private-gaps.parquet")
    w["ratio"]=amount_ratio(w)
    w["short"]=w.ratio.lt(.99)
    w["peer"]=~w.index.get_level_values(1).str[:6].isin(POOL)
    p=w[w.peer].groupby(level=0)
    market=p.ratio.agg(["size","count","median"])
    market["short"]=p.short.sum()
    market["pct"]=market.short/market["count"]
    market.to_csv(out/"market.csv")
    print(market.to_string(),flush=True)
    rawlog=raw_audit(lake.parent/"raw/tushare_sidecars/moneyflow",dates,
                     a.reset_index().rename(columns={"dt":"trade_date"}).set_index(KEY).sort_index())
    save(out/"raw.json",rawlog)
    x.to_parquet(out/"governed.parquet")
    summary=dict(files=count,raw_dates=len(rawlog),raw_keys=sum(v["compared"] for v in rawlog.values()),
                 fetched_min=min(v["fetched"] for v in rawlog.values())[:10],fetched_max=max(v["fetched"] for v in rawlog.values())[:10],
                 shared=len(main),clock_ok=int(main.clock.sum()),all_inputs=len(x),clock_rejected=int((~x.clock).sum()),
                 flags=int(x.gap.sum()),common_flags=len(q),both_low=int(((q.buy_pct<.99)&(q.sell_pct<.99)).sum()),
                 day_amount_within_yuan=int(((q.lake_amount-q.amount).abs()<=1).sum()),
                 day_vol_within_share=int(((q.lake_vol-q.volume).abs()<=1).sum()),
                 bars_equal=int(q.bars_minus_day.eq(0).sum()),bars_unknown=int(q.bars_minus_day.isna().sum()),
                 missing_volume=int((q.missing_shares>400).sum()),vwap_inside=int(q.in_range.sum()),
                 slot_within400=int((q.nearest_slot_error<=400).sum()),
                 median_missing_pct=float(100*(1-q.ratio).median()),by_year={},
                 strict="INCONCLUSIVE",public_reconstruction="NOT_RUN",
                 industry_clock=x.sw_precision.value_counts().to_dict())
    for y,g in x.groupby(days.year):
        summary["by_year"][str(y)]=[len(g),int(g.gap.sum()),int(g.eligible.sum())]
    print(summary)
    save(out/"audit.json",summary)
    save(out/"inputs.lock",dict(sources=locks,legacy=digest(old),features=LOCK,
        files={p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file()}))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    governance(*map(Path,sys.argv[1:]))

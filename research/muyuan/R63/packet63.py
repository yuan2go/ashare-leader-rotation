"""Build an offline bridge in a separate location. Never writes eligibility, model or ledger upstream."""
import sys
from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd
from signals63 import CAL,LAYERS,LIMIT,POOL,PREV,digest,read,save,check_journal
from inputs62 import B,M,I
from forward62 import raw_bundle,predict_rows
from gateway63 import CN


def table(folder,name):
    return pd.DataFrame(read(folder/(name+".json"))["rows"])


def restrict(a):
    return a[a.ts_code.str.startswith(("00","30","60","68"))].copy()


def indexed(a):
    return restrict(a).set_index("ts_code",verify_integrity=True)


def check_files(folder,hashes):
    for name,h in hashes.items():
        assert Path(name).name==name and digest(folder/name)==h,name


def calendar(probe,days):
    check_files(probe,read(probe/"check.lock"))
    a,b = [table(probe,x+"_trade_cal").sort_values("cal_date") for x in ("SSE","SZSE")]
    assert a.cal_date.tolist()==b.cal_date.tolist()==pd.date_range(
        "20261201","20271231").strftime("%Y%m%d").tolist()
    assert a.is_open.astype(int).tolist()==b.is_open.astype(int).tolist()
    valid = a.loc[a.is_open.astype(int)==1,"cal_date"]
    assert valid.iloc[:len(days)].tolist()==days
    future = valid[valid>="20270101"]
    return dict(rows=len(a),open_2027=len(future),first=future.min(),last=future.max(),
                december_2026_last=valid[valid<"20270101"].max(),verified_exchange_release=False)


def seam(probe,lake):
    a = lake[lake.trade_date==pd.Timestamp("20261130")].set_index("ts_code",verify_integrity=True)
    b = indexed(table(probe,"20261130_daily"))
    f = indexed(table(probe,"20261130_adj_factor"))
    assert set(a.index[~a.is_suspended])==set(b.index)
    delta = (a.close-b.close.astype(float)).abs()
    factor = (a.adj_factor-f.adj_factor.reindex(a.index).astype(float)).abs()
    assert delta.count()==len(b) and factor.count()==len(a)
    assert delta.max()<1e-8
    conflict = factor[factor>1e-8].index
    assert not set(conflict.str[:6])&set(POOL)
    return conflict,dict(quarantined=len(conflict),matching=len(a)-len(conflict),day="20261130",close=len(b),factors=len(a),close_gap=float(delta.max()),
                factor_gap=float(factor.max()))


def build(folder,cap,probe):
    meta = indexed(pd.concat([table(folder,"basic_"+s) for s in "LDP"]))
    assert meta.list_date.notna().all()
    members = pd.concat([table(folder,v.stem) for v in folder.glob("sector_*.json")])
    members["out_date"] = members.out_date.replace("",None)
    assert members.in_date.str.fullmatch("[0-9]{8}").all()
    assert members.l1_code.nunique()==31
    stocks,market,summary = [],[],[]
    for d in cap["days"]:
        def get(k):
            return table(folder,d+"_"+k)
        daily = get("daily")
        other = probe/(d+"_daily.json")
        if daily.empty and other.exists():
            daily = table(probe,d+"_daily")
        if daily.empty:
            break
        day = pd.Timestamp(d)
        a = meta[(meta.list_date<=d)&(meta.delist_date.fillna("99999999")>d)].copy()
        b = indexed(daily)
        codes = a.index
        f = indexed(get("adj_factor")).adj_factor.astype(float).reindex(codes)
        limits = indexed(get("stk_limit")).reindex(codes)
        susp = restrict(get("suspend_d"))
        st = restrict(get("stock_st"))
        blocked = set(susp.loc[susp.suspend_type=="S","ts_code"])
        assert set(codes)-set(b.index)==blocked&set(codes) and set(b.index)<=set(codes)
        assert (f>0).all() and np.isfinite(f).all()
        hi,lo = limits.up_limit.astype(float),limits.down_limit.astype(float)
        assert ((hi>lo)&(lo>0)).all()
        price = b[["open","high","low","close"]].astype(float)
        assert ((price.low>0)&(price.low<=price[["open","close"]].min(axis=1))&
                (price.high>=price[["open","close"]].max(axis=1))).all() and np.isfinite(price).all().all()
        active = members[(members.in_date<=d)&(members.out_date.fillna("99999999")>d)]
        sw = active.sort_values(["in_date","is_new","l1_code"],ascending=[False,False,True])
        sector = sw.drop_duplicates("ts_code").set_index("ts_code").l1_code.reindex(codes)
        row = pd.DataFrame(dict(trade_date=day,close=price.close.reindex(codes),adj_factor=f,
                is_suspended=codes.isin(blocked),is_st=codes.isin(st.ts_code),
                is_suspended_at_open=codes.isin(blocked),l1_code=sector,list_date=pd.to_datetime(a.list_date),
                delist_date=pd.to_datetime(a.delist_date)),index=codes)
        market.append(row.reset_index())
        own = row[row.index.str[:6].isin(POOL)].copy()
        assert len(own)==len(POOL)
        own["high"],own["low"] = price.high,price.low
        own["code"] = own.index.str[:6]
        own = own.rename(columns=dict(trade_date="date",high="h",low="l",close="c",
                                     adj_factor="f",is_suspended="suspended"))
        stocks.append(own[["date","code","h","l","c","f","suspended"]])
        summary.append(dict(day=d,listed=len(a),bars=len(b),halted=int(row.is_suspended.sum()),
            st=int(row.is_st.sum()),no_sector=int(sector.isna().sum()),
            multiple=int(sw[sw.ts_code.isin(codes)].groupby("ts_code").size().gt(1).sum())))
    return pd.concat(stocks,ignore_index=True),pd.concat(market,ignore_index=True),summary


def reconcile(archive,extra):
    left = pd.read_parquet(archive/"stocks.parquet")
    overlap = pd.read_parquet(archive/"stock_only.parquet")
    x = overlap.merge(extra,on=["date","code"],validate="one_to_one",suffixes=("","_new"))
    assert len(x)==len(overlap) and x.suspended.equals(x.suspended_new)
    for k in "hlc":
        np.testing.assert_allclose(x[k],x[k+"_new"],rtol=0,atol=1e-8)
    ratio = (x.f/x.f_new).groupby(x.code)
    diff = float((ratio.max()/ratio.min()-1).max())
    assert diff<1e-8 and len(ratio.last())==len(POOL)
    tail = extra[extra.date>overlap.date.max()].copy()
    tail["f"] *= tail.code.map(ratio.last())
    return pd.concat([left,overlap,tail],ignore_index=True),dict(rows=len(x),ratio_gap=diff,extended=len(tail))


def stage(ev,out,end,probe_name):
    root = ev/"R62/v3"
    archive = root/"staging"
    prior = read(PREV)["files_private"]
    for file in ("staging/stocks.parquet","staging/market.parquet","staging/stock_only.parquet","bridge.parquet"):
        assert digest(root/file)==prior[file]
    chain,head = check_journal(root)
    raw,probe = out/"raw"/end,out/"checks"/probe_name
    cap = read(raw/"capture.lock")
    check_files(raw,cap["files"])
    assert set(cap["files"])=={p.name for p in raw.glob("*.json")}
    assert set(read(probe/"check.lock"))=={p.name for p in probe.glob("*.json")}
    cal = calendar(probe,cap["days"])
    first = pd.read_parquet(archive/"market.parquet")
    conflict,join = seam(probe,first)
    extra,new,counts = build(raw,cap,probe)
    # Keep the original capture. Never splice two factor vintages across a conflicting return.
    quarantine = new.ts_code.isin(conflict)
    join["excluded_rows"] = int(quarantine.sum())
    new.loc[quarantine,"adj_factor"] = np.nan
    daily,link = reconcile(archive,extra)
    days = sorted(daily.date.unique())
    packet = dict(kind="RECONSTRUCTION_ONLY",sessions=[str(pd.Timestamp(d).date()) for d in days if d>=CAL[-1]])
    market = pd.concat([first,new],ignore_index=True)
    keys = pd.MultiIndex.from_product([days[1:],POOL,LAYERS],names=["date","code","layer"])
    eligibility = keys.to_frame(index=False)
    eligibility["common"] = False
    folder = out/"packet"/probe_name
    folder.mkdir(parents=True,exist_ok=False)
    for name,frame in [("stocks",daily),("market",market),("eligibility",eligibility)]:
        frame.to_parquet(folder/(name+".parquet"),index=False)
    hashes = {f.name:digest(f) for f in folder.glob("*.parquet")}
    save(folder/"offline.json",packet)
    rebuilt,_ = raw_bundle(ev,folder/"offline.json",packet,hashes)
    assert not rebuilt.common.any()
    key = ["date","code","layer"]
    ref = pd.read_parquet(root/"bridge.parquet").set_index(key).sort_index()
    old = rebuilt[rebuilt.date<=first.trade_date.max()].set_index(key).sort_index()
    assert ref.index.equals(old.index) and ref.sector.equals(old.sector)
    assert ref[B+M+I].isna().equals(old[B+M+I].isna())
    error = float((ref[B+M+I]-old[B+M+I]).abs().max().max())
    assert error<1e-8
    recent = rebuilt[rebuilt.date>first.trade_date.max()]
    ready = np.isfinite(recent[B+M+I]).all(axis=1)&recent.sector.notna()
    last = recent[ready&(recent.date==days[-1])]
    smoke = predict_rows(read(root/"candidate.json"),last)
    assert all(0<=p<=1 for score in smoke.values() for p in score.values())
    assert check_journal(root)[1]==head
    state = dict(mode=packet["kind"],calendar=cal,seam=join,overlap=link,daily=counts,through=counts[-1]["day"],
        missing_sessions=cap["days"][len(counts):],layers={k:int((ready&(recent.layer==k)).sum()) for k in LAYERS},
        bridge_error=error,bridge_rows=len(ref),december_rows=len(recent),complete_features=int(ready.sum()),
        stock_days=len(extra),market_rows=len(new),l1_count=31,candidate_scores=sum(map(len,smoke.values())),
        journal_head=head,journal_rows=len(chain),activated=False,eligible=0,forecasts=0,natural_oos=0,
        captured=cap["received"],checked=datetime.now(CN).isoformat(),evidence=hashes,
        capture_sha256=digest(raw/"capture.lock"),probe_sha256=digest(probe/"check.lock"),
        blockers=["YEAR_INCOMPLETE","PUBLICATION_AND_VENDOR_CLOCKS","PIT_MEMBERSHIP_AND_STATUS",
                  "R60_ELIGIBILITY","RELEASE_RIGHTS_REVIEW"])
    save(folder/"audit.json",state)
    print(state["through"],len(extra),len(new),state["layers"],cal,join,state["candidate_scores"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    stage(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])

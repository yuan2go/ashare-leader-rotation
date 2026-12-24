"""Isolated 2027 shadow ledger. An incomplete training vintage is never activated."""
import sys
from pathlib import Path
from datetime import datetime,time

import numpy as np
import pandas as pd

from inputs62 import (B,M,I,CAL,LAYERS,LIMIT,MY,POOL,PROTOCOL,TARGETS,digest,
                      fold_groups,load,raw_prices,read,save)
from fit62 import apply,isolate,model,training
from bridge62 import features
from ledger61 import CN,append,hash_record,resolve,timestamp,validate_packet
from alarm61 import allowed

YEAR = 2027
ARMS = ["B","M","I"]


def freeze(frames,through):
    version = dict(year=YEAR,through=through,protocol=digest(PROTOCOL),mapping={},folds={})
    for layer,f in frames.items():
        assert set(f.code)==set(POOL)
        cut = int(f.i.max()+1)
        hist,pool = training(f,cut)
        q = f[f.i==cut-1]
        assert len(q)==len(POOL) and q.sector.notna().all()
        for j,(ban,sub) in enumerate(fold_groups(q,hist)):
            tx,n = isolate(pool,sub,ban)
            key = layer+"_"+str(j)
            version["folds"][key] = {arm:model(tx,arm) for arm in ARMS}
            for row in sub.itertuples():
                version["mapping"]["|".join((layer,row.code,row.sector))] = key
    assert len(version["mapping"])==2*len(POOL)
    return version


def predict_rows(version,frame):
    scores = {}
    for (layer,code,sector),g in frame.groupby(["layer","code","sector"]):
        assert len(g)==1 and np.isfinite(g[B+M+I].to_numpy(float)).all()
        fold = version["mapping"]["|".join([layer,code,sector])]
        key = layer+"|"+code
        scores[key] = {}
        for arm in ARMS:
            scores[key].update({k:float(v[0]) for k,v in apply(g,arm,version["folds"][fold][arm]).items()})
    return scores


def check(out):
    chain,last = [],"0"*64
    for j,p in enumerate(sorted((out/"forward").glob("*.json"))):
        row = read(p)
        h = row.pop("hash")
        assert p.name==f"{j:08d}.json" and row["seq"]==j
        assert row["previous"]==last and h==hash_record(row)
        if j:
            assert timestamp(row["logged"])>=timestamp(chain[-1]["logged"])
            assert row["payload"]==row["proof"]["payload_sha256"]
        if row["kind"]=="ANNUAL":
            assert digest(out/"annual.json")==row["model"]
        chain.append(row)
        last = h
    assert chain[0]["kind"]=="INIT" and chain[0]["protocol"]==digest(PROTOCOL)
    assert digest(out/"candidate.json")==chain[0]["candidate"]
    assert hash_record(chain[0])==read(out/"genesis.json")["head"]
    return chain,last


def init(out):
    frozen = {k:load(out,k).query("i<=@LIMIT").copy() for k in LAYERS}
    # The provisional model uses only the historical experiment. Never admit staged forecasts.
    v = freeze(frozen,str(CAL[LIMIT].date()))
    save(out/"candidate.json",v)
    x = pd.read_parquet(out/"bridge.parquet")
    last = x[x.date==x.date.max()]
    scores = predict_rows(v,last)
    assert len(scores)==42 and all(len(g)==6 and all(0<=s<=1 for s in g.values()) for g in scores.values())
    (out/"forward").mkdir()
    h = append(out,[],"0"*64,dict(kind="INIT",protocol=digest(PROTOCOL),year=YEAR,
        candidate=digest(out/"candidate.json"),through=v["through"],status="WAITING_FOR_2026_CLOSE_AND_PIT",
        shadow=True,T_lock=None,activated=False,forecasts=0,natural_oos=0))
    save(out/"genesis.json",dict(head=h["hash"],created=h["logged"],status=h["status"],
                                  candidate=h["candidate"],folds=len(v["folds"]),year=YEAR,
                                  historical_smoke=sum(map(len,scores.values())),forecasts=0,natural_oos=0))


def bundle(ev,out,path,packet,proof):
    assert proof['r60_eligibility_verified'] is True and proof['complete_market'] is True
    return raw_bundle(ev,path,packet,proof['evidence'])


def raw_bundle(ev,path,packet,hashes):
    # Incoming frames are audited receipts, not bare, client-supplied feature scores.
    def table(name):
        file = path.parent/(name+".parquet")
        assert digest(file)==hashes[file.name]
        return pd.read_parquet(file)
    cal = CAL.append(pd.DatetimeIndex(pd.to_datetime(packet["sessions"][1:])))
    daily,market,eligible = table("stocks"),table("market"),table("eligibility")
    assert set(daily.code)==set(POOL) and daily.date.max()==market.trade_date.max()==cal[-1]
    assert daily.date.min()==CAL[LIMIT] and market.trade_date.min()<=pd.Timestamp("2026-06-01")
    assert set(daily.date)==set(cal[LIMIT:]) and len(daily)==len(POOL)*(len(cal)-LIMIT)
    assert not daily.duplicated(["date","code"]).any()
    assert set(eligible.layer)==set(LAYERS) and set(eligible.code)==set(POOL)
    assert eligible.common.dtype==bool and not eligible.duplicated(["date","layer","code"]).any()
    assert set(eligible.date)==set(cal[LIMIT+1:]) and len(eligible)==42*(len(cal)-LIMIT-1)
    assert market.ts_code.notna().all() and (market.groupby("trade_date").size()>=100).all()
    assert daily.suspended.dtype==bool
    good = daily[~daily.suspended]
    assert np.isfinite(good[["h","l","c","f"]]).all().all()
    assert ((good.h>=good.c)&(good.c>=good.l)&(good.l>0)&(good.f>0)).all()
    assert daily.loc[daily.suspended,["h","l","c"]].isna().all().all()
    base = raw_prices(ev)
    base = base[base.index.get_level_values(0)<=CAL[LIMIT]][["h","l","c"]]
    a = daily.set_index(["date","code"],verify_integrity=True).sort_index()
    a.index.names = ["dt","code"]
    adj = a[["h","l","c"]].mul(a.f,axis=0)
    factor = base.xs(CAL[LIMIT]).c/adj.xs(CAL[LIMIT]).c
    assert np.isfinite(factor).all() and (factor>0).all()
    adj = adj.mul(factor,axis=0,level=1)
    np.testing.assert_allclose(adj.xs(CAL[LIMIT]),base.xs(CAL[LIMIT]),rtol=1e-8)
    stocks = pd.concat([base,adj[adj.index.get_level_values(0)>CAL[LIMIT]]])
    frame = features(market,stocks,cal)
    frame = frame[frame.date>CAL[LIMIT]].merge(eligible[["date","code","layer","common"]],
           on=["date","code","layer"],how="left",validate="one_to_one")
    assert frame.common.notna().all() and len(frame)==len(eligible)
    frame["i"] = cal.get_indexer(frame.date)
    frame["risk"] = frame.common
    frame["close"] = stocks.c.reindex(pd.MultiIndex.from_frame(frame[["date","code"]])).to_numpy()
    assert np.isfinite(frame.loc[frame.common,B+M+I]).all().all()
    assert frame.loc[frame.common,"sector"].notna().all()
    return frame,cal


def decisions(scores,chain,i):
    output = {}
    for key,row in scores.items():
        code = key.split("|")[1]
        past = [r for r in chain if r["kind"]=="FORECAST" and key in r["rows"]]
        resolved = {r["forecast"]:r for r in chain if r["kind"]=="OUTCOME" and r["code"]==code}
        output[key] = {}
        for tag,score in row.items():
            previous = [r["rows"][key][tag]["p"] for r in past[-120:]]
            level = float(np.quantile(previous,.8)) if len(previous)>=60 else None
            active = []
            for r in past:
                if r["rows"][key][tag]["alarm"]:
                    u = resolved.get(r["seq"])
                    hit = u and u["labels"][tag.split("_")[1]]["hit"]
                    active.append((r["index"],r["index"]+(11 if hit else 242)))
            fire = level is not None and score>level and allowed(i,active,8)
            output[key][tag] = dict(p=score,threshold=level,alarm=fire)
    return output


def ingest(ev,out,path):
    chain,last = check(out)
    now = datetime.now(CN)
    packet,proof = validate_packet(path,now,chain)
    kind = packet["kind"]
    row = dict(kind=kind,sessions=packet["sessions"],proof=proof,payload=proof["payload_sha256"],packet=packet)
    days = packet["sessions"]
    i = len(days)-1
    active = [r for r in chain if r["kind"]=="ANNUAL"]
    if kind=="ANNUAL":
        assert not active and now.year==YEAR and days[-1].startswith("2026-12-")
        assert proof["full_year_complete"] is True and proof["training_verified"] is True
        assert timestamp(proof["published"])>=datetime.fromisoformat(days[-1]+"T15:00:00+08:00")
        tail,cal = bundle(ev,out,path,packet,proof)
        frames = {}
        for layer in LAYERS:
            prev = load(out,layer)
            new = tail[tail.layer==layer]
            assert new.common.any() and new[new.common].date.max()>=cal[-12]
            frames[layer] = pd.concat([prev[prev.i<=LIMIT],new],ignore_index=True)
        v = freeze(frames,days[-1])
        save(out/"annual.json",v)
        row.update(model=digest(out/"annual.json"),through=days[-1])
    elif kind=="FORECAST":
        assert len(active)==1 and now.year==YEAR and days[-1]==str(now.date())==packet["day"]
        assert time(15)<=now.time()<=time(20)
        assert timestamp(proof["published"])>=datetime.combine(now.date(),time(15),CN)
        assert all(r["kind"]!="FORECAST" or r["index"]<i for r in chain)
        frame,cal = bundle(ev,out,path,packet,proof)
        model62 = read(out/"annual.json")
        today = frame[(frame.date==cal[-1])&frame.common]
        assert len(today)>0 and model62["protocol"]==digest(PROTOCOL)
        predictions = predict_rows(model62,today)
        row.update(day=days[-1],index=i,rows=decisions(predictions,chain,i),model=active[0]["model"])
    else:
        assert kind=="OUTCOME"
        seq,code = packet["forecast"],packet["code"]
        assert type(seq) is int and 0<seq<len(chain)
        old = chain[seq]
        assert old["kind"]=="FORECAST" and any(k.endswith("|"+code) for k in old["rows"])
        assert not any(r["kind"]=="OUTCOME" and r["forecast"]==seq and r["code"]==code for r in chain)
        j = old["index"]
        assert i>=j+11 and timestamp(proof["published"])>=datetime.combine(
            datetime.fromisoformat(days[j+11]).date(),time(15),CN)
        assert packet["dates"]==([str(d.date()) for d in CAL[-20:-1]]+days)[j:j+31]
        row.update(forecast=seq,code=code,labels=resolve(packet["close"]))
    append(out,chain,last,row)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    action,out = sys.argv[1],Path(sys.argv[2])
    if action=="init":
        init(out)
    elif action=="ingest":
        ingest(Path(sys.argv[3]),out,Path(sys.argv[4]))
    else:
        assert action=="audit"
    chain,head = check(out)
    print("records",len(chain),"head",head)

"""Independent R65 shadow ledger. A read-only consumer of the R62 and R64 signed-off inputs."""
from datetime import datetime
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from signals65 import (LAYERS,LIMIT,POOL,MY,CORE,PROTOCOL,STAMP,PREV,read,save,
                       digest,verify_input,check_files,restore)
from diagnostics65 import WARN,is_cut
from journal64 import (audit as audit64,validate_sequence,calendar_days,annual,forecast,CN)
from signals64 import pressure,load
from forward62 import bundle
from ledger61 import append,validate_packet,hash_record,timestamp,resolve


def next_state(prev,src):
    last = prev["state"] if prev else {l+"|"+c:[.8]*len(CORE) for l in LAYERS for c in POOL}
    assert set(src["targets"])==set(last)
    state = last.copy()
    alarms,active = {},{}
    for layer in LAYERS:
        keys = [layer+"|"+c for c in POOL]
        primary = [k for k,c in zip(keys,POOL) if c!=MY]
        valid = [k for k in keys if k in src["available"]]
        if src["update"]:
            pool = [src["targets"][k][2] for k in valid if k in primary]
            assert pool
            for k in valid:
                _,e,p,_,_ = src["targets"][k]
                t,s = restore(p,last[k][4])
                state[k] = [.8,.5 if src["stress"] else .8,e,float(np.mean(pool)),p,float(t),float(s)]
        for k in keys:
            assert state[k][4]==src["targets"][k][2]
        for name in WARN:
            j = CORE.index(name)
            key = layer+"|"+name
            active[key] = bool(is_cut(np.mean([state[k][j] for k in primary])))
            alarms[key] = active[key] and not (prev and prev["active"][key])
            alarms[key] = bool(alarms[key])
    return dict(state=state,alarms=alarms,active=active)


def advance(rows,src,shock):
    old = [r for r in rows if r["kind"]=="FORECAST"]
    assert src["update"]==(len(old)%5==0)
    new = next_state(old[-1] if old else None,src)
    pad = rows[1]["padding"]+[r["shock"] for r in old]
    assert len(pad)>=10
    onset = bool(shock and not any(pad[-10:]))
    pending = [r["seq"] for r in old[-10:] if any(r["alarms"].values())]
    closed = {}
    if len(old)>=11:
        alarm = old[-11]
        hits = [i+1 for i,r in enumerate(old[-10:]) if r["onset"]]
        for k,v in alarm["alarms"].items():
            if v:
                closed[k] = dict(seq=alarm["seq"],lead=hits[0] if hits else None,
                                 status="HIT" if hits else "MISS")
    if any(new["alarms"].values()):
        pending.append(src["seq"])
    return dict(**new,shock=bool(shock),onset=onset,pending=pending,closed=closed,
                model=src["model"],day=src["day"],update=src["update"])


def audit(ledger,parent,out):
    source,prior,anchor = audit64(ledger,parent)
    rows,last = [],"0"*64
    for i,path in enumerate(sorted((out/"forward").glob("*.json"))):
        a = read(path)
        h = a.pop("hash")
        assert i<len(prior) and path.name==f"{i:08d}.json" and i==a["seq"]
        assert a["previous"]==last and hash_record(a)==h and a["parent"]==hash_record(prior[i])
        assert a["protocol"]==digest(PROTOCOL) and a["kind"]==prior[i]["kind"]
        assert timestamp(a["logged"])>=timestamp(prior[i]["logged"])
        if i:
            assert timestamp(a["logged"])>=timestamp(rows[-1]["logged"])
            assert a["payload"]==prior[i]["payload"] and a["sessions"]==prior[i]["sessions"]
        if a["kind"]=="FORECAST":
            for k,v in advance(rows,prior[i],a["shock"]).items():
                assert a[k]==v
        elif a["kind"]=="OUTCOME":
            assert all(a[k]==prior[i][k] for k in ("forecast","code","labels"))
        rows.append(a)
        last = h
    assert rows[0]["evidence"]==digest(out/"score.lock")
    assert hash_record(rows[0])==read(out/"genesis.json")["head"]
    return source,prior,rows,last


def init(ev,out):
    parent = ev/"R64/v1"
    raw,prior,h = audit64(ev/"R62/v3",parent)
    assert len(raw)==len(prior)==1 and h==verify_input(out)["parent"]
    check_files(out,read(out/"score.lock"))
    probe = parent/"checks"/STAMP
    days = calendar_days(probe)
    assert digest(probe/"check.lock")==prior[0]["calendar"]
    bridge = parent/"packet"/STAMP
    assert digest(bridge/"audit.json")==prior[0]["bridge"]
    assert not pd.read_parquet(bridge/"eligibility.parquet").common.any()
    (out/"forward").mkdir()
    row = append(out,[],"0"*64,dict(kind="INIT",protocol=digest(PROTOCOL),parent=h,
         evidence=digest(out/"score.lock"),calendar=prior[0]["calendar"],bridge=prior[0]["bridge"],
         parent_manifest=digest(PREV),year=2027,activated=False,status="WAITING_FOR_2026_CLOSE_AND_PIT",
         forecasts=0,natural_oos=0,T_lock=None))
    save(out/"genesis.json",dict(head=row["hash"],created=row["logged"],parent=h,
         calendar=row["calendar"],bridge=row["bridge"],planned_2027=sum(d.startswith("2027") for d in days),
         forecasts=0,natural_oos=0,status=row["status"],activated=False))
    print(audit(ev/"R62/v3",parent,out)[-1])


def conditions(ledger,tail):
    hist = load(ledger,LAYERS[0])
    history = hist[hist.i<=LIMIT].groupby("i").market_rms.first()
    current = tail.groupby("i")[["market_rms","market_negative"]].first()
    full = pd.concat([history,current.market_rms])
    assert np.array_equal(full.index,np.arange(len(full)))
    q = pressure(full.to_numpy())[-10:]
    neg = current.market_negative.to_numpy()[-10:]
    assert np.isfinite(q+neg).all()
    return float(q[-1]),((q>=.95)&(neg>=.8)).tolist()


def mirror(ev,ledger,parent,out,probe,path):
    upstream,prior,rows,head = audit(ledger,parent,out)
    assert len(upstream)==len(prior)==len(rows)+1
    now = datetime.now(CN)
    src = prior[-1]
    packet,proof = validate_packet(path,now,upstream[:-1])
    assert packet==upstream[-1]["packet"] and proof==upstream[-1]["proof"]
    assert digest(probe/"check.lock")==rows[0]["calendar"]
    validate_sequence(calendar_days(probe),packet,rows,now)
    assert timestamp(src["logged"])<=now and src["kind"]==packet["kind"]
    row = dict(protocol=digest(PROTOCOL),kind=src["kind"],parent=hash_record(src),
               payload=src["payload"],sessions=src["sessions"])
    if src["kind"]=="OUTCOME":
        assert resolve(packet["close"])==src["labels"]
        row.update({k:src[k] for k in ("forecast","code","labels")})
    else:
        tail,cal = bundle(ev,ledger,path,packet,proof)
        q,shocks = conditions(ledger,tail)
        assert digest(ledger/"annual.json")==src["model"]
        if src["kind"]=="ANNUAL":
            assert proof["full_year_complete"] is True and proof["training_verified"] is True
            v,rates = annual(ledger,tail,cal)
            assert v==read(ledger/"annual.json") and rates==src["prior"]
            row.update(model=src["model"],through=src["through"],padding=shocks)
        else:
            check = forecast(ledger,tail,read(ledger/"annual.json"),prior[1],prior[:-1],upstream[-1])
            assert all(src[k]==v for k,v in check.items()) and src["q"]==q
            row.update(advance(rows,src,shocks[-1]))
    assert audit64(ledger,parent)[2]==hash_record(src)
    append(out,rows,head,row)
    print(audit(ledger,parent,out)[-1])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    action = sys.argv[1]
    if action=="init":
        init(*map(Path,sys.argv[2:]))
    elif action=="mirror":
        mirror(*map(Path,sys.argv[2:]))
    else:
        assert action=="audit"
        chain,prior,rows,h = audit(*map(Path,sys.argv[2:]))
        print(len(chain),len(prior),len(rows),h)

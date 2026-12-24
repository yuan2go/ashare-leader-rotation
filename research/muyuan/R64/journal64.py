"""Append-only 2027 research sidecar. Only accept the next verified, contemporaneous R62 record."""
from datetime import datetime
from pathlib import Path
import sys
import numpy as np
import pandas as pd

from signals64 import (PROTOCOL,LIMIT,LAYERS,POOL,CAL,check_journal,load,pressure,budgets,
                       read,save,digest,verify_input)
from preflight63 import calendar_days,timing
from packet63 import check_files
from gateway63 import CN
from ledger61 import append,timestamp,hash_record,resolve,validate_packet
from forward62 import bundle,predict_rows,freeze
from inputs62 import fold_groups
from fit62 import training,isolate


def prefix(chain,rows):
    assert 0<len(rows)<=len(chain)
    previous = "0"*64
    for j,(a,b) in enumerate(zip(chain,rows)):
        assert a["seq"]==b["seq"]==j and a["kind"]==b["kind"]
        assert b["previous"]==previous and b["parent"]==hash_record(a)
        assert b["protocol"]==digest(PROTOCOL)
        assert timestamp(b["logged"])>=timestamp(a["logged"])
        if j:
            assert timestamp(b["logged"])>=timestamp(rows[j-1]["logged"])
            assert b["payload"]==a["payload"] and b["sessions"]==a["sessions"]
        previous = hash_record(b)
    return previous


def audit(ledger,out):
    chain,_ = check_journal(ledger)
    rows = []
    for j,p in enumerate(sorted((out/"forward").glob("*.json"))):
        row = read(p)
        h = row.pop("hash")
        assert p.name==f"{j:08d}.json" and h==hash_record(row)
        rows.append(row)
    last = prefix(chain,rows)
    init = read(out/"genesis.json")
    assert hash_record(rows[0])==init["head"]
    assert rows[0]["calendar"]==init["calendar"] and rows[0]["evidence"]==digest(out/"score.lock")
    return chain,rows,last


def init(ledger,out,stamp):
    chain,parent = check_journal(ledger)
    assert len(chain)==1 and parent==verify_input(out)["parent"]
    check_files(out,read(out/"score.lock"))
    probe = out/"checks"/stamp
    days = calendar_days(probe)
    bridge = out/"packet"/stamp
    r = read(bridge/"audit.json")
    check_files(bridge,r["evidence"])
    assert r["journal_head"]==parent and not r["activated"] and not r["eligible"]
    assert r["probe_sha256"]==digest(probe/"check.lock")
    assert not (out/"genesis.json").exists()
    (out/"forward").mkdir()
    row = append(out,[],"0"*64,dict(kind="INIT",protocol=digest(PROTOCOL),parent=parent,
        year=2027,evidence=digest(out/"score.lock"),calendar=digest(probe/"check.lock"),
        bridge=digest(bridge/"audit.json"),activated=False,forecasts=0,natural_oos=0,
        T_lock=None,status="WAITING_FOR_2026_CLOSE_AND_PIT"))
    save(out/"genesis.json",dict(head=row["hash"],created=row["logged"],parent=parent,
         calendar=row["calendar"],bridge=row["bridge"],planned_2027=sum(d.startswith("2027") for d in days),
         status=row["status"],activated=False,forecasts=0,natural_oos=0))
    print("sealed INIT",audit(ledger,out)[2])


def annual(ledger,tail,cal):
    frames,prior = {},{}
    for layer in LAYERS:
        old = load(ledger,layer)
        recent = tail[tail.layer==layer]
        assert recent[recent.common].date.max()>=cal[-12]
        a = pd.concat([old[old.i<=LIMIT],recent],ignore_index=True)
        frames[layer] = a
        hist,pool = training(a,len(cal))
        for ban,q in fold_groups(a[a.i==len(cal)-1],hist):
            tx,_ = isolate(pool,q,ban)
            for row in q.itertuples():
                prior["|".join([layer,row.code,row.sector])] = float(tx.crash.mean())
    version = freeze(frames,str(cal[-1].date()))
    assert set(prior)==set(version["mapping"])
    return version,prior


def forecast(ledger,tail,version,ann,old,current):
    # Use the verified current vintage for the post-anchor tail. Never project full-period weights.
    hist = load(ledger,LAYERS[0])
    history = hist[hist.i<=LIMIT].groupby("i").market_rms.first()
    fresh = tail.groupby("i").market_rms.first()
    full = pd.concat([history,fresh])
    assert np.array_equal(full.index,np.arange(len(full)))
    q = float(pressure(full.to_numpy())[-1])
    assert np.isfinite(q)
    today = tail[(tail.i==len(full)-1)&tail.common]
    assert len(today) and set(today.layer)==set(LAYERS)
    scores = predict_rows(version,today)
    assert set(scores)==set(current["rows"])
    last = [r for r in old if r["kind"]=="FORECAST"]
    targets = dict(last[-1]["targets"]) if last else {
        layer+"|"+code:[.8]*5 for layer in LAYERS for code in POOL}
    update = len(last)%5==0
    for r in today.itertuples():
        key = r.layer+"|"+r.code
        p = scores[key]["B_crash"]
        assert abs(current["rows"][key]["B_crash"]["p"]-p)<1e-12
        rate = ann["prior"][key+"|"+r.sector]
        e,m,j,a = budgets(np.array([r.ew]),np.array([p]),np.array([rate]),np.array([q]))[0,:4]
        if update:
            targets[key] = [.8,float(e),float(m),float(a),float(j)]
    return dict(q=q,stress=q>=.8,update=update,targets=targets,available=sorted(scores),
                day=current["day"],model=current["model"])


def validate_sequence(days,packet,rows,now):
    assert now.year==2027
    sessions = packet["sessions"]
    assert sessions==days[:len(sessions)] and sessions[-1]<=str(now.date())
    if packet["kind"]=="FORECAST":
        complete = [d for d in sessions if d.startswith("2027-")]
        prior = [r["day"] for r in rows if r["kind"]=="FORECAST"]
        assert complete==prior+[packet["day"]]
    if packet["kind"]!="OUTCOME":
        timing(packet,days,now,rows)


def mirror(ev,ledger,out,probe,path):
    chain,rows,head = audit(ledger,out)
    assert len(chain)==len(rows)+1
    now = datetime.now(CN)
    src = chain[-1]
    assert timestamp(src["logged"])<=now
    packet,proof = validate_packet(path,now,chain[:-1])
    assert proof==src["proof"] and packet==src["packet"]
    assert digest(probe/"check.lock")==rows[0]["calendar"]
    days = calendar_days(probe)
    validate_sequence(days,packet,rows,now)
    assert packet["kind"]==src["kind"] and packet["sessions"]==src["sessions"]
    kind = src["kind"]
    row = dict(protocol=digest(PROTOCOL),kind=kind,parent=hash_record(src),
               payload=src["payload"],sessions=src["sessions"])
    if kind=="OUTCOME":
        idx,c = packet["forecast"],packet["code"]
        assert type(idx) is int and 0<idx<len(rows) and rows[idx]["kind"]=="FORECAST"
        assert any(k.endswith("|"+c) for k in rows[idx]["available"])
        assert not any(r["kind"]=="OUTCOME" and r["forecast"]==idx and r["code"]==c for r in rows)
        dates = list(CAL[-20:-1].strftime("%Y-%m-%d"))+src["sessions"]
        i = dates.index(rows[idx]["day"])
        assert len(dates)>i+11 and packet["dates"]==dates[i-19:i+12]
        assert timestamp(proof["published"])>=datetime.fromisoformat(dates[i+11]+"T15:00:00+08:00")
        labels = resolve(packet["close"])
        assert labels==src["labels"] and idx==src["forecast"] and c==src["code"]
        row.update(forecast=idx,code=c,labels=labels)
    else:
        last = src["sessions"][-1]
        assert timestamp(proof["published"])>=datetime.fromisoformat(last+"T15:00:00+08:00")
        tail,cal = bundle(ev,ledger,path,packet,proof)
        version = read(ledger/"annual.json")
        assert src["model"]==digest(ledger/"annual.json")
        if kind=="ANNUAL":
            assert proof["full_year_complete"] is True and proof["training_verified"] is True
            computed,prior = annual(ledger,tail,cal)
            assert version==computed and src["through"]==last
            row.update(through=last,prior=prior,model=src["model"])
        else:
            assert kind=="FORECAST" and rows[1]["model"]==src["model"]
            row.update(forecast(ledger,tail,version,rows[1],rows,src))
    assert check_journal(ledger)[1]==hash_record(src)
    append(out,rows,head,row)
    print("mirrored",kind,audit(ledger,out)[2])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    action = sys.argv[1]
    if action=="init":
        init(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
    elif action=="mirror":
        mirror(*map(Path,sys.argv[2:]))
    else:
        assert action=="audit"
        chain,rows,h = audit(*map(Path,sys.argv[2:]))
        print(len(chain),len(rows),h)

"""Private append-only shadow journal. No dates supplied as CLI clock overrides."""
import hashlib
import json
import os
import sys
from datetime import date,datetime,time,timedelta,timezone
from pathlib import Path

import numpy as np

from source61 import CAL,LAYERS,POOL,PROTOCOL,TARGETS,digest,read,save
from alarm61 import allowed,first
from freeze61 import predict

CN = timezone(timedelta(hours=8))
ANCHOR = str(CAL[-1].date())
CLOCKS = ("published","visible","received","checked","effective","permitted")


def hash_record(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,
                                     separators=(",",":")).encode()).hexdigest()


def timestamp(v):
    if len(v)==10:
        return datetime.combine(date.fromisoformat(v),time(23,59,59),CN)
    value = datetime.fromisoformat(v)
    assert value.tzinfo is not None
    return value.astimezone(CN)


def audit(out):
    folder = out/"forward"
    chain = []
    last = "0"*64
    for i,path in enumerate(sorted(folder.glob("*.json"))):
        assert path.name==f"{i:08d}.json"
        row = read(path)
        h = row.pop("hash")
        assert h==hash_record(row) and row["previous"]==last and row["seq"]==i
        if chain:
            assert row["kind"] in ("FORECAST","OUTCOME")
            assert row["payload"]==row["proof"]["payload_sha256"]
            assert row["packet"]["sessions"]==row["sessions"]
            assert timestamp(row["logged"])>=timestamp(chain[-1]["logged"])
        chain.append(row)
        last = h
    assert chain and chain[0]["kind"]=="INIT"
    assert chain[0]["model"]==digest(out/"models.json") and chain[0]["protocol"]==digest(PROTOCOL)
    assert hash_record(chain[0])==read(out/"genesis.json")["head"]
    assert read(out/"models.json")["protocol"]==chain[0]["protocol"]
    return chain,last


def append(out,chain,last,record):
    now = datetime.now(CN)
    if chain:
        assert now>=timestamp(chain[-1]["logged"])
    if record["kind"]=="FORECAST":
        assert str(now.date())==record["day"] and time(15)<=now.time()<=time(20)
    row = dict(record,seq=len(chain),previous=last,logged=now.isoformat())
    row["hash"] = hash_record(row)
    path = out/"forward"/f"{len(chain):08d}.json"
    with path.open("x",encoding="utf8",newline="\n") as f:
        f.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+"\n")
        f.flush()
        os.fsync(f.fileno())
    return row


def init(out):
    model = read(out/"models.json")
    assert digest(out/"models.json")==read(out/"freeze.json")["sha"]
    assert model["protocol"]==digest(PROTOCOL)
    (out/"forward").mkdir()
    genesis = append(out,[],"0"*64,dict(kind="INIT",protocol=digest(PROTOCOL),
        model=digest(out/"models.json"),anchor=ANCHOR,through_year=model["year"],
        state="DRAFT_NOT_LOCKED",T_lock=None,mode="SHADOW",status="WAITING_FOR_VERIFIED_INPUT",
        reasons=["NO_CURRENT_COMMON_PANEL","HISTORICAL_PIT_UNPROVEN"],forecasts=0,natural_oos=0))
    save(out/"genesis.json",dict(head=genesis["hash"],created=genesis["logged"],
                                 model=genesis["model"],status=genesis["status"],
                                 forecasts=0,natural_oos=0))


def validate_packet(path,now,chain):
    raw = path.read_bytes()
    packet = json.loads(raw)
    proof = read(path.with_suffix(".receipt.json"))
    assert proof["payload_sha256"]==hashlib.sha256(raw).hexdigest()
    assert proof["pit_verified"] is True and proof["calendar_verified"] is True
    assert proof["versioned"] is True and proof["universe_verified"] is True
    assert proof["evidence"]
    for filename,sha in proof["evidence"].items():
        assert Path(filename).name==filename and digest(path.parent/filename)==sha
    times = {k:timestamp(proof[k]) for k in CLOCKS}
    assert max(times.values())<=now
    assert times["published"]<=times["visible"]<=times["received"]<=times["checked"]
    cal = packet["sessions"]
    assert cal[0]==ANCHOR and cal==sorted(set(cal)) and cal[-1]<=str(now.date())
    assert all(date.fromisoformat(d).weekday()<5 and str(date.fromisoformat(d))==d for d in cal)
    for old in chain:
        if "sessions" in old:
            assert cal[:len(old["sessions"])]==old["sessions"]
    return packet,proof


def decide(model,item,i,chain):
    code,layer,sector = item["code"],item["layer"],item["sector"]
    assert code in POOL and layer in LAYERS
    fold = model["mapping"]["|".join((layer,code,sector))]
    values = item["features"]
    assert set(values)==set(model["features"][layer]["M4"])
    assert all(type(x) in (int,float) and np.isfinite(x) for x in values.values())
    key = layer+"|"+code
    history = [r for r in chain if r["kind"]=="FORECAST" and key in r["rows"]]
    settled = {r["forecast"]:r for r in chain if r["kind"]=="OUTCOME" and r["code"]==code}
    scores = {}
    for tag,m in model["folds"][fold].items():
        arm,t = tag.split("_")
        x = np.array([values[k] for k in model["features"][layer][arm]])
        score = float(predict(m,x))
        past = [r["rows"][key][tag]["p"] for r in history[-120:]]
        threshold = float(np.quantile(past,.8)) if len(past)>=60 else None
        alarms = []
        for r in history:
            h = r["rows"][key][tag]
            if h["alarm"]:
                u = settled.get(r["seq"])
                credited = bool(u and u["labels"][t]["hit"])
                alarms.append((r["index"],r["index"]+(11 if credited else 242)))
        fire = threshold is not None and score>threshold and allowed(i,alarms,8)
        scores[tag] = dict(p=score,threshold=threshold,alarm=fire)
    return key,scores


def resolve(path):
    # First 20 prices include the decision close. Final price is the maturity day.
    assert len(path)==31 and all(v is None or (np.isfinite(v) and v>0) for v in path)
    p = np.array(path,float)
    result = {}
    for t in TARGETS:
        if not np.isfinite(p[19:30]).all():
            result[t] = dict(status="UNKNOWN",hit=False,label=None)
            continue
        label = bool((p[20:30]/p[19:29]<=.95).any() if t=="crash" else
                     (p[19:30]/np.maximum.accumulate(p[19:30])<=.9).any())
        hits = [int(j) for j in first(p,t) if 20<=j<=29 and
                (t=="crash" or p[j]/p[19:j+1].max()<=.9)]
        result[t] = dict(status="READY",hit=bool(hits),label=label,
                         lead=hits[0]-19 if hits else None)
    return result


def ingest(out,path):
    chain,last = audit(out)
    now = datetime.now(CN)
    receipt = digest(path.with_suffix(".receipt.json"))
    packet,proof = validate_packet(path,now,chain)
    assert receipt==digest(path.with_suffix(".receipt.json"))
    cal = packet["sessions"]
    row = dict(kind=packet["kind"],sessions=cal,payload=proof["payload_sha256"],
               receipt=receipt,proof=proof,packet=packet)
    i = len(cal)-1
    if packet["kind"]=="FORECAST":
        model = read(out/"models.json")
        assert str(now.date())==cal[-1]==packet["day"] and now.year==model["year"]
        assert timestamp(proof["published"])>=datetime.combine(now.date(),time(15),CN)
        assert all(r["kind"]!="FORECAST" or r["index"]<i for r in chain)
        records = dict(decide(model,a,i,chain) for a in packet["items"])
        assert len(records)==len(packet["items"])>0
        row.update(day=cal[-1],index=i,rows=records)
    else:
        assert packet["kind"]=="OUTCOME"
        seq,code = packet["forecast"],packet["code"]
        assert type(seq) is int and 0<seq<len(chain)
        old = chain[seq]
        assert old["kind"]=="FORECAST" and any(k.endswith("|"+code) for k in old["rows"])
        assert not any(r["kind"]=="OUTCOME" and r["forecast"]==seq and r["code"]==code for r in chain)
        j = old["index"]
        assert i>=j+11 and timestamp(proof["published"])>=datetime.combine(
            date.fromisoformat(cal[j+11]),time(15),CN)
        calendar = [str(d.date()) for d in CAL[-20:-1]]+cal
        assert packet["dates"]==calendar[j:j+31]
        row.update(forecast=seq,code=code,labels=resolve(packet["close"]))
    append(out,chain,last,row)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    action,out = sys.argv[1],Path(sys.argv[2])
    if action=="init":
        init(out)
    elif action=="ingest":
        ingest(out,Path(sys.argv[3]))
    else:
        assert action=="audit"
    records,head = audit(out)
    print("verified",len(records),"records",head)

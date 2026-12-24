"""Read-only checks before any separate R62 annual or daily admission. No minting of receipts."""
from datetime import datetime,time
import sys
from pathlib import Path
import pandas as pd

from signals63 import CAL,read,check_journal
from gateway63 import CN
from packet63 import table,check_files
from verify63 import schedule
from forward62 import bundle,validate_packet
from ledger61 import timestamp


def calendar_days(probe):
    check_files(probe,read(probe/"check.lock"))
    schedule(probe)
    parts = []
    for s in ("SSE","SZSE"):
        a = table(probe,s+"_trade_cal")
        assert sorted(a.cal_date)==pd.date_range("20261201","20271231").strftime("%Y%m%d").tolist()
        parts.append(sorted(a.loc[a.is_open.astype(int)==1,"cal_date"]))
    assert parts[0]==parts[1]
    # No scheduled closure between the last ALR anchor and the end of November.
    nov = pd.bdate_range(CAL[-1],"20261130")
    return nov.union(pd.to_datetime(parts[0])).strftime("%Y-%m-%d").tolist()


def timing(packet,days,now,chain):
    assert now.year==2027 and packet["kind"] in ("ANNUAL","FORECAST")
    active = [r for r in chain if r["kind"]=="ANNUAL"]
    if packet["kind"]=="ANNUAL":
        assert not active
        expected = [d for d in days if d<"2027-01-01"]
    else:
        assert len(active)==1 and active[0]["through"]=="2026-12-31"
        assert time(15)<=now.time()<=time(20)
        today = str(now.date())
        assert today in days and packet["day"]==today
        expected = [d for d in days if d<=today]
        assert not any(r["kind"]=="FORECAST" and r["day"]>=today for r in chain)
    assert packet["sessions"]==expected
    return expected[-1]


def preflight(ev,ledger,probe,path):
    chain,head = check_journal(ledger)
    now = datetime.now(CN)
    packet,proof = validate_packet(path,now,chain)
    last = timing(packet,calendar_days(probe),now,chain)
    assert timestamp(proof["published"])>=datetime.fromisoformat(last+"T15:00:00+08:00")
    if packet["kind"]=="ANNUAL":
        assert proof["full_year_complete"] is True and proof["training_verified"] is True
    frame,cal = bundle(ev,ledger,path,packet,proof)
    for _,layer in frame.groupby("layer"):
        valid = layer[layer.common]
        assert len(valid)>0
        if packet["kind"]=="ANNUAL":
            assert valid.date.max()>=cal[-12]
        else:
            current = valid[valid.date==cal[-1]]
            model = read(ledger/"annual.json")
            assert len(current)>0 and all("|".join((r.layer,r.code,r.sector)) in model["mapping"]
                                         for r in current.itertuples())
    assert check_journal(ledger)[1]==head
    print("input checks only",packet["kind"],last,len(frame),"writes=0")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    preflight(*map(Path,sys.argv[1:]))

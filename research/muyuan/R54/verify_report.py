"""Verify public aggregates alone, or compare with a private rerun directory."""
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
REPORT=ROOT/"report"


def read(name):
    return json.loads((REPORT/name).read_bytes())


def compare(x,y):
    if isinstance(x,dict):
        assert x.keys()==y.keys()
        for k in x:
            compare(x[k],y[k])
    elif isinstance(x,list):
        assert len(x)==len(y)
        for a,b in zip(x,y):
            compare(a,b)
    elif isinstance(x,float):
        assert abs(x-y)<1e-10
    else:
        assert x==y


def verify(out=None):
    if not __debug__:
        raise RuntimeError("Assertions required")
    meta=read("manifest.json")
    assert hashlib.sha256((ROOT/"protocol.md").read_bytes()).hexdigest()==meta["protocol_sha256"]
    assert meta["state"]["STRICT"]=="INCONCLUSIVE" and meta["state"]["T_lock"] is None
    for name in ("audit.json","power.json","crosscheck.json","diagnostics.json","venue.json","venue.csv"):
        file=REPORT/name
        assert hashlib.sha256(file.read_bytes()).hexdigest()==meta["public_lf"][name]
        if out:
            if name.endswith(".json"):
                compare(read(name),json.loads((out/name).read_bytes()))
            else:
                assert file.read_bytes()==(out/name).read_bytes().replace(b"\r\n",b"\n")
    a=read("audit.json")
    assert a["common_flags"]==a["both_low"]==a["bars_equal"]==a["missing_volume"]==110
    assert sum(row[1] for row in a["by_year"].values())==a["flags"]
    assert read("crosscheck.json")["prior_flags"]+110==a["flags"]
    d=read("diagnostics.json")
    assert len(d)==8 and set(d)==set(read("power.json"))
    for v in d.values():
        for name in ("MY","peer"):
            m=v[name]
            assert m["issued"]==m["pending"]+m["unknown"]+m["mature"]
            for key,model in [("skill","plus"),("placebo","fake")]:
                compare(m[key],1-m[model]["brier"]/m["base"]["brier"])
    with (REPORT/"venue.csv").open(encoding="utf8") as h:
        rows=[r for r in csv.DictReader(h) if r["market"]=="combined"]
    assert len(rows)==20
    wide=[r for r in rows if int(r["short"])*2>=int(r["n"])]
    assert sum(int(r["short"]) for r in wide)==read("venue.json")["current"]
    print("R54 aggregate checks OK", "including local outputs" if out else "")


if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else None)

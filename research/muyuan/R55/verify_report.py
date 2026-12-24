"""Check release without private data, or compare a replay to the release."""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORT = ROOT/"report"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def compare(a,b):
    if isinstance(a,dict):
        assert a.keys()==b.keys()
        for k in a:
            compare(a[k],b[k])
    elif isinstance(a,list):
        assert len(a)==len(b)
        for x,y in zip(a,b):
            compare(x,y)
    elif isinstance(a,float):
        assert math.isfinite(a) and abs(a-b)<1e-10
    else:
        assert a==b


def verify(out=None):
    manifest = json.loads((REPORT/"manifest.json").read_bytes())
    assert manifest["protocol"]==sha(ROOT/"protocol.md")
    report = {}
    for name in ("results.json","power.json","sorting.json","crosscheck.json","common.json"):
        f = REPORT/name
        assert sha(f)==manifest["public_lf"][name]
        report[name] = json.loads(f.read_bytes())
        if out:
            compare(report[name],json.loads((out/name).read_bytes()))
    summary = report["results.json"]
    assert summary["formal"]==dict(state="DRAFT_NOT_LOCKED",T_lock=None,new_oos=0,
                                  STRICT="INCONCLUSIVE",PUBLIC_RECONSTRUCTION="NOT_RUN",
                                  holm_placeholders={f"H{i}":1. for i in range(1,5)})
    assert report["crosscheck.json"]["intervals_and_p"]==24
    for layer in ("FIXED_ONLY","REVISED_PROXY"):
        table = summary[layer]
        for block in ("G","M"):
            for pool in ("peer","MY"):
                m = table[block][pool]
                assert m["issued"]==m["ready"]+m["pending"]+m["unknown"]
                assert sum(z[0] for z in m["V"]["by_year"].values())==m["ready"]
                assert m["codes"]==(1 if pool=="MY" else 20)
                compare(m["E"]["mean"],m["events"]/m["ready"])
                for t in ["V","E","F","K","U"]:
                    q = m[t]
                    k = "mse" if t=="V" else "brier"
                    compare(q["skill"],1-q["plus"][k]/q["base"][k])
                for name in ("all","highest_fifth"):
                    z = m["strata"][name]
                    compare(z["event"],z["up"]+z["down"]-z["both"])
            for task in ["V","E"]:
                dev = report["power.json"][layer][block+"_"+task]
                if dev["days"]<600:
                    assert dev["power"] is None
                elif dev["power"] is not None:
                    compare(dev["power"],min(dev["normal"],dev["sim"]))
        for k in ["20","60","120"]:
            pairs = [("G","V"),("G","E"),("M","V"),("M","E")]
            p = {f"H{i}":table[g]["peer"][t][k]["diagnostic_p"] for i,(g,t) in enumerate(pairs,1)}
            bound = 0.
            for i,h in enumerate(sorted(p,key=p.get)):
                bound = min(1.,max(bound,(4-i)*p[h]))
                compare(table["diagnostic_holm_"+k][h],bound)
    common = report["common.json"]
    assert common["FIXED_ONLY"]["n"]==common["REVISED_PROXY"]["n"]
    for key,entry in common.items():
        for t in ["V","E"]:
            m = entry[t]
            compare(m["skill"],1-m["plus"]/m["base"])
        compare(entry["high_E"]["relative"],summary[key]["G"]["peer"]["strata"]["highest_fifth"]["event"])
    assert len(report["sorting.json"])==48
    for row in report["sorting.json"]:
        if row["target"]=="E" and row["quota"]=="plus":
            q = summary[row["layer"]][row["block"]][row["sample"]]["strata"]["highest_fifth"]
            compare(q["event"],row["E"])
            compare(q["n"],row["n"])
    print("R55 public aggregates verified", "against replay" if out else "")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else None)

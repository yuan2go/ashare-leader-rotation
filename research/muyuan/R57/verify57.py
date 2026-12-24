"""Check the public aggregate bundle, optionally build it from local evidence."""
import json
import sys
from pathlib import Path

import numpy as np

from inputs57 import LAYERS, PROTOCOL, ROOT, digest
from fit57 import H
from score57 import adjust

FOLDER = PROTOCOL.parent/"report"
PUBLIC = ["power","results","trace","controls","explain","crosscheck"]


def get(p):
    return json.loads(p.read_bytes())


def build(out):
    # No row-level data, paths, local names or duplicate source caches in the bundle.
    FOLDER.mkdir(exist_ok=False)
    meta = get(out/"inputs.lock")
    del meta["lags"]
    files = [k+".json" for k in PUBLIC]+["daily.npy","pairs.npy","features.parquet",
            "inputs.lock","power.lock"]+[k+"."+s for k in ["dev","eval","paired","purged"]
                                         for s in ["lock","csv","parquet"]]
    meta["artifacts"] = {k:digest(out/k) for k in files}
    meta["public_lf"] = {}
    for k in PUBLIC:
        p = FOLDER/(k+".json")
        p.write_bytes((out/p.name).read_bytes().replace(b"\r\n",b"\n"))
        meta["public_lf"][p.name] = digest(p)
    (FOLDER/"manifest.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False)+"\n",
                                        encoding="utf8",newline="\n")


def verify():
    m = get(FOLDER/"manifest.json")
    assert digest(PROTOCOL)==m["protocol"] and m["files"]==408
    prev = get(ROOT/"R56/report/manifest.json")
    assert m["sources"]==prev["sources"] and m["features56"]==prev["features"]
    assert m["sw_clock"]==["sw2021_backfilled_interval"]
    for k,v in m["public_lf"].items():
        assert digest(FOLDER/k)==v
    power,results,trace,controls,extra,checks = [get(FOLDER/(k+".json")) for k in PUBLIC]
    assert results["formal"]["STRICT"]=="INCONCLUSIVE" and results["formal"]["new_oos"]==0
    assert checks["intervals_and_p"]==36 and checks["refits"]==228
    old = get(ROOT/"R56/report/outside.json")
    for k,v in old["months"].items():
        assert abs(trace["months"][k]["outside"]-v)<1e-12
    for k,val in trace["window"].items():
        for breakdown in ["sectors","days"]:
            assert abs(sum(a[k] for a in trace[breakdown].values())-val)<1e-12
    assert abs(sum(extra["window"]["old_dispersion"])-trace["window"]["dispersion"])<1e-12
    for layer in LAYERS:
        table = results[layer]
        assert table["peer"]["support"] and not table["failed"]
        assert table["peer"]["ready"]>=controls[layer]["paired"]["ready"]
        for w in ("20","60","120"):
            assert adjust({h:table[h][w]["diagnostic_p"] for h in H})==table["holm"+w]
            assert min(table["holm"+w].values())>.05
        for h in H:
            d = table[h]
            x = power[layer][h]
            assert x["days"]>=600 and x["power"]==min(x["normal"],x["sim"])>=.8
            assert abs(d["skill"]-(1-d["plus"]/d["base"]))<1e-12
            assert abs(d["inside"]["contribution"]+d["outside"]["contribution"]-d["skill"])<1e-12
            if h in ("H1","H2","H5"):
                assert abs(sum(extra["window"][layer][h])-d["inside"]["contribution"])<1e-12
        for h in H[:3]:
            a = controls[layer][h]
            assert a["random_summary"][1]==np.median([a["rand"+str(i)]["skill"] for i in range(10)])
    print("R57 aggregate verification OK")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if len(sys.argv)>1:
        build(Path(sys.argv[1]))
    verify()

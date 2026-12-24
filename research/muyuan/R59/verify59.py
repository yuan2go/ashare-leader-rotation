"""Check public summaries, optionally export an allow-listed aggregate bundle."""
import json
import sys
from pathlib import Path

import hashlib

from lake59 import EXT, LAYERS, PROTOCOL, ROOT, digest, select
from score59 import H, adjust, verify as verify_predictions

PUBLIC = ["results","calibration","power","review","crosscheck"]
REPORT = PROTOCOL.parent/"report"


def get(path):
    return json.loads(path.read_bytes())


def export(out,lake):
    assert not REPORT.exists()
    meta = get(out/"inputs.lock")
    del meta["offset"]
    selected,summary = select(lake)
    assert hashlib.sha256(selected.to_parquet(index=False)).hexdigest()==meta["selection"]
    assert digest(out/"selection.parquet")==meta["selection"]
    meta["sampling"] = summary
    files = [k+".json" for k in PUBLIC]+[l+".parquet" for l in LAYERS]+[
        "selection.parquet","raw_external.parquet","lake.lock","inputs.lock","power.lock"]
    for phase in ("dev","eval"):
        verify_predictions(out,phase)
        files.extend(phase+"."+ext for ext in ("parquet","csv","npz","lock"))
    assert len(files)==len(set(k.casefold() for k in files))
    meta["artifacts"] = {k:digest(out/k) for k in files}
    assert meta["artifacts"]["raw_external.parquet"]==meta["external"]
    for layer in LAYERS:
        assert meta["artifacts"][layer+".parquet"]==meta["files59"][layer]
    REPORT.mkdir()
    meta["public_lf"] = {}
    for k in PUBLIC:
        path = REPORT/(k+".json")
        path.write_bytes((out/path.name).read_bytes().replace(b"\r\n",b"\n"))
        meta["public_lf"][path.name] = digest(path)
    (REPORT/"manifest.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False)+"\n",
                                       encoding="utf8",newline="\n")


def verify():
    m = get(REPORT/"manifest.json")
    assert m["protocol"]==digest(PROTOCOL)
    prev = get(ROOT/"R58/report/manifest.json")
    assert m["sources"]==prev["sources"] and m["r58"]==prev["features"]
    assert m["sw_clock"]==["sw2021_backfilled_interval"] and m["files"]==408
    assert m["artifacts"]["raw_external.parquet"]!=m["artifacts"]["EXTERNAL.parquet"]
    for k,v in m["public_lf"].items():
        assert digest(REPORT/k)==v
    result,cal,power,review,check = [get(REPORT/(k+".json")) for k in PUBLIC]
    assert result["formal"]["STRICT"]=="INCONCLUSIVE" and result["formal"]["new_oos"]==0
    assert result["formal"]["placeholders"]==dict.fromkeys(H,1.)
    assert check["skills"]==144 and check["intervals_p"]==72
    assert check["distributions"]==5*sum(check["mature"].values())
    assert EXT not in power and m["sampling"]["n"]==5*m["sampling"]["sectors"]
    t = result[EXT]["peer"]
    assert t["codes"]+sum(review["no_mature"].values())==m["sampling"]["n"]
    for k in ("by_size","by_sector"):
        assert sum(g["n"] for g in review[k].values())==t["ready"]
    for layer in LAYERS:
        a = result[layer]
        assert a["peer"]["support"] and not a["failed"]
        assert a["peer"]["ready"]==cal[layer]["all"]["n"]
        assert a["peer"]["ready"]+a.get("my",{}).get("ready",0)==check["mature"][layer]
        for h in H:
            v = a[h]
            assert v.get("classes",True) and abs(1-v["plus"]/v["base"]-v["skill"])<1e-12
            if layer!=EXT:
                p = power[layer][h]
                assert p["days"]>=600 and p["power"]==min(p["sim"],p["normal"])
        for w in ("20","60","120"):
            assert a["holm"+w]==adjust({h:a[h][w]["diagnostic_p"] for h in H})
            assert min(a["holm"+w].values())>.05
        for tag in ("all","stress","normal"):
            for arm,z in cal[layer][tag]["interval"].items():
                assert abs(z["coverage"]+z["low"]+z["high"]-1)<1e-12
                assert z["score"]>=z["width"] and z["lower"]<=z["upper"]
            for event in cal[layer][tag]["probability"].values():
                for arm,g in event.items():
                    if "bins" in g:
                        assert sum(r[0] for r in g["bins"])==g["n"]
                        assert abs(sum(r[0]*r[2] for r in g["bins"])/g["n"]-g["actual"])<1e-12
    print("R59 public summaries verified")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if len(sys.argv)>1:
        export(*map(Path,sys.argv[1:]))
    verify()

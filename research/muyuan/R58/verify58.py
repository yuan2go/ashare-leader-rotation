"""Public audit. With an evidence directory, export only the allow-listed aggregates."""
import json
import sys
from pathlib import Path

import numpy as np

from market58 import PROTOCOL, ROOT, digest
from score58 import H, LAYERS, adjust, seal

PUBLIC = ["power","results","diagnostics","attribution","crosscheck"]
REPORT = PROTOCOL.parent/"report"


def get(path):
    return json.loads(path.read_bytes())


def export(out):
    assert not REPORT.exists()
    m = get(out/"inputs.lock")
    del m["lags"]
    stages = ["dev","eval","minute","ablation"]
    for k in stages:
        seal(out,k)
    files = [k+".json" for k in PUBLIC]+["market.parquet","market.lock","inputs.lock",
            "features.parquet","power.lock"]+[k+"."+s for k in stages for s in ("lock","parquet","csv")]
    m["artifacts"] = {k:digest(out/k) for k in files}
    REPORT.mkdir()
    m["public_lf"] = {}
    for k in PUBLIC:
        p = REPORT/(k+".json")
        p.write_bytes((out/p.name).read_bytes().replace(b"\r\n",b"\n"))
        m["public_lf"][p.name] = digest(p)
    (REPORT/"manifest.json").write_text(json.dumps(m,indent=2,ensure_ascii=False)+"\n",
                                       encoding="utf8",newline="\n")


def verify():
    meta = get(REPORT/"manifest.json")
    prev = get(ROOT/"R57/report/manifest.json")
    assert meta["protocol"]==digest(PROTOCOL) and meta["r57"]==prev["features"]
    assert meta["files"]==408 and meta["sources"]==prev["sources"]
    assert meta["sw_clock"]==["sw2021_backfilled_interval"] and meta["min_cover"]>=.8
    for k,v in meta["public_lf"].items():
        assert digest(REPORT/k)==v
    power,res,diag,att,checks = [get(REPORT/(k+".json")) for k in PUBLIC]
    assert checks==dict(skill=48,intervals_p=36,benchmark_losses=180,refits=38,calibration_series=252)
    assert res["formal"]["STRICT"]=="INCONCLUSIVE" and res["formal"]["new_oos"]==0
    assert res["formal"]["placeholders"]==dict.fromkeys(H,1.)
    for l in LAYERS:
        t = res[l]
        assert not t["failed"] and t["all"]["support"] and t["extreme"]["support"]
        for w in ("20","60","120"):
            assert t["holm"+w]==adjust({h:t[h][w]["diagnostic_p"] for h in H})
            assert min(t["holm"+w].values())>.05
        for j,h in enumerate(H):
            p = power[l][h]
            assert p["days"]>=600 and p["power"]==min(p["normal"],p["sim"])
            assert t[h]["n"]==t["all" if j<3 else "extreme"]["ready"]
            assert abs(1-t[h]["plus"]/t[h]["base"]-t[h]["skill"])<1e-12
        for j,k in enumerate(["total","over","under"],4):
            s = t["H"+str(j)]["skill"]
            assert abs(sum(v[k]["contribution"] for v in att[l]["year"].values())-s)<1e-12
            assert abs(att[l]["stress"]["RDC_vs_Z"][j-4]-s)<1e-12
        for q in ("all","stress","normal","minute_all","minute_stress","my","my_stress"):
            for a in diag[l][q].values():
                if isinstance(a,dict) and "mse" in a:
                    assert abs(a["high"]+a["low"]-a["mse"])<1e-12
        assert sum(b["n"] for b in diag[l]["bins_stress"])==t["extreme"]["ready"]
    print("R58 aggregate checks OK")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if len(sys.argv)>1:
        export(Path(sys.argv[1]))
    verify()

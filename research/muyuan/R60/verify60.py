"""Export only aggregate summaries. Verify the public bundle without private data."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE/"report"
PREVIOUS = HERE.parent/"R59/report/manifest.json"
PUBLIC = ["results","power","diagnostics","groups","crosscheck"]
FIXED,REVISED = "FIXED_ONLY","REVISED_PROXY"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def export(out):
    from inputs60 import LAYERS, panel
    from train56 import check_dev,seal
    assert not REPORT.exists()
    check_dev(out)
    seal(out,"eval")
    lock = read(out/"inputs.lock")
    files = [k+".json" for k in PUBLIC]+["inputs.lock","power.lock"]
    files += [p+"."+s for p in ("dev","eval") for s in ("lock","parquet","csv")]
    for layer in LAYERS:
        panel(out,layer)
        del lock[layer]["offset"]
        files.append(layer+".parquet")
    lock["artifacts"] = {name:sha(out/name) for name in files}
    REPORT.mkdir()
    lock["public_lf"] = {}
    for k in PUBLIC:
        dest = REPORT/(k+".json")
        dest.write_bytes((out/dest.name).read_bytes().replace(b"\r\n",b"\n"))
        lock["public_lf"][dest.name] = sha(dest)
    (REPORT/"manifest.json").write_text(json.dumps(lock,indent=2,ensure_ascii=False)+"\n",
                                         encoding="utf8",newline="\n")


def verify():
    manifest = read(REPORT/"manifest.json")
    assert manifest["protocol"]==sha(HERE/"protocol.md")
    assert manifest["manifest"]==sha(PREVIOUS) and manifest["files"]==408
    prev = read(PREVIOUS)
    assert manifest["source"]==prev["artifacts"]["inputs.lock"]
    assert manifest["lake"]==prev["artifacts"]["lake.lock"]
    for k in PUBLIC:
        name = k+".json"
        assert manifest["public_lf"][name]==sha(REPORT/name)
    r,p,d,g,c = [read(REPORT/(k+".json")) for k in PUBLIC]
    assert r["formal"]["STRICT"]=="INCONCLUSIVE" and r["formal"]["new_oos"]==0
    assert len(r["formal"]["holm"])==20 and set(r["formal"]["holm"].values())=={1.}
    assert set(g)==set(p)=={FIXED,REVISED}
    assert set(c["mature"])==set(d)==set(r)-{"formal"}
    assert c["skills"]==108 and c["intervals_p"]==120 and c["newton"]==8
    assert c["alarm_series"]==132 and c["auc"]==216
    for layer in d:
        row = r[layer]
        cov = row["coverage"]
        assert c["mature"][layer]==cov["ready"]
        assert cov["ready"]+cov["unknown"]+cov["pending"]==cov["issued"]<=cov["valid"]<=cov["risk"]
        for t,item in d[layer].items():
            for model,v in item["models"].items():
                assert v["hits"]<=v["alerts"]<=v["issued"]
                assert v["hits"]+v["miss"]==item["events"]["observable"]<=item["events"]["first"]
                if model in ("M0","HV20"):
                    continue
                base = "M"+(str(int(model[-1])-1) if model.startswith("M") else model[-1])
                if model=="M6" and layer in ("BRIDGE","EXTERNAL"):
                    base = "M2"
                delta = 1-v["brier"]/item["models"][base]["brier"]
                assert abs(delta-row["contrasts"][model+"_"+t]["skill"])<1e-10
    for layer in p:
        a = r[layer]["contrasts"]
        assert set(p[layer])==set(g[layer])==set(a)==set(r["formal"]["holm"])
        for k in a:
            assert a[k]["powered"]==((p[layer][k]["power"] or 0)>=.8)
        for w in ["20","60","120"]:
            raw = {k:(v[w]["diagnostic_p"] if v[w] else 1.) for k,v in a.items()}
            bound = 0.
            for k in sorted(raw,key=raw.get):
                upper = sum(v>=raw[k] for v in raw.values())*raw[k]
                bound = max(bound,min(1.,upper))
                assert abs(a[k]["holm"+w]-bound)<1e-12
    print("R60 public summaries and upstream hashes verified")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if len(sys.argv)>1:
        export(Path(sys.argv[1]))
    verify()

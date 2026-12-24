"""Allow-listed aggregate export and offline consistency verification."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE/"report"
PREV = HERE.parent/"R60/report"
PUBLIC = ["results","groups","power","crosscheck","freeze","genesis"]


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def export(out):
    from ledger61 import audit
    rows,head = audit(out)
    assert len(rows)==1 and read(out/"genesis.json")["head"]==head
    assert read(out/"power.lock")==[sha(out/"inputs.lock"),sha(out/"power.json")]
    for k,v in read(out/"eval.lock").items():
        assert sha(out/k)==v
    m = read(out/"inputs.lock")
    files = [k+".json" for k in PUBLIC]+["eval.lock","power.lock","inputs.lock",
        "peers.parquet","alarms.parquet","events.parquet","models.json","forward/00000000.json"]
    m["private"] = {k:sha(out/k) for k in files}
    REPORT.mkdir()
    m["public"] = {}
    for name in PUBLIC:
        p = REPORT/(name+".json")
        p.write_bytes((out/p.name).read_bytes().replace(b"\r\n",b"\n"))
        m["public"][p.name] = sha(p)
    (REPORT/"manifest.json").write_text(json.dumps(m,indent=2,ensure_ascii=False)+"\n",
                                         encoding="utf8",newline="\n")


def verify():
    m = read(REPORT/"manifest.json")
    assert m["protocol"]==sha(HERE/"protocol.md") and m["previous"]==sha(PREV/"manifest.json")
    assert m["sources"]==read(HERE.parent/"R59/report/manifest.json")["sources"]
    assert m["peers"]==m["private"]["peers.parquet"] and m["lake_files"]==408
    assert m["rows"]==21*870*4 and m["sw_clock"]==["sw2021_backfilled_interval"]
    for k in PUBLIC:
        assert m["public"][k+".json"]==sha(REPORT/(k+".json"))
    r,g,p,c,f,h = [read(REPORT/(k+".json")) for k in PUBLIC]
    assert f["sha"]==h["model"]==m["private"]["models.json"] and f["max_abs_error"]<1e-6
    assert h["forecasts"]==h["natural_oos"]==r["formal"]["new_oos"]==0
    assert r["formal"]["STRICT"]=="INCONCLUSIVE" and set(r["formal"]["p"].values())=={1.}
    assert c["sequences"]==1260 and c["intervals"]==24 and c["max_busy"]<=12
    old = read(PREV/"results.json")
    n = count = 0
    for layer in g:
        assert r[layer]["coverage"]["ready"]==old[layer]["coverage"]["ready"]
        for t in ("dd","crash"):
            x = r[layer][t]
            n += x["8"]["n"]
            for by in ("sector","year","kind","market","joint"):
                for field in ("n","hit2","hit4"):
                    assert sum(a[field] for a in g[layer][t][by].values())==x["8"][field]
            assert x["equal"]["M2"]["false"]==x["equal"]["M4"]["false"]
            for name in ("4","8","12","equal"):
                a = x[name]
                assert a["hit4"]-a["hit2"]==a["unique4"]-a["unique2"]
                for tag in (["M2","M4"] if name=="equal" else ["M2","M3","M4","f4","d4"]):
                    v = a[tag]
                    assert v["hits"]+v["false"]==v["alerts"] and v["hits"]+v["miss"]==a["n"]
                    count += v["issued"] or 0
                assert abs(a["M4"]["recall"]-a["M2"]["recall"]-a["delta"])<1e-12
            if layer in p:
                tests = r[layer]["tests"]
                assert tests["recall_"+t]["effect"]==x["8"]["delta"]
                assert abs(tests["Brier_"+t]["effect"]-x["brier"]["skill"])<1e-10
        if layer in p:
            tests = r[layer]["tests"]
            assert set(tests)==set(p[layer])==set(r["formal"]["p"])
            for k,v in tests.items():
                assert v["powered"]==((p[layer][k]["power"] or 0)>=.8)
            for w in ["20","60","120"]:
                all_tests = {**old[layer]["contrasts"],**tests}
                assert len(all_tests)==24
                vals = {k:v[w]["diagnostic_p"] if v[w] else 1. for k,v in all_tests.items()}
                for k in tests:
                    adj = max(x*sum(y>=x for y in vals.values()) for x in vals.values() if x<=vals[k])
                    assert abs(min(1.,adj)-tests[k]["holm"+w])<1e-12
    assert c["alarms"]==count and c["first"]==n
    print("R61 public summaries, budget totals, Holm family and seals OK")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if len(sys.argv)>1:
        export(Path(sys.argv[1]))
    verify()

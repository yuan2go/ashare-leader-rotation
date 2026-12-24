"""Publish only aggregate summaries and verify the committed evidence offline."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE/"report"
PRIOR = HERE.parent/"R61/report"
PUBLIC = ["results","groups","power","decisions","exposure","crosscheck","bridge","genesis","supply"]


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def export(out):
    from forward62 import check
    from train56 import check_dev,seal
    check_dev(out)
    seal(out,"eval")
    assert len(check(out)[0])==1 and not REPORT.exists()
    for k,v in read(out/"score.lock").items():
        assert sha(out/k)==v
    m = read(out/"inputs.lock")
    for k in m["layers"]:
        assert m["layers"][k].pop("offsets")
        assert m["layers"][k]["sha"]==sha(out/(k+".parquet"))
    assert m["lake"]==sha(out/"lake.parquet")
    for name,h in read(out/"supply.json")["sha"].items():
        assert sha(out/"staging"/name)==h
    m["files_private"] = {str(f.relative_to(out).as_posix()):sha(f)
                          for f in sorted(out.rglob("*")) if f.is_file() and "inbound" not in f.parts}
    # No server response data, identifiers or gateway address.
    latest = sorted((out/"inbound").glob("*/status.json"))
    if latest:
        v = read(latest[-1])
        m["probe"] = dict(time=v["retrieved"],start=v["start"],end=v["end"],
                           sources={name:{k:x.get("code",x["state"]) for k,x in s.items()
                                          if k in ["trade_cal","daily","adj_factor"]}
                                    for name,s in v["sources"].items()})
    REPORT.mkdir()
    m["public"] = {}
    for k in PUBLIC:
        p = REPORT/(k+".json")
        p.write_bytes((out/p.name).read_bytes().replace(b"\r\n",b"\n"))
        m["public"][p.name] = sha(p)
    (REPORT/"manifest.json").write_text(json.dumps(m,indent=2,ensure_ascii=False)+"\n",
                                         encoding="utf8",newline="\n")


def verify():
    m = read(REPORT/"manifest.json")
    assert m["protocol"]==sha(HERE/"protocol.md") and m["previous"]==sha(PRIOR/"manifest.json")
    assert m["sources"]==read(PRIOR/"manifest.json")["sources"] and m["files"]==408
    assert m["sw_clock"]==["sw2021_backfilled_interval"]
    for k in PUBLIC:
        assert m["public"][k+".json"]==sha(REPORT/(k+".json"))
    r,g,p,d,x,c,b,h,s = [read(REPORT/(k+".json")) for k in PUBLIC]
    assert c["intervals"]==48 and c["sequences"]==2268 and c["books"]==68
    assert h["candidate"]==m["files_private"]["candidate.json"]
    assert h["forecasts"]==h["natural_oos"]==r["formal"]["new_oos"]==s["common"]==0
    assert s["max_error"]<1e-8 and all(v["max_error"]<1e-8 for v in b["layers"].values())
    assert len(r["formal"]["p"])==8 and set(r["formal"]["p"].values())=={1.}
    assert r["formal"]["STRICT"]=="INCONCLUSIVE"
    n = count = 0
    for layer in g:
        cov = r[layer]["coverage"]
        assert cov["ready"]+cov["pending"]+cov["unknown"]==cov["issued"]==cov["common"]
        for t in ("crash","dd"):
            a = r[layer][t]
            n += a["n"]
            for budget in ("4","8","12"):
                row = a[budget]
                for name in a["loss"]:
                    v = row[name]
                    count += v["issued"]
                    assert v["false"]+v["hits"]==v["alerts"]<=v["issued"]
                    assert v["hits"]+v["miss"]==a["n"]
            for key,u,v in [("market","B","M"),("industry","M","I")]:
                for by in ["year","sector","kind","market","joint"]:
                    assert sum(y[0] for y in g[layer][t][key][by].values())==a["n"]
                if layer in p:
                    for metric,actual in [("Brier",1-a["loss"][v]/a["loss"][u]),
                                          ("recall",a["8"][v]["recall"]-a["8"][u]["recall"])]:
                        name = key+"_"+metric+"_"+t
                        test = r[layer]["tests"][name]
                        assert abs(actual-test["effect"])<1e-10
                        assert test["powered"]==((p[layer][name]["power"] or 0)>=.8)
            for slip in ("2","7"):
                for arm,entry in d[layer][t][slip].items():
                    ref = x["_".join([layer,t,slip,arm])]
                    if ref:
                        assert abs(entry["net"]-ref["net"]-ref["net_delta"])<1e-10
        if layer in p:
            a = r[layer]["tests"]
            family = {**read(HERE.parent/"R60/report/results.json")[layer]["contrasts"],
                      **read(PRIOR/"results.json")[layer]["tests"],**a}
            assert len(family)==32
            for w in ("20","60","120"):
                raw = {k:y[w]["diagnostic_p"] if y[w] else 1. for k,y in family.items()}
                for k in a:
                    adj = max(z*sum(j>=z for j in raw.values()) for z in raw.values() if z<=raw[k])
                    assert abs(min(adj,1.)-a[k]["holm"+w])<1e-12
    assert c["alarms"]==count and c["first"]==n
    print("R62 aggregate summaries, Holm family, diagnostics and seals OK")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if len(sys.argv)>1:
        export(Path(sys.argv[1]))
    verify()

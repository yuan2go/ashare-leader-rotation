"""Check aggregate arithmetic and optional replay; export never copies ledgers."""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORT = ROOT/"report"
NAMES = ["power.json","results.json","attribution.json","outside.json","crosscheck.json"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def export(out,dest):
    dest.mkdir(parents=True,exist_ok=False)
    manifest = json.loads((out/"inputs.lock").read_bytes())
    manifest.pop("offsets")
    manifest["controls"] = json.loads((out/"controls.lock").read_bytes())
    manifest["artifacts"] = {p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()
                             and p.name!="before-tie-check.json"}
    manifest["public_lf"] = {}
    for name in NAMES:
        target = dest/name
        target.write_bytes((out/name).read_bytes().replace(b"\r\n",b"\n"))
        manifest["public_lf"][name] = sha(target)
    (dest/"manifest.json").write_bytes((json.dumps(manifest,indent=2)+"\n").encode())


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


def verify(out):
    manifest = json.loads((REPORT/"manifest.json").read_bytes())
    assert manifest["protocol"]==sha(ROOT/"protocol.md")
    data = {}
    for name in NAMES:
        assert sha(REPORT/name)==manifest["public_lf"][name]
        data[name] = json.loads((REPORT/name).read_bytes())
        if out:
            compare(data[name],json.loads((out/name).read_bytes()))
    summary = data["results.json"]
    family = [b+"_"+t for b in "PC" for t in "AUD"]
    assert summary["formal"]==dict(state="DRAFT_NOT_LOCKED",T_lock=None,new_oos=0,
        STRICT="INCONCLUSIVE",PUBLIC_RECONSTRUCTION="NOT_RUN",placeholders=dict.fromkeys(family,1.))
    assert data["crosscheck.json"]["intervals_and_p"]==44
    for layer in ("FIXED_ONLY","REVISED_PROXY"):
        z = summary[layer]
        for b in "PC":
            for who in ("peer","MY"):
                m = z[b][who]
                assert m["ready"]+m["unknown"]+m["pending"]==m["issued"]
                assert m["codes"]==(20 if who=="peer" else 1)
                for t in ["A","U","D","T","up"]:
                    compare(m[t]["skill"],1-m[t]["plus"]/m[t]["base"])
                if b=="C":
                    reg = m["regime"]
                    assert reg["compressed"]["n"]+reg["normal"]["n"]==m["ready"]
                    assert reg["first"]["n"]<=reg["compressed"]["n"]
        for w in ("20","60","120"):
            raw = {key:z[key[0]]["peer"][key[-1]][w]["diagnostic_p"] for key in family}
            bound = 0.
            for j,k in enumerate(sorted(raw,key=raw.get)):
                bound = min(1.,max(bound,(6-j)*raw[k]))
                compare(z["diagnostic_holm_"+w][k],bound)
        for k in family:
            a = data["power.json"][layer][k]
            if a["days"]>=600 and not a["failed"]:
                compare(a["power"],min(a["normal"],a["sim"]))
            else:
                assert a["power"] is None
        for t in "VAUD":
            a = data["attribution.json"]["baskets"][layer][t]
            for k in ["rand","sw"]:
                values = sorted(a[k+str(j)] for j in range(10))
                compare(a[k+"_median"],(values[4]+values[5])/2)
    att = data["attribution.json"]
    for a in [att["overall"],*att["yearly"].values()]:
        compare(a["gap"],sum(a["contributions"].values()))
        assert len(a["factorial"])==16
        for v in a["factorial"].values():
            compare(v["skill"],1-v["plus"]/v["base"])
        # Independent Shapley formula using subset weights instead of permutations.
        for j,k in enumerate(["baseline","holdout","inside","outside"]):
            val = 0.
            for bits,z in a["factorial"].items():
                if bits[j]=="0":
                    nxt = bits[:j]+"1"+bits[j+1:]
                    val += (a["factorial"][nxt]["skill"]-z["skill"])/(4*math.comb(3,bits.count("1")))
            compare(a["contributions"][k],val)
    outside = data["outside.json"]
    for total in [sum(outside[k].values()) for k in ["components","months"]]:
        compare(att["overall"]["contributions"]["outside"],total)
    print("R56 aggregate checks OK", "including private replay" if out else "")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if len(sys.argv)==4 and sys.argv[1]=="export":
        export(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        verify(Path(sys.argv[1]) if len(sys.argv)>1 else None)

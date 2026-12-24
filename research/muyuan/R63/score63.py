"""Historical comparisons only. No evidence of first visibility or prospective observations."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

from signals63 import ROOT,CAL,BEGIN,LIMIT,POOL,MY,ARMS,DYNAMIC,read,save,check_dev,digest,seal
from fit62 import joined
from account63 import MAIN,CAPITAL,compute,NAMES
from measure63 import draw,effect,resample,mapping

DATES = CAL[BEGIN:LIMIT+1]
DAY = np.arange(BEGIN,LIMIT+1)
LEFT,RIGHT = CAL.searchsorted(["2024-10-01","2024-12-01"])


def stats(r):
    return dict(net=float(np.prod(1+r)-1),dd=float(draw(r)),annual=float(242*r.mean()),
                vol=float(np.sqrt(242)*r.std(ddof=1)))


def actual(b):
    x = b.sum(1)
    initial = CAPITAL*b.shape[1]
    eq = np.r_[initial,x[:,0]]
    return dict(**stats(np.diff(eq)/eq[:-1]),exposure=float((x[:,1]/eq[1:]).mean()),
                turnover=float(abs(b[:,:,4]).sum()/initial),
                fees=int(x[:,2].sum())/100,impact=int(x[:,3].sum())/100,
                blocked=int(x[:,5].sum()),no_lot=int(x[:,6].sum()),trades=int((b[:,:,4]!=0).sum()))


def summary(books,mask):
    result = {}
    for s,(b,net,raw) in books.items():
        a = {k:actual(b[:,mask,j]) for j,k in enumerate(NAMES)}
        out = dict(actual=a)
        for tag,r in [("matched",net),("unmatched",raw)]:
            out[tag] = {k:stats(x) for k,x in zip(ARMS,r[:,mask].mean(1).T)}
        result[str(s)] = out
    return result


def controls(random,f,matched):
    out = {}
    for j,k in enumerate(DYNAMIC):
        if k not in random:
            out[k] = None
            continue
        d = random[k]
        x = (d.mean(0)-f.mean())*242
        y = draw(f)-draw(d.T)
        er,ed = matched[j]
        out[k] = dict(n=len(x),annual_difference=np.quantile(x,[.025,.5,.975]).tolist(),
                      dd_reduction=np.quantile(y,[.025,.5,.975]).tolist(),
                      fraction_ge_return=float((x>=er).mean()),fraction_ge_dd=float((y>=ed).mean()),
                      fraction_ge_both=float(((x>=er)&(y>=ed)).mean()))
    return out


def holm(tests,layer):
    family = tests.copy()
    for n,key in [(60,"contrasts"),(61,"tests"),(62,"tests")]:
        family.update(read(ROOT/f"R{n}/report/results.json")[layer][key])
    assert len(family)==40
    for w in ("20","60","120"):
        p = {k:t[w]["diagnostic_p"] if t[w] else 1. for k,t in family.items()}
        bound = 0.
        for j,k in enumerate(sorted(p,key=p.get)):
            bound = min(1.,max(bound,(40-j)*p[k]))
            if k in tests:
                tests[k]["holm"+w] = bound


def groups(src,a,x):
    a = a[a.code!=MY]
    top_day = int(a.groupby("i").size().idxmax())
    top_sector = a.groupby("sector").size().idxmax()
    f = src[src.i.between(BEGIN,LIMIT)&(src.code!=MY)]
    sector = f.pivot(index="i",columns="code",values="sector").reindex(
        index=DAY,columns=np.array(POOL)[MAIN]).to_numpy()
    stress = f.groupby("i").rankM.first().reindex(DAY).to_numpy()
    def window(mask):
        return mapping(effect(x[mask].mean(1)))
    g = {"stress":window(stress>=.8),"normal":window(stress<.8),
         "oct_nov":window((DAY>=LEFT)&(DAY<RIGHT)),
         "without_overlap":window((DAY+10<LEFT)|(DAY>=RIGHT)),
         "drop_i":window(DAY!=top_day)}
    for y in DATES.year.unique():
        g[str(y)] = window(DATES.year==y)
        g["drop_"+str(y)] = window(DATES.year!=y)
    for s in sorted(a.sector.unique()):
        for name,mask in [(s,sector==s),("drop_"+s,sector!=s)]:
            rows = mask.any(1)
            g[name] = mapping(effect((x*mask[:,:,None]).sum(1)[rows]/mask.sum(1)[rows,None]))
    return dict(day=str(CAL[top_day].date()),sector=top_sector,missing_sector=int(pd.isna(sector).sum()),
                differences=g)


def coverage(a):
    b = a[a.status=="READY"]
    counts = {t:[int(b[t].sum()),int(len(b)-b[t].sum())] for t in ["E","dd","crash"]}
    ok = (b.i.nunique()>=100 and b.sector.nunique()>=3 and b.year.nunique()>=3
          and all(min(v)>=100 for v in counts.values()))
    return dict(issued=len(a),status=a.status.value_counts().to_dict(),days=b.i.nunique(),
                sectors=b.sector.nunique(),years=b.year.nunique(),counts=counts,support=bool(ok))


def calculate(out,layer,src,a,rng,power):
    books,random = compute(out,"eval",layer,rng)
    b,x,_ = books[2]
    for slip,(book,net,raw) in books.items():
        np.savez_compressed(out/f"{layer}_{slip}.npz",ledger=book,matched=net,unmatched=raw)
    main = x[:,MAIN,:5]
    portfolio = main.mean(1)
    report = dict(replay=summary(books,MAIN),muyuan=summary(books,~MAIN),
                  coverage=coverage(a[a.code!=MY]),holdout=coverage(a[a.code==MY]),
                  groups=groups(src,a,main))
    actuals = report["replay"]["2"]["actual"]
    obs = effect(portfolio)
    report["random"] = controls(random,portfolio[:,0],obs)
    tests = {}
    for key,v in mapping(obs).items():
        arm,t = key.split("_")
        a1,f = actuals[arm],actuals["F"]
        change = a1["annual"]-f["annual"] if t=="return" else f["dd"]-a1["dd"]
        g = report["groups"]
        stable = min(g["differences"][k][key] for k in ("drop_i","drop_"+g["sector"]))>0
        tests[key] = dict(effect=float(v),actual=change,stable=bool(stable),power=power[key]["power"],
                          formal_p=1.,verdict="INCONCLUSIVE")
    for w in (60,20,120):
        noise = resample(portfolio,w)
        for k,d in mapping(noise.transpose(1,2,0)).items():
            v = tests[k]["effect"]
            tests[k][str(w)] = dict(interval=(v-np.quantile(d,[.975,.025])).tolist(),
                                     diagnostic_p=float((1+(d>=v-.01).sum())/10001))
    holm(tests,layer)
    for k,t in tests.items():
        t["historical_gates"] = bool(t["power"]>=.8 and report["coverage"]["support"]
            and t["effect"]>.01 and t["actual"]>0 and t["stable"] and t["holm60"]<=.05
            and k.split("_")[0] in random)
    report["tests"] = tests
    print(layer,[(k,round(v["effect"],5),round(v["holm60"],4)) for k,v in tests.items()],flush=True)
    return report


def run(ev,out):
    assert not (out/"results.json").exists()
    check_dev(out)
    seal(out,"eval")
    rng = np.random.default_rng(6302)
    power = read(out/"power.json")
    report = {}
    for layer,src,a,_ in joined(ev/"R62/v3","eval"):
        report[layer] = calculate(out,layer,src,a,rng,power[layer]["tests"])
    save(out/"results.json",report)
    save(out/"score.lock",{f.name:digest(f) for f in out.iterdir() if f.is_file() and f.suffix in
         (".npz",".json",".lock",".csv",".parquet")})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(*map(Path,sys.argv[1:]))

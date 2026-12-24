"""Evaluate the conditional M2 and recovery rules, with crisis clusters and synchronous calendar placebos."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from signals65 import (ROOT,BASE,ARMS,NAMES,CAL,BEGIN,LIMIT,POOL,MY,read,save,digest,check_dev,seal)
from fit62 import joined
from book65 import MAIN,compute,effect
from measure65 import mapping,resample
from score63 import stats,actual,coverage,DATES,DAY,LEFT,RIGHT

def summary(books,mask):
    result = {}
    for s,(b,net,raw) in books.items():
        a = {k:actual(b[:,mask,j]) for j,k in enumerate(NAMES)}
        out = dict(actual=a)
        for tag,r in [("matched",net),("unmatched",raw)]:
            out[tag] = {k:stats(x) for k,x in zip(ARMS,r[:,mask].mean(1).T)}
        result[str(s)] = out
    return result



def rotations(shuffled,feasible,matched,unmatched,rng):
    def compare(z,real):
        all_effects = effect(z)
        result = {}
        for j,k in enumerate(BASE):
            a = all_effects[:,j]
            ge = a>=effect(real)[j]
            result[k] = dict(ge_return=int(ge[:,0].sum()),ge_dd=int(ge[:,1].sum()),
                ge_both=int(ge.all(axis=1).sum()),quantiles=np.quantile(a,[.025,.5,.975],axis=0).tolist())
        return result
    available = np.flatnonzero(feasible)
    r = dict(all_offsets=len(feasible),eligible=len(available),unmatched=compare(shuffled[0],unmatched))
    if len(available):
        idx = rng.choice(available,999,replace=True)
        r.update(unique=len(np.unique(idx)),draws=len(idx),matched=compare(shuffled[1,idx],matched))
    return r


from score64 import clusters


def crises(m,x,w,b):
    full,partial = [],[]
    inside,complete = np.zeros(len(x),bool),np.zeros(len(x),bool)
    for l,r,ok in clusters(m.index[m.shock],BEGIN,LIMIT):
        window = (DAY>=l)&(DAY<=r)
        inside |= window
        if not ok:
            partial.append([str(CAL[l].date()),str(CAL[r].date())])
            continue
        complete |= window
        j = l-BEGIN
        a = x[window]
        prior = b[j-1,:,4,:2].sum(0) if j else None
        full.append(dict(start=str(CAL[l].date()),end=str(CAL[r].date()),days=len(a),
            shocks=int(m.loc[l:r,"shock"].sum()),prior_target=float(w[j,:,4].mean()),
            below_F=int((w[j,:,4]<.8).sum()),previous_close_exposure=float(prior[1]/prior[0]) if j else None,
            net=(np.prod(1+a,axis=0)-1).tolist(),first=mapping(effect(a[:1])),
            after=mapping(effect(a[1:])),whole=mapping(effect(a)),drop=mapping(effect(x[~window]))))
    years = len({e["start"][:4] for e in full})
    return dict(events=full,truncated=partial,years=years,days=int(complete.sum()),n=len(full),
                support=len(full)>=5 and years>=3,
                pooled=mapping(effect(x[complete])) if full else None,
                normal=mapping(effect(x[~inside])) if (~inside).any() else None)


def holm(tests,layer):
    family = tests.copy()
    for n,key in [(60,"contrasts"),(61,"tests"),(62,"tests"),(63,"tests"),(64,"tests")]:
        family.update(read(ROOT/f"R{n}/report/results.json")[layer][key])
    assert len(family)==60
    for w in ("20","60","120"):
        p = {k:t[w]["diagnostic_p"] if t[w] else 1. for k,t in family.items()}
        bound = 0.
        for j,k in enumerate(sorted(p,key=p.get)):
            bound = min(1.,max(bound,(60-j)*p[k]))
            if k in tests:
                tests[k]["holm"+w] = bound


def groups(src,a,x,m):
    a = a[a.code!=MY]
    top_day = int(a.groupby("i").size().idxmax())
    top_sector = a.groupby("sector").size().idxmax()
    f = src[src.i.between(BEGIN,LIMIT)&(src.code!=MY)]
    sector = f.pivot(index="i",columns="code",values="sector").reindex(
        index=DAY,columns=np.array(POOL)[MAIN]).to_numpy()
    stress = m.q.reindex(DAY).to_numpy()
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



def calculate(ev,out,layer,src,a,rng,power):
    books,w,shuffled,feasible,m,pred = compute(ev,out,"eval",layer)
    assert len(a)==len(pred)
    b,x,raw = books[2]
    for s,(book,net,u) in books.items():
        np.savez_compressed(out/f"{layer}_{s}.npz",ledger=book,matched=net,unmatched=u,targets=w)
    main = x[:,MAIN,:7]
    portfolio = main.mean(1)
    crisis = crises(m,portfolio,w[:,MAIN],b[:,MAIN])
    report = dict(replay=summary(books,MAIN),muyuan=summary(books,~MAIN),
                  coverage=coverage(a[a.code!=MY]),holdout=coverage(a[a.code==MY]),
                  groups=groups(src,a,main,m),crisis=crisis,
                  holdout_crisis=crises(m,x[:,~MAIN,:7].mean(1),w[:,~MAIN],b[:,~MAIN]))
    report["random"] = rotations(shuffled,feasible,portfolio,raw[:,MAIN,:7].mean(1),rng)
    print(layer,crisis["n"],crisis["years"],int(feasible.sum()),flush=True)
    actuals = report["replay"]["2"]["actual"]
    tests = {}
    for k,v in mapping(effect(portfolio)).items():
        arm,_,ref,t = k.split("_")
        j,f = actuals[arm],actuals[ref]
        change = j["annual"]-f["annual"] if t=="return" else f["dd"]-j["dd"]
        g = report["groups"]
        stable = min(g["differences"][tag][k] for tag in ("drop_i","drop_"+g["sector"]))>0
        wins = sum(int(c["whole"][k]>0) for c in crisis["events"])
        leave = min((c["drop"][k] for c in crisis["events"]),default=None)
        tests[k] = dict(effect=float(v),actual=change,stable=bool(stable),power=power[k]["power"],
                        crisis_wins=wins,minimum_leave_one_out=leave,formal_p=1.,verdict="INCONCLUSIVE")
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
            and feasible.any() and crisis["support"] and t["crisis_wins"]>crisis["n"]/2
            and t["minimum_leave_one_out"]>0)
    report["tests"] = tests
    print(layer,[(k,round(v["effect"],5),round(v["holm60"],4)) for k,v in tests.items()],flush=True)
    return report


def run(ev,out):
    assert not (out/"results.json").exists()
    check_dev(out)
    seal(out,"eval")
    rng = np.random.default_rng(6502)
    power = read(out/"power.json")
    report = {}
    for layer,src,a,_ in joined(ev/"R62/v3","eval"):
        report[layer] = calculate(ev,out,layer,src,a,rng,power[layer]["tests"])
    save(out/"results.json",report)
    save(out/"score.lock",{f.name:digest(f) for f in out.iterdir() if f.is_file() and f.suffix in
         (".npz",".json",".lock",".csv",".parquet")})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(*map(Path,sys.argv[1:]))

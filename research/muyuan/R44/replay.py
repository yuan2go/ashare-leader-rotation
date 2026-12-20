"""R44 historical development only. No fit, no broker, no T_lock."""
from pathlib import Path
import sys, io, json, tarfile, hashlib, pickle, copy
from dataclasses import replace
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "R43"
sys.path.insert(0, str(PREV))
from data43 import read, save, sha, dump, MY, COVER, universe, SETS
from kernel import Book, Rules, SCENES, lock, sell_pre, local, clone, STATE, ORDER, REF
from heads import Ridge
from admission import guard

PRIVATE = Path("prior44")
REPORT = HERE / "report"
ARMS = ["H_R", "B", "D", "DP", "DPV", "quarter", "early2"]
N = 1000
MANIFEST = {f: h for h,f in (s.split() for s in (PREV/"SHA256SUMS").read_text().splitlines())}

def archived(mode,scene,files):
    f = f"report/{mode}_{scene}.tar.xz"
    assert sha(PREV/f) == MANIFEST[f]
    with tarfile.open(PREV/f, "r:xz") as tar:
        return {name: tar.extractfile(name).read() for name in files}

def inputs(mode):
    data = archived(mode, "base", ["sell.csv", "weights.json","fits.csv"])
    fits = read(io.BytesIO(data["fits.csv"]))
    assert (fits.last_matured < fits.cut).all()
    params = json.loads(data["weights.json"])
    lookup = {}
    for key,p in params.items():
        if not key.startswith("sell-"):
            continue
        model = Ridge.__new__(Ridge)
        for field, value in p.items():
            setattr(model, field, np.asarray(value))
        lookup[key] = model
    # Label columns and future eligibility never enter score validation or the agent.
    pred = read(io.BytesIO(data["sell.csv"]), usecols=["code","t","fit",*SETS])
    return lookup, {(x.code,x.t): x for x in pred.itertuples()}

def score(m,h,i,models,stored):
    """H_R has only seen data through the current close."""
    if not m.high[i]:
        return [np.nan]*3
    t = i*48+47
    intent = lock(m,h,i,"H")
    x = m.vec("sell",t,sell_pre(m,h,intent))
    key = f"sell-{m.dates[i][:4]}-{m.g}"
    ref = stored[m.k,t]
    out = []
    for arm in SETS:
        model = models.get(key+"-"+arm)
        val = np.nan if model is None else float(model.predict(x[:len(model.med)]))
        np.testing.assert_allclose(val,getattr(ref,arm),atol=1e-12,rtol=1e-9,equal_nan=True)
        if np.isfinite(val):
            assert ref.fit == key and (val<=0)==(getattr(ref,arm)<=0)
        out.append(val)
    return out

def authorize(b,m,i,key,skip=False,quarter=False):
    if b.e:
        return "BUSY"
    if skip:
        return "VETO"
    e = lock(m,b,i,key)
    if quarter:
        qty = (e.q//200)*100 if m.raw else e.q/2
        e = replace(e,q=qty,N=qty*e.P)
    b.submit(e)
    return "SEND"

def simulate(m,scene,models,stored,stop=None):
    books = {arm:Book(arm,Rules(scene)) for arm in ARMS}
    h0 = Book("H_R",Rules("base"))
    last = -1
    rows, choices, points, ignored = [], [], [], []
    for i in range(m.start, (stop if stop is not None else m.end)+1):
        h0.day(m,i)
        for b in books.values():
            b.day(m,i)
        ref = books["B"]
        flag = ref.confirm(m,i)
        assert flag == m.alert.get(i,0)
        if flag == 2:
            key = m.k+"b"+str(i)
            if ref.e or i<last:
                ignored.append([m.k,key,i,"BUSY" if ref.e else "LOCK"])
            else:
                scores = score(m,h0,i,models,stored)
                e = lock(m,ref,i,key)
                points.append((e,clone(ref,e)))
                last = e.T
                signals = dict(zip(SETS,scores))
                actions = [authorize(books[a],m,i,key,signals.get(a,np.nan)<=0,a=="quarter")
                           for a in ARMS[1:]]
                choices.append([m.k,m.g,key,i,m.dates[i],e.due,e.T,*scores,*actions])
        for a,b in books.items():
            rows.append([m.k,a,i,*b.state(m,i)])
    orders = [[m.k,a,*z] for a,b in books.items() for z in b.orders]
    return rows, choices, points, orders, ignored, books

def label(m,e,b):
    c,H,W,y,status = local(m,b,e)
    if e.T == m.end and np.isfinite(y):
        status,y = "AWAIT_MATURITY",np.nan
    L = max(0.,(H-W)/H) if np.isfinite(y) else np.nan
    return [e.key,status,y,L,c.sold>0,c.reason, bool(c.e), c.maxup if c.sold else np.nan]

def replay(ms,mode,scene,models,stored):
    home = PRIVATE/(mode+"_"+scene)
    home.mkdir(exist_ok=True)
    ledger, decisions, labels, orders, ignored = [],[],[],[],[]
    with open(home/"final.bin","wb") as file:
        for k,m in ms.items():
            l,d,p,o,f,books = simulate(m,scene,models,stored)
            ledger.extend(l);decisions.extend(d);orders.extend(o);ignored.extend(f)
            # Only after finalizing all actions for a name.
            labels.extend(label(m,e,b) for e,b in p)
            pickle.dump((m.k,books),file)
    daily = pd.DataFrame(ledger,columns=("code arm i "+STATE).split())
    cols = "code group key i date due end D DP DPV B_act D_act DP_act DPV_act quarter_act early2_act"
    d = pd.DataFrame(decisions,columns=cols.split())
    observations = pd.DataFrame(labels,columns="key status y loss filled reason live maxup".split())
    data = d.merge(observations,on="key",validate="one_to_one")
    # Frozen reference identity checked after replay, including pending positions.
    old = archived(mode,scene,["events.csv","basket.csv"])
    ev = read(io.BytesIO(old["events.csv"]))
    ref = ev[ev.arm==REF].set_index("event")
    assert set(d.key)==set(ref.index)
    np.testing.assert_allclose(data.y,ref.loc[data.key,"y"],atol=1e-10,equal_nan=True)
    np.testing.assert_allclose(data.loss,ref.loc[data.key,"L"],atol=1e-10,equal_nan=True)
    basket = read(io.BytesIO(old["basket.csv"]))
    z = daily[daily.code!=MY].groupby(["i","arm"]).nav.sum().unstack()
    for x,y in [("B",REF),("H_R","H_R"),("early2","early2")]:
        np.testing.assert_allclose(z[x],basket[y],atol=.001,rtol=0)
    assert not daily.external.ne(0).any() and daily[["sale","fresh","reserve"]].min().min()>=0
    save(home/"ledger.csv.gz",daily)
    save(home/"orders.csv.gz",orders,"code arm "+ORDER)
    save(home/"ignored.csv",ignored,"code key i why")
    save(home/"decisions.csv",d)
    save(home/"events.csv",data)
    print(mode,scene,len(daily),"intents",len(d),"scored",d.D.notna().sum(),"skipped",d.D_act.eq("VETO").sum(),flush=True)

def main():
    if len(sys.argv)!=1:
        raise SystemExit("Historical diagnostics only")
    guard("historical")
    assert sha(PREV/"SHA256SUMS")=="1f34c99306b9b6919a040001db207d4b4a5062dd66b38df102733d509cee20d0"
    for name,value in MANIFEST.items():
        assert sha(PREV/name)==value,name
    PRIVATE.mkdir(exist_ok=True); REPORT.mkdir(exist_ok=True)
    ms=universe()
    for mode in ("pool","raw"):
        sub={k:m.mode(mode=="raw") for k,m in ms.items() if mode=="pool" or k in COVER}
        models,stored=inputs(mode)
        for scene in SCENES:
            replay(sub,mode,scene,models,stored)

if __name__=="__main__":main()

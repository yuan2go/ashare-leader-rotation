"""Pre-trade prefix tests, restart validation and registered post-hoc bridges."""
import pickle
import sys
import subprocess
from base49 import (MY, R48, TMP, OUT, C, MODELS, FIRST, SCENES, CAL, np, pd, read,
                    save, json, Book, Rules, STATE, ORDER, universe, panel, guard, sha)
from fit49 import features, COLS, predict, size
from random49 import send


def audit_scores(m,e,weights):
    frame=features(m)
    counts=0
    for r in e.itertuples():
        cut=features(m,r.i)
        np.testing.assert_allclose(cut.values,frame.iloc[:r.i+1].values,equal_nan=True)
        days=np.flatnonzero(m.high[:r.i+1] & (np.arange(r.i+1)>=r.i-C["window"]))
        assert days[-1]==r.i
        for a in MODELS:
            model=weights[r.date[:4]+"-"+r.group+"-"+a]
            p,l=predict(model,cut[COLS[a]].iloc[days].values)
            prev=p[:-1]
            rank=np.mean((prev<p[-1]).astype(float)+.5*(prev==p[-1])) if len(prev) else np.nan
            assert len(prev)==getattr(r,a+"_n")
            assert size(rank,len(prev))==getattr(r,a+"_size")
            np.testing.assert_allclose([p[-1],l[-1],rank],
                [getattr(r,a+"_prob"),getattr(r,a+"_loss_hat"),getattr(r,a+"_rank")],
                atol=1e-10,equal_nan=True)
            counts+=1
    return counts


def endings(m,e,account,src,dst):
    def value(b):
        return np.array([b.state(m,m.end)[6],b.q,b.cash+b.wallet])
    def actual(a):
        v=account.loc[m.k,a]
        return np.array([v.nav,v.shares,v.cash])
    sizes={r.i:(r.key,getattr(r,src+"_size")) for r in e.itertuples()}
    prev=actual(src)
    rows=[]
    for r in e.sort_values("i").itertuples():
        a,b=getattr(r,src+"_size"),getattr(r,dst+"_size")
        if a==b:
            continue
        sizes[r.i]=(r.key,b)
        book=Book("switch",Rules())
        for i in range(m.start,m.end+1):
            book.day(m,i)
            if i in sizes:
                send(book,m,i,*sizes[i])
        val=value(book)
        rows.append([src,dst,m.k,m.g,r.key,r.date,r.B_status,a,b,*prev,*val,*(val-prev)])
        prev=val
    np.testing.assert_allclose(prev,actual(dst),atol=.001,rtol=0)
    return rows


def checkpoint(m,e,scene,path):
    # At close, after authorization. Retain inventory dates, tax lots, pending orders and detector.
    b=Book("P",Rules(scene))
    s={r.i:(r.key,r.P_size) for r in e.itertuples()}
    segments=[]
    for i in range(m.start,m.end+1):
        if i==m.start or b.e or i-1 in s or CAL[i][:4]!=CAL[i-1][:4]:
            if segments:
                segments[-1][1]=i-1
            b.orders.clear()
            segments.append([i,m.end,pickle.dumps(b)])
        b.day(m,i)
        if i in s:
            send(b,m,i,*s[i])
    with path.open("wb") as f:
        pickle.dump((m.identity,m.raw,scene,segments),f)
    path.with_suffix(".sha").write_text(sha(path))


def restore(m,e,scene,path,ledger,journal):
    assert path.with_suffix(".sha").read_text()==sha(path)
    with path.open("rb") as f:
        identity,raw,scenario,segments=pickle.load(f)
    assert (identity,raw,scenario)==(m.identity,m.raw,scene)
    s={r.i:(r.key,r.P_size) for r in e.itertuples()}
    states,orders=[],[]
    sell=sold=buy=0
    for start,end,data in segments:
        b=pickle.loads(data)
        assert b.arm=="P" and b.r.scene==scene
        sell+=int(bool(b.e and not b.sold))
        sold+=int(bool(b.e and b.sold))
        buy+=int(b.pending is not None)
        for i in range(start,end+1):
            b.day(m,i)
            if i in s:
                send(b,m,i,*s[i])
            states.append([i,*b.state(m,i)])
        orders.extend(b.orders)
    for result,names,reference in [(states,"i "+STATE,ledger),(orders,ORDER,journal)]:
        actual=pd.DataFrame(result,columns=names.split())
        saved=reference[reference.code==m.k][names.split()].reset_index(drop=True).fillna(
            {"event":"","reason":"","live":""})
        pd.testing.assert_frame_equal(actual,saved,check_dtype=False,rtol=1e-10,atol=1e-6)
    return [len(segments)-1,sell,sold,buy,len(states),len(orders)]


def main(resume=False):
    guard(True)
    stocks=universe()
    prefix,bridges,checks=[],[],[]
    accounts=read(OUT/"accounts.csv")
    for mode in ("pool","raw"):
        ms=panel(stocks,mode)
        account=accounts[(accounts["mode"]==mode)&(accounts.scene=="base")].set_index(["code","arm"])
        weights=json.loads((TMP/(mode+"_weights.json")).read_text())
        for scene in SCENES:
            h=TMP/(mode+"_"+scene)
            events=read(h/"events.csv")
            folder=h/"checkpoint"
            folder.mkdir(exist_ok=True)
            if resume:
                z=read(h/"ledger.csv.gz")
                j=read(h/"orders.csv.gz")
                ledger=z[z.arm=="P"]
                journal=j[j.arm=="P"]
            for k,m in ms.items():
                e=events[events.code==k]
                path=folder/(k+".bin")
                if resume:
                    checks.append([mode,scene,k,*restore(m,e,scene,path,ledger,journal)])
                else:
                    checkpoint(m,e,scene,path)
                    if scene=="base":
                        prefix.append([mode,k,len(e),audit_scores(m,e,weights)])
                        for src,dst in [("B","V"),("P","V"),("B","D")]:
                            bridges.extend([mode,*r] for r in endings(m,e,account,src,dst))
            print(mode,scene,"restored" if resume else "recorded",flush=True)
    if resume:
        save(OUT/"restart.csv",checks,"mode scene code restores sell_pending sold pending days journal")
    else:
        save(OUT/"prefix.csv",prefix,"mode code events forecasts")
        save(OUT/"posthoc.csv",bridges,
             "mode src dst code group key date status size0 size1 nav0 q0 cash0 nav1 q1 cash1 nav shares cash")


if __name__=="__main__":
    main()
    subprocess.run([sys.executable,"-c","import sys;sys.path.insert(0,"+
                    repr(str(OUT.parent))+");from audit49 import main;main(True)"],check=True)

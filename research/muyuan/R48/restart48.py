"""Write restricted checkpoints, then verify every segment in a separate interpreter."""
import copy
import pickle
import subprocess
import sys
from base48 import (guard, R47, TMP, OUT, SCENES, STATE, ORDER, np, pd, json, sha,
                    panel, universe, Book, Rules, read, save, package, old, CAL)
from run48 import advance, request, review, step
from fit47 import prepare


def tick(m, i, state, weights, poison=False):
    ref,book,current=state
    if current and current["review"]==i:
        review(m,ref,i,current)
        if poison:
            # Same opening and carried order state. No close, bar, or subsequent opening.
            a=copy.copy(m)
            for field in ("close","bar","mc","mo","u47"):
                setattr(a,field,getattr(m,field)[:i])
            a.o=m.o[:i+1]
            a.mult=m.mult[:i+1]
            r=dict(current,route="PENDING_REVIEW",L=False,Q=False,QV=False,delayed_slot=-1)
            review(a,ref,i,r)
            assert all(r[k]==current[k] for k in ("route","L","Q","QV","delayed_slot"))
    def first(e,t,op,slot,legal):
        if poison and legal:
            # Recompute the original request with future returns and volume removed.
            a=copy.copy(m)
            stop=t+int(not op)
            for field in ("close","bar","mc","mo","u47"):
                v=getattr(m,field).copy()
                v.flat[stop:]=np.nan
                setattr(a,field,v)
            a.pre47=m.pre47[:current["i"]+1]
            a.o=m.o[:i+1]
            r=current.copy()
            request(a,weights,r,e,t,op,slot,legal)
        request(m,weights,current,e,t,op,slot,legal)
        if poison and legal:
            assert r==current
        return False
    advance(ref,m,i,first)
    step(book,m,i,current,"Q")
    if ref.confirm(m,i)==2 and not ref.e and (not current or i>=current["end"]):
        key=m.k+"b"+str(i)
        for b in (ref,book):
            assert old.authorize(b,m,i,key)=="SEND"
        current=dict(i=i,date=CAL[i],key=key,t=-1,review=-1,end=ref.e.T,P=False,V=False,Q=False,
                     L=False,QV=False,delayed_slot=-1,route="NO_REQUEST")
    return ref,book,current


def identity(m,scene):
    return m.identity,m.raw,m.k,scene,sha(R47/"SHA256SUMS")


def process(restore):
    guard(True)
    stocks=universe()
    for m in stocks.values():
        prepare(m)
    stats=[]
    for mode in ("pool","raw"):
        blobs,_=package(R47/"report",mode,"predictions")
        weights=json.loads(blobs["weights.json"])
        for scene in SCENES:
            h=TMP/(mode+"_"+scene)
            z=read(h/"ledger.csv.gz").fillna({"live":""})
            o=read(h/"orders.csv.gz").fillna({"event":"","reason":""})
            folder=h/"checkpoint"
            folder.mkdir(exist_ok=True)
            for k,m in panel(stocks,mode).items():
                r=Rules(scene)
                target=folder/(k+".bin")
                if restore:
                    assert sha(target)==target.with_suffix(".sha").read_text()
                    with target.open("rb") as f:
                        identity0,points=pickle.load(f)
                    assert identity0==identity(m,scene)
                    daily={a:z[(z.code==k)&(z.arm==a)] for a in ("B","Q")}
                    rows={"B":[],"Q":[]}
                    logs={"B":[],"Q":[]}
                    for start,stop,state in points:
                        for i in range(start,stop+1):
                            state=tick(m,i,state,weights,True)
                            for b in state[:2]:
                                rows[b.arm].append(b.state(m,i))
                        for b in state[:2]:
                            logs[b.arm].extend(b.orders)
                    for a in ("B","Q"):
                        actual=pd.DataFrame(rows[a],columns=STATE.split())
                        saved=daily[a][STATE.split()].reset_index(drop=True)
                        pd.testing.assert_frame_equal(actual,saved,check_dtype=False,atol=1e-6,rtol=1e-10)
                        log=pd.DataFrame(logs[a],columns=ORDER.split())
                        log0=o[(o.code==k)&(o.arm==a)][ORDER.split()].reset_index(drop=True)
                        pd.testing.assert_frame_equal(log,log0,check_dtype=False,atol=1e-6,rtol=1e-10)
                    stats.append([mode,scene,k,len(points)-1,
                                  sum(bool(b.e and not b.sold) for _,_,(_,b,c) in points),
                                  sum(bool(b.e and b.sold) for _,_,(_,b,c) in points),
                                  sum(b.pending is not None for _,_,(_,b,c) in points),
                                  sum(bool(c and c["review"]==start) for start,_,(_,b,c) in points),
                                  len(rows["Q"]),len(logs["Q"])])
                else:
                    state=(Book("B",r),Book("Q",r),None)
                    points=[]
                    for i in range(m.start,m.end+1):
                        _,b,c=state
                        if i==m.start or b.e or (c and c["review"]==i) or CAL[i][:4]!=CAL[i-1][:4]:
                            if points:
                                points[-1][1]=i-1
                            for book in state[:2]:
                                book.orders.clear()
                            points.append([i,m.end,copy.deepcopy(state)])
                        state=tick(m,i,state,weights)
                    with target.open("wb") as f:
                        pickle.dump((identity(m,scene),points),f)
                    target.with_suffix(".sha").write_text(sha(target))
            print(mode,scene,"restored" if restore else "checkpointed",flush=True)
    if restore:
        save(OUT/"restart.csv",stats,"mode scene code restores sell_pending sold pending review days journal")


if __name__=="__main__":
    process(False)
    subprocess.run([sys.executable,"-c","import sys;sys.path.insert(0,"+
                    repr(str(OUT.parent))+");from restart48 import process;process(True)"],check=True)

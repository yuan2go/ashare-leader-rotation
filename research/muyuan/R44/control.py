"""Online random veto. No equality conditioning, future counts, outcome data or model fitting."""
from replay import PRIVATE, MY, COVER, N, SCENES, Book, Rules, authorize, read, save, universe, guard
import numpy as np
import copy, sys

def plans(d,k,g):
    train = d[(d.group!=g)&(d.code!=MY)&d.D.notna()]
    test = d[d.code==k].sort_values("i")
    rows=[]
    for a in test.itertuples():
        past=train[train.date.str[:4]<a.date[:4]]
        skips=int(past.D_act.eq("VETO").sum())
        p=(skips+1)/(len(past)+2)
        rows.append([k,a.key,a.i,len(past),skips,p])
    probs=np.array([r[-1] for r in rows])
    mask=np.array([np.random.default_rng(np.random.SeedSequence([44,int(k),j,1])).random(len(test))<probs
                   for j in range(N)])
    return rows,mask

def paths(m,r,rows,mask):
    # Split states only when the present decision differs. No forward look at other columns.
    v=np.full((m.end-m.first+2,N),np.nan)
    log=[]
    todo=[(Book("random",r),np.arange(N),0)]
    day=m.start
    for pos,row in enumerate([*rows,[m.k,"",m.end]]):
        k,key,stop=row[:3]
        nxt=[]
        for b,ids,group in todo:
            for i in range(day,stop+1):
                b.day(m,i)
                if i>=m.first-1:
                    v[i-m.first+1,ids]=b.state(m,i)[6]
            for o in b.orders:
                log.append([pos,group,*o])
            b.orders=[]
            if not key:
                continue
            for decision in (False,True):
                kept=ids[mask[ids,pos]==decision]
                if not len(kept):continue
                q=copy.deepcopy(b)
                status=authorize(q,m,stop,key,decision)
                if status!="SEND":
                    q.record(stop*48+47,status,reason=key)
                nxt.append((q,kept,int(kept[0])))
        todo=nxt
        day=stop+1
    assert np.isfinite(v).all() and v.min()>0
    # Check individual uncompressed streams including schedule and carry through each boundary.
    for j in [0,N-1]:
        book=Book("random",r)
        decisions={a[2]:(a[1],bool(b)) for a,b in zip(rows,mask[j])}
        for i in range(m.start,m.end+1):
            book.day(m,i)
            if i in decisions:
                key,skip=decisions[i]
                authorize(book,m,i,key,skip)
            if i>=m.first-1:
                assert abs(v[i-m.first+1,j]-book.state(m,i)[6])<1.e-6
    return v,log

def main():
    guard("historical")
    ms=universe()
    for mode in ["pool","raw"]:
        sub={k:m.mode(mode=="raw") for k,m in ms.items() if mode=="pool" or k in COVER}
        for scene in SCENES:
            home=PRIVATE/(mode+"_"+scene)
            d=read(home/"decisions.csv")
            mc=home/"mc";mc.mkdir(exist_ok=True)
            params=[];tapes={}
            for k,m in sub.items():
                rows,mask=plans(d,k,m.g)
                params.extend(rows);tapes[k]=mask
                v,orders=paths(m,Rules(scene),rows,mask)
                np.save(mc/(k+".npy"),v)
                save(mc/(k+".csv.gz"),orders,"step leader event t kind quantity px fee tax reason eligible_at")
            save(home/"rates.csv",params,"code key i prior veto p")
            np.savez_compressed(home/"draws.npz",**tapes)
            print(mode,scene,len(params),len(sub)*N,"paths",flush=True)

if __name__=="__main__":
    if len(sys.argv)!=1:raise SystemExit("Historical diagnostics only")
    main()

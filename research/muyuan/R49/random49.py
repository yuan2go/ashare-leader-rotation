"""Online three-size control. Reconstruct the B schedule before joining any scores."""
import copy
import pickle
from base49 import (N, MY, TMP, SCENES, ORDER, guard, np, pd, read, save,
                    Book, Rules, old, lock, universe, panel, plans)


def send(book,m,i,key,size):
    assert size in (0,25,50)
    result=old.authorize(book,m,i,key,skip=size==0,quarter=size==25)
    assert result==("VETO" if size==0 else "SEND"),(key,size,result)
    return result


def schedule(ms,scene,scores):
    rows=[]
    for k,m in ms.items():
        b=Book("B",Rules(scene))
        last=-1
        for i in range(m.start,m.end+1):
            b.day(m,i)
            if b.confirm(m,i)==2 and not b.e and i>=last:
                key=k+"b"+str(i)
                send(b,m,i,key,50)
                last=b.e.T
                rows.append([k,m.g,key,i,m.dates[i],scores.at[(k,i),"P_size"]])
    return pd.DataFrame(rows,columns="code group key i date P_size".split())


def simulate(m,r,rows,mask,h):
    v=np.full((m.end-m.first+2,N),np.nan)
    groups=[(Book("random",r),np.arange(N))]
    logs=[]
    day=m.start
    for pos,row in enumerate([*rows,[m.k,"",m.end]]):
        _,key,stop=row[:3]
        children=[]
        for b,ids in groups:
            for i in range(day,stop+1):
                # In adjusted units, an idle book with no cash flow only marks its units.
                if (not m.raw and i>=m.first-1 and not b.e and b.reserve<=1e-8 and
                        not b.fresh and not b.recv and b.wallet==0 and b.liability==0):
                    grid=b.q*m.c[i:stop+1]+b.reserve
                    v[i-m.first+1:stop-m.first+2,ids]=grid[:,None]
                    b.last=stop
                    break
                b.day(m,i)
                if i>=m.first-1:
                    v[i-m.first+1,ids]=b.state(m,i)[6]
            logs.extend([pos,int(ids[0]),*o] for o in b.orders)
            b.orders.clear()
            if not key:
                continue
            for s in (0,25,50):
                kept=ids[mask[ids,pos]==s]
                if not len(kept):
                    continue
                child=copy.deepcopy(b)
                send(child,m,stop,key,s)
                children.append((child,kept))
        if key:
            groups=children
        day=stop+1
    assert np.isfinite(v).all() and v.min()>0
    for j in (0,N-1):
        b=Book("random",r)
        decisions={a[2]:(a[1],s) for a,s in zip(rows,mask[j])}
        for i in range(m.start,m.end+1):
            b.day(m,i)
            if i in decisions:
                send(b,m,i,*decisions[i])
            if i>=m.first-1:
                assert abs(v[i-m.first+1,j]-b.state(m,i)[6])<1e-6
    np.save(h/(m.k+".npy"),v)
    save(h/(m.k+".csv.gz"),logs,"step leader "+ORDER)
    with (h/(m.k+".bin")).open("wb") as f:
        pickle.dump(groups,f)


def run(ms,mode,scene):
    h=TMP/(mode+"_"+scene)
    mc=h/"mc"
    mc.mkdir(parents=True,exist_ok=True)
    scores=read(TMP/(mode+"_scores.csv"),usecols=["code","i","P_size"]).set_index(["code","i"])
    e=schedule(ms,scene,scores)
    params=[]
    tapes={}
    for k,m in ms.items():
        rows,mask=plans(e,k,m.g)
        params.extend(rows)
        tapes[k]=mask
        simulate(m,Rules(scene),rows,mask,mc)
    save(h/"rates.csv",params,"code key i n0 n25 n50 p0 p25 p50")
    np.savez_compressed(h/"draws.npz",**tapes)
    print(mode,scene,len(e),len(ms)*N,flush=True)


if __name__=="__main__":
    guard(True)
    stocks=universe()
    for mode in ("pool","raw"):
        for scene in SCENES:
            run(panel(stocks,mode),mode,scene)

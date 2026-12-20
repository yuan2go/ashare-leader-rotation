"""The decision tape is written in chronological order on B. No outcomes are read by the policies."""
import copy
import pickle
from base48 import (CONFIG, guard, R47, OUT, TMP, ARMS, N, FIRST, MY, SCENES, CAL,
                    np, pd, json, read, save, Book, Rules, old, STATE, ORDER, clone,
                    lock, universe, panel, package, plans)
from touch47 import advance, price, pair
from fit47 import prefix, prepare, decision


def request(m, weights, r, e, t, op, slot, legal):
    assert r["t"] < 0 and e.key==r["key"] and slot>t
    r.update(t=t, phase="OPEN" if op else "CLOSE", legal=legal, slot=slot)
    if legal:
        x = prefix(m,r["i"],e.due,t,op)
        pred = decision(weights,m.g,r["date"],x)
        r.update(P=pred["P_act"], V=pred["V_act"], P_A=pred["P_A"], V_A=pred["V_A"])
        if r["P"] or r["V"]:
            r.update(review=t//48+1,route="PENDING_REVIEW")
    return False


def review(m, b, i, r):
    """Before b.day, using only the opening observation and the carried R0 state."""
    assert i==r["review"] and 48*i>r["t"]
    if not b.e or b.e.key!=r["key"] or b.pending is not None or not b.sold:
        r["route"]="R0_COMMITTED"
        return
    t = i*48
    if t+1 >= 48*b.e.T:
        r["route"]="TOO_LATE"
        return
    o = price(m,t,True)
    if not np.isfinite(o) or i in m.black or m.status.get(t) in ("HALT","UNKNOWN"):
        r["route"]="UNKNOWN_OPEN"
        return
    if o<=.97*b.basis:
        r["route"]="R0_OPEN"
        return
    confirmed = bool(o/price(m,b.e.due,True)>=1+CONFIG["barrier"]-1e-12)
    r.update(route="CONFIRMED" if confirmed else "BELOW", L=r["P"], Q=r["P"] and confirmed,
             QV=r["V"] and confirmed, delayed_slot=t+1+b.r.delay)


def step(b,m,i,r,a):
    if not r or not b.e:
        b.day(m,i)
        return
    assert b.e.key==r["key"]
    if a=="P":
        advance(b,m,i,lambda e,t,op,slot,legal: r["P"] and t==r["t"] and
                op==(r["phase"]=="OPEN") and slot==r["slot"])
        return
    if r["review"]==i and r[a]:
        assert b.sold and b.pending is None and 48*i+1+b.r.delay==r["delayed_slot"]
        b.commit(48*i,48*i+1,"overnight")
    b.day(m,i)


def label(m, source, e, r):
    base = pair(m,source,e)
    assert (base["t"],base["legal"],base["phase"])==(r["t"],r["legal"],r["phase"])
    row = dict(r, status=base["status"], timely=base["timely"], y=base["y"], K=base["K"],
               loss=base["loss"], matured=base["matured"], reason=base["reason"])
    books = {a:clone(source,e) for a in ["hold","B","P","L","Q","QV"]}
    for a,b in books.items():
        if a!="hold":
            b.submit(e)
    for i in range(r["i"]+1,min(m.end,e.T)+1):
        for a,b in books.items():
            if a in ("B","hold"):
                b.day(m,i)
            else:
                step(b,m,i,r,a)
    h, wait = books["hold"],books["B"]
    for a,b in books.items():
        if a=="hold":
            continue
        row[a+"_live"]=bool(b.e)
        row[a+"_unknown"]=b.unknown
        row[a+"_reason"]=b.reason
        good = base["matured"]>0 and not b.e and not b.unknown and h.q>0
        if not good:
            row["matured"]=-1
        av = b.state(m,min(e.T,m.end))[6]
        row[a+"_gain"]=(av-wait.state(m,e.T)[6])/e.N if good else np.nan
        row[a+"_dk"]=(b.q-wait.q)/h.q if good else np.nan
        row[a+"_extra"]=b.q-wait.q if good and m.raw else np.nan
        row[a+"_loss"]=max(0.,1-av/h.state(m,e.T)[6]) if good else np.nan
        if good and a!="B" and not r[a]:
            assert abs(row[a+"_gain"])<1e-12 and abs(row[a+"_dk"])<1e-12
    if row["matured"]>0:
        np.testing.assert_allclose([row["P_gain"],row["P_dk"]],
                                   [r["P"]*base["A"],r["P"]*base["dK"]],atol=1e-10)
    return row


def simulate(m,scene,weights):
    books = {a:Book(a,Rules(scene)) for a in ARMS}
    ref = books["B"]
    last = -1
    active = None
    ledger, pending, ignored = [], [], []
    for i in range(m.start,m.end+1):
        if active and active["review"]==i:
            review(m,ref,i,active)
        # Every request is made from the same B risk state. Response uses only the matching phase.
        advance(ref,m,i,lambda *args:request(m,weights,active,*args))
        for a,b in books.items():
            if a!="B":
                step(b,m,i,active,a)
        assert ref.confirm(m,i)==m.alert.get(i,0)
        if m.alert.get(i)==2:
            key=m.k+"b"+str(i)
            if ref.e or i<last:
                ignored.append([m.k,key,i,"BUSY" if ref.e else "LOCK"])
            else:
                e=lock(m,ref,i,key)
                last=e.T
                active=dict(code=m.k,group=m.g,key=key,i=i,date=CAL[i],due=e.due,end=e.T,
                            legal=False,t=-1,slot=-1,phase="NONE",review=-1,delayed_slot=-1,
                            P=False,V=False,L=False,Q=False,QV=False,P_A=np.nan,V_A=np.nan,route="NO_REQUEST")
                pending.append((clone(ref,e),e,active))
                for a in ARMS[1:]:
                    assert old.authorize(books[a],m,i,key)=="SEND"
        for a,b in books.items():
            ledger.append([m.k,a,i,*b.state(m,i)])
    return books,ledger,[label(m,*p) for p in pending],ignored


def replay(m,r,decisions,choose):
    b=Book("replay",r)
    active=None
    v=[]
    for i in range(m.start,m.end+1):
        step(b,m,i,active,choose(active) if active else "Q")
        if i in decisions:
            active=decisions[i]
            assert old.authorize(b,m,i,active["key"])=="SEND"
        if i>=m.first-1:
            v.append(b.state(m,i)[6])
    return b,np.array(v)


def bridge(m,r,d,books):
    def end(b):
        return np.array([b.state(m,m.end)[6],b.q,b.cash+b.wallet])
    enabled=set()
    start = prev = end(books["P"])
    rows=[]
    for e in d.values():
        if not e["P"]:
            continue
        enabled.add(e["key"])
        b,_=replay(m,r,d,lambda a:"Q" if a["key"] in enabled else "P")
        val=end(b)
        rows.append([m.k,e["key"],e["date"],e["route"],e["status"],e["timely"],*prev,*val,*(val-prev)])
        prev=val
    np.testing.assert_allclose(prev,end(books["Q"]),atol=1e-6,rtol=0)
    return rows


def random_paths(m,r,d,mask,h):
    # Keep indistinguishable paths together. Split only at today's actionable opening.
    groups=[(Book("random",r),np.arange(N))]
    v=np.full((m.end-m.first+2,N),np.nan)
    logs=[]
    current=None
    pos=-1
    for i in range(m.start,m.end+1):
        if current and current["review"]==i and current["L"]:
            children=[]
            for b,ids in groups:
                logs.extend([i,int(ids[0]),*o] for o in b.orders)
                b.orders.clear()
                for flag in (False,True):
                    child=ids[mask[ids,pos]==flag]
                    if not len(child):
                        continue
                    q=copy.deepcopy(b)
                    if flag:
                        assert q.sold and q.pending is None and q.e.key==current["key"]
                        q.commit(48*i,48*i+1,"overnight")
                    children.append((q,child))
            groups=children
        for b,ids in groups:
            b.day(m,i)
            if i in d:
                assert old.authorize(b,m,i,d[i]["key"])=="SEND"
            if i>=m.first-1:
                v[i-m.first+1,ids]=b.state(m,i)[6]
        if i in d:
            current=d[i]
            pos+=1
    for b,ids in groups:
        logs.extend([m.end+1,int(ids[0]),*o] for o in b.orders)
    assert pos+1==mask.shape[1] and np.isfinite(v).all() and v.min()>0
    for j in (0,N-1):
        enabled={a["key"] for z,a in enumerate(d.values()) if mask[j,z]}
        test={i:dict(e,random=e["L"] and e["key"] in enabled) for i,e in d.items()}
        _,vv=replay(m,r,test,lambda a:"random")
        np.testing.assert_allclose(vv,v[:,j],rtol=0,atol=1e-6)
    np.save(h/(m.k+".npy"),v)
    save(h/(m.k+".csv.gz"),logs,"until leader "+ORDER)
    with (h/(m.k+".bin")).open("wb") as f:
        pickle.dump(groups,f)


def run(ms,mode,scene,weights):
    h=TMP/(mode+"_"+scene)
    h.mkdir(exist_ok=True)
    mc=h/"mc"
    mc.mkdir(exist_ok=True)
    lines,obs,skip,orders,steps=[],[],[],[],[]
    tapes={}
    with (h/"final.bin").open("wb") as f:
        for k,m in ms.items():
            books,z,events,ignored=simulate(m,scene,weights)
            lines.extend(z)
            obs.extend(events)
            skip.extend(ignored)
            orders.extend([k,a,*o] for a,b in books.items() for o in b.orders)
            pickle.dump((k,books),f)
            tapes[k]={r["i"]:r for r in events}
            if scene=="base":
                steps.extend(bridge(m,Rules(scene),tapes[k],books))
    ledger=pd.DataFrame(lines,columns=("code arm i "+STATE).split())
    e=pd.DataFrame(obs)
    _,tab=package(R47/"report",mode,scene)
    ref=tab("events").set_index("key")
    assert set(ref.index)==set(e.key)
    ref=ref.loc[e.key].reset_index()
    for name in ("i","due","end","status","legal","t","phase","slot","P_act","V_act"):
        assert ref[name].equals(e[name.removesuffix("_act")]),name
    np.testing.assert_allclose(e.y,ref.y,equal_nan=True,atol=1e-10)
    peers=ledger[ledger.code!=MY].groupby(["i","arm"]).nav.sum().unstack()
    my=ledger[ledger.code==MY].groupby("arm").last()
    prev=read(R47/"report/accounts.csv")
    prev=prev[(prev.code==MY)&(prev["mode"]==mode)&(prev.scene==scene)].set_index("arm")
    for a in ("B","H_R","P"):
        np.testing.assert_allclose(peers[a],tab("basket")[a],rtol=0,atol=.001)
        assert abs(my.loc[a,"nav"]-prev.loc[a,"nav"])<.001
    assert ledger.external.eq(0).all() and ledger[["sale","fresh","reserve"]].min().min()>=0
    assert not ledger.duplicated(["code","arm","i"]).any()
    save(h/"ledger.csv.gz",ledger)
    save(h/"orders.csv.gz",orders,"code arm "+ORDER)
    save(h/"events.csv",e)
    save(h/"ignored.csv",skip,"code key i why")
    if scene=="base":
        save(OUT/(mode+"_bridge.csv"),steps,
             "code key date route status timely nav0 q0 cash0 nav1 q1 cash1 nav shares cash")
    params=[]
    draws={}
    for k,m in ms.items():
        rows,mask=plans(e,k,m.g)
        params.extend(rows)
        draws[k]=mask
        random_paths(m,Rules(scene),tapes[k],mask,mc)
    save(h/"rates.csv",params,"code key i prior confirmed p")
    np.savez_compressed(h/"draws.npz",**draws)
    print(mode,scene,len(ledger),len(orders),len(e),e.P.sum(),e.L.sum(),e.Q.sum(),e.QV.sum(),flush=True)


if __name__=="__main__":
    guard(True)
    ms=universe()
    for m in ms.values():
        prepare(m)
    for mode in ("pool","raw"):
        blobs,_=package(R47/"report",mode,"predictions")
        weights=json.loads(blobs["weights.json"])
        for scene in SCENES:
            run(panel(ms,mode),mode,scene,weights)

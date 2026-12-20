"""Common B clock, causal pre-sale sizing and independent, recursive portfolios."""
from dataclasses import replace
import pickle
from base49 import (guard, R48, R47, ARMS, MODELS, MY, SCENES, TMP, OUT, CAL, np, pd, read,
                    save, json, package, Book, Rules, lock, clone, STATE, ORDER, universe, panel)
from random49 import send
from touch47 import advance
from fit47 import prepare, prefix, decision


def repair(b,m,i,weights):
    def decide(e,t,op,slot,legal):
        if not legal:
            return False
        j=e.decision//48
        x=prefix(m,j,e.due,t,op)
        return decision(weights,m.g,CAL[j],x)["P_act"]
    advance(b,m,i,decide)


def local_outcomes(m,src,e,weights):
    # Every arm starts with the same FIFO half-lot. Quarter leaves half of that lot invested.
    books={a:clone(src,e) for a in ("H_R","B","Quarter","Repair")}
    for a in ("B","Repair"):
        books[a].submit(e)
    small=(e.q//200)*100 if m.raw else e.q/2
    if small>0:
        books["Quarter"].submit(replace(e,q=small,N=small*e.P))
    stop=min(m.end,e.T)
    for i in range(e.decision//48+1,stop+1):
        for a,b in books.items():
            if a=="Repair":
                repair(b,m,i,weights)
            else:
                b.day(m,i)
    h=books["H_R"]
    hv=h.state(m,stop)[6]
    row=dict(key=e.key)
    for a,b in books.items():
        zero=(not b.sold and b.reason in ("HALT","NO_FILL","DOWN","INVENTORY"))
        if e.T>m.end:
            status="PENDING_END"
        elif not e.N or b.unknown or (m.stale[e.T] and m.status.get(e.T*48)!="HALT"):
            status="UNKNOWN"
        elif e.T==m.end:
            status="AWAIT_MATURITY"
        elif b.e:
            status="OPEN"
        elif zero:
            status="ZERO"
        else:
            status="MATURE"
        ok=status in ("MATURE","ZERO")
        w=b.state(m,stop)[6]
        vals=dict(status=status,live=bool(b.e),unknown=b.unknown,reason=b.reason,
                  filled=b.sold>0,y=(w-hv)/e.N if ok else np.nan,
                  K=(b.q-h.q)/h.q if ok else np.nan,
                  loss=max(0.,1-w/hv) if ok else np.nan,
                  extra=b.q-h.q if ok and m.raw else np.nan)
        if status=="ZERO":
            assert w==hv and b.q==h.q
        row.update({a+"_"+k:v for k,v in vals.items()})
    row["matured"]=e.T+1 if np.isfinite(row["B_loss"]) else -1
    return row


def effects(t):
    d=t.copy()
    for a in [*MODELS,"P25"]:
        s=d[a+"_size"]
        assert s.isin([0,25,50]).all()
        for name in ("y","K","loss","extra"):
            d[a+"_"+name]=np.select([s==50,s==25],[d["B_"+name],d["Quarter_"+name]],
                                     d["H_R_"+name]).astype(float)
    return d


def run_one(m,scene,scores,weights):
    books={a:Book(a,Rules(scene)) for a in ARMS}
    ledger,events,ignored,points=[],[],[],[]
    last=-1
    for i in range(m.start,m.end+1):
        for a,b in books.items():
            if a=="Repair":
                repair(b,m,i,weights)
            else:
                b.day(m,i)
        b=books["B"]
        flag=b.confirm(m,i)
        assert flag==m.alert.get(i,0)
        if flag==2:
            key=m.k+"b"+str(i)
            if b.e or i<last:
                ignored.append([m.k,key,i,"BUSY" if b.e else "LOCK"])
            else:
                score=scores[m.k,i]
                assert score["date"]==CAL[i] and score["event"]==m.k+"s"+str(i)
                e=lock(m,b,i,key)
                points.append((clone(b,e),e))
                last=e.T
                row=dict(score,code=m.k,i=i,key=key,due=e.due,end=e.T,
                         B_size=50,Quarter_size=25,H_R_size=0,Repair_size=50)
                for a in ARMS[1:]:
                    send(books[a],m,i,key,int(row[a+"_size"]))
                events.append(row)
        for a,b in books.items():
            ledger.append([m.k,a,i,*b.state(m,i)])
    # No forward outcomes are evaluated during policy selection or account updates.
    labels=[local_outcomes(m,src,e,weights) for src,e in points]
    return books,ledger,events,labels,ignored


def bridge(m,z,books):
    def state(b):
        return np.array([b.state(m,m.end)[6],b.q,b.cash+b.wallet])
    decisions={r.i:(r.key,50) for r in z.itertuples()}
    previous=state(books["B"])
    steps=[]
    for r in z[z.P_size!=50].sort_values("i").itertuples():
        decisions[r.i]=(r.key,r.P_size)
        b=Book("bridge",Rules())
        for i in range(m.start,m.end+1):
            b.day(m,i)
            if i in decisions:
                send(b,m,i,*decisions[i])
        now=state(b)
        steps.append([m.k,r.key,r.date,r.P_size,r.B_status,r.B_loss,r.B_y,
                      *previous,*now,*(now-previous)])
        previous=now
    np.testing.assert_allclose(previous,state(books["P"]),rtol=0,atol=1e-6)
    return steps


def run(ms,mode,scene,weights,scores):
    h=TMP/(mode+"_"+scene)
    h.mkdir(exist_ok=True)
    records,orders,points,labels,ignored,steps=[],[],[],[],[],[]
    with (h/"final.bin").open("wb") as f:
        for k,m in ms.items():
            books,lines,events,target,skip=run_one(m,scene,scores,weights)
            pickle.dump((k,books),f)
            records.extend(lines)
            orders.extend([k,a,*o] for a,b in books.items() for o in b.orders)
            points.extend(events)
            labels.extend(target)
            ignored.extend(skip)
            if scene=="base":
                z=pd.DataFrame(events).merge(pd.DataFrame(target),on="key",validate="one_to_one")
                steps.extend(bridge(m,z,books))
    e=effects(pd.DataFrame(points).merge(pd.DataFrame(labels),on="key",validate="one_to_one"))
    l=pd.DataFrame(records,columns=("code arm i "+STATE).split())
    assert not l.duplicated(["code","arm","i"]).any()
    assert l.external.eq(0).all() and l[["sale","reserve","fresh"]].min().min()>=0
    _,prev=package(R48/"report",mode,scene)
    old=prev("events").set_index("key")
    assert set(e.key)==set(old.index)
    old=old.loc[e.key]
    assert old.status.tolist()==e.B_status.tolist()
    assert old.due.tolist()==e.due.tolist() and old.end.tolist()==e.end.tolist()
    ix=e.matured>0
    for col in ("y","K","loss"):
        np.testing.assert_allclose(e.loc[ix,"B_"+col],old[col].values[ix],atol=1e-10)
    # R48 only scored Repair when the reference was complete. Keep its independent
    # close status even if B is OPEN, but compare paired losses on R48's clock.
    assert e.Repair_live.tolist()==old.P_live.tolist()
    assert e.Repair_unknown.tolist()==old.P_unknown.tolist()
    assert e.Repair_reason.fillna("").tolist()==old.P_reason.fillna("").tolist()
    np.testing.assert_allclose(e.Repair_loss.where(ix),old.P_loss,equal_nan=True,atol=1e-10)
    peers=l[l.code!=MY].groupby(["i","arm"]).nav.sum().unstack()
    final=l.groupby(["code","arm"]).last()
    basket=prev("basket")
    for name,oldname in [("B","B"),("H_R","H_R"),("Repair","P")]:
        np.testing.assert_allclose(peers[name],basket[oldname],atol=.001,rtol=0)
    for prevround,arms in [("R44",{"Quarter":"quarter"}),("R48",{"H_R":"H_R","B":"B","Repair":"P"})]:
        a=read(R48.parent/prevround/"report/accounts.csv")
        a=a[(a["mode"]==mode)&(a.scene==scene)]
        for arm,oldname in arms.items():
            totals=a[a.arm==oldname].set_index("code")
            new=final.xs(arm,level="arm").loc[totals.index]
            np.testing.assert_allclose(new.nav,totals.nav,atol=.001,rtol=0)
            np.testing.assert_allclose(new.shares,totals["units" if prevround=="R44" else "shares"],atol=.00001)
    save(h/"ledger.csv.gz",l)
    save(h/"orders.csv.gz",orders,"code arm "+ORDER)
    save(h/"events.csv",e)
    save(h/"ignored.csv",ignored,"code key i why")
    if scene=="base":
        save(OUT/(mode+"_bridge.csv"),steps,
             "code key date size status loss y nav0 q0 cash0 nav1 q1 cash1 nav shares cash")
        save(OUT/(mode+"_muyuan.csv"),e[e.code==MY])
    print(mode,scene,len(l),len(orders),len(e),e.P_size.value_counts().to_dict(),flush=True)


if __name__=="__main__":
    guard(True)
    stocks=universe()
    for m in stocks.values():
        prepare(m)
    for mode in ("pool","raw"):
        weights=json.loads(package(R47/"report",mode,"predictions")[0]["weights.json"])
        scores=read(TMP/(mode+"_scores.csv")).set_index(["code","i"]).to_dict("index")
        for scene in SCENES:
            run(panel(stocks,mode),mode,scene,weights,scores)

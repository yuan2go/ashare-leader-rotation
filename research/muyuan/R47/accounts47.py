"""Same B sales, live prefix callbacks, paired labels only after replay."""
from base47 import (old,ARMS,TRADERS,MY,OUT,R46,TMP,Rules,Book,STATE,ORDER,N,
                    np,pd,save,read,universe,panel,SCENES,lock,clone,check,archive,json)
from fit47 import prepare,prefix,decision,pattern
from touch47 import advance,pair
import pickle,copy

def simulate(m,scene,weights):
    books={a:Book(a,Rules(scene)) for a in ARMS}
    rows,choices,points,ignored=[],{},[],[]
    seen={a:{} for a in ARMS[2:]}
    def decide(a,e,t,op,slot,legal):
        seen[a][e.key]=(t,op,slot,legal)
        row=choices[e.key]
        if a=="Always":
            row.update(t=t,phase="OPEN" if op else "CLOSE",slot=slot,legal=legal)
            if legal:
                x=prefix(m,row["i"],e.due,t,op)
                row.update(pattern=pattern(x),**decision(weights,m.g,row["date"],x),Always_act=True)
        else:assert seen[a][e.key]==seen["Always"][e.key]
        return row[a+"_act"]
    last=-1
    for i in range(m.start,m.end+1):
        for a,b in books.items():
            if a in seen:advance(b,m,i,lambda *v:decide(a,*v))
            else:b.day(m,i)
        ref=books["B"]
        flag=ref.confirm(m,i)
        assert flag==m.alert.get(i,0)
        if flag==2:
            key=m.k+"b"+str(i)
            if ref.e or i<last:
                ignored.append([m.k,key,i,"BUSY" if ref.e else "LOCK"])
            else:
                e=lock(m,ref,i,key)
                points.append((e,clone(ref,e)))
                last=e.T
                for a in ARMS[1:]:assert old.authorize(books[a],m,i,key)=="SEND"
                choices[key]=dict(code=m.k,group=m.g,key=key,i=i,date=m.dates[i],due=e.due,end=e.T,
                                  t=-1,phase="NONE",slot=-1,legal=False,**{a+"_act":False for a in seen})
        for a,b in books.items():rows.append([m.k,a,i,*b.state(m,i)])
    assert all(z==seen["Always"] for z in seen.values())
    return rows,list(choices.values()),points,ignored,books

def replay(ms,mode,scene,weights):
    home=TMP/(mode+"_"+scene)
    home.mkdir(exist_ok=True)
    ledger,dec,labels,orders,ignored=[],[],[],[],[]
    with (home/"final.bin").open("wb") as out:
        for k,m in ms.items():
            l,d,p,f,books=simulate(m,scene,weights)
            ledger.extend(l);dec.extend(d);ignored.extend(f)
            orders.extend([k,a,*o] for a,b in books.items() for o in b.orders)
            labels.extend(pair(m,b,e) for e,b in p)
            pickle.dump((k,books),out)
    z=pd.DataFrame(ledger,columns=("code arm i "+STATE).split())
    d=pd.DataFrame(dec)
    obs=pd.DataFrame(labels).rename(columns={"event":"key"})
    data=d.merge(obs,on=["key","legal","t","slot","phase"],validate="one_to_one")
    ref=archive(mode,scene,"events.csv").set_index("key")
    assert set(ref.index)==set(d.key) and len(data)==len(d)
    ref=ref.loc[d.key].reset_index()
    for c in ("y","loss","K"):
        np.testing.assert_allclose(data[c],ref[c],atol=1e-10,equal_nan=True)
    for c in ("status","filled","live","end","due"):assert data[c].equals(ref[c])
    oldnav=archive(mode,scene,"basket.csv")
    peers=z[z.code!=MY].groupby(["i","arm"]).nav.sum().unstack()
    my=z[z.code==MY].groupby("arm").last()
    prev=read(R46/"report/accounts.csv")
    prev=prev[(prev.code==MY)&(prev["mode"]==mode)&(prev.scene==scene)].set_index("arm")
    for a in ("B","H_R"):
        np.testing.assert_allclose(peers[a],oldnav[a],atol=.001,rtol=0)
        assert abs(my.loc[a,"nav"]-prev.loc[a,"nav"])<.001
    assert not z.external.ne(0).any() and z[["sale","fresh","reserve"]].min().min()>=0
    save(home/"ledger.csv.gz",z)
    save(home/"orders.csv.gz",orders,"code arm "+ORDER)
    save(home/"ignored.csv",ignored,"code key i why")
    save(home/"decisions.csv",d)
    save(home/"events.csv",data)
    print(mode,scene,len(z),"rows",len(d),"intents",d.legal.sum(),"legal",d.P_act.sum(),"P",flush=True)

def plans(d,k,g):
    train=d[(d.group!=g)&(d.code!=MY)&d.legal]
    rows=[]
    for a in d[d.code==k].sort_values("i").itertuples():
        past=train[train.date.str[:4]<a.date[:4]]
        acts=int(past.P_act.sum())
        rows.append([k,a.key,a.i,len(past),acts,(acts+1)/(len(past)+2)])
    probs=np.array([r[-1] for r in rows])
    mask=np.array([np.random.default_rng(np.random.SeedSequence([47,int(k),j,1])).random(len(rows))<probs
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
                advance(b,m,i,lambda *args:b.early47) if b.e else b.day(m,i)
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
                q.early47=decision
                assert old.authorize(q,m,stop,key)=="SEND"
                nxt.append((q,kept,int(kept[0])))
        todo=nxt
        day=stop+1
    assert np.isfinite(v).all() and v.min()>0
    # Check individual uncompressed streams including schedule and carry through each boundary.
    for j in [0,N-1]:
        book=Book("random",r)
        decisions={a[2]:(a[1],bool(b)) for a,b in zip(rows,mask[j])}
        for i in range(m.start,m.end+1):
            advance(book,m,i,lambda *args:book.early47) if book.e else book.day(m,i)
            if i in decisions:
                key,skip=decisions[i]
                book.early47=skip
                assert old.authorize(book,m,i,key)=="SEND"
            if i>=m.first-1:
                assert abs(v[i-m.first+1,j]-book.state(m,i)[6])<1.e-6
    return v,log

def random_replay(ms,mode,scene):
    h=TMP/(mode+"_"+scene)
    d=read(h/"decisions.csv")
    mc=h/"mc";mc.mkdir(exist_ok=True)
    params=[];tapes={}
    for k,m in ms.items():
        rows,mask=plans(d,k,m.g)
        params.extend(rows);tapes[k]=mask
        v,orders=paths(m,Rules(scene),rows,mask)
        np.save(mc/(k+".npy"),v)
        save(mc/(k+".csv.gz"),orders,"step leader "+ORDER)
    save(h/"rates.csv",params,"code key i prior early p")
    np.savez_compressed(h/"draws.npz",**tapes)
    print(mode,scene,len(ms)*N,"controls",flush=True)

if __name__=="__main__":
    check()
    ms=universe()
    for m in ms.values():prepare(m)
    for run in ("accounts","random"):
        for mode in ("pool","raw"):
            sub=panel(ms,mode)
            rule=json.loads((TMP/(mode+"_weights.json")).read_text())
            for scene in SCENES:
                if run=="accounts":replay(sub,mode,scene,rule)
                else:random_replay(sub,mode,scene)

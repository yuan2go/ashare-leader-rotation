"""Replay only fixed decisions. No targets or eventual fills enter the authorization logic."""
from base46 import (old,ARMS,TRADERS,MY,OUT,R45,TMP,Rules,Book,STATE,ORDER,N,
                    np,pd,save,read,universe,panel,SCENES,lock,clone,check,archive)
from paths46 import FIELDS,outcome
from control import paths
import pickle

def simulate(m,scene,rule,prior):
    books={a:Book(a,Rules(scene)) for a in ARMS}
    rows,choices,points,ignored=[],[],[],[]
    last=-1
    for i in range(m.start,m.end+1):
        for b in books.values():b.day(m,i)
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
                skip={**prior[key],**rule[m.k,i]}
                act=[old.authorize(books[a],m,i,key,skip.get(a,False),False) for a in ARMS[1:]]
                choices.append([m.k,m.g,key,i,m.dates[i],e.due,e.T,*act])
        for a,b in books.items():rows.append([m.k,a,i,*b.state(m,i)])
    return rows,choices,points,ignored,books

def replay(ms,mode,scene,rule):
    home=TMP/(mode+"_"+scene)
    home.mkdir(exist_ok=True)
    prior=archive(mode,scene,"events.csv",["key","R44_act","D_act"]).set_index("key")
    prior=prior.rename(columns={"R44_act":"R44","D_act":"R45"}).eq("VETO").to_dict("index")
    ledger,dec,labels,orders,ignored=[],[],[],[],[]
    with (home/"final.bin").open("wb") as out:
        for k,m in ms.items():
            l,d,p,f,books=simulate(m,scene,rule,prior)
            ledger.extend(l);dec.extend(d);ignored.extend(f)
            orders.extend([k,a,*o] for a,b in books.items() for o in b.orders)
            labels.extend(outcome(m,b,e) for e,b in p)
            pickle.dump((k,books),out)
    z=pd.DataFrame(ledger,columns=("code arm i "+STATE).split())
    actions=[a+"_act" for a in ARMS[1:]]
    d=pd.DataFrame(dec,columns=["code","group","key","i","date","due","end",*actions])
    obs=pd.DataFrame(labels,columns=["key",*FIELDS[1:]])
    data=d.merge(obs,on="key",validate="one_to_one")
    ref=archive(mode,scene,"events.csv").set_index("key")
    assert set(ref.index)==set(d.key) and not d[actions].eq("BUSY").any().any()
    ref=ref.loc[d.key].reset_index()
    for c in ("y","loss"):
        np.testing.assert_allclose(data[c],ref[c],atol=1e-10,equal_nan=True)
    for c in ("status","filled","live","end","due","B_act","R44_act"):assert data[c].equals(ref[c])
    assert data.R45_act.equals(ref.D_act)
    oldnav=archive(mode,scene,"basket.csv")
    peers=z[z.code!=MY].groupby(["i","arm"]).nav.sum().unstack()
    my=z[z.code==MY].groupby("arm").last()
    prev=read(R45/"report/accounts.csv")
    prev=prev[(prev.code==MY)&(prev["mode"]==mode)&(prev.scene==scene)].set_index("arm")
    for x in ("B","H_R","R44","R45"):
        y="D" if x=="R45" else x
        np.testing.assert_allclose(peers[x],oldnav[y],atol=.001,rtol=0)
        assert abs(my.loc[x,"nav"]-prev.loc[y,"nav"])<.001
    assert not z.external.ne(0).any() and z[["sale","fresh","reserve"]].min().min()>=0
    save(home/"ledger.csv.gz",z)
    save(home/"orders.csv.gz",orders,"code arm "+ORDER)
    save(home/"ignored.csv",ignored,"code key i why")
    save(home/"decisions.csv",d)
    save(home/"events.csv",data)
    print(mode,scene,len(z),"rows",len(d),"intents",d.V_act.eq("VETO").sum(),"vetoes",flush=True)

def plans(d,k,g):
    train=d[(d.group!=g)&(d.code!=MY)]
    rows=[]
    for a in d[d.code==k].sort_values("i").itertuples():
        past=train[train.date.str[:4]<a.date[:4]]
        skips=int(past.V_act.eq("VETO").sum())
        rows.append([k,a.key,a.i,len(past),skips,(skips+1)/(len(past)+5)])
    probs=np.array([r[-1] for r in rows])
    mask=np.array([np.random.default_rng(np.random.SeedSequence([46,int(k),j,1])).random(len(rows))<probs
                   for j in range(N)])
    return rows,mask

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
    save(h/"rates.csv",params,"code key i prior veto p")
    np.savez_compressed(h/"draws.npz",**tapes)
    print(mode,scene,len(ms)*N,"controls",flush=True)

if __name__=="__main__":
    check()
    ms=universe()
    for run in ("accounts","random"):
        for mode in ("pool","raw"):
            sub=panel(ms,mode)
            rule=read(TMP/(mode+"_choices.csv")).set_index(["code","i"])[TRADERS].to_dict("index")
            for scene in SCENES:
                if run=="accounts":replay(sub,mode,scene,rule)
                else:random_replay(sub,mode,scene)

"""Historical only. Never writes outside private scratch and research/muyuan/R43/report."""
from heads import *
import pickle,sys,os
def play(m,r,heads,pack=None,stop=None):
    if pack is None:
        books={a:Book(a,r) for a in ARMS}
        for a in SETS:books[a].preds=[]
        rows=[];events=[];skip=[];locked=-1;start=m.start;points=[]
    else:
        books,rows,events,skip,locked,start,points,identity=pack
        assert identity==(m.identity,m.raw,r.scene,hashlib.sha256(pickle.dumps(heads.params)).hexdigest())
    def predictor(arm):
        if arm in SETS:return lambda m,t,s:heads.predict(m,t,s,arm)
    for i in range(start,(m.end if stop is None else stop)+1):
        for a,b in books.items():
            b.day(m,i,predictor(a))
        f=books[REF].confirm(m,i)
        assert f==m.alert.get(i,0)
        if f==2:
            key=m.k+'b'+str(i)
            common=not books[REF].e and i>=locked
            for a,b in books.items():
                if a in ('V00','H_R'):continue
                controlled=a not in ('B_N','B_R_native')
                if (controlled and not common) or b.e:
                    skip.append([m.k,key,i,a,'pending' if b.e else 'reference_lock']);continue
                e=lock(m,b,i,key)
                # Keep scoring clones separate from live state; defer computation until after playback.
                points.append((a,e,clone(b,e)))
                b.submit(e)
            if common:locked=e.T
        for a,b in books.items():rows.append([m.k,a,i,*b.state(m,i)])
    if stop is not None:
        return (books,rows,events,skip,locked,stop+1,points,
          (m.identity,m.raw,r.scene,hashlib.sha256(pickle.dumps(heads.params)).hexdigest()))
    for a,e,b in points:
        u,H,W,y,status=local(m,b,e,predictor(a),arm=a)
        v,_,Z,y0,_=local(m,b,e)
        gain=(y-y0)*e.N
        L=max(0.,(H-W)/H) if isfinite(y) else np.nan
        at=[z[1] for z in u.orders if z[2]=='cover']
        events.append([m.k,m.g,a,e.key,e.decision,e.q,e.P,e.N,e.due,e.T,u.sold,u.price,u.first,
                       u.reason,at[-1] if at else -1,status,int(bool(u.e)),H,W,Z,y,L,u.maxup,
                       gain,max(gain,0),max(-gain,0),y*e.N/(u.price*u.sold) if u.sold else np.nan,
                       y*e.N/m.c[e.T] if isfinite(y) else np.nan])
    return (rows,events,skip,[[m.k,a,*o] for a,b in books.items() for o in b.orders],
            [[m.k,a,*p] for a in SETS for p in books[a].preds],books)
EVENT='code group arm event decision q P N due T sold sale_px trigger reason covered status still_open hold wealth static y L maxup net avoided forgone filled_y eq'
COLS=['code arm i '+STATE,EVENT,'code event i arm reason','code arm '+ORDER,'code arm event t prediction']
def run(ms,r,mode):
    home=PRIV/(mode+'_'+r.scene);home.mkdir(exist_ok=True)
    logs=[];labels=label_table(ms,r,logs)
    save(home/'cf_orders.csv.gz',logs,'task code key '+ORDER)
    heads=Heads();heads.fit(ms,labels)
    dump(home/'weights.json',heads.params)
    save(home/'fits.csv',heads.info,'task year group events span cut last_matured test_rows supported')
    for task,(df,x) in labels.items():
        save(home/(task+'.csv.gz'),df);np.save(home/(task+'.npy'),x)
    batch=[[] for a in COLS]
    with open(home/'final.bin','wb') as f:
        for m in ms.values():
            res=play(m,r,heads)
            for rows,tape in zip(batch,res[:-1]):rows.extend(tape)
            pickle.dump((m.k,res[-1]),f)
    for name,rows,cols in zip(['ledger','events','skip','orders','decisions'],batch,COLS):
        save(home/(name+'.csv.gz'),rows,cols)
    if mode=='pool' and r.scene=='base':
        with open(PRIV/'historical.bin','wb') as f:pickle.dump(heads,f)
    print(mode,r.scene,'sell,repair',[(len(d),int(d.y.notna().sum())) for d,x in labels.values()],
        'tape lengths',list(map(len,batch)),flush=True)
if __name__=='__main__':
    from admission import guard
    guard("historical")
    if any(a not in SCENES for a in sys.argv[1:]): raise SystemExit("historical scenes only")
    ms=universe()
    save(PUB/'coverage.csv',[[m.k,m.g,m.dates[m.start],m.dates[m.end],m.end-m.start+1,
        m.stale[m.start:m.end+1].sum(),m.dates[m.min0],m.nbars,len(m.black),len(m.actions),len(m.missing_actions),m.k in COVER,m.identity] for m in ms.values()],
        'code group start end sessions missing_daily minute_first bars quarantined corporate mismatch raw_conditional input_id')
    dump(PUB/'feature_schema.json',{t:{a:names(t,a) for a in SETS} for t in TASKS})
    for mode in ('pool','raw'):
        sub={k:m.mode(mode=='raw') for k,m in ms.items() if mode=='pool' or k in COVER}
        for sc in sys.argv[1:] or SCENES:run(sub,Rules(sc),mode)

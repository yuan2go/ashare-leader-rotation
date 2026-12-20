"""Fixed annual fits. The only runtime inputs are decision time and the observed prefix."""
from base47 import (MY,FIRST,CAL,OUT,TMP,TRADERS,read,save,dump,check,np,pd,
                    Transform,ridge,logistic,sigmoid,universe,panel)
from fit46 import signal,avg,ratio
from touch47 import price
S="sigma20 remaining excess opening".split()
P=S+" time_per_pt overnight balance direction last6 concentration streak depth duration lag recovered carry3 lag3 lag_change down3".split()
V=P+" vol_down heavy_pos vol6 volume3 heavy_carry".split()
COLS={"S":S,"P":P,"V":V}
def prepare(m):
    a=signal(m)
    r=m.mc/m.mo-1.
    r[list(m.black)]=np.nan
    down=(r<0)
    a["down3"]=avg(down.mean(1)-ratio((abs(r)*down).sum(1),abs(r).sum(1)),3)
    a["volume3"]=a.absorb3-a.down3
    m.pre47=a.to_dict("records")
    v=np.full_like(m.mc,np.nan)
    with np.load("r34/"+m.k+".npz") as tape:
        v[[m.idx[s] for s in tape["dt"]]]=tape["v"]
    v[list(m.black)]=np.nan
    m.u47=v/np.maximum(1.,pd.DataFrame(v).shift().rolling(20).median().to_numpy())

def prefix(m,i,due,t,op):
    anchor=price(m,due,True)
    ret=price(m,t,op)/anchor-1
    assert t>=due and ret>=.03-2e-12
    start=due//48
    stop=t+int(not op)
    x=m.pre47[i]
    # Include every observed daily opening jump, but no close/volume from an uncompleted bar.
    y=[anchor];ticks=[0];overnight=0.
    for d in range(start,t//48+1):
        if d!=start:
            o=price(m,d*48,True)
            overnight+=o-y[-1]
            y.append(o);ticks.append(d*48-due)
        j=max(0,due-d*48);k=min(48,stop-d*48)
        y.extend(m.close[d,j:k]*m.mult[d]);ticks.extend(range(d*48+j-due+1,d*48+k-due+1))
    y=np.asarray(y);ticks=np.asarray(ticks)
    r=(m.mc.ravel()[due:stop]/m.mo.ravel()[due:stop]-1)
    u=m.u47.ravel()[due:stop]
    assert len(r)>0
    positive=r>0
    n=len(r);run=longest=0
    for flag in positive:
        run=run+1 if flag else 0
        longest=max(run,longest)
    dd=1-y/np.maximum.accumulate(y)
    bottom=dd.argmax();top=y[:bottom+1].argmax()
    recover=np.flatnonzero(y[bottom:]>=y[top])
    lag=ticks[bottom+recover[0]]-ticks[bottom] if len(recover) else ticks[-1]-ticks[bottom]
    # The 6-bar window uses bar returns, overnight jumps have their own column.
    out=[x["sigma20"],(48*(start+5)-stop)/240,ret-.03,int(op),
         n/(100*ret),overnight/(anchor*ret),np.sign(r).mean(),np.diff(y).sum()/abs(np.diff(y)).sum(),
         np.prod(1.+r[-6:])-1,r.max()/r[positive].sum() if positive.any() else np.nan,
         longest/n,dd[bottom],ticks[bottom]-ticks[top],lag,int(bool(len(recover))),
         x["carry3"],x["lag3"],x["lag_change"],x["down3"],
         u[r<0].sum()/u.sum()-(r<0).mean() if u.sum()>0 else np.nan,
         ((u>=1.5)&positive).mean() if np.isfinite(u).all() else np.nan,
         u[-6:].mean(),x["volume3"],x["heavy_carry"]]
    return np.array(out,float)

def fit(x,t):
    tr=Transform(x);z=tr.apply(x)
    return dict(scale={k:v.tolist() for k,v in vars(tr).items()},
                A=ridge(z,t.A.to_numpy()).tolist(),K=ridge(z,t.dK.to_numpy()).tolist(),
                favorable=logistic(z,(t.A>0).to_numpy(float)).tolist(),
                fall=logistic(z,t.timely.to_numpy()).tolist())

def predict(md,x):
    tr=Transform.__new__(Transform)
    for k,v in md["scale"].items():setattr(tr,k,np.asarray(v))
    z=np.c_[np.ones(len(x)),tr.apply(x)]
    def prob(w):return sigmoid(z@w) if len(w)>1 else np.full(len(x),w[0])
    return np.column_stack([z@md["A"],z@md["K"],prob(md["favorable"]),prob(md["fall"])])

def decision(weights,g,date,x):
    out={}
    for a in TRADERS:
        md=weights.get(f"{date[:4]}-{g}-{a}")
        p=predict(md,x[None,:len(COLS[a])])[0] if md else np.full(4,np.nan)
        out.update(zip([a+"_"+v for v in ("A","K","fav","fall")],p))
        out[a+"_act"]=bool(p[0]>.001)
    return out

def process(ms,mode):
    t=read(TMP/(mode+"_targets.csv"))
    t=t[t.legal].reset_index(drop=True)
    x=np.stack([prefix(ms[r.code],r.i,(r.i+1)*48,r.t,r.phase=="OPEN") for r in t.itertuples()])
    save(TMP/(mode+"_features.csv.gz"),pd.DataFrame(x,columns=V))
    weights={};fits=[]
    for year in range(2023,2027):
        cut=np.searchsorted(CAL,str(year))
        for g in sorted(t.group.unique()):
            tr=t.code.ne(MY)&t.group.ne(g)&t.matured.gt(0)&t.matured.lt(cut)
            train=t[tr]
            span=train.i.max()-train.i.min()+1
            ok=len(train)>=60 and span>=252
            fits.append([year,g,cut,train.matured.max(),len(train),span,(train.A>0).sum(),train.timely.sum(),ok])
            if not ok:continue
            for a in TRADERS:
                weights[f"{year}-{g}-{a}"]=fit(x[tr,:len(COLS[a])],train)
    pred=[]
    for j,r in t[t.i>=FIRST].iterrows():
        pred.append(dict(event=r.event,pattern=pattern(x[j]),**decision(weights,r.group,r.date,x[j])))
    save(TMP/(mode+"_forecast.csv.gz"),pd.DataFrame(pred))
    dump(TMP/(mode+"_weights.json"),weights)
    save(OUT/(mode+"_fits.csv"),fits,"year group cut latest n span favorable fall ready")
    print(mode,len(weights),"models",len(pred),"observations",flush=True)
    if mode=="raw":
        d=read(TMP/"dates.csv")
        rows=[]
        for r in d.itertuples():
            if r.legal:
                u=prefix(ms[MY],r.i,(r.i+1)*48,r.t,r.phase=="OPEN")
                rows.append(dict(event=r.event,**decision(weights,r.group,r.date,u)))
        save(OUT/"dates.csv",d.merge(pd.DataFrame(rows),how="left",on="event"))

def pattern(x):
    c=x[V.index("concentration")]
    return "NO_POS" if not np.isfinite(c) else "SINGLE" if c>=.5 else "SPREAD"

if __name__=="__main__":
    check()
    ms=universe()
    for m in ms.values():prepare(m)
    dump(OUT/"schema.json",COLS)
    for mode in ["pool","raw"]:process(panel(ms,mode),mode)

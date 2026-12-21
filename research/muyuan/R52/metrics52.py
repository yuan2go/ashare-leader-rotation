"""Public day-clustered tests for volume-price and participation proxies."""
import numpy as np
import pandas as pd
from factors52 import D,START,STOP,H,TASKS,MODELS,CAL,MY,OUT,SRC,read,save,guard
from evaluate50 import holm,auc

RULES = [("H1","U","X","B"),("H2","FP","X","B"),("H3","RK","X","B"),
         ("H4","U","M","D"),("H5","U","X","M")]
SIGNALS = ["control","candidate","persistent","other","pushUp","pushDown","stall",
           "absorb","held","high","highPressure","highOther","low","lowPressure","lowOther"]
TARGETS = TASKS+["recovery","safe_days"]


def enrich(t):
    a = t.copy()
    ok = a.status=="OK"
    a["other"] = (a.control==1)&(a.candidate==0)
    a["pushUp"],a["pushDown"] = a.push==1,a.push==-1
    for k,s in [("high",1),("low",-1)]:
        a[k] = a.breakout==s
        a[k+"Pressure"] = a[k]&(a.candidate==1)
        a[k+"Other"] = a[k]&(a.candidate==0)
    for k in SIGNALS:
        v = ok&a[k].eq(1)
        a[k] = v.astype(int)
        a[k+"_first"] = (v&(~v.shift(fill_value=False)|a.code.ne(a.code.shift()))).astype(int)
        spacing = np.zeros(len(t),int)
        for _,g in a[v].groupby("code"):
            prev = -10
            for j,i in zip(g.index,g.i):
                if i-prev>=10:
                    spacing[j] = 1
                    prev = i
        a[k+"_spaced"] = spacing
    return a


def draws(daily,b):
    n = len(daily)
    pref = np.vstack([np.zeros(daily.shape[1]),np.tile(daily,(2,1)).cumsum(0)])
    starts = np.random.default_rng(D["seed"]).integers(n,size=(D["bootstrap"],(n+b-1)//b))
    ends = starts+np.minimum(b,n-np.arange(starts.shape[1])*b)
    sums = (pref[ends]-pref[starts]).sum(1)
    check = np.concatenate([np.arange(i,j)%n for i,j in zip(starts[0],ends[0])])
    assert len(check)==n and np.allclose(sums[0],daily[check].sum(0))
    return np.vstack([daily.sum(0),sums])


def ci(v):
    delta = v[1:]-v[0]
    return v[0]-np.quantile(delta,[.975,.025])


def cluster(t):
    n = STOP+1-START
    x = [np.ones(len(t))]
    for k in TASKS:
        x.extend((t[k+"_"+m].values-t[k].values)**2 for m in MODELS)
    daily = np.zeros((n,len(x)))
    np.add.at(daily,t.i.to_numpy()-START,np.column_stack(x))
    rows,details = [],[]
    for b in D["blocks"]:
        sums = draws(daily,b)
        def loss(k,m):
            return sums[:,1+TASKS.index(k)*len(MODELS)+MODELS.index(m)]/sums[:,0]
        group = []
        for name,tasks,m,ref in RULES:
            pv = []
            support = t.i.nunique()>=500
            for k in tasks:
                y = t[k]
                support &= min(y.sum(),len(y)-y.sum())>=100
                base,new = loss(k,ref),loss(k,m)
                gain = 1-new/base
                gap = (1-D["gain"])*base-new
                p = (1+np.sum(gap[1:]-gap[0]>=gap[0]))/len(gap)
                pv.append(p)
                details.append([b,name,k,m,ref,base[0],new[0],gain[0],*ci(gain),gap[0],p])
            group.append([b,name,tasks,m,ref,support,max(pv) if support else 1.])
        for row,p in zip(group,holm([r[-1] for r in group])):
            rows.append(row+[p,"INCONCLUSIVE" if not row[-2] else "PASS" if p<=D["alpha"] else "FAIL"])
    comparisons = []
    for pos,neg in [("candidate","other"),("persistent","other"),("pushUp","pushDown"),
                    ("highPressure","highOther"),("lowPressure","lowOther")]:
        a,b = t[pos].values,t[neg].values
        z = np.zeros((n,2+2*len(TASKS)))
        y = t[TASKS].values
        np.add.at(z,t.i.values-START,np.column_stack([a,b,y*a[:,None],y*b[:,None]]))
        s = draws(z,60)
        na,nb = (z[:,:2]>0).sum(0)
        supported = min(na,nb)>=50 and min(s[0,:2])>=100 and (s[:,:2]>0).all()
        for j,k in enumerate(TASKS):
            with np.errstate(invalid="ignore",divide="ignore"):
                diff = s[:,2+j]/s[:,0]-s[:,2+j+len(TASKS)]/s[:,1]
            comparisons.append([pos,neg,k,a.sum(),b.sum(),na,nb,diff[0],
                                *(ci(diff) if supported else [np.nan,np.nan]),supported])
    return (pd.DataFrame(rows,columns="block test tasks model base support p holm decision".split()),
            pd.DataFrame(details,columns="block test task model base old new gain low high margin p".split()),
            pd.DataFrame(comparisons,columns="pos neg task n_pos n_neg days_pos days_neg diff low high support".split()))


def subsets(t,h):
    yield "all","all",t
    for name,by in [("year",t.date.str[:4]),("group",t.group),("side",t.d),("stock",t.code),
                    ("stable",t.stable),("offset",(t.i-START)%h)]:
        for k,q in t.groupby(by):
            yield name,k,q
            if name=="stock" and t.code.nunique()>1:
                yield "drop",k,t[t.code!=k]


def evaluate(dest=OUT):
    guard()
    rows,cal,events,counts,pivots = [],[],[],[],[]
    clock = read(SRC/"R51/report/pivot_clock.csv.xz")
    for h in H:
        t = enrich(read(OUT/f"events{h}.csv.xz"))
        counts.append(t.groupby(["code","status","label"]).size().reset_index(name="n").assign(h=h))
        if h==10:
            for df,name in zip(cluster(t[(t.code!=MY)&(t.label=="READY")]),["tests","contrasts","differences"]):
                save(df,name+".csv",dest)
            save(t[t.code==MY],"muyuan10.csv",dest)
            save(t[["code","date","label"]+[k+s for k in SIGNALS for s in ("","_first","_spaced")]],
                 "alerts.csv.xz",dest)
        for panel,g in [("peers",t[t.code!=MY]),("MY",t[t.code==MY]),
                        ("MY_common",t[(t.code==MY)&(t.i<=STOP)])]:
            ready = g.label=="READY"
            if panel=="MY_common":
                ready &= g.maturity<=STOP
            u = g[ready]
            for name,key,q in subsets(u,h):
                for k in TASKS:
                    y = q[k].values
                    p = q[[k+"_"+m for m in MODELS]].values
                    loss = np.mean((p-y[:,None])**2,axis=0)
                    ranks = [auc(y,v) if name=="all" else np.nan for v in p.T]
                    rows.append([h,panel,name,key,k,len(y),y.mean(),*loss,*ranks,1-loss[-1]/loss[0]])
                    if name=="all":
                        for m,pred in zip(MODELS,p.T):
                            bins = np.minimum(9,(pred*10).astype(int))
                            for j in np.unique(bins):
                                flag = bins==j
                                cal.append([h,panel,k,m,j,flag.sum(),pred[flag].mean(),y[flag].mean()])
            for side,mask in [("both",g.status=="OK"),("up",g.d==1),("down",g.d==-1)]:
                for sig in ["all"]+SIGNALS:
                    for suff in ([""] if sig=="all" else ["","_first","_spaced"]):
                        chosen = mask if sig=="all" else mask&g[sig+suff].eq(1)
                        q = g[chosen&ready]
                        events.append([h,panel,side,sig,suff[1:] or "daily",chosen.sum(),len(q),
                                       int(q.U.sum()),int((q.U==0).sum()),*q[TARGETS].mean()])
            if h==10:
                for code,q in g.groupby("code"):
                    c = clock[clock.code==code].set_index("i")
                    last = q.i.max()
                    for sig in ["candidate","persistent","control","other","high","low","absorb","held"]:
                        j = q.loc[q[sig+"_first"]==1,"i"].values
                        j = j[(j<=last-10)&(c.loc[j,"complete"].values==1)]
                        for d in [1,-1]:
                            peaks = c.index[(c.extreme==d)&(c.index<=last-5)].values
                            lag = peaks[:,None]-j[None,:]
                            early = (lag>0)&(lag<=5)
                            late = (lag<0)&(lag>=-5)
                            pivots.append([panel,code,sig,d,len(j),len(peaks),early.any(1).sum(),
                                           (lag==0).any(1).sum(),late.any(1).sum()])
    save(pd.concat(counts),"counts.csv",dest)
    save(pd.DataFrame(rows,columns="h panel dimension key task n rate".split()+MODELS+
                      ["auc_"+m for m in MODELS]+["gain_X"]),"scores.csv",dest)
    save(pd.DataFrame(cal,columns="h panel task model bin n predicted actual".split()),"calibration.csv",dest)
    save(pd.DataFrame(events,columns="h panel side signal mode issued ready hits non_up".split()+TARGETS),"signals.csv",dest)
    save(pd.DataFrame(pivots,columns="panel code signal extreme eligible total before same after".split()),"timing.csv",dest)


if __name__=="__main__":
    evaluate()

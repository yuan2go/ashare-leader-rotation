"""Public R50 scoring and synchronized circular-block tests."""
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from trend50 import D, H, MY, START, CAL, TASKS, OUT, guard, save


def load(h, folder=OUT):
    return pd.read_csv(folder/f"events{h}.csv.xz",dtype={"code":str},keep_default_na=False,na_values=[""])


def weights(block):
    n = len(CAL)-START
    b = D["replications"]
    start = np.random.default_rng(D["seed"]).integers(0,n,(b,(n+block-1)//block))
    lengths = np.minimum(block,n-block*np.arange(start.shape[1]))
    diff = np.zeros((b,n+1),dtype=np.int16)
    end = start+lengths
    r = np.arange(b)[:,None]
    np.add.at(diff,(r,start),1)
    np.add.at(diff,(r,end%n),-1)
    diff[:,0] += (end>=n).sum(1)
    w = diff[:,:-1].cumsum(1,dtype=np.int16)
    assert (w>=0).all() and (w.sum(1)==n).all()
    assert np.array_equal(w[0],np.bincount(np.concatenate(
        [(s+np.arange(k))%n for s,k in zip(start[0],lengths)]),minlength=n))
    return w.astype(float)


def holm(p):
    ix = np.argsort(p)
    result = np.empty(len(p))
    result[ix] = np.minimum(1,np.maximum.accumulate(np.array(p)[ix]*np.arange(len(p),0,-1)))
    return result


def infer(t,task,w,block):
    y = t[task].to_numpy()
    a,b = (t.band.to_numpy()==k for k in ("strong","weak"))
    loss = [(t[task+"_"+k].to_numpy()-y)**2 for k in ("B","T")]
    support = all(j.sum()>=500 and t.loc[j,"i"].nunique()>=100 and
                  min(y[j].sum(),(1-y[j]).sum())>=30 for j in (a,b))
    daily = np.zeros((w.shape[1],7))
    np.add.at(daily,t.i.to_numpy()-START,np.column_stack([a*y,a,b*y,b,*loss,np.ones(len(t))]))
    res = np.vstack([daily.sum(0),w@daily])
    hit,na,miss,nb,base,new,n = res.T
    direction = -1 if task=="R" else 1
    if not (np.minimum(na,nb)>0).all():
        support=False
    with np.errstate(invalid="ignore",divide="ignore"):
        spread = hit/na-miss/nb
        margin = ((1-D["gain"])*base-new)/n
        gain = 1-new/base
    def stats(x,sign):
        if not np.isfinite(x).all():
            return [x[0],np.nan,np.nan,1.]
        err = x[1:]-x[0]
        q = np.quantile(err,[.975,.025])
        p = (1+(sign*err>=sign*x[0]).sum())/len(x)
        return [x[0],*(x[0]-q),p]
    gap = stats(spread,direction)
    inc = stats(margin,1)
    return [block,task,support,*gap,*stats(gain,1)[:3],*inc,
            max(gap[-1],inc[-1]) if support else 1.]


def tests(t):
    rows = []
    columns = ("block task support gap gap_lo gap_hi p_gap gain gain_lo gain_hi "
               "margin margin_lo margin_hi p_margin p").split()
    for block in D["blocks"]:
        w = weights(block)
        f = pd.DataFrame([infer(t,task,w,block) for task in TASKS],columns=columns)
        f["holm"] = holm(f.p)
        f["decision"] = np.where(~f.support,"INCONCLUSIVE",np.where(f.holm<=D["alpha"],"PASS","FAIL"))
        rows.append(f)
    return pd.concat(rows,ignore_index=True)


def auc(y,p):
    n = y.sum()
    return ((rankdata(p)@y-n*(n+1)/2)/(n*(len(y)-n))) if 0<n<len(y) else np.nan


def slices(t,h):
    yield "all","all",t
    for k,a in t.groupby(t.date.str[:4]):
        yield "year",k,a
    for d in [-1,1]:
        yield "side",("up" if d==1 else "down"),t[t.d==d]
    for g,a in t.groupby("group"):
        yield "group",g,a
    for k,a in t.groupby("code"):
        yield "stock",k,a
        if t.code.nunique()>1:
            yield "drop",k,t[t.code!=k]
    for i in range(h):
        yield "offset",str(i),t[(t.i-START)%h==i]
    yield "oldEnd","2026-08-06",t[t.maturity<=np.searchsorted(CAL,"2026-08-06")]


def evaluate(source=OUT,dest=OUT):
    guard()
    scores,bands,calibration,counts,examples = [],[],[],[],[]
    targets = ["F","P","R","recovery","nextOpen","days"]
    for h in H:
        data = load(h,source)
        count = data.groupby(["code","group","status","label"]).size().reset_index(name="n")
        counts.append(count.assign(h=h))
        data = data[data.label=="READY"]
        for panel,t in [("peers",data[data.code!=MY]),("MY",data[data.code==MY])]:
            if h==10 and panel=="peers":
                save(tests(t),"tests.csv",dest)
            if panel=="MY":
                case = t[((t.band=="strong")&(t.R==1))|((t.band=="weak")&(t.P==1))]
                examples.append(case[["code","date","d","S","band","F","P","R","F_T","P_T","R_T"]].assign(h=h))
            for dimension,key,q in slices(t,h):
                if q.empty:
                    continue
                prefix = [h,panel,dimension,key]
                if dimension not in ["drop","offset"]:
                    for band in ["all","weak","mid","strong"]:
                        u = q if band=="all" else q[q.band==band]
                        if len(u):
                            bands.append([*prefix,band,len(u),u.i.nunique(),*u[targets].mean()])
                mask = q.band.to_numpy()
                for task in TASKS:
                    y = q[task].to_numpy()
                    p = q[[task+"_"+m for m in "NBTC"]].to_numpy()
                    losses = ((p-y[:,None])**2).mean(0)
                    full = dimension=="all"
                    a = [auc(y,p[:,j]) for j in [1,2,3]] if full else [np.nan]*3
                    gp = [y[mask==k].mean() if (mask==k).any() else np.nan for k in ["strong","weak"]]
                    scores.append([*prefix,task,len(y),y.mean(),gp[0]-gp[1],*losses,
                                   1-losses[2]/losses[1],1-losses[3]/losses[1],*a])
                    if full:
                        for j,m in enumerate("NBTC"):
                            bins = np.minimum(9,np.floor(p[:,j]*10).astype(int))
                            for k in np.unique(bins):
                                pick = bins==k
                                calibration.append([h,panel,task,m,k,pick.sum(),p[pick,j].mean(),y[pick].mean()])
    save(pd.concat(counts),"counts.csv",dest)
    save(pd.concat(examples),"my_counterexamples.csv",dest)
    save(pd.DataFrame(scores,columns=("h panel dimension key task n rate gap N B T C gain_T gain_C "
                                      "auc_B auc_T auc_C").split()),"scores.csv",dest)
    save(pd.DataFrame(bands,columns="h panel dimension key band n dates".split()+targets),"bands.csv",dest)
    save(pd.DataFrame(calibration,columns="h panel task model decile n predicted actual".split()),"calibration.csv",dest)


if __name__=="__main__":
    evaluate()

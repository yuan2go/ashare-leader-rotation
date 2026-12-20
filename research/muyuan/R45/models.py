"""Fixed yearly cross-fits. Security and group identifiers route rows but are never predictors."""
from base45 import (np,pd,CAL,MY,TMP,OUT,MODELS,WIDTH,D,DP,PV,read,save,dump,universe,panel,check)

def rolling_stock(a):
    frame=pd.DataFrame(a)
    lag=frame.shift(1).rolling(252,min_periods=60)
    mean=lag.mean().to_numpy()
    sd=lag.std(ddof=0).to_numpy()
    return np.where(sd<1e-12,np.where(np.isfinite(a),0.,np.nan),
                    (a-mean)/np.where(sd<1e-12,1.,sd))

def signals(m):
    # Only knowledge at the end of each decision day. All inputs dimensionless.
    level=np.column_stack((m.daily,m.x[:,47,:]))
    return level,rolling_stock(level)

class Transform:
    def __init__(self,x):
        self.fill=np.array([np.median(c[np.isfinite(c)]) if np.isfinite(c).any() else 0 for c in x.T])
        a=self.impute(x)
        self.mu=a.mean(0)
        sd=a.std(0)
        self.sd=np.where(sd<1e-12,1.,sd)
        self.center=self.clip(a).mean(0)
    def impute(self,x):
        bad=~np.isfinite(x)
        return np.concatenate((np.where(bad,self.fill,x),bad),axis=1)
    def clip(self,x):return np.clip((x-self.mu)/self.sd,-5.,5.)
    def apply(self,x):return self.clip(self.impute(x))-self.center

def ridge(x,y):
    # 0.1 penalty per observation on slopes. Fit each head on its own support.
    mu=x.mean(0)
    z=x-mu
    b=np.linalg.solve(z.T@z+.1*len(z)*np.eye(z.shape[1]),z.T@(y-y.mean()))
    return np.r_[y.mean()-mu@b,b]

def sigmoid(s):
    return 1./(1.+np.exp(-np.clip(s,-40.,40.)))

def logistic(x,y):
    z=np.c_[np.ones(len(x)),x]
    mu=y.mean()
    if mu==0 or mu==1:return np.array([mu])
    w=np.zeros(z.shape[1]);w[0]=np.log(mu/(1-mu))
    reg=.1*np.eye(len(w));reg[0,0]=0
    for _ in range(60):
        p=sigmoid(z@w)
        grad=z.T@(p-y)/len(x)+reg@w
        if abs(grad).max()<1e-10:break
        h=(z.T*(p*(1-p)))@z/len(x)+reg
        w-=np.linalg.solve(h,grad)
    else:raise RuntimeError("logistic convergence")
    return w

def fit(x,target):
    tr=Transform(x)
    z=tr.apply(x)
    y=target.y.to_numpy()
    win=y>0
    tail=target.loss.to_numpy()>=.05
    params={"p":logistic(z,win),"gain":ridge(z[win],y[win]),
            "loss":ridge(z[~win],-y[~win]),"severe":logistic(z,tail),"direct":ridge(z,y)}
    null={"p":win.mean(),"severe":tail.mean(),"ev":y.mean()}
    for k in ("up","down"):
        v=target[k].to_numpy(); ok=np.isfinite(v)
        if ok.sum()<60:raise ValueError("range support")
        params[k]=ridge(z[ok],v[ok]);null[k]=v[ok].mean()
    return {"scale":{k:v.tolist() for k,v in vars(tr).items()},
            "coef":{k:v.tolist() for k,v in params.items()},"null":{k:float(v) for k,v in null.items()}}

def predict(model,x):
    tr=Transform.__new__(Transform)
    for key,v in model["scale"].items():setattr(tr,key,np.array(v))
    z=np.c_[np.ones(len(x)),tr.apply(x)]
    out={}
    for k,b in model["coef"].items():
        if k in ("p","severe"):
            out[k]=sigmoid(z@b) if len(b)>1 else np.full(len(x),b[0])
        else:
            out[k]=z@b if k=="direct" else np.maximum(0.,z@b)
    out["ev"]=out["p"]*out["gain"]-(1.-out["p"])*out["loss"]
    for k,v in model["null"].items():out["null_"+k]=np.full(len(x),v)
    return out

def gate(days,values):
    # Rerank using the current frozen model on the stock's own *past* feature rows only.
    starts=np.searchsorted(days,days-252)
    pct=np.full(len(days),np.nan)
    n=np.zeros(len(days),int)
    for pos,(start,val) in enumerate(zip(starts,values)):
        prev=values[start:pos]
        prev=prev[np.isfinite(prev)]
        n[pos]=len(prev)
        if n[pos]>=20 and np.isfinite(val):
            pct[pos]=(np.sum(prev<val)+.5*np.sum(prev==val))/n[pos]
    return n,pct,(values<=0)&(pct<=.2)

def prepare(ms,t):
    level=[];norm=[]
    for k,sub in t.groupby("code",sort=False):
        raw,z=signals(ms[k])
        level.append(raw[sub.i]);norm.append(z[sub.i])
    assert t.equals(t.sort_values(["code","i"]))
    return np.vstack(level),np.vstack(norm)

def folds(ms,mode):
    t=read(TMP/(mode+"_targets.csv"))
    level,z=prepare(ms,t)
    weights={};fits=[];parts=[];dec=[]
    for year in range(2023,2027):
        cut=np.searchsorted(CAL,str(year))
        until=np.searchsorted(CAL,str(year+1))
        for group in sorted(t.group.unique()):
            a=(t.group!=group)&(t.code!=MY)&(t.matured>0)&(t.matured<cut)&(t.end<cut)&t.y.notna()
            train=t[a]
            assert not train.code.eq(MY).any() and not train.group.eq(group).any()
            # Includes the exact history needed to form the first ranks of this year.
            b=(t.group==group)&(t.i>=cut-252)&(t.i<until)
            q=t[b][["code","group","event","date","i"]].reset_index(drop=True)
            current=q.i>=cut
            n=len(train);span=int(train.i.max()-train.i.min()+1) if n else 0
            wins=int(train.y.gt(0).sum())
            ready=n>=60 and span>=252 and min(wins,n-wins)>=10
            fits.append([year,group,cut,train.matured.max(),n,span,wins,n-wins,
                int(train.loss.ge(.05).sum()),int(train.up.notna().sum()),int(current.sum()),ready])
            if not ready:
                for k in ("Level","D","DP","DPV","Ridge","D0"):
                    q[k]=False
                dec.append(q[current].copy())
                continue
            for arm in MODELS:
                x=(level if arm=="Level" else z)[:,:WIDTH[arm]]
                model=fit(x[a],train)
                mid=f"{year}-{group}-{arm}"
                weights[mid]=model
                pred=predict(model,x[b])
                frame=q[["code","event","i"]].copy()
                frame["model"]=mid;frame["arm"]=arm
                for field,v in pred.items():frame[field]=v
                for field,name in ([("ev",arm),("direct","Ridge")] if arm=="D" else [("ev",arm)]):
                    rank=np.full(len(q),np.nan);count=np.zeros(len(q),int);skip=np.zeros(len(q),bool)
                    for _,idx in q.groupby("code").indices.items():
                        count[idx],rank[idx],skip[idx]=gate(q.i.to_numpy()[idx],pred[field][idx])
                    q[name]=skip
                    frame[field+"_rank"]=rank
                    frame[field+"_n"]=count
                    frame[field+"_veto"]=skip
                if arm=="D":q["D0"]=pred["ev"]<=0
                parts.append(frame[current].copy())
            dec.append(q[current].copy())
    scores=pd.concat(parts,ignore_index=True)
    d=pd.concat(dec,ignore_index=True)
    assert not d.event.duplicated().any() and len(d)==(t.i>=np.searchsorted(CAL,"2023")).sum()
    assert scores.groupby("event").arm.nunique().eq(4).all()
    save(TMP/(mode+"_forecasts.csv.gz"),scores)
    save(TMP/(mode+"_choices.csv"),d)
    save(OUT/(mode+"_fits.csv"),fits,"year group cutoff last_matured n span wins nonwin severe ranges forecast_rows ready")
    dump(TMP/(mode+"_models.json"),weights)
    print(mode,len(weights),"models",len(d),"high days",len(scores),"forecasts",flush=True)

if __name__=="__main__":
    check()
    ms=universe()
    dump(OUT/"schema.json",{"D":D,"DP_add":DP,"DPV_add":PV,"execution_features":[]})
    for mode in ("pool","raw"):folds(panel(ms,mode),mode)

"""Annual historical heads. No tuning, no prospective training entry point."""
from kernel import *
TASKS=('sell','repair')
class Ridge:
    def __init__(self,x,y,w):
        assert np.isfinite(y).all() and min(w)>0
        self.med=[]
        for col in x.T:
            ids=np.argsort(col);ids=ids[np.isfinite(col[ids])]
            mass=w[ids].cumsum()
            self.med.append(0. if not len(ids) else col[ids[np.searchsorted(mass,.5*mass[-1])]])
        x=self.impute(x);w=w/w.sum()
        self.mu=w@x;self.sd=np.sqrt(w@((x-self.mu)**2));self.sd[self.sd<1e-12]=1
        z=np.clip((x-self.mu)/self.sd,-5,5);self.center=w@z
        z-=self.center;self.inter=w@y
        self.beta=np.linalg.solve((z.T*w)@z+.1*np.eye(z.shape[1]),z.T@(w*(y-self.inter)))
    def impute(self,x):
        bad=~np.isfinite(x)
        return np.concatenate([np.where(bad,self.med,x),bad],axis=-1)
    def predict(self,x):
        z=np.clip((self.impute(x)-self.mu)/self.sd,-5,5)-self.center
        return self.inter+z@self.beta
    def encode(self):
        return {k:np.asarray(v).tolist() for k,v in vars(self).items()}

def label_table(ms,r,logs):
    out={task:[] for task in TASKS};vectors={k:[] for k in out}
    def add(task,m,b,e,t,state,y,status,w,A,B,wave):
        # Historical slot timestamp. Unknown and right-censored rows remain in the tape.
        out[task].append([m.k,m.g,e.key,wave,t,e.T,e.T+1 if isfinite(y) else -1,
            int(m.dates[t//48][:4]),status,w,y,A,B,e.q,e.P,e.N,e.due])
        vectors[task].append(m.vec(task,t,state))
    for m in ms.values():
        h=Book('H_R',r);b=Book(REF,r)
        last=-100;wave=-100;locked=-1
        for i in range(m.start,m.end+1):
            h.day(m,i);b.day(m,i)
            if m.high[i]:
                if i-last>5:wave=i
                last=i
                e=lock(m,h,i,m.k+'s'+str(i))
                if i+1<m.min0 and e.T<=m.end:
                    y=H=W=np.nan;code='UNKNOWN_MINUTE'
                else:
                    c,H,W,y,code=local(m,h,e)
                    logs.extend([['sell',m.k,e.key,*o] for o in c.orders])
                add('sell',m,h,e,e.decision,sell_pre(m,h,e),y,code,1.,W,H,wave)
            a=b.confirm(m,i)
            assert a==m.alert.get(i,0)
            if a!=2 or b.e or i<locked:continue
            e=lock(m,b,i,m.k+'b'+str(i));locked=e.T
            c,H,W,y,code=local(m,b,e,risk=True)
            logs.extend([['static',m.k,e.key,*o] for o in c.orders])
            states=[]
            for t,state in c.risks:
                u,_,w,uy,status=local(m,b,e,force=t)
                logs.extend([['early'+str(t),m.k,e.key,*o] for o in u.orders if o[1]>=t])
                v=uy-y
                if not isfinite(v):status=code if not isfinite(y) else status
                states.append((t,state,v,status,w))
            complete=all(isfinite(z[2]) for z in states)
            for t,state,v,status,w in states:
                add('repair',m,b,e,t,state,v,status,1/len(states) if complete else np.nan,w,W,b.wave)
            b.submit(e)
    cols='code group event wave t T matured year status weight y W1 W0 q P N due'
    return {task:(pd.DataFrame(rows,columns=cols.split()),np.array(vectors[task])) for task,rows in out.items()}

class Heads:
    def __init__(self):
        self.models={};self.info=[];self.params={}
    def fit(self,ms,tables):
        cal=next(iter(ms.values())).dates
        for task,(df,x) in tables.items():
            w=df.weight.to_numpy();y=df.y.to_numpy()
            for arm in SETS:df[arm]=np.nan
            df['fit']=''
            for year in range(2023,2027):
                cut=np.searchsorted(cal,str(year))
                for g in sorted(df.group.unique()):
                    a=(df.group!=g)&(df.code!=MY)&(df.matured>0)&(df.matured<cut)&(df['T']<cut)&(df.t//48<cut)&np.isfinite(w)&np.isfinite(y)
                    b=(df.group==g)&(df.year==year)
                    n=df.event[a].nunique(); span=int((df.t[a]//48).max()-(df.t[a]//48).min()+1) if n else 0
                    supported=n>=60 and span>=252
                    assert MY not in set(df.code[a]) and not set(df.event[a])&set(df.event[b])
                    assert not n or abs(w[a].sum()-n)<1.e-6
                    mid=f'{task}-{year}-{g}'
                    df.loc[b,'fit']=mid if supported else 'R0_LOW_SUPPORT'
                    self.info.append([task,year,g,n,span,cut,int(df.matured[a].max()) if n else -1,int(b.sum()),supported])
                    if not supported:continue
                    for arm in SETS:
                        p=len(names(task,arm))
                        model=Ridge(x[a,:p],y[a],w[a])
                        self.models[task,year,g,arm]=model
                        self.params[mid+'-'+arm]=model.encode()
                        df.loc[b,arm]=model.predict(x[b,:p])
    def predict(self,m,t,state,arm):
        year=int(m.dates[t//48][:4])
        model=self.models.get(('repair',year,m.g,arm))
        if model is None or not np.isfinite(state).all():return None
        return float(model.predict(m.vec('repair',t,state)[:len(model.med)]))

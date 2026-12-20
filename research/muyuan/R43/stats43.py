"""Descriptive historical joint inference. All endpoints are reused historical observations."""
from kernel import *
from collections import defaultdict
NBOOT=10000
def holm(p):
    p=np.nan_to_num(p,nan=1.);ix=np.argsort(p,axis=-1)
    z=np.take_along_axis(p,ix,axis=-1)*np.arange(4,0,-1)
    return np.take_along_axis(np.maximum.accumulate(z,axis=-1).clip(max=1),np.argsort(ix,axis=-1),axis=-1)
def counts(n,L,length):
    rng=np.random.default_rng(43)
    ix=rng.integers(0,n,(NBOOT,(length+L-1)//L))
    ans=np.zeros((NBOOT,n),dtype=np.uint16)
    for i in range(0,NBOOT,250):
        ids=((ix[i:i+250,:,None]+np.arange(L))%n).reshape(250,-1)[:,:length]
        ans[i:i+250]=np.array([np.bincount(z,minlength=n) for z in ids])
    assert (ans.sum(1)==length).all()
    return ans
def dd(v):return float(np.max(1-v/np.maximum.accumulate(v)))
def log(v):return np.diff(np.log(v),axis=0)
def divide(a,b):return a/np.where(b>0,b,np.nan)
def testmatrix(w,mat):
    z=w@mat
    return np.concatenate((z[...,:6]/np.sum(w,axis=-1,keepdims=True),
        divide(z[...,6::2],z[...,7::2])),axis=-1)
def family(p):
    return np.stack([np.max(p[...,:3],axis=-1),p[...,3],np.max(p[...,6:],axis=-1),np.max(p[...,4:6],axis=-1)],axis=-1)
labels=['N-V00','native-H','native-random','DPV-ref','DPV-D','DPV-DP',
        'sell-D','sell-DP','repair-D','repair-DP']
delta=np.array([.00005]*6+[0.]*4)
def inference(mat,L,tag,rows):
    n=len(mat);c=counts(n,L,n)
    obs=testmatrix(np.ones(n),mat)
    draws=testmatrix(c,mat)
    err=draws-obs
    p=(1+(err>=obs-delta).sum(0))/(NBOOT+1)
    p[~np.isfinite(err).all(0)]=1.
    p0=family(p);adj=holm(p0)
    lo,hi=obs-np.quantile(err,[.975,.025],axis=0)
    for k,name in enumerate(labels):
        g=[0,0,0,1,3,3,2,2,2,2][k]
        rows['hypotheses'].append([*tag,L,'H'+str(g+1),name,obs[k],delta[k],lo[k],hi[k],p[k],p0[g],adj[g],
            'MISSING' if not np.isfinite(obs[k]) else 'INSUFFICIENT' if not np.isfinite(err[:,k]).all() else 'DESCRIPTIVE_ONLY'])
    return c
def tailavg(x,w):
    order=np.argsort(-x)
    a=w[:,order].astype(float)
    n=np.maximum(1,np.ceil(.10*a.sum(1)))
    return (np.minimum(a,np.maximum(0,n[:,None]-a.cumsum(1)+a))@x[order])/n
def tail(v,e,first,c,tag,rows):
    counts_daily=np.zeros((len(v[REF])-1,4))
    x=e[e.arm=='DPV'].set_index('event')
    for j,a in enumerate([REF,'D','DP']):
        y=e[e.arm==a].set_index('event')
        z=x[['T','L']].join(y[['T','L']],rsuffix='_b').dropna()
        assert (z['T']==z.T_b).all()
        if not len(z):continue
        i=z['T'].to_numpy(int)-first
        u=z.L.to_numpy();w=z.L_b.to_numpy()
        severe=(u>=.05)|(w>=.05)
        np.add.at(counts_daily[:,j+1],i,severe.astype(int))
        if not j:np.add.at(counts_daily[:,0],i,1)
        ct=np.vstack((np.ones(len(i)),c[:,i]))
        p=divide(ct@((u>=.05).astype(float)-(w>=.05)),ct.sum(1))
        t=tailavg(u,ct)-tailavg(w,ct)
        upper=lambda s:2*s[0]-np.quantile(s[1:],.05)
        gap=dd(v['DPV'])-dd(v[a])
        flag='INCONCLUSIVE' if (len(i)<100 or severe.sum()<20 or not np.isfinite(p).all()
                 or np.std(p)<1e-12 or np.std(t)<1e-12) else ('FAIL' if upper(p)>.01 or upper(t)>.005 or gap>.01 else 'WITHIN_HISTORICAL_GUARD')
        rows['risk'].append([*tag,a,len(i),int((u>=.05).sum()),int((w>=.05).sum()),int(severe.sum()),
            int(((u>=.05)!=(w>=.05)).sum()),p[0],upper(p),t[0],upper(t),gap,flag])
    return counts_daily
def power(mat,support,mse,tag,rows):
    c=counts(len(mat),60,504)
    obs=testmatrix(np.ones(len(mat)),mat)
    err=testmatrix(c,mat)-obs
    # Planning scenario, not a fitted alternative. 1 bp/day and 2% relative MSE reduction.
    margin=np.r_[np.full(6,.00005),np.array(mse)*.01]
    pp=[]
    for j,h in enumerate(margin):
        e=err[:,j];sd=np.std(e)*np.sqrt(504)
        valid=np.isfinite(e)
        if not valid.any() or np.std(e[valid])<1.e-14:
            valid[:]=False;sd=np.nan
        if valid.any() and h>0:
            p=np.ones(NBOOT)
            # Keep unsupported replicates as failures, never count their errors as zero.
            p[valid]=(1+NBOOT-np.searchsorted(np.sort(e),e[valid]+h,side='left'))/(1+NBOOT)
        else:p=np.ones(NBOOT)
        pp.append(p)
        rows['power'].append([*tag,labels[j],h,sd,9.49*(sd/h)**2 if h>0 else np.nan,float((p<=.0125).mean()) if valid.any() else np.nan,valid.mean()])
    gates=holm(family(np.stack(pp,axis=1)))<=.05
    sup=(c@support)>=[100,20,20,20]
    prob=gates.mean(0)
    if tag[0]=='raw':prob[1:]=np.nan
    rows['support'].append([*tag,*prob,*sup.mean(0),float(gates.all(1).mean()),
        float((gates.all(1)&sup.all(1)).mean())])
def evaluate(mode,sc,rows):
    home=PRIV/(mode+'_'+sc)
    ledger=read(home/'ledger.csv.gz',usecols=['code','i','arm','nav','shares','reserve','sale','fresh','uncertain'])
    ev=read(home/'events.csv.gz')
    data=[read(home/(t+'.csv.gz')) for t in ['sell','repair']]
    keys=sorted(set(ledger.code)-{MY})
    groups=dict(zip(data[0].code,data[0].group))
    first=np.searchsorted(sorted(read('r34/assets.csv.gz').dt.unique()),'2023-01-03')
    stocks={k:l.pivot(index='i',columns='arm',values='nav') for k,l in ledger.groupby('code')}
    random={}
    for k,l in stocks.items():
        p=np.load(home/'random'/(k+'.npy'))
        random[k]=np.vstack([np.full(1000,l.loc[first-1,'H_R']),p])
        assert len(random[k])==len(l.loc[first-1:])
    for (k,a),p in ledger.groupby(['code','arm']):
        x=p.iloc[-1]
        rows['accounts'].append([mode,sc,k,groups[k],a,x.shares,x.reserve+x.sale+x.fresh,x.nav,x.nav/CASH-1,dd(np.r_[CASH,p.nav]),x.uncertain])
    for k,l in stocks.items():
        z=l.iloc[-1]
        rows['decomposition'].append([mode,sc,k,z.B_R_native-z.V00,z.B_N-z.V00,z.H_R-z.V00,z.B_R_native-z.B_N-z.H_R+z.V00])
    for g,kk in [('peers',keys),('MY',[MY])]:
        tag=(mode,sc,g)
        l=sum(stocks[k] for k in kk)
        v={a:l[a].loc[first-1:].to_numpy() for a in ARMS}
        n=len(v['V00'])-1;end=first+n-1
        rand=sum(random[k] for k in kk)
        np.save(home/(g+'_mc.npy'),rand)
        def differences(v,rand):
            return np.array([log(v['B_N'])-log(v['V00']),log(v['B_R_native'])-log(v['H_R']),
                log(v['B_R_native'])-log(rand).mean(1),*[log(v['DPV'])-log(v[a]) for a in (REF,'D','DP')]]).T
        mat=differences(v,rand)
        rows['stress'].append([*tag,n,*(mat.mean(0)*1e4)])
        e=ev[ev.code.isin(kk)]
        for a in ARMS:
            x=e[e.arm==a];q=x[x.L.notna()]
            ret=[stocks[k][a].iloc[-1]/CASH for k in kk]
            rows['summary'].append([*tag,a,len(kk),l[a].iloc[-1],np.mean(ret)-1,np.exp(np.mean(np.log(ret)))-1,
              dd(np.r_[CASH*len(kk),l[a]]),v[a][-1]/v[a][0]-1,dd(v[a]),len(x),int((x.sold>0).sum()),len(q),
              int((q.covered>=0).sum()),int(x.still_open.sum()),int((x.status=='PENDING_END').sum()),
              int((q.L>=.05).sum()),int((q.reason=='advantage').sum()),q.avoided.sum(),q.forgone.sum(),q.L.max()])
        if sc!='base':continue
        if g=='peers':
            for dropped in sorted(set(groups[k] for k in keys))+keys:
                sel=[k for k in keys if dropped not in (k,groups[k])]
                if not sel:continue
                rem={a:sum(stocks[k][a].loc[first-1:].to_numpy() for k in sel) for a in ARMS}
                rows['remove'].append([*tag,dropped,*(differences(rem,sum(random[k] for k in sel)).mean(0)*1e4)])
        mse=[]
        for task,tab in zip(['sell','repair'],data):
            u=tab[tab.code.isin(kk)&(tab.t//48>=first)&(tab.t//48<=end)]
            valid=u[u.matured<=end].dropna(subset=['y','weight',*SETS]).copy()
            assert (valid['T']<=end).all()
            w=valid.weight.to_numpy()
            loss=(valid[SETS].to_numpy()-valid.y.to_numpy()[:,None])**2
            loss0=(w@loss)/w.sum() if len(valid) else np.full(3,np.nan)
            if task=='sell' and len(valid):
                wave=1/valid.groupby(['code','wave']).t.transform('size').to_numpy()
                wave=wave@loss/wave.sum()
            else:wave=np.full(3,np.nan)
            for j in range(2):
                den=np.bincount(valid['T'].astype(int)-first,w,minlength=n)
                num=np.bincount(valid['T'].astype(int)-first,w*(.99*loss[:,j]-loss[:,2]),minlength=n)
                mat=np.c_[mat,num,den];mse.append(loss0[j])
            rows['mse'].append([*tag,task,len(u),u.event.nunique(),len(valid),valid.event.nunique(),*loss0,
                     1-loss0[2]/loss0[0],1-loss0[2]/loss0[1],*wave])
        save(home/(g+'_days.csv'),mat,' '.join(labels[:6]+[k+s for k in labels[6:] for s in ('_num','_den')]))
        c=inference(mat,60,tag,rows)
        support=tail(v,e,first,c,tag,rows)
        power(mat,support,mse,tag,rows)
        for L in (20,120):inference(mat,L,tag,rows)
SCHEMA={
'accounts':'code group arm shares cash nav return dd uncertain',
'decomposition':'code total sale reinvest interaction',
'summary':'arm n terminal arithmetic geometric mdd active_return active_dd intents sold mature covered pending censored severe early avoided forgone worst_L',
'stress':'days '+' '.join(labels[:6]),'remove':'drop '+' '.join(labels[:6]),
'mse':'task rows events scored scored_events D DP DPV vs_D vs_DP wave_D wave_DP wave_DPV',
'hypotheses':'block family contrast estimate null lower upper sub_p family_p holm descriptive',
'risk':'baseline events dpv_severe other_severe union discordant diff upper95 es_diff es_upper95 dd_diff guard',
'power':'contrast margin sd_lr approx_days marginal estimable','support':'H1 H2 H3 H4 n100 tail_ref tail_D tail_DP joint joint_with_counts'}
if __name__=='__main__':
    rows=defaultdict(list)
    for mode in ('pool','raw'):
        for sc in SCENES:
            evaluate(mode,sc,rows)
            print(mode,sc,flush=True)
        for name,v in rows.items():save(PUB/(name+'.csv'),v,'mode scene '+('' if name in ('accounts','decomposition') else 'sample ')+SCHEMA[name])

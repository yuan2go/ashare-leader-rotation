"""Single prespecified paired test, diagnostic return and tail breakdown."""
from signals import *
from book import periods, INITIAL

def masks(x):
    yield 'MY',x[x.code==MY]
    yield 'peers',x[x.code!=MY]
    for g in sorted(set(U.values())-{'MY'}):
        yield g,x[x.code.map(U)==g]

def boot(a):
    n=len(a); L=60; rng=np.random.default_rng(42)
    widths=np.minimum(L,n-np.arange(0,n,L))
    h=np.r_[0,np.cumsum(np.r_[a,a[:L]])]
    j=rng.integers(n,size=(10000,len(widths)))
    v=(h[j+widths]-h[j]).sum(1)/n
    return [n,a.mean(),*np.quantile(v,[.025,.975]),(1+sum(v>=2*a.mean()-1e-14))/10001]

def account(d,p,cy,sig):
    sums=[];ret=[]; risk=[]
    for (case,win),z in p.groupby(['case','win']):
        if win=='recent':z=z[z.code==MY]
        for g,t in masks(z):
            if t.empty: continue
            k=t.pivot(index='code',columns='rule',values='ret')
            m=t.pivot(index='code',columns='rule',values='dd')
            for r,v in t.groupby('rule'):
                logday=(np.log1p(v.ret)/v.sessions).mean()
                sums.append([case,win,g,r,len(v),logday,v.ret.mean(),v.ret.median(),v.dd.mean(),
                             v.dd.median(),v.exposure.mean(),v.sales.sum(),v.waiting.sum(),v.pending.sum(),
                             (v.ret>0).sum(),v.blocks.sum()])
                if r!='B':
                    diff=k.B-k[r];dd=m.B-m[r]
                    ret.append([case,win,g,r,len(v),diff.mean(),diff.median(),dd.mean(),
                                sum(diff>1.e-9),sum(dd>1.e-9),sum((diff>1.e-9)&(dd>1.e-9)),
                                (np.log1p(k.B)-np.log1p(k[r])).mean()/v.sessions.iloc[0]])
            lo,hi=periods[win]
            if win not in ('main','late','active'):continue
            for r in ['A','B','D1','A0','B0']:
                if r not in k:continue
                sold=t[t.rule==r].sales.sum()
                a=cy[(cy['case']==case)&cy.code.isin(k.index)&(cy.rule==r)&(cy.sale>=lo)&(cy.date<=hi)]
                n=len(a);h=sum(a.gain<=-.05)
                opportunity=sig[(sig.code.isin(k.index))&(sig.date>=lo)&(sig.date<=hi)]
                first=int((opportunity['markF0' if r.endswith('0') else 'markF']==1).sum())
                risk.append([case,win,g,r,first,sold,n,sold-n,h,h/n if n else np.nan,
                             h/first if first else np.nan,a.gain.mean(),a.gain.min(),
                             a.gain.nsmallest(int(np.ceil(n*.1))).mean(),sum(a.gain<0),
                             ((-a.gain-.05).clip(lower=0)).mean(),sum(a.reason=='hit')])
    summary=frame(sums,'case win sample rule n logDay avgReturn medReturn avgDD medDD exposure sales waiting pending positive blocks')
    save(summary,'groups')
    save(frame(ret,'case win sample against n meanDiff medianDiff ddDiff improved lowerDD both logDiff'),'contrasts')
    rr=frame(risk,'case win sample rule first sold closed unresolved heavy perClosed perFirst mean worst worstDecile negative excess hit')
    save(rr,'tail')
    valid=d[(d['case']=='base')&(d.code!=MY)&(d.date>=FIRST)].copy()
    a=valid[valid.rule.isin(['A','B'])].pivot(index='date',columns=['rule','code'],values='log')
    assert a.notna().all().all() and a.shape[1]==40
    ab=a.B-a.A
    m=ab[ab.index<CUT].mean(axis=1)
    result=frame([boot(m.values)],'days meanLogDiff lower upper p')
    result['holm']=result.p
    save(result,'test')
    diag=[]
    for win,mat in [('main',ab[ab.index<CUT]),('late',ab[ab.index>=CUT]),('active',ab)]:
        for k in mat:
            diag.append([win,'code',k,mat.drop(columns=k).values.mean()])
        for g in sorted(set(U.values())-{'MY'}):
            diag.append([win,'sector',g,mat[[k for k in mat if U[k]!=g]].values.mean()])
        q=pd.to_datetime(mat.index).to_period('Q')
        for i in q.unique():
            diag.append([win,'quarter',str(i),mat[q!=i].values.mean()])
    save(frame(diag,'win type omitted logDiff'),'omit')
    print(result.to_string(index=False))
    return summary,rr

def mc(s,rr):
    draws=read(out/'draws.csv.gz')
    res=[]
    for (win,kind),a in draws.groupby(['win','kind']):
        for g,x in masks(a):
            b=s[(s['case']=='base')&(s.win==win)&(s['sample']==g)&(s.rule=='B')].iloc[0]
            v=x.groupby('draw').agg(daily=('logDay','mean'),ret=('ret','mean'),dd=('dd','mean'),
                       sales=('sales','sum'),closed=('closed','sum'),heavy=('heavy','sum'))
            assert len(v)==1000
            if kind=='match':assert v.sales.eq(b.sales).all()
            loss=rr[(rr['case']=='base')&(rr.win==win)&(rr['sample']==g)&(rr.rule=='B')].iloc[0]
            res.append([win,g,kind,b.sales,v.sales.mean(),b.logDay,v.daily.mean(),
                        (1+sum(v.daily>=b.logDay-1.e-13))/1001,b.avgReturn,v.ret.mean(),
                        *v.ret.quantile([.025,.975]),b.avgDD,v.dd.mean(),loss.heavy,v.heavy.mean(),
                        (1+sum(v.heavy<=loss.heavy))/1001,v.closed.mean(),v.heavy.sum()/max(v.closed.sum(),1)])
    save(frame(res,'win sample kind Bsales simSales Blog simLog tailLog Breturn simReturn p025 p975 Bdd simDD Bheavy simHeavy tailHeavy simClosed simRate'),'random')

def diagnostic(f,filled):
    score=[]; counts=[]; parts=[]; paired=[]
    # labels only consulted here, never in transaction generation
    for w,(lo,hi) in periods.items():
        if w not in ('main','late','active'):continue
        for g,x in masks(f[(f.date>=lo)&(f.date<=hi)]):
            end=min(hi,END[MY] if g=='MY' else END['000630'])
            for typ,sel,mark in [('all',x,0),('A',x[x.markF==1],1),('B',x[x.markF==2],2)]:
                samples=[(typ,sel)]
                if mark:
                    v=filled[(filled.rule==typ)&(filled.date<=end)]
                    samples.append((typ+'_filled',sel.merge(v[['code','signal']],left_on=['code','date'],right_on=['code','signal'],validate='1:1')))
                for tag,t in samples:
                    a=t[t.end<=end].copy()
                    counts.append([w,g,tag,len(t),len(a),sum(t.end.isna()),sum(t.end>end)])
                    if not len(a):continue
                    for y in targets:
                        v=a[y]
                        base=a['base'+y]
                        raw=a['p'+y]
                        adj=a['c'+str(mark)+y] if mark else raw
                        score.append([w,g,tag,y,len(a),v.mean(),base.mean(),raw.mean(),adj.mean(),
                                      ((base-v)**2).mean(),((raw-v)**2).mean(),((adj-v)**2).mean()])
                    hit=a.touch==1
                    pos=a.gain[hit].sum()/len(a);neg=a.gain[~hit].sum()/len(a)
                    assert abs(pos+neg-a.gain.mean())<1e-10
                    parts.append([w,g,tag,len(a),hit.sum(),a.gain[hit].mean(),a.gain[~hit].mean(),
                                  pos,neg,a.gain.mean(),a.heavy.sum(),a.miss.sum()])
            # same first alert cohort, 8 full calendar sessions of follow-up, no year reset
            a=x[(x.markF==1)&(x.day+8<=cal.searchsorted(end,side='right')-1)].copy()
            b=x[x.markF==2][['code','firstF','gain','miss','heavy','date']]
            a=a.merge(b,on=['code','firstF'],suffixes=('A','B'),how='left',validate='1:1')
            a=a[a.gainA.notna() & (a.gainB.notna()|a.dateB.isna())]
            yes=a.dateB.notna()
            if len(a):
                paired.append([w,g,len(a),sum(yes),a.gainA.mean(),a.gainB.fillna(0).mean(),
                               -a.gainA[~yes].sum()/len(a),(a.gainB[yes]-a.gainA[yes]).sum()/len(a),
                               a.heavyA.sum(),a.heavyB.sum()])
    save(frame(score,'win sample set target n actual base forecast corrected baseLoss rawLoss correctedLoss'),'calibration')
    save(frame(counts,'win sample set total mature missing outside'),'maturity')
    save(frame(parts,'win sample set mature touched meanHit meanNoHit hitPart noHitPart total heavy miss'),'depth')
    save(frame(paired,'win sample first confirmed A B skip timing heavyA heavyB'),'paired8')

def main():
    d=read(out/'ledger.csv.gz')
    p=read(out/'performance.csv');cy=read(out/'cycles.csv.gz')
    f=read(out/'signals.csv.gz').merge(read(out/'labels.csv.gz'),on=['code','date'],how='left',validate='1:1')
    filled=read(out/'fills.csv.gz')
    filled=filled[(filled['case']=='base')&(filled.action=='sell')]
    s,rr=account(d,p,cy,f)
    mc(s,rr)
    diagnostic(f,filled)
    save(p[(p.code==MY)],'muyuan')
    save(cy[(cy.code==MY)&(cy['case']=='base')&(cy.sale>=FIRST)],'muyuan_cycles')
    a=p[(p['case']=='base')&(p.win=='active')].set_index(['code','rule'])
    groups=[]
    for k in U:
        b=a.loc[(k,'B')]
        groups.append([k,U[k],*[a.loc[(k,r),'ret'] for r in ['H','A','D1','B']],
                       b.ret-a.loc[(k,'A'),'ret'],a.loc[(k,'A'),'dd'],b.dd,
                       a.loc[(k,'A'),'sales'],b.sales,b.waiting])
    save(frame(groups,'code sector H A D1 B delta ddA ddB sellsA sellsB waitingB'),'stocks')
if __name__=='__main__':main()

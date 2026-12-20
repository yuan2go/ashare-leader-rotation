"""Public historical evidence checks without market files; no order creation."""
from stats43 import *
import tarfile,io
def main():
    prereg=json.loads((DIR/'R43_preregistration.json').read_text())
    assert prereg['protocol_sha256']==sha(DIR/prereg['protocol_file'])
    assert prereg['status']=='DRAFT_NOT_LOCKED'
    pending=prereg['preregistration_to_complete']
    assert not pending['formal_start_allowed'] and pending['t_lock_utc'] is None
    if (DIR/'SHA256SUMS').exists():
        for line in (DIR/'SHA256SUMS').read_text().splitlines():
            digest,f=line.split(maxsplit=1)
            assert sha(DIR/f)==digest,f
    evidence=read(PUB/'hypotheses.csv')
    stress=read(PUB/'stress.csv')
    mse=read(PUB/'mse.csv')
    legacy=read(PUB/'legacy.csv.gz')
    assert legacy.iloc[-1][['Bq','Nq','Hq']].tolist()==[75487,66587,76087]
    for mode in ('pool','raw'):
        draws=np.load(PUB/('plans_'+mode+'.npz'))
        probs=read(PUB/('prob_'+mode+'.csv'))
        for k,sub in probs.groupby('code'):
            limits=sub[['skip','wait1','wait2','wait3']].to_numpy().cumsum(1)
            for j,row in enumerate(draws[k]):
                r=np.random.default_rng(np.random.SeedSequence([43,int(k),j,1]))
                np.testing.assert_array_equal(row,(r.random((len(sub),1))>limits).sum(1))
        for scene in SCENES:
            with tarfile.open(PUB/(mode+'_'+scene+'.tar.xz'),'r:xz') as f:
                content={item.name:f.extractfile(item).read() for item in f}
            def df(name):return read(io.BytesIO(content[name+'.csv']))
            b=df('basket');x=df('mc_stats')
            a=b[b.i>=x.i.min()-1]
            assert len(a)==len(x)+1 and len(df('mc_terminal'))==1000
            z=np.array([log(a.B_N)-log(a.V00),log(a.B_R_native)-log(a.H_R),
               log(a.B_R_native)-x.mean_log,*[log(a.DPV)-log(a[k]) for k in (REF,'D','DP')]]).T
            truth=stress[(stress['mode']==mode)&(stress.scene==scene)&(stress['sample']=='peers')]
            np.testing.assert_allclose(z.mean(0)*1e4,truth[labels[:6]].values[0],atol=1e-8)
            records=df('events')
            assert (records['T']==records.due//48+5).all()
            orders=df('orders')
            commits=orders[orders.kind=='commit']
            assert (commits.t<commits.eligible_at).all()
            assert not commits.duplicated(['arm','event']).any()
            fits=df('fits')
            assert (fits.cut>fits.last_matured).all()
            assert (fits.supported==((fits.events>=60)&(fits.span>=252))).all()
            for task in ['sell','repair']:
                tab=df(task)
                assert tab[SETS].notna().sum(axis=1).isin([0,3]).all()
                assert tab[tab.status.isin(['PENDING_END','AWAIT_MATURITY','UNKNOWN','UNKNOWN_MINUTE'])].y.isna().all()
                if scene!='base':continue
                for g in ('MY','peers'):
                    q=tab[(tab.code==MY)==(g=='MY')].dropna(subset=[*SETS,'y','weight'])
                    v=mse[(mse['mode']==mode)&(mse['sample']==g)&(mse.task==task)].iloc[0]
                    assert len(q)==v.scored and q.event.nunique()==v.scored_events
                    if not len(q):continue
                    np.testing.assert_allclose(np.average((q[SETS].values-q.y.values[:,None])**2,axis=0,weights=q.weight),
                         v[SETS].astype(float),rtol=1.e-8)
            if scene!='base':continue
            for g in ('MY','peers'):
                m=df(g+'_days').to_numpy()
                if g=='peers':np.testing.assert_allclose(m[:,:6],z,atol=5e-11)
                for L in [60,20,120]:
                    v=defaultdict(list);inference(m,L,(mode,scene,g),v)
                    q=evidence[(evidence['mode']==mode)&(evidence['sample']==g)&(evidence.block==L)]
                    np.testing.assert_allclose(np.array([j[6:13] for j in v['hypotheses']],float),
                           q.iloc[:,6:13].values.astype(float),atol=1.e-10,rtol=1.e-7,equal_nan=True)
    print('DRAFT_NOT_LOCKED. 8 panels, historical basket, eligibility, draws, MSE, 120 bootstrap contrasts and Holm verified.')
if __name__=='__main__':main()

"""Derived, redistributable research evidence only. Never archive input quotes or private lots."""
from kernel import *
import tarfile,io,sys
def bundle(mode,sc):
    h=PRIV/(mode+'_'+sc)
    l=read(h/'ledger.csv.gz');end=l.groupby('code').i.max()
    tag=mode+'_'+sc
    with tarfile.open(PUB/(tag+'.tar.xz'),'w:xz',preset=4) as tar:
        def add(name,obj):
            if not isinstance(obj,bytes):obj=obj.to_csv(index=False,float_format='%.12g').encode()
            info=tarfile.TarInfo(name);info.size=len(obj);info.mtime=0
            tar.addfile(info,io.BytesIO(obj))
        for f in ['fits.csv','weights.json']+(['peers_days.csv','MY_days.csv'] if sc=='base' else []):
            add(f,(h/f).read_bytes())
        for name in ('sell','repair'):
            d=read(h/(name+'.csv.gz')).drop(columns=['P','q','N','W1','W0'])
            wait=d.matured>d.code.map(end)
            d.loc[wait,'status']='AWAIT_MATURITY';d.loc[wait,'y']=np.nan
            add(name+'.csv',d)
        if sc=='base':add('aux.csv',read(h/'aux.csv.gz'))
        for f in ('orders','events','skip','decisions','cf_orders'):
            d=read(h/(f+'.csv.gz'))
            if 'px' in d:
                d=d.drop(columns=['px'])
                # Omit ex-date ratios and quoted budgets. Keep plan, action and timing.
                d.loc[d.kind.isin(['commit','ex']),'quantity']=np.nan
                if f=='cf_orders':
                    d=d[['task','key','t','kind','reason','eligible_at']]
            if f=='events':d=d.drop(columns=['P','N','sale_px','hold','wealth','static'])
            add(f+'.csv',d)
        # Run-length encoded end-of-day subledgers. Never reconstructible single-name price series.
        z=l.drop(columns=['nav','i']);changed=z.ne(z.shift()).any(axis=1)
        add('balances.csv',l.loc[changed].drop(columns='nav'))
        v=l[l.code!=MY].groupby(['i','arm']).nav.sum().unstack().reset_index()
        add('basket.csv',v)
        paths=np.load(h/'peers_mc.npy')
        add('mc_terminal.csv',pd.DataFrame({'draw':np.arange(1000),'peers_nav':paths[-1],'MY_nav':np.load(h/'MY_mc.npy')[-1]}))
        add('mc_stats.csv',pd.DataFrame({'i':np.arange(end.drop(MY).min()-len(paths)+2,end.drop(MY).min()+1),
              'mean_log':np.diff(np.log(paths),axis=0).mean(1),'sd_log':np.diff(np.log(paths),axis=0).std(1)}))
        add('mc_identity.csv',pd.DataFrame([[k,sha(h/'random'/(k+'.npy')),sha(h/'random'/(k+'.csv.gz'))] for k in end.index],columns=['code','ledger_sha','orders_sha']))
    print(tag,(PUB/(tag+'.tar.xz')).stat().st_size,flush=True)
if __name__=='__main__':
    for mode in ('pool','raw'):
        for sc in SCENES:bundle(mode,sc)
    manifest=[]
    for d in [*(PRIV/(m+'_'+s) for m in ('pool','raw') for s in SCENES),PRIV/'resume']:
        for f in sorted(d.rglob('*')):
            if f.is_file():manifest.append([str(f.relative_to(PRIV)),f.stat().st_size,sha(f)])
    save(PUB/'private_index.csv',manifest,'relative bytes sha256')

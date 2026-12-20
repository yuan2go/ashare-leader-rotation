"""No refitting. Evaluate the previously issued conditional predictions through each year end."""
from common import *
def main():
    f=read(base/'signals.csv.gz')
    d=f.merge(read(base/'labels.csv.gz'),on=['code','date'],how='left',validate='1:1')
    f=read(base/'fills.csv.gz');f=f[(f['case']=='base')&(f.action=='sell')&f.rule.isin(['A','B'])]
    annual=[];summary_rows=[]
    ref=read(base/'calibration.csv')
    for r,tag in zip(['A','B'],[1,2]):
        a=d[d.markF==tag].merge(f[f.rule==r][['code','signal','date']].rename(columns={'date':'sold'}),
                left_on=['code','date'],right_on=['code','signal'],how='left',validate='1:1')
        assert a.sold.notna().all()
        for g in ['MY','peers',*sorted(set(U.values())-{'MY'})]:
            q=a[a.group==g] if g!='peers' else a[a.code!=MY]
            for period in ['active','main','late','2023','2024','2025','2026']:
                lo,hi=periods[period] if period in periods else (period+'-01-01',period+'-12-31')
                end=min(hi,END[MY if g=='MY' else '000630'])
                s=q[(q.date>=lo)&(q.date<=end)]
                m=s[(s.end<=end)&(s.sold<=end)]
                for k in ['gain','miss','touch','heavy','down','tail']:
                    if len(m):
                        truth=m[k];b=m['base'+k];p=m['p'+k];c=m['c'+str(tag)+k]
                        l0,l1,l2=[((truth-j)**2).mean() for j in (b,p,c)]
                        if period=='active':
                            t=ref[(ref.win==period)&(ref['sample']==g)&(ref['set']==r+'_filled')&(ref.target==k)].iloc[0]
                            np.testing.assert_allclose([len(m),truth.mean(),l0,l1,l2],[t.n,t.actual,t.baseLoss,t.rawLoss,t.correctedLoss],atol=1e-10)
                        vals=[truth.mean(),b.mean(),p.mean(),c.mean(),l0,l1,l2,
                              1-l1/l0 if l0>0 else np.nan,1-l2/l0 if l0>0 else np.nan]
                    else:vals=[np.nan]*9
                    annual.append([g,period,r,k,len(s),len(m),*vals])
    z=table(annual,'sample period arm target issued mature actual train pred adjusted naiveLoss rawLoss adjustedLoss rawSkill adjustedSkill','annual.csv')
    # Use the same unit: cells count, not a significance test on possibly overlapping forecasts.
    q=z[(z.period.str.startswith('20'))&(z.mature>0)]
    for kind in ['peers','industry','MY']:
        d=q[q['sample'].isin(set(U.values())-{'MY'})] if kind=='industry' else q[q['sample']==kind]
        for (arm,k),v in d.groupby(['arm','target']):
            summary_rows.append([kind,arm,k,len(v),v.mature.sum(),v.mature.min(),v.mature.max(),
                     (v.rawSkill>0).sum(),(v.adjustedSkill>0).sum(),(v.actual>v.pred).sum()])
    table(summary_rows,'sample arm target cells mature smallest largest better correctedBetter actualAbovePred','skill_counts.csv')
    print(len(z),'forecast cells including explicit missing labels')
if __name__=='__main__':main()

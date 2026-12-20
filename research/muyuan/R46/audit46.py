"""Post-summary audit only. Never invoked by the prediction or account workflow."""
from base46 import (pd,np,TMP,OUT,CAL,FIRST,TRADERS,DATES,MY,Book,Rules,read,save,panel,universe,old,check)
from stats46 import matched
from fit46 import PRICE,VOL

def replay(m,by,skipped):
    b=Book("bridge",Rules("base"))
    for i in range(m.start,m.end+1):
        b.day(m,i)
        if i in by:
            key=by[i]
            assert old.authorize(b,m,i,key,key in skipped)==("VETO" if key in skipped else "SEND")
    return b.q,b.state(m,m.end)[6]

def bridge(mode,ms,e,steps,stocks):
    a=read(OUT/"accounts.csv")
    a=a[(a["mode"]==mode)&(a.scene=="base")].set_index(["code","arm"])
    for k,m in ms.items():
        sec=e[e.code==k].sort_values("i")
        by=sec.set_index("i").key.to_dict()
        skipped=set()
        start_q,start=replay(m,by,skipped)
        before,q=start,start_q
        assert abs(start-a.loc[(k,"B"),"nav"])<1.e-4
        for z in sec[sec.V_act=="VETO"].itertuples():
            skipped.add(z.key)
            units,nav=replay(m,by,skipped)
            steps.append([mode,k,m.g,z.key,z.date,z.status,-z.y*10000,nav-before,units-q])
            before,q=nav,units
        assert abs(before-a.loc[(k,"V"),"nav"])<1.e-4
        assert abs(q-a.loc[(k,"V"),"units"])<1.e-5
        y=sec.dropna(subset=["y"])
        stocks.append([mode,k,m.g,len(skipped),len(y),-y[y.V_act=="VETO"].y.sum()*1e4,
                      start,before,before-start,before/start-1,q-start_q])


def nearest(i,positions):
    options=[j-i for j in positions if abs(j-i)<=2]
    return min(options,key=lambda a:(abs(a),a)) if options else np.nan

def peaks(ms,mode,e):
    rows=[];dates=[]
    for k,m in ms.items():
        eligible=np.flatnonzero(m.high & (np.arange(len(CAL))>=FIRST)&(np.arange(len(CAL))<=m.end))
        b=e[e.code==k]
        alerts=[j for j in eligible if m.F.get(j,False)]
        sig=[eligible,alerts,b.i.values,b[b.V_act.eq("SEND")].i.values]
        price=m.c*m.mult
        for i in range(FIRST,m.end-4):
            p=price[i-5:i+6]
            if m.stale[i-5:i+6].any() or not np.isfinite(p).all():continue
            if np.argmax(p)==5 and p[6:].min()<=p[5]*.97:
                rows.append([mode,k,m.g,CAL[i],i,*(nearest(i,j) for j in sig)])
        if k==MY:
            for day in DATES:
                i=m.idx[day]
                dates.append([mode,day,*(nearest(i,j) for j in sig)])
    return rows,dates

def split(z):
    offer=z.offered
    for label,q in [("all",z),("B",z[offer]),("outside",z[~offer]),
                    ("outside_F",z[~offer&z.F]),("outside_nonF",z[~offer&~z.F])]:
        yield label,q

def count(q):
    return [len(q),q["first"].eq("DOWN").sum(),q["first"].eq("UP").sum(),
        q["first"].eq("NONE").sum(),(q.second_down>=0).sum(),q.timely.sum(),
        q.K.gt(1e-12).sum(),q.y.gt(0).sum(),q.loss.ge(.05).sum(),q.y.mean(),q.K.mean()]

def paths(r,mode,sample):
    out=[]
    for scope,q in split(r):
        for part,v in [("total",q),*q.groupby("year"),*q.groupby("group"),*q.groupby("first"),
                 ("later_down",q[q["first"].eq("UP") & q.second_down.ge(0)]),
                 ("up_no_down",q[q["first"].eq("UP") & q.second_down.lt(0)]),
                 ("late_down",q[q.second_down.ge(245)]),
                 ("near",q[q.near.eq(True)&q.reason.eq("timeout")]),
                 ("gap_first",q[q.gap.eq(True)]),("sale_gap3",q[q.sold_gap.abs().ge(.03)]),
                 ("wave_first",q[q.waveIndex.eq(1)]),("wave_later",q[q.waveIndex.gt(1)])]:
            out.append([mode,sample,scope,part,*count(v)])
    return out

def features(z):
    rows=[]
    for g,t in [("peers",z[z.code!=MY]),*z.groupby("group")]:
        t=t[t.hit]
        for x in PRICE+VOL:
            a=t[t[x].notna()]
            cols=[x,"actual_dn","K","timely"]
            grp=a.groupby(["code","year","bucket"])[cols]
            diff=a[cols]-grp.transform("mean")
            support=grp.transform("size").gt(1).sum()
            val=diff.corr().iloc[0,1:]
            rows.append([g,x,len(t),len(a),int(support),*val])
    return rows

def main():
    check()
    ms=universe()
    steps,stocks,ref,dates,summary,comparisons,uni,waves=[],[],[],[],[],[],[],[]
    for mode in ("pool","raw"):
        sub=panel(ms,mode)
        e=read(TMP/(mode+"_base")/"events.csv")
        bridge(mode,sub,e,steps,stocks)
        pr,ds=peaks(sub,mode,e)
        ref.extend(pr);dates.extend(ds)
        t=read(TMP/(mode+"_targets.csv"))
        t["F"]=[sub[k].F.get(i,False) for k,i in zip(t.code,t.i)]
        t["wave"]=t.groupby("code").i.diff().fillna(6).gt(5).cumsum()
        t["waveIndex"]=t.groupby(["code","wave"]).cumcount()+1
        raw=read(TMP/(mode+"_features.csv.gz"))
        t[PRICE+VOL]=raw[PRICE+VOL]
        z=matched(t,read(TMP/(mode+"_forecast.csv.gz")),e)
        v=z[z.arm=="V"].copy()
        if mode=="pool":uni=features(v)
        for (k,w),q in v.groupby(["code","wave"]):
            waves.append([mode,k,w,q.date.min(),q.date.max(),q.F.sum(),q.offered.sum(),*count(q)])
        for sample in ["MY","peers"]:
            r=v[(v.code==MY)==(sample=="MY")]
            summary.extend(paths(r,mode,sample))
            for scope,q in split(r):
                for by in (["daily","intrabar"] if sample=="MY" else ["daily"]):
                    for (a,b),c in q.groupby(["first",by]):
                        comparisons.append([mode,sample,scope,by,a,b,len(c)])
        k=v[v.code==MY]
        cols="code i first p_dn p_up p_none ek pct veto pre_depth daily intrabar".split()
        b=e[e.code==MY].merge(k[cols],on=["code","i"],how="left",validate="one_to_one")
        save(OUT/(mode+"_muyuan.csv"),b)
    common="n dn up none any_down early positive_K positive_y severe mean_Y mean_K"
    save(OUT/"bridge.csv",steps,"mode code group key date status local_bp terminal_delta units_delta")
    save(OUT/"terminal.csv",stocks,"mode code group veto n summed_local_bp B V terminal_delta relative units_delta")
    save(OUT/"peaks.csv",ref,"mode code group date i high F B V")
    save(OUT/"offsets.csv",dates,"mode date high F B V")
    save(OUT/"paths.csv",summary,"mode sample scope part "+common)
    save(OUT/"waves.csv",waves,"mode code wave start end F offered "+common)
    save(OUT/"resolution.csv",comparisons,"mode sample scope reference first alternate n")
    save(OUT/"factors.csv",uni,"group feature touched observed mixed_support corr_down corr_K corr_cover")
    print(len(steps),"terminal effects",len(ref),"peak markers",len(waves),"wave rows")

if __name__=="__main__":main()

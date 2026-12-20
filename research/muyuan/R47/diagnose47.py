"""Post-decision-only diagnostics. No training, no new trade thresholds."""
from base47 import MY,OUT,TMP,R46,FIRST,CAL,read,save,np,pd,check,universe,panel
from stats47 import matched
from audit46 import nearest

def summarize(z):
    s=z.P_act
    return [len(z),s.sum(),z.second.eq("DOWN").sum(),z.second.eq("UP").sum(),z.second.eq("NONE").sum(),
            z.timely.sum(),(z.A>0).sum(),(z.dK>0).sum(),z.A.mean()*1e4,z.dK.mean()*1e4,
            z.P_A.mean()*1e4,z.P_fall.mean(),(s*z.A).sum()*1e4,(s*z.dK).sum()*1e4]

def groups(z):
    yield "all","all",z
    for c in ["group","pattern","phase","second","timely","P_act"]:
        for name,g in z.groupby(c):yield c,name,g
    for name,g in z.groupby([z.P_act,z.timely]):yield "acted_fall",str(int(name[0]))+"_"+str(int(name[1])),g
    for name,g in z.groupby(z.date.str[:4]):yield "year",name,g

def run():
    check()
    full=universe()
    path=[];waves=[];markers=[];waterfall=[];raw=[]
    for mode in ["pool","raw"]:
        ms=panel(full,mode)
        all_t=read(TMP/(mode+"_targets.csv"))
        z=matched(all_t,read(TMP/(mode+"_forecast.csv.gz")))
        t=all_t[all_t.i>=FIRST].copy()
        e=read(TMP/(mode+"_base")/"events.csv")
        e=e.merge(t[["code","i","first","hit_day"]],on=["code","i"],validate="one_to_one")
        assert len(e)==len(read(TMP/(mode+"_base")/"events.csv"))
        peaks=read(R46/"report/peaks.csv")
        for name in ["MY","peers"]:
            tag=[mode,name]
            sub=e[e.code.eq(MY)==(name=="MY")].copy()
            sub["route"]=np.select([sub.matured<0,sub.legal,sub.t>=0,sub["first"].eq("UP")],
                                    ["UNRESOLVED","LEGAL","LAST_SLOTS","AFTER_R0"],"OTHER")
            for (u,v),g in sub.groupby(["first","route"],dropna=False):
                waterfall.append([*tag,u,v,len(g),g.timely.sum(),g.P_act.sum()])
            if name=="MY":
                sub["touch_date"]=[CAL[j//48] if j>=0 else None for j in sub.t]
                save(OUT/(mode+"_muyuan.csv"),sub)
            q=sub[(sub.matured>=0)&sub.legal]
            a=z[z.code.eq(MY)==(name=="MY")]
            within=a.event.isin(sub.code+"s"+sub.i.astype(str))
            for scope,d in [("B",q),("H_R",a),("outside_B",a[~within]),("H_R_matched",a[within])]:
                for part,key,b in groups(d):
                    path.append([*tag,scope,part,key,*summarize(b)])
            # First signal is distinct from every F and from the second signal.
            f=t[(t.code.eq(MY)==(name=="MY"))&(t.mark==1)].copy()
            def delay(r):
                m=ms[r.code]
                return next((j for j in (1,2,3) if m.alert.get(r.i+j)==2),0 if r.i+3<=m.end else -1)
            f["lag"]=[delay(r) for r in f.itertuples()]
            raw.append(f.assign(mode=mode))
            confirmed=f[f.lag>0]
            for status,g in [("first",f),("confirmed",confirmed),("alone",f[f.lag==0]),("pending",f[f.lag==-1])]:
                m=g[g.matured>0]
                waves.append([*tag,status,len(g),len(m),m.y.mean()*1e4,m.K.mean()*1e4,
                              (m.y>0).sum(),m.legal.sum(),(m.loss>=.05).sum()])
            p=peaks[(peaks["mode"]==mode)&(peaks.code.eq(MY)==(name=="MY"))]
            for r in p.itertuples():
                candidates=f[f.code==r.code]
                marker=[nearest(r.i,b.i.to_numpy()) for b in [candidates,candidates[candidates.lag>0],
                        candidates[candidates.lag==0]]]
                markers.append([*tag,r.code,r.date,r.i,r.high,r.F,*marker,r.B])
    save(OUT/"paths.csv",path,"mode sample scope part value n acted down up neither fall positive_A positive_K A_bp dK_bp pred_A_bp pred_fall total_P_A_bp total_P_dK_bp")
    save(OUT/"waves.csv",waves,"mode sample kind n mature y_bp K_bp positive legal severe")
    save(OUT/"peaks.csv",markers,"mode sample code date i high F first confirmed_first alone_first B")
    save(OUT/"routes.csv",waterfall,"mode sample first route n fall acted")
    save(OUT/"first.csv.gz",pd.concat(raw,ignore_index=True))
    print(len(path),"strata",len(markers),"peaks",sum(map(len,raw)),"first alerts")

if __name__=="__main__":run()

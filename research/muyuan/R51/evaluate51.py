"""R51 public paired analyses, warning diagnostics, aggregation."""
import numpy as np
import pandas as pd
from paths51 import (D, H, MY, CAL, START, OUT, MODELS, TASKS, guard,
                     read, save, prior)
from stats51 import scores,estimate

OBS = TASKS+["recovery","safe_days"]
ALARMS = "exhaust divergence longer slowing weakening topT topX".split()


def signals(t):
    a = t.copy()
    ok = a.status=="OK"
    a["longer"] = (a.spacing>0)&(a.few==0)
    a["slowing"] = a.acc<=-10
    a["weakening"] = a.v<=-10
    for m in ["T","X"]:
        a["pct"+m] = a.groupby("code")["R_"+m].transform(lambda x:prior.rank(x.to_numpy()))
        a["top"+m] = a["pct"+m]>=.90
    for alarm in ALARMS:
        fired = a[alarm].eq(1)&ok
        a[alarm] = fired.astype(int)
        a[alarm+"_first"] = (fired&(~fired.shift(fill_value=False)|a.code.ne(a.code.shift()))).astype(int)
        spaced = np.zeros(len(a),dtype=int)
        for _,g in a[fired].groupby("code"):
            prev = -10
            for j,i in zip(g.index,g.i):
                if i-prev>=10:
                    spaced[j] = 1
                    prev = i
        a[alarm+"_spaced"] = spaced
    return a


def warnings(t,panel,rows):
    for key,g in [("both",t),("up",t[t.d==1]),("down",t[t.d==-1])]:
        for alarm in ALARMS:
            coverage = g.status=="OK"
            if alarm.startswith("top"):
                coverage &= g["pct"+alarm[-1]].notna()
            eligible = g[coverage&(g.label=="READY")]
            for mode in ["","_first","_spaced"]:
                chosen = g[g[alarm+mode]==1]
                q = chosen[chosen.label=="READY"]
                tp = int(q.R.sum())
                positives = int(eligible.R.sum())
                rows.append([panel,key,alarm,mode.strip("_") or "daily",len(eligible),positives,
                             len(chosen),len(q),tp,tp/positives if positives else np.nan,
                             *q[OBS].mean(),(q.loc[q.R==1,"safe_days"]+1).mean()])


def states(t,h,panel,rows):
    g = t[t.label=="READY"].copy()
    def classify(col):
        return np.select([g.incomplete==1,col>=10,col<=-10],["missing","plus","minus"],default="flat")
    g["speed"] = classify(g.v)
    g["accel"] = classify(g.acc)
    g["phase"] = np.select([g.incomplete==1,(g.v>0)&(g.acc<0),(g.v>0)&(g.acc>=0),
                             (g.v<0)&(g.acc<0),(g.v<0)&(g.acc>=0)],
                            ["missing","rising_slower","rising_faster","falling_faster",
                             "falling_slower"],default="level")
    g["duration"] = pd.cut(g.age,[0,5,10,20,60],labels=["1-5","6-10","11-20","21-60"])
    for name,u in [("all",g),("stable",g[g.stable==1]),("stable_up",g[(g.d==1)&(g.stable==1)]),
                   ("stable_down",g[(g.d==-1)&(g.stable==1)])]:
        for dim in ["speed","accel","phase","duration","exhaust","divergence"]:
            for k,r in u.groupby(dim,observed=True):
                rows.append([h,panel,name,dim,k,len(r),*r[OBS].mean(),r.S.mean()])


def paired(t,pairs):
    ref = t.set_index(["code","i"])
    p = pairs.copy()
    for arm in ["pos","neg"]:
        q = ref.loc[list(zip(p.code,p[arm]))].reset_index(drop=True)
        assert (q.d==p.d).all() and q.stable.eq(1).all()
        speed = p.kind=="speed"
        assert ((q.v[speed]>=10) if arm=="pos" else (q.v[speed]<=-10)).all()
        assert (q["first"][~speed].eq(1) if arm=="pos" else q.exhaust[~speed].eq(0)).all()
        for col in ["date","label","S"]+OBS:
            p[arm+"_"+col] = q[col]
    assert (p.S_gap<=8).all() and (p.return_gap<=.03).all() and (p.vol_ratio<=1.3).all()
    assert (p.pos-p.neg).abs().between(10,252).all()
    rows = []
    for panel,codes in [("MY",t.code==MY),("peers",t.code!=MY)]:
        for side,mask in [("both",codes),("up",codes&(t.d==1)),("down",codes&(t.d==-1))]:
            u = t[mask&(t.stable==1)]
            for kind in ["speed","fade"]:
                pos = u.v>=10 if kind=="speed" else u["first"]==1
                neg = u.v<=-10 if kind=="speed" else u.exhaust==0
                q = p[(p.kind==kind)&p.code.isin(u.code.unique())]
                if side!="both":
                    q = q[q.d==(1 if side=="up" else -1)]
                assert not pd.concat([q[["code","pos"]].rename(columns={"pos":"i"}),
                                      q[["code","neg"]].rename(columns={"neg":"i"})]).duplicated().any()
                ready = q[(q.pos_label=="READY")&(q.neg_label=="READY")]
                for col in OBS:
                    a,b = (ready[k+"_"+col] for k in ["pos","neg"])
                    rows.append([panel,side,kind,col,pos.sum(),neg.sum(),len(q),len(ready),
                                 a.mean(),b.mean(),(a-b).mean(),*ready[["S_gap","return_gap","vol_ratio"]].mean()])
    return p,pd.DataFrame(rows,columns=("panel side kind target candidate_pos candidate_neg pairs ready "
                                       "pos neg diff S_gap return_gap vol_ratio").split())


def evaluate(dest=OUT):
    guard()
    rows,cal,diag,alerts,counts = [],[],[],[],[]
    for h in H:
        t = read(OUT/f"events{h}.csv.xz")
        counts.append(t.groupby(["code","status","label"]).size().reset_index(name="n").assign(h=h))
        if h==10:
            t = signals(t)
            peers = t[(t.code!=MY)&(t.label=="READY")]
            a,b = estimate(peers)
            save(a,"tests.csv",dest)
            save(b,"contrasts.csv",dest)
            p,s = paired(t,read(OUT/"pairs.csv"))
            save(p,"paired.csv.xz",dest)
            save(s,"match_summary.csv",dest)
            save(t[t.code==MY],"muyuan10.csv",dest)
            save(t[["code","date","R","K","P","label","pctT","pctX"]+
                   [k+v for k in ALARMS for v in ["","_first","_spaced"]]],"alerts.csv.xz",dest)
        for panel,u in [("peers",t[t.code!=MY]),("MY",t[t.code==MY])]:
            scores(u[u.label=="READY"],h,panel,rows,cal)
            states(u,h,panel,diag)
            if h==10:
                warnings(u,panel,alerts)
    save(pd.concat(counts),"counts.csv",dest)
    save(pd.DataFrame(rows,columns="h panel dimension key task n rate".split()+MODELS+
                      ["auc_"+m for m in MODELS]+["gain_X"]),"scores.csv",dest)
    save(pd.DataFrame(cal,columns="h panel task model bin n p y".split()),"calibration.csv",dest)
    save(pd.DataFrame(diag,columns="h panel subset dimension state n".split()+OBS+["mean_S"]),"states.csv",dest)
    save(pd.DataFrame(alerts,columns=("panel side alarm mode eligible events issued ready hits recall".split()+
                                      OBS+["mean_hit_day"])),"warnings.csv",dest)


if __name__=="__main__":
    evaluate()

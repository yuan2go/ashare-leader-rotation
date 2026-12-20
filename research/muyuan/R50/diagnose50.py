"""Post hoc diagnostics only. See diagnostic_plan.md."""
import numpy as np
import pandas as pd
from trend50 import MY,OUT,save,inputs,features,targets,windows,CAL
from evaluate50 import load


def first(t):
    chosen = []
    for _,g in t.groupby("code"):
        last = -10
        for i,j in zip(g.index[g.band=="strong"],g.i[g.band=="strong"]):
            if j-last>=10:
                chosen.append(i)
                last = j
    return t.index.isin(chosen)


def episodes(t):
    assert t.index.is_unique and t.equals(t.sort_values(["code","i"]))
    onset = t.code.ne(t.code.shift())|t.band.ne(t.band.shift())|t.d.ne(t.d.shift())
    subset = first(t)
    rows,detail = [],[]
    for rule,mask in [("onset",onset),("later",~onset),("spaced",subset)]:
        for panel,ind in [("peers",t.code!=MY),("MY",t.code==MY)]:
            q = t.loc[mask&ind&t.status.eq("OK")]
            for (d,band),u in q.groupby(["d","band"]):
                a = u[u.label=="READY"]
                rows.append([panel,rule,d,band,len(u),len(a),*a[["F","P","R","recovery"]].mean()])
                if panel=="MY" and band=="strong":
                    detail.append(u[["date","label","d","S","F","P","R","recovery"]].assign(rule=rule))
    return (pd.DataFrame(rows,columns="panel rule d band issued ready F P R recovery".split()),
            pd.concat(detail))


def run():
    t = load(10)
    for name,frame in zip(["episodes","my_strong"],episodes(t)):
        save(frame,name+".csv")
    items = []
    for k,a,_,_ in inputs():
        f = features(a)
        y = targets(a,f,10)
        r = t[(t.code==k)&(t.label=="READY")].set_index("i")
        ix = r.index.to_numpy()
        assert (y.loc[ix,"R"]==r.R).all()
        path = windows(np.log(a.c.to_numpy()),11)[ix]
        z = r.d.to_numpy()[:,None]*(path[:,1:]-path[:,[0]])
        hit = z<=-.05
        r["fixed"] = ((hit[:,:-1]&hit[:,1:]).any(1)&(z[:,-1]<=-.025)).astype(float)
        r["sigma"] = f.loc[ix,"sigma"]
        r["barrier"] = r.sigma*.75*np.sqrt(10)
        r["future_sigma"] = np.diff(path,axis=1).std(1,ddof=1)
        r[["signed","adverse"]] = y.loc[ix,["signed","adverse"]]
        items.append(r)
    df = pd.concat(items)
    rows = []
    cols = "sigma barrier future_sigma signed adverse".split()
    for panel,sub in [("peers",df[df.code!=MY]),("MY",df[df.code==MY])]:
        for side,q in [("both",sub),("up",sub[sub.d==1]),("down",sub[sub.d==-1])]:
            for band,u in q.groupby("band"):
                rows.append([panel,side,band,len(u),u.R.mean(),u.fixed.mean(),*u[cols].mean(),*u[cols].median()])
    save(pd.DataFrame(rows,columns="panel side band n R fixed".split()+cols+["med_"+k for k in cols]),"barrier.csv")


if __name__=="__main__":
    run()

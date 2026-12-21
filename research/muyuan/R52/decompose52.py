"""Post hoc only. Split the heterogeneous non-candidate comparison, without refitting."""
import numpy as np
import pandas as pd
from factors52 import read, save, OUT, MY, START, STOP, guard
from metrics52 import draws, ci


def report(dest):
    t = read(OUT/"events10.csv.xz")
    t = t[t.label=="READY"]
    rows = []
    for panel,g in [("peers",t[t.code!=MY]),("MY",t[t.code==MY])]:
        for k,sub in [("newhigh",g[g.breakout==1]),("not_newhigh",g[g.breakout!=1])]:
            a = sub.candidate==1
            b = (sub.control==1)&~a
            c = sub.control==0
            assert (a.astype(int)+b+c==1).all()
            for name,u,v in [("pressure vs same filters",a,b),
                             ("filters only vs outside",b,c),
                             ("pressure vs outside",a,c)]:
                x,y = sub[u],sub[v]
                diff = x.U.mean()-y.U.mean()
                lo,hi = np.nan,np.nan
                if panel=="peers" and min(len(x),len(y))>=100 and min(x.i.nunique(),y.i.nunique())>=50:
                    day = np.zeros((STOP-START+1,4))
                    np.add.at(day,sub.i.values-START,np.column_stack([u,v,u*sub.U,v*sub.U]))
                    n,m,p,q = draws(day,60).T
                    if min(n.min(),m.min())>0:
                        z = p/n-q/m
                        assert abs(z[0]-diff)<1e-12
                        lo,hi = ci(z)
                rows.append([panel,k,name,len(x),x.U.sum(),x.U.mean(),len(y),y.U.sum(),y.U.mean(),diff,lo,hi])
    save(pd.DataFrame(rows,columns="panel cohort contrast n1 hit1 rate1 n2 hit2 rate2 diff low high".split()),
         "posthoc.csv",dest)


if __name__=="__main__":
    guard()
    report(OUT)

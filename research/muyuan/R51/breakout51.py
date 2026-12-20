"""Second post hoc control. Look for extra information *within* a new high/low."""
import sys
import numpy as np
import pandas as pd
from tempfile import TemporaryDirectory
from pathlib import Path
from paths51 import MY, OUT, guard, read, save, sha


def run(folder):
    t = read(OUT/"events10.csv.xz").merge(read(OUT/"pivot_clock.csv.xz"),
        on=["code","i"],validate="one_to_one")
    assert len(t)==940*21
    t["lead"] = np.nan
    for _,g in t.groupby("code"):
        for j in range(5,0,-1):
            hit = (g.extreme.shift(-j)==g.d)&(g.complete==1)
            t.loc[g.index[hit],"lead"] = j
    t["entry"] = ((t.new==1)&((t.new.shift()!=1)|(t.d!=t.d.shift())|(t.code!=t.code.shift())))
    # Missing strength lookback means no observed contrast, not absence of divergence.
    t = t[(t.new==1)&(t.complete==1)&(t.incomplete==0)&(t.label=="READY")].copy()
    t["early"] = t.lead.notna()
    t["same"] = t.extreme==t.d
    save(t["code date d entry divergence lead early same F P R K".split()],"breakout_events.csv.xz",folder)
    rows = []
    for panel,q in [("MY",t[t.code==MY]),("peers",t[t.code!=MY])]:
        for side,u in [("both",q),("high",q[q.d==1]),("low",q[q.d==-1])]:
            for sample,v in [("daily",u),("first",u[u.entry])]:
                for group,a in [("all",v),("div",v[v.divergence==1]),("other",v[v.divergence==0])]:
                    rows.append([panel,side,sample,group,len(a),a.early.sum(),a.early.mean(),
                                 a.same.mean(),*a[["F","P","R","K"]].mean()])
    save(pd.DataFrame(rows,columns="panel side sample group n hits early same F P R K".split()),"breakout.csv",folder)


if __name__=="__main__":
    guard()
    if sys.argv[1:]==["build"]:
        run(OUT)
    else:
        with TemporaryDirectory() as tmp:
            run(Path(tmp))
            for p in Path(tmp).iterdir():
                assert sha(p)==sha(OUT/p.name)
            print("breakout control verified")

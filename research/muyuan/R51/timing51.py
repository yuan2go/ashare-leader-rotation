"""Exploratory pivot timing. This code runs after predictions and never feeds them."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import pandas as pd
from paths51 import OUT, MY, START, CAL, prior, guard, save, read, sha
from evaluate51 import ALARMS,signals


def pivots():
    rows = []
    for k,a,_,_ in prior.inputs():
        c = a.c.to_numpy()[START:]
        for i,v in enumerate(c):
            side = 0
            if 5<=i<len(c)-5:
                near = np.r_[c[i-5:i],c[i+1:i+6]]
                side = 1 if v>near.max() else -1 if v<near.min() else 0
            complete = 10<=i<len(c)-10 and np.isfinite(c[i-10:i+11]).all()
            rows.append([k,i+START,int(complete),side])
    return pd.DataFrame(rows,columns=["code","i","complete","extreme"])


def timing(frame,dest):
    t = signals(read(OUT/"events10.csv.xz")).merge(frame,on=["code","i"],validate="one_to_one")
    assert len(t)==21*(len(CAL)-START)
    details,totals = [],[]
    for code,g in t.groupby("code"):
        for d in [1,-1]:
            peaks = g.loc[g.extreme==d,"i"].to_numpy()
            assert (np.diff(peaks)>5).all()
            for alarm in ALARMS:
                use = (g.d==d)&(g.complete==1)
                if alarm.startswith("top"):
                    use &= g["pct"+alarm[-1]].notna()
                days = g.i[use].values
                flags = g[alarm+"_first"][use].values.astype(bool)
                n = len(days)
                # Disjoint five-day advance windows for same-side strict extrema.
                lo = np.searchsorted(days,peaks-5)
                hi = np.searchsorted(days,peaks)
                active = hi>lo
                def first(start,stop):
                    a,b = np.searchsorted(days,[start,stop])
                    hits = days[a:b][flags[a:b]]
                    return int(hits[0]) if len(hits) else -1
                before = same = late = 0
                for p,qualify in zip(peaks,active):
                    i,j,k = first(p-5,p),first(p,p+1),first(p+1,p+6)
                    before += int(i>=0)
                    same += int(j>=0)
                    late += int(k>=0)
                    details.append([code,d,alarm,CAL[p],int(qualify),
                                    *[CAL[m] if m>=0 else "" for m in [i,j,k]],p-i if i>=0 else np.nan])
                if n>1:
                    # All nonzero circular offsets on the direction-specific clock.
                    offsets = np.arange(n)[:,None]
                    cs = np.r_[0,np.tile(flags,2).cumsum()]
                    freq = (cs[offsets+hi]>cs[offsets+lo]).sum(1)
                    assert freq[0]==before and max(freq)<=flags.sum()
                    assert freq[1]==sum(np.roll(flags,-1)[a:b].any() for a,b in zip(lo,hi))
                    reference = freq[1:].mean()
                else:
                    reference = float(before)
                totals.append([code,d,alarm,n,flags.sum(),len(peaks),active.sum(),
                               before,same,late,reference])
    cols = "opportunities alerts total eligible early same late reference".split()
    stat = pd.DataFrame(totals,columns=["code","d","alarm"]+cols)
    save(stat,"timing_stock.csv",dest)
    save(pd.DataFrame(details,columns="code d alarm pivot eligible early same late lead".split()),
         "pivot_hits.csv.xz",dest)
    rows = []
    for panel,t in [("MY",stat[stat.code==MY]),("peers",stat[stat.code!=MY])]:
        for side,u in [("both",t),("high",t[t.d==1]),("low",t[t.d==-1])]:
            v = u.groupby("alarm")[cols].sum().reset_index()
            v["precision"] = v.early/v.alerts.replace(0,np.nan)
            v["coverage"] = v.early/v.eligible.replace(0,np.nan)
            v["null_precision"] = v.reference/v.alerts.replace(0,np.nan)
            rows.append(v.assign(panel=panel,side=side))
    save(pd.concat(rows),"timing.csv",dest)


if __name__=="__main__":
    guard()
    if sys.argv[1:]==["build"]:
        frame = pivots()
        save(frame,"pivot_clock.csv.xz")
        timing(frame,OUT)
    elif len(sys.argv)==1:
        with TemporaryDirectory() as tmp:
            timing(read(OUT/"pivot_clock.csv.xz"),Path(tmp))
            for p in Path(tmp).iterdir():
                assert sha(p)==sha(OUT/p.name)
            print("post hoc timing verified")
    else:
        raise SystemExit("build with historical inputs or verify without arguments")

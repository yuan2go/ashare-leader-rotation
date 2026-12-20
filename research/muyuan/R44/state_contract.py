"""Unfitted engineering candidate. Never imported by R44 accounts, weights or signals."""
from math import isfinite
from replay import MY, REPORT, Book, Rules, universe, sell_pre, lock, read, save
import numpy as np

def scale_free(state):
    """Subtract dependence on the unit of an adjusted share, preserving execution ratios."""
    p,inventory,available,quantity,fee,quoted = state
    if (not all(map(isfinite,state)) or min(p,inventory,available,quantity)<=0
            or quantity>available or available>inventory or fee<0):
        raise ValueError("unknown or inconsistent pre-trade state")
    return np.array([available/inventory,quantity/available,fee/(p*quantity),quoted])

def main():
    from replay import PRIVATE
    ms=universe()
    tab=read(PRIVATE/"pool_base"/"decisions.csv")
    rows=[]
    for k,events in tab.groupby("code"):
        m=ms[k].mode(False)
        h=Book("H_R",Rules())
        start=m.start
        for e in events.itertuples():
            for i in range(start,e.i+1):h.day(m,i)
            start=e.i+1
            s=sell_pre(m,h,e=lock(m,h,e.i,"H"))
            z=scale_free(s)
            errors=[]
            for factor in (.5,2.):
                equiv=[s[0]/factor,*(v*factor for v in s[1:4]),*s[4:]]
                errors.append(max(abs(z-scale_free(equiv))))
            assert max(errors)<1e-12
            rows.append([k,e.key,max(errors),*z])
    out=np.array([v[3:] for v in rows])
    save(REPORT/"state_contract.csv",rows,"code key max_error available_ratio planned_ratio fee_ratio quoted")
    print(len(rows),"rows. Value ranges",np.ptp(out,axis=0))
    for field in range(6):
        bad=s.copy();bad[field]=np.nan
        try:scale_free(bad)
        except ValueError:continue
        raise AssertionError("invalid state accepted")

if __name__=="__main__":main()

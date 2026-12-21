"""Delayed issuer snapshots, for contextual checks only. Not imported in feature construction."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import pandas as pd
import numpy as np
from factors52 import HERE, OUT, MY, CAL, read, save, guard, sha


def report(dest):
    filings = pd.read_csv(HERE/"holders.csv",dtype={"doc":str})
    assert filings.period.is_monotonic_increasing and (filings.disclosure>filings.period).all()
    a = read(OUT/"muyuan10.csv")
    rows,periods = [],[]
    for j,r in filings.iterrows():
        q = pd.Period(r.period,freq="Q")
        cut = q.start_time.date().isoformat()
        avail = CAL[CAL.searchsorted(r.disclosure,side="right")]
        assert avail>r.disclosure
        window = a[(a.date>=cut)&(a.date<=r.period)]
        signals = window[window.status=="OK"]
        after = a[a.date==avail].iloc[0]
        periods.append([r.period,r.disclosure,avail,len(window),len(signals),signals.candidate.sum(),
                        signals.persistent.sum(),signals.absorb.sum(),after.status,after.label,after.U])
        for k in filings.columns[4:]:
            cur = r[k]
            prev = filings.loc[j-1,k] if j else np.nan
            url = "https://static.cninfo.com.cn/finalpage/"+r.disclosure+"/"+r.doc+".PDF"
            rows.append([r.period,r.disclosure,avail,k,cur,cur-prev,url,r.pages])
    save(pd.DataFrame(rows,columns="period disclosure available account shares change source pages".split()),
         "disclosures.csv",dest)
    save(pd.DataFrame(periods,columns=("period disclosure available sessions usable candidate persistent "
                                     "absorb available_status available_label available_U").split()),
         "quarters.csv",dest)
    # Selected public counterexamples only. Do not infer absence on unobserved dates.
    blocks = pd.DataFrame([["2026-09-08",184000],["2026-10-12",263000],["2026-11-04",679600]],
                          columns=["date","shares"])
    blocks["buyer"] = blocks["seller"] = "机构专用"
    blocks["after"] = [CAL[CAL.searchsorted(v,side="right")] for v in blocks.date]
    blocks["source"] = "https://basic.10jqka.com.cn/002714/"
    blocks.loc[2,"source"] = "https://www.stcn.com/article/detail/4322521.html"
    save(blocks.merge(a[["date","status","candidate","persistent","absorb","label","U"]],
                      on="date",validate="one_to_one"),"blocks.csv",dest)


if __name__=="__main__":
    guard()
    if sys.argv[1:]==["build"]:
        report(OUT)
    else:
        with TemporaryDirectory() as tmp:
            report(Path(tmp))
            for p in Path(tmp).iterdir():
                assert sha(p)==sha(OUT/p.name)
            print("disclosure arithmetic verified")

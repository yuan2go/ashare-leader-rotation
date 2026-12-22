"""Post-hoc source diagnostic, independent of targets and predictions."""
import json
from pathlib import Path
import sys

import pandas as pd
import pyarrow.parquet as pq

from audit import AMT, CAL, KEY, POOL, amount_ratio, digest, save


def check(lake,out):
    manifest=json.loads((out/"inputs.lock").read_bytes())["sources"]
    ix=CAL.get_indexer(pd.read_csv(out/"market.csv",parse_dates=["trade_date"]).trade_date)
    assert ix.min()>0 and ix.max()+1<len(CAL)
    days=CAL[sorted(set(ix-1)|set(ix)|set(ix+1))]
    parts=[]
    for root,cols in [(lake/"sidecars/moneyflow_oos",AMT),
                      (next((lake/"step1b_catalogs").glob("*-8ba027d4663de16e")),["amount"])]:
        path=root/"snapshot_manifest.json"
        assert digest(path)==manifest[root.name]
        files=[]
        for file in json.loads(path.read_bytes())["files"]:
            name=file["path"]
            if cols!=AMT and not name.startswith("raw_daily_bars/"):
                continue
            if not any(("year="+str(t.year)) in name and
                       (cols==AMT or f"month={t.month:02d}" in name) for t in days):
                continue
            assert digest(root/name)==file["sha256"]
            tab=pq.ParquetFile(root/name).read(columns=KEY+cols,use_threads=False).to_pandas(date_as_object=False)
            files.append(tab[tab.trade_date.isin(days)&~tab.ts_code.str[:6].isin(POOL)])
        parts.append(pd.concat(files).set_index(KEY,verify_integrity=True))
    ratio=amount_ratio(parts[0].join(parts[1])).unstack()
    rows=[]
    for i in ix:
        a=ratio.loc[CAL[i-1:i+2]].T.dropna()
        for name,g in [("combined",a),*a.groupby(a.index.str[-2:])]:
            rows.append([str(CAL[i].date()),name,len(g),*g.lt(.99).sum().tolist()])
    report=pd.DataFrame(rows,columns="date market n prior short next".split())
    report.to_csv(out/"venue.csv",index=False)
    v=report[report.market=="combined"]
    b=v[v.short>=v.n*.5]
    print(b)
    save(out/"venue.json",dict(total_days=len(v),higher_than_both=int((v.short>v[["prior","next"]].max(axis=1)).sum()),
        widespread_days=len(b),matched_stock_days=int(b.n.sum()),previous=int(b.prior.sum()),
        current=int(b.short.sum()),following=int(b.next.sum())))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    check(*map(Path,sys.argv[1:]))

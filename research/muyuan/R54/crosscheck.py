"""Independent outcome & skill check using R34 closes, not R53 labels."""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd

from audit import CAL, END, MY, ROOT, START, digest, save


def check(ev,out):
    audit=json.loads((out/"inputs.lock").read_bytes())
    assert all(digest(out/k)==v for k,v in audit["files"].items())
    pred=pd.read_parquet(out/"eval.parquet")
    assert digest(out/"eval.parquet")==json.loads((out/"eval.lock").read_bytes())["pred"]
    g=pd.read_parquet(out/"governed.parquet")
    price=pd.read_csv(ev/"R34-verified/assets.csv.gz",dtype={"code":str},parse_dates=["dt"])
    bad=pd.read_csv(ROOT/"R44/report/bar_review.csv",dtype={"code":str},parse_dates=["date"])
    price["adj"]=price.c*price.f
    c=price.pivot(index="dt",columns="code",values="adj").reindex(CAL)
    for r in bad.itertuples():
        if r.close_mismatch:
            c.loc[r.date,r.code]=np.nan
    # Independent vectorized formulation, including missing future paths.
    barrier=.75*np.sqrt(10)*np.log(c).diff().rolling(20).std()
    above=[c.shift(-j)>=c*np.exp(barrier) for j in range(1,11)]
    y=(c.shift(-10)>=c*np.exp(barrier/2)) & np.logical_or.reduce(
        [one&two for one,two in zip(above,above[1:])])
    ok=c.rolling(11).count().shift(-10).eq(11)
    y=y.astype(float).where(ok)
    y.index=range(len(CAL))
    truth=y.rename_axis(index="i",columns="code").stack().rename("y").reset_index()
    truth=truth[(truth.i+11<=np.where(truth.code.eq(MY),len(CAL)-1,CAL.get_loc(END)))]
    assert not pred.duplicated(["case","layer","code","i"]).any()
    tab=pred.merge(truth,on=["i","code"],validate="many_to_one")
    result=json.loads((out/"diagnostics.json").read_bytes())
    for (layer,case,my),a in tab.groupby(["layer","case",tab.code.eq(MY)]):
        item=result[layer+"_"+case]["MY" if my else "peer"]
        assert [len(a),int(a.y.sum())]==[item["mature"],item["positive"]]
        a=a.copy()
        a["bl"]=(a.y-a.base)**2
        a["zl"]=(a.y-a.plus)**2
        assert abs(1-a.zl.mean()/a.bl.mean()-item["skill"])<1e-12
        assert abs(1-((a.y-a.placebo)**2).mean()/a.bl.mean()-item["placebo"])<1e-12
        if my or case!="main":
            continue
        # Use direct gathering, without the cumulative-sum code used for scoring.
        agg=a.groupby("i").agg(n=("code","size"),b=("bl","sum"),z=("zl","sum"))
        arr=agg.reindex(range(CAL.get_loc(START),CAL.get_loc(END)+1),fill_value=0).to_numpy()
        for k in [20,60,120]:
            starts=np.random.default_rng(5301).integers(870,size=(10000,(870+k-1)//k))
            batches=[]
            for s in np.split(starts,100):
                ix=(s[:,:,None]+np.arange(k))%870
                batches.append(arr[ix.reshape(100,-1)[:,:870]].sum(1))
            n,b,z=np.vstack(batches).T
            ci=2*item["skill"]-np.quantile(1-z/b,[.975,.025])
            assert np.allclose(ci,item[str(k)]["interval"],rtol=0,atol=1e-10)
            p=(1+np.sum((.99*b-z)/n>=2*(.99*a.bl-a.zl).mean()))/10001
            assert abs(p-item[str(k)]["diagnostic_p"])<1e-12
    dates=g.index.get_level_values(0)
    main=g[(dates>=START)&(dates<=END)]
    t=main[main.gap]
    wide=pd.read_csv(out/"market.csv",parse_dates=["trade_date"]).set_index("trade_date")
    market=wide[wide.pct>=.5]
    check=pd.read_parquet(out/"extras.parquet")
    primary=check[check.case=="main"].copy()
    primary["dt"]=CAL[primary.i]
    z=primary.set_index(["dt","code"]).Z.reindex(main.index)
    exposure=g.gap.unstack().reindex(CAL).eq(True).rolling(20,min_periods=1).sum().shift(1)
    exposure=exposure.rename_axis(index="dt",columns="code").stack().reindex(main.index).gt(0)
    delta=(g.lake_amount/g.amount-1).abs()
    q=dict(verified_groups=len(result)*2,independent_intervals=6,
           flagged_dates=len(wide),broad_dates=len(market),broad_keys=int(t.index.get_level_values(0).isin(market.index).sum()),
           broad_stats={str(i.date()):[int(row["short"]),int(row["count"])] for i,row in market.iterrows()},
           upstream_daily_diff_gt1pct=int((delta>.01).sum()),common_eligible=int(main.eligible.sum()),
           common_lag_Z=int(z.count()),common_lag_exposed=int(exposure.sum()),
           common_lag_exposed_and_valid=int((exposure&z.notna()).sum()),
           prior_flags=int(g[dates<START].gap.sum()),prior_flags_high=int((g[dates<START].ratio>1.01).sum()))
    print(q)
    save(out/"crosscheck.json",q)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    check(*map(Path,sys.argv[1:]))

"""Prior development data cross-check, never supply these post hoc audits to trading."""
from replay import (PREV, HERE, PRIVATE, REPORT, read, save, dump, sha, np, pd, json,
                    MY, Book, Rules, universe, inputs, COVER, sell_pre, lock)
from data43 import D, PRE

def audit(ms):
    cal=read(PREV/"report/calendar.csv").market_date
    baseline=read(PRIVATE/"data_calendar.csv").date
    alt=json.loads((PRIVATE/"historical_calendar_crosscheck.json").read_text())
    nextday=read(PRIVATE/"data_verified_calendar_lookahead.csv").date
    assert list(baseline)==list(cal[:len(baseline)])
    assert list(alt)==list(baseline)
    assert nextday.iloc[0]==cal.iloc[len(baseline)]
    rights=read(HERE/"rights.csv")
    actions=read("prior43/data_actions.csv")
    for r in rights.itertuples():
        x=actions[(actions.code==r.code)&(actions.ex_date==r.ex)]
        assert len(x)==1
        x=x.iloc[0]
        assert x.announce_date<r.ex
        assert abs(x.cash_per_share-r.cash)<1.e-8 and abs(x.bonus_per_share-r.bonus)<1.e-8
        if pd.notna(r.record):assert cal[ms[r.code].idx[r.ex]-1]==r.record
        if pd.notna(r.pay):assert x.pay_date==r.pay
        if pd.notna(r.delivery):assert x.share_date==r.delivery
    susp=read(HERE/"suspension.csv")
    covered=set()
    for r in susp.itertuples():
        m=ms[r.code]
        for j in range(m.idx[r.start],m.idx[r.resume]):
            assert m.stale[j]
            covered.add((m.k,j))
        assert not m.stale[m.idx[r.resume]]
    assets=read("r34/assets.csv.gz")
    stats=[];unverified=[];anomalies=[]
    for k,m in ms.items():
        d=assets[assets.code==k].set_index("dt")
        z=np.load("r34/"+k+".npz")
        dt=z["dt"].astype(str); bars=d.loc[dt]
        o,c,v=[z[f].astype(float) for f in "ocv"]
        drift=abs(v.sum(1)/bars.volume.to_numpy()-1)
        anchor=bars.o.to_numpy()/o[:,0]
        px=abs(c[:,-1]*anchor-bars.c.to_numpy())
        for i in np.flatnonzero((drift>.0001)|(px>.005)):
            anomalies.append([k,dt[i],drift[i],px[i]>.005])
        for i in range(m.start,m.end+1):
            if m.stale[i]:
                unverified.append([k,m.dates[i],"HALT_EVIDENCE" if (k,i) in covered else "UNKNOWN"])
        stats.append([k,m.g,len(dt),len(dt)*48,int((px>.005).sum()),int((drift>.0001).sum()),
                      int((drift>.01).sum()),drift.max(),len(m.actions),len(m.missing_actions),
                      len([a for a in covered if a[0]==k]),k in COVER])
    save(REPORT/"data.csv",stats,"code group days bars close_mismatch volume_over1bp volume_over1pct max_abs_volume_gap rights unmatched halts conditional_raw")
    save(REPORT/"absent.csv",unverified,"code date evidence")
    save(REPORT/"bar_review.csv",anomalies,"code date volume_gap close_mismatch")
    daily=read("data.csv").set_index("date")
    a=assets[assets.code==MY].set_index("dt")
    prev=daily.loc[a.index]
    assert (abs(a[["o","h","l","c"]].values-prev[["open","high","low","close"]].values)<=.005).all()
    intraday=read("input/bars.csv.gz")
    days=intraday.day.str[:10]
    assert days.is_monotonic_increasing and intraday.day.is_unique
    assert (intraday.groupby(days).size()==48).all()
    z=np.load("r34/"+MY+".npz")
    assert np.array_equal(days.unique(),z["dt"].astype(str))
    c=intraday.close.to_numpy().reshape((-1,48))
    close=z["c"]*a.loc[z["dt"].astype(str)].o.to_numpy()[:,None]/z["o"][:,[0]]
    volume=intraday.volume.to_numpy().reshape((-1,48))
    z=rights[rights.code==MY]
    summary=dict(matched_calendar=len(baseline),lookahead=nextday.iloc[0],
           crosscheck_uncovered=len(cal)-len(baseline)-1,stale=len(unverified),resolved_halt=len(covered),
           daily_overlap_MY=len(prev),daily_ohlc_excess=0,MY_bars=len(intraday),
           MY_price_mismatch=int((abs(close-c)>.005).sum()),
           MY_volume_mismatch=int((abs(volume-np.load("r34/"+MY+".npz")["v"])>.5).sum()),
           MY_ex_and_cash=len(z),MY_record=int(z.record.notna().sum()),MY_pay=int(z.pay.notna().sum()),
           MY_share_delivery=int(z.delivery.notna().sum()),T_lock=None,formal_start_allowed=False)
    dump(REPORT/"admission.json",summary)
    print(summary)
    m=ms["601088"]
    assert set(m.dates[i] for i in m.missing_actions)=={"2017-07-10","2017-09-01"}

def explain(ms):
    rows=[]
    for mode in ("pool","raw"):
        models,_=inputs(mode)
        d=read(PRIVATE/(mode+"_base")/"decisions.csv")
        for k,g in d.groupby("code"):
            m=ms[k].mode(mode=="raw")
            h=Book("H_R",Rules())
            start=m.start
            for e in g.itertuples():
                for i in range(start,e.i+1):h.day(m,i)
                start=e.i+1
                x=m.vec("sell",e.i*48+47,sell_pre(m,h,lock(m,h,e.i,"H")))[:len(PRE+D)]
                model=models["sell-"+e.date[:4]+"-"+m.g+"-D"]
                z=np.clip((model.impute(x)-model.mu)/model.sd,-5,5)-model.center
                prod=z*model.beta
                terms=prod.reshape(2,-1).sum(0)
                state=terms[:len(PRE)].sum()
                daily=terms[len(PRE):].sum()
                value=model.inter+state+daily
                assert abs(value-e.D)<1e-10
                rows.append([mode,k,m.g,e.key,e.date,model.inter*1e4,state*1e4,daily*1e4,
                    value*1e4, bool((value<=0)!=((model.inter+daily)<=0)),e.D_act])
    q=pd.DataFrame(rows,columns="mode code group key date intercept_bp state_bp daily_bp estimate_bp state_sign_flip decision".split())
    save(REPORT/"contributions.csv",q)
    a=q[q["mode"]=="raw"].merge(q[q["mode"]=="pool"],on=["code","key","group","date"],suffixes=("_raw","_pool"))
    save(REPORT/"common.csv",a)
    print("same opportunities",len(a),"decision differences",(a.decision_raw!=a.decision_pool).sum())
if __name__=="__main__":
    tapes=universe()
    audit(tapes)
    explain(tapes)

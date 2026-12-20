"""Local event factory. Quotes here are never passed to the predictor."""
from base45 import (np,pd,Book,Rules,universe,high_labels,lock,local,panel,save,check,TMP)

def path(m,e):
    if e.T>m.end or any(i in m.black for i in range(e.D,e.T+1)):
        return np.nan,np.nan
    days=slice(e.D,e.T+1)
    levels=np.column_stack([m.o[days],m.close[days]])*m.mult[days,None]
    if not np.isfinite(levels).all() or levels[0,0]<=0:
        return np.nan,np.nan
    rel=levels/levels[0,0]-1.
    return float(rel.max()),float(-rel.min())

def generate(ms,mode):
    rows=[]
    for k,m in ms.items():
        h=Book("H_R",Rules())
        for i in range(m.start,m.end+1):
            h.day(m,i)
            if not m.high[i]:continue
            e=lock(m,h,i,k+"s"+str(i))
            y=loss=up=down=np.nan
            if e.D<m.min0 and e.T<=m.end:
                status="UNKNOWN_MINUTE"
            else:
                c,H,W,y,status=local(m,h,e)
                if e.T==m.end and np.isfinite(y):
                    y=np.nan
                    status="AWAIT_MATURITY"
                if np.isfinite(y):
                    loss=max(0.,1-W/H)
                    up,down=path(m,e)
            rows.append([k,m.g,i,m.dates[i],e.key,e.T,e.T+1 if np.isfinite(y) else -1,status,y,loss,up,down])
    a=pd.DataFrame(rows,columns="code group i date event end matured status y loss up down".split())
    b=high_labels(mode).set_index("event")
    assert set(a.event)==set(b.index) and a.event.is_unique
    b=b.loc[a.event]
    np.testing.assert_allclose(a.y,b.y,atol=1e-10,equal_nan=True)
    assert (a.end.to_numpy()==b["T"].to_numpy()).all()
    assert (a.status.to_numpy()==b.status.to_numpy()).all()
    save(TMP/(mode+"_targets.csv"),a)
    print(mode,len(a),a.status.value_counts().to_dict(),"ranges",a.up.notna().sum(),flush=True)

if __name__=="__main__":
    check()
    tapes=universe()
    for mode in ("pool","raw"):
        generate(panel(tapes,mode),mode)

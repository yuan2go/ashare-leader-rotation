"""R0 has priority. Make a single decision at the first eligible +3% observation."""
from base47 import (MY,DATES,OUT,TMP,CAL,Book,Rules,lock,clone,local,after,np,pd,
                    archive,check,save,universe,panel)
from paths46 import side,first

def price(m,t,op):
    i,j=divmod(t,48)
    return (m.o[i] if op and not j else m.bar[i,j] if op else m.close[i,j])*m.mult[i]

def advance(b,m,i,decide):
    def test(t,op):
        e=b.e
        if getattr(b,"seen47",None)==e.key:return False
        if t//48 in m.black or price(m,t,op)<price(m,e.due,True)*(1.03-1.e-12):return False
        if not np.isfinite(price(m,t,op)):return False
        slot=t+1 if op else after(t)
        b.seen47=e.key
        legal=slot<48*e.T
        return decide(e,t,op,slot+b.r.delay,legal) and legal
    t=i*48
    if b.e and b.sold and b.pending is None and b.e.D<i and test(t,True):
        b.commit(t,t+1,"open_repair")
    def observe(m,t,state):
        return .002 if test(t,False) else None
    b.day(m,i,observe)

def follow(m,e,t,op):
    p=price(m,t,op)
    z=[]
    for d in range(t//48,e.T+1):
        if d in m.black:return None
        if d>t//48:z.append(price(m,d*48,True))
        j=t%48+int(not op) if d==t//48 else 0
        z.extend(m.close[d,j:]*m.mult[d])
    if not np.isfinite(z).all():return None
    a=side(np.array(z)/p-1)
    k=first(a!=0)
    return "NONE" if k<0 else ("UP" if a[k]==1 else "DOWN")

def pair(m,b,e):
    result=dict(event=e.key,status="UNKNOWN_MINUTE",filled=False,live=False,legal=False,
                t=-1,phase="NONE",slot=-1,reason=None,second=None,matured=-1,
                **dict.fromkeys("y loss K timely A dK early_loss raw_delta raw_extra".split(),np.nan))
    if e.D<m.min0:return result
    c,hv,w,y,status=local(m,b,e)
    if e.T==m.end and np.isfinite(y):status="AWAIT_MATURITY";y=np.nan
    a=clone(b,e);a.submit(e)
    def touch(ev,t,op,slot,legal):
        assert result["t"]<0 and ev==e and slot>t
        result.update(legal=legal,t=t,phase="OPEN" if op else "CLOSE",slot=slot)
        return True
    for i in range(e.decision//48+1,min(e.T,m.end)+1):advance(a,m,i,touch)
    result.update(status=status,filled=c.sold>0,live=bool(c.e),reason=c.reason,y=y,
                  early_live=bool(a.e),early_unknown=a.unknown,early_reason=a.reason)
    assert a.sold==c.sold
    if not np.isfinite(y):return result
    result.update(loss=max(0.,1-w/hv))
    if c.e:return result
    h=clone(b,e)
    for i in range(e.decision//48+1,e.T+1):h.day(m,i)
    assert abs(h.state(m,e.T)[6]-hv)<1e-5 and h.q>0
    result.update(K=(c.q-h.q)/h.q,timely=int(c.reason in ("open97","close97") and c.sold>0 and c.q>0))
    if m.raw:result["raw_delta"]=c.q-h.q
    if a.unknown or a.e:return result
    aw=a.state(m,e.T)[6]
    if result["legal"]:
        assert a.first==result["t"] and a.issued[0][1]==result["slot"]
        result["second"]=follow(m,e,result["t"],result["phase"]=="OPEN")
    else:assert abs(aw-w)<1e-7 and a.q==c.q
    result.update(A=(aw-w)/e.N,dK=(a.q-c.q)/h.q,early_loss=max(0.,1-aw/hv),matured=e.T+1)
    if m.raw:result["raw_extra"]=a.q-c.q
    return result

def run(ms,mode):
    rows=[];dates=[]
    for k,m in ms.items():
        h=Book("H_R",Rules())
        for i in range(m.start,m.end+1):
            h.day(m,i)
            special=mode=="raw" and k==MY and CAL[i] in DATES
            if not m.high[i] and not special:continue
            e=lock(m,h,i,k+"s"+str(i))
            a=dict(code=k,group=m.g,i=i,date=CAL[i],end=e.T,mark=m.alert.get(i,0),**pair(m,h,e))
            if m.high[i]:rows.append(a)
            if special:dates.append(dict(high=m.high[i],F=m.F.get(i),**a))
    t=pd.DataFrame(rows)
    prev=archive(mode,"predictions","targets.csv").set_index("event")
    assert set(prev.index)==set(t.event)
    prev=prev.loc[t.event]
    assert (prev.status.to_numpy()==t.status).all()
    for field in ["y","loss","end","K"]:
        np.testing.assert_allclose(t[field],prev[field],atol=1e-10,equal_nan=True)
    t["first"]=prev["first"].values
    t["hit_day"]=prev.hit_day.values
    save(TMP/(mode+"_targets.csv"),t)
    if dates:save(TMP/"dates.csv",pd.DataFrame(dates))
    print(mode,len(t),t.legal.sum(),t[t.legal].status.value_counts().to_dict(),flush=True)

if __name__=="__main__":
    check()
    ms=universe()
    for mode in ["pool","raw"]:run(panel(ms,mode),mode)

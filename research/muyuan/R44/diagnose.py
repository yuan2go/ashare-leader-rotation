"""Post-summary checks. Neither rescaled vectors nor leave-one values can produce main orders."""
from replay import (PRIVATE, REPORT, MY, Book, Rules, PREV, read, save, lock, sell_pre,
                    authorize, inputs, universe, np, pd)

def unit(ms):
    models,_=inputs("pool")
    data=read(PRIVATE/"pool_base"/"decisions.csv")
    out=[]
    for k,sec in data.groupby("code"):
        m=ms[k].mode(False)
        h=Book("H_R",Rules())
        start=m.start
        for e in sec.itertuples():
            for i in range(start,e.i+1):
                h.day(m,i)
            start=e.i+1
            state=sell_pre(m,h,lock(m,h,e.i,"H"))
            md=models["sell-"+e.date[:4]+"-"+m.g+"-D"]
            vals=[]
            for n in (1.,2.,.5):
                y=state.copy()
                y[0]/=n
                for j in [1,2,3]:y[j]*=n
                assert abs(y[0]*y[3]-state[0]*state[3])<1e-6
                vec=m.vec("sell",e.i*48+47,y)
                vals.append(float(md.predict(vec[:len(md.med)]))*1e4)
            assert abs(vals[0]-e.D*1e4)<1e-6
            out.append([k,m.g,e.key,e.date,*vals,(vals[0]<=0)!=(vals[1]<=0),(vals[0]<=0)!=(vals[2]<=0)])
    save(REPORT/"units.csv",out,"code group key date score_bp twice_bp half_bp flip_twice flip_half")

def influence(m):
    m.mode(True)
    q=read(PRIVATE/"raw_base"/"decisions.csv")
    q=q[q.code==MY].set_index("i")
    out=[]
    for keep in ["all_vetoes","original_B",*q[q.D_act=="VETO"].key]:
        b=Book("B",Rules())
        for i in range(m.start,m.end+1):
            b.day(m,i)
            if i in q.index:
                e=q.loc[i]
                authorize(b,m,i,e.key,keep not in (e.key,"original_B") and e.D_act=="VETO")
        out.append([keep,b.q,b.cash,b.state(m,m.end)[6]])
    save(REPORT/"influence.csv",out,"restore units cash terminal")
    saved=read(REPORT/"accounts.csv")
    for r,arm in zip(out,["D","B"]):
        z=saved[(saved["mode"]=="raw")&(saved.scene=="base")&(saved.code==MY)&(saved.arm==arm)].iloc[0]
        assert abs(z.nav-r[-1])<.0001 and z.units==r[1]
    days=["2026-08-14","2026-09-04","2026-09-10","2026-10-28","2026-11-06","2026-11-16","2026-11-19"]
    rows=[]
    for day in days:
        t=m.idx[day]
        rows.append([day,m.high[t],m.F.get(t),m.alert.get(t,0),t in q.index,
            q.loc[t,"D_act"] if t in q.index else "NO_INTENT"])
    save(REPORT/"dates.csv",rows,"date daily_high legacy_F mark offered raw_decision")
if __name__=="__main__":
    ms=universe()
    unit(ms)
    influence(ms[MY])

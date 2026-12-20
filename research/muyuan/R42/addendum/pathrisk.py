"""Measure missed upside while a position is actually reduced. No post-cover prices."""
from common import *
def observe(m,k,sale,cover,slot):
    u=cal.get_loc(sale);v=cal.get_loc(cover) if cover else m.stop-1
    tape=[];missing=0
    for i in range(u,v+1):
        if i not in m.quotes:
            missing+=1;continue
        p,_,f,_,_,_,_,intr,_=m.quotes[i]
        op,cl=intr
        mult=1. if k==MY else f
        tape.append((p*mult,i,0))
        limit=slot if i==v and cover else 48
        tape.extend((cl[j]*mult,i,j+1) for j in range(limit))
        if i==v and cover and slot>0:tape.append((op[slot]*mult,i,slot))
    assert len(tape)>0 and tape[0][1]==u
    scale=tape[0][0];rmax,di,bar=max(tape,key=lambda z:z[0])
    first=next((m.date(i) for p,i,_ in tape if p/scale>=1.05-1e-12),'')
    return [v-u+1,missing,len(tape),m.date(di),bar,rmax/scale-1,first,tape[-1][0]/scale-1]
def metrics(t):
    a=t[t.closed]
    b=a[a.spike]
    return [len(t),len(a),len(t)-len(a),len(b),a.spike.mean(),a.heavy.sum(),a.heavy.mean(),
            len(b[~b.heavy]),len(b[b.gain>=0]),a.peak.max(),a.peak.mean(),a.peak.quantile(.9),
            a.sale.nunique(),a.loc[a.spike,'sale'].nunique(),a.loc[a.spike,'first5'].nunique()]
def run():
    f=read(here/'controlled_cycles.csv.gz')
    out=[]
    for k,g in f.groupby('code'):
        m=Market(k)
        for e in g.itertuples():
            closed=pd.notna(e.date)
            parts=observe(m,k,e.sale,e.date if closed else '',int(e.slot))
            if closed:
                assert abs(.9985/(1+parts[-1])-1-e.gain)<.002
            out.append([k,sample(k),e.rule,e.origin,e.sale,e.date,e.slot,e.gain,closed,*parts,
                        bool(parts[6]),bool(closed and e.gain<=-.05)])
    z=table(out,'code sample rule origin sale cover slot gain closed days missing observations topDay topSlot peak first5 exitChange spike heavy','excursions.csv.gz')
    rows=[];pairs=[]
    for w in wins:
        lo,hi=periods[w]
        for g,d in z.groupby('sample'):
            t=d[(d.sale>=lo)&(d.sale<=hi)].copy()
            t['closed']=t.closed & (t.cover<=hi)
            for r,a in t.groupby('rule'):
                rows.append([g,w,r,*metrics(a)])
            # Match on first alerts, mature both legs by period end, no mixing origins.
            for c in ['A','D1']:
                a=d[(d.rule==c)&(d.origin>=lo)&(d.origin<=hi)]
                b=d[(d.rule=='B')&(d.origin>=lo)&(d.origin<=hi)]
                j=a.merge(b,on=['code','origin'],validate='1:1',suffixes=('X','B'))
                j=j[(j.coverX<=hi)&(j.coverB<=hi)]
                for what in ['spike','heavy']:
                    x,y=j[what+'X'],j[what+'B']
                    pairs.append([g,w,c,what,len(a),len(b),len(j),(x&y).sum(),(x&~y).sum(),
                           (~x&y).sum(),(~x&~y).sum(),j.loc[x&~y,'origin'].nunique(),j.loc[~x&y,'origin'].nunique()])
    table(rows,'sample win rule sold closed unresolved peak5 peak5rate heavy heavyRate recoveredNonHeavy recoveredFlatOrBetter worstRise avgRise p90Rise saleDates peak5SaleDates first5Dates','pathrisk.csv')
    table(pairs,'sample win X metric allX allB paired both onlyX onlyB neither datesOnlyX datesOnlyB','paired_risk.csv')
    print(len(z),'sales, no future prices after cover')
if __name__=='__main__':run()

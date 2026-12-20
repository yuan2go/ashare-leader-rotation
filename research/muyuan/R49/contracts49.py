"""Synthetic edge cases outside the empirical sample."""
import copy
from base49 import guard, Book, Rules, MY, universe, np, lock, clone
from fit49 import size, rank_history
from replay49 import local_outcomes
from random49 import send
from checks import synthetic


def main():
    guard(True)
    m=copy.deepcopy(universe()[MY]).mode(True)
    synthetic(m)
    assert [size(x,20) for x in (.7999,.80,.8999,.90,np.nan)]==[50,25,25,0,50]
    assert size(.99,19)==50
    nums,ranks=rank_history(np.array([0,1,251,252,253]),np.array([.1,.2,.2,.2,.2]))
    assert nums.tolist()==[0,1,2,3,3]
    np.testing.assert_allclose(ranks[1:],[1,.75,2/3,.5])
    for x in (m.c,m.o,m.bar,m.close):
        x[:]=10.
    m.mult[:]=1
    m.stale[:]=False
    m.black=set()
    m.actions={}
    i=m.first
    for s,n in [(0,0),(25,500),(50,1100)]:
        b=Book("P",Rules(),0)
        b.lots=[(2300,i-1,0)]
        send(b,m,i,"test",s)
        assert (b.e.q if b.e else 0)==n
    e=lock(m,b,i,"test")
    src=clone(b,e)
    for status in ("HALT","NO_FILL","DOWN","UNKNOWN"):
        m.status={e.due:status}
        r=local_outcomes(m,src,e,{})
        for arm in ("B","Quarter","Repair"):
            if status=="UNKNOWN":
                assert np.isnan(r[arm+"_y"]) and r[arm+"_status"]=="UNKNOWN"
            else:
                assert r[arm+"_y"]==0 and r[arm+"_status"]=="ZERO"
    m.status={48*e.T+j:"UP" for j in range(48)}
    r=local_outcomes(m,src,e,{})
    assert r["B_status"]=="OPEN" and r["Quarter_live"] and r["matured"]==-1
    assert np.isnan(r["B_K"]) and np.isnan(r["Quarter_y"])
    m.status={}
    m.end=e.T
    r=local_outcomes(m,src,e,{})
    assert r["B_status"]=="AWAIT_MATURITY" and np.isnan(r["B_y"])
    print("R49 ranks, FIFO half-lot, rounding and unresolved outcomes verified")


if __name__=="__main__":
    main()

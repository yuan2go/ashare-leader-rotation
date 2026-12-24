"""Synthetic unit tests, no journal writes."""
from datetime import datetime
from unittest import TestCase,main
import numpy as np
from signals65 import LAYERS,POOL,MY,CORE,restore
from journal65 import next_state,advance,validate_sequence,CN
from diagnostics65 import coverage,warning
from book65 import rotate,MAIN
from account63 import match


def signal(i,cut):
    state = {l+"|"+c:[.8,.6,.3 if cut else .8,.4,.3] for l in LAYERS for c in POOL}
    return dict(seq=i+2,kind="FORECAST",day=str(i),model="synthetic",targets=state,
                available=list(state),stress=cut,update=i%5==0)


class Tests(TestCase):
    def test_release(self):
        x = np.array([.8,.4,.8,.8,.6,.3,.6])
        t,s = restore(x,np.r_[.8,x[:-1]])
        np.testing.assert_allclose(t,[.8,.4,.4,.8,.6,.3,.3])
        np.testing.assert_allclose(s,[.8,.4,.6,.8,.6,.3,.45])

    def test_holdout_budget(self):
        src = signal(0,True)
        key = LAYERS[0]+"|"+MY
        src["targets"][key][2] = .7
        state = next_state(None,src)
        self.assertAlmostEqual(state["state"][key][3],.3)
        self.assertTrue(state["alarms"][LAYERS[0]+"|P"])
        src["available"].remove(key)
        new = next_state(state,src)
        self.assertEqual(new["state"][key],state["state"][key])
        self.assertFalse(any(new["alarms"].values()))

    def test_alert_clock(self):
        a = np.full((20,3),.8)
        a[1:11] = .75
        alerts,_ = warning(a)
        self.assertEqual(np.flatnonzero(alerts).tolist(),[0])
        self.assertEqual(coverage(alerts,np.array([0]))[1],1)
        self.assertEqual(coverage(alerts,np.array([10]))[0].tolist(),[10])
        self.assertEqual(coverage(alerts,np.array([11]))[1],1)

    def test_unresolved(self):
        alarms = np.zeros(22,bool)
        alarms[-1] = True
        _,f,p = coverage(alarms,np.array([3]))
        self.assertEqual((f,p),(0,1))

    def test_maturity_and_cluster(self):
        rows = [dict(kind="INIT"),dict(kind="ANNUAL",padding=[False]*10)]
        key = LAYERS[0]+"|P"
        for i in range(12):
            src = signal(i,i<5)
            out = advance(rows,src,i in (4,7))
            self.assertEqual(out["onset"],i==4)
            if i<11:
                self.assertFalse(out["closed"])
                self.assertIn(2,out["pending"])
            else:
                self.assertEqual(out["closed"][key],dict(seq=2,status="HIT",lead=4))
                self.assertFalse(out["pending"])
            rows.append(dict(out,kind="FORECAST",seq=i+2))

    def test_year_boundary(self):
        r = [dict(kind="INIT"),dict(kind="ANNUAL",padding=[False]*9+[True])]
        self.assertFalse(advance(r,signal(0,True),True)["onset"])

    def test_no_backfill(self):
        days = ["2026-12-31","2027-01-04","2027-01-05"]
        rows = [dict(kind="INIT"),dict(kind="ANNUAL",through=days[0])]
        packet = dict(kind="FORECAST",sessions=days,day=days[-1])
        clock = datetime(2027,1,5,18,tzinfo=CN)
        with self.assertRaises(AssertionError):
            validate_sequence(days,packet,rows,clock)
        rows.append(dict(kind="FORECAST",day=days[1]))
        validate_sequence(days,packet,rows,clock)
        with self.assertRaises(AssertionError):
            validate_sequence(days,packet,rows,clock.replace(hour=21))
        with self.assertRaises(AssertionError):
            validate_sequence(days,packet,rows+[packet],clock)

    def test_rotation(self):
        rng = np.random.default_rng(13)
        n,k = 35,len(CORE)
        a = np.arange(n)
        h,d = rng.random(n),np.ones(n)
        w = rng.uniform(.3,.8,(n,k))
        w[:,0] = .8
        z = match(w.T,h,d)
        shifted = np.zeros((2,n-1,n,k))
        ok = np.ones(n-1,bool)
        rotate(w,(a,d,h,d*MAIN.sum(),a,w.T,z),shifted,ok)
        self.assertTrue(ok.any())
        for j in range(1,n):
            np.testing.assert_allclose(shifted[0,j-1],np.roll(w,j,axis=0))
        np.testing.assert_allclose(shifted[1,ok].mean(1),.8)
        np.testing.assert_allclose(abs(np.diff(shifted[1,ok],axis=1)).sum(1),
            np.tile(abs(np.diff(z)).sum(1),(ok.sum(),1)),atol=1e-10)


if __name__=="__main__":
    main()

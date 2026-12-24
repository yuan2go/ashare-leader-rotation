"""Synthetic boundary checks. No private inputs required."""
from types import SimpleNamespace
import unittest
import numpy as np
import pandas as pd

from inputs62 import B,M,I,CAL,FIXED,POOL,MY,vector
from fit62 import project,design,model,apply
from bridge62 import own
from decision62 import sleeve,terms,CAPITAL,SWITCH
from forward62 import decisions,resolve,bundle
from alarm61 import allowed


def bar(i,op=10.,price=10.,factor=1.,halt=False):
    return SimpleNamespace(i=i,open=op,close=price,adj_factor=factor,
                           is_suspended_at_open=halt,up_limit=11.,down_limit=9.)


class Model(unittest.TestCase):
    def test_market_exclusion(self):
        a = np.array([-.1,.01,-.01,.02])
        mask = np.array([False,True,True,True])
        v = vector(mask,a,np.full(4,.02),3)
        self.assertAlmostEqual(v[0],.02/3)
        self.assertEqual(v[4],0.)
        self.assertTrue(np.isnan(vector(mask,a,np.full(4,.02),4)).all())

    def test_projection(self):
        rng = np.random.default_rng(1)
        x = rng.normal(size=(100,3))
        x[:,2] = x[:,1]
        y = x[:,[0]]+rng.normal(size=(100,2))
        residual,fit = project(x,y)
        np.testing.assert_allclose(residual.T@x,0,atol=1e-9)
        np.testing.assert_allclose(residual.sum(0),0,atol=1e-9)
        new,_ = project(np.r_[x,500*x],np.r_[y,500*y],fit)
        np.testing.assert_allclose(new[:len(x)],residual)

    def test_causal_price(self):
        a = np.exp(np.cumsum(np.random.default_rng(3).normal(0,.02,120)))
        data = pd.DataFrame(dict(c=a,h=a*1.05,l=a*.95))
        before = own(data)
        data.loc[95:,"c"] *= .98
        pd.testing.assert_frame_equal(before.iloc[:95],own(data).iloc[:95])
        self.assertEqual(list(before),B)

    def test_predictor_ignores_labels(self):
        r = np.random.default_rng(2)
        data = pd.DataFrame(r.normal(size=(400,len(B+M+I))),columns=B+M+I)
        data["dd"],data["crash"] = r.integers(2,size=(2,len(data)))
        for k in ("B","M","I"):
            m = model(data.iloc[:300],k)
            before = apply(data.iloc[300:],k,m)
            after = apply(data.iloc[300:].drop(columns=["dd","crash"]),k,m)
            for tag in before:
                np.testing.assert_array_equal(before[tag],after[tag])


class Accounting(unittest.TestCase):
    def test_cent_mark(self):
        a = sleeve([bar(1)],set(),2)[0]
        self.assertEqual(a[1],2200000)
        self.assertEqual(a[0],CAPITAL-a[2]-a[3])
        self.assertTrue(0<a[0]-a[1]<100000)

    def test_fee_and_stamp(self):
        self.assertEqual(terms(10,100,True,SWITCH-1,0)[1],600)
        self.assertEqual(terms(10,100,True,SWITCH,0)[1],550)
        self.assertEqual(terms(10,100,False,SWITCH-1,0)[1],500)

    def test_next_open_and_extension(self):
        a = sleeve([bar(i) for i in range(24)],{1,11},2)
        self.assertEqual(np.flatnonzero(a[:,4]).tolist(),[0,2,22])
        self.assertEqual(a[2,4],-1100000)
        self.assertEqual(a[2:22,8].sum(),20)

    def test_blocked(self):
        p = [bar(i) for i in range(17)]
        p[2],p[3],p[12] = bar(2,op=9.),bar(3,halt=True),bar(12,op=11.)
        x = sleeve(p,{1},7)
        self.assertEqual(np.flatnonzero(x[:,4]).tolist(),[0,4,13])
        self.assertEqual(x[:,5].sum(),3)

    def test_equivalent_shares(self):
        a = sleeve([bar(0),bar(1,5.,5.,2.),bar(2,np.nan,np.nan,2.,True)],set(),2)
        self.assertEqual(len(set(a[:,0])),1)


class Shadow(unittest.TestCase):
    def test_credit_and_expiry(self):
        self.assertFalse(allowed(10,[(0,11)],1))
        self.assertTrue(allowed(11,[(0,11)],1))
        self.assertFalse(allowed(241,[(0,242)],1))

    def test_cold_start(self):
        key = FIXED+"|"+MY
        history = [dict(kind="FORECAST",rows={key:{"I_dd":dict(p=.2,alarm=False)}},
                        seq=i,index=i) for i in range(60)]
        def fire(h):
            return decisions({key:{"I_dd":.3}},h,61)[key]["I_dd"]["alarm"]
        self.assertFalse(fire(history[:-1]))
        self.assertTrue(fire(history))

    def test_uncertified_input(self):
        with self.assertRaises(AssertionError):
            bundle(None,None,None,None,dict(r60_eligibility_verified=False))

    def test_maturity(self):
        p = [100.]*31
        p[20] = 90.
        self.assertTrue(resolve(p)["dd"]["hit"])
        p[21] = None
        self.assertEqual(resolve(p)["crash"]["status"],"UNKNOWN")


if __name__=="__main__":
    unittest.main()

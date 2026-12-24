import unittest

import numpy as np
import pandas as pd

from data56 import INSIDE,MY,compression,labels,ridge
from train56 import predict
from peers import select,corr_table
from score56 import FAMILY,expanded,first_starts,holm
from bridge import BITS,COMBOS,shapley


class Checks(unittest.TestCase):
    def test_jump_and_clock(self):
        f = pd.DataFrame(dict(code=MY,i=range(12),risk=[True]+[False]*11,
                              close=[100]+[110]*11,high=[100]+[115]*11,low=[100]+[109]*11,sigma=.01))
        self.assertEqual(labels(f,10).status[0],"PENDING")
        y = labels(f,11).iloc[0]
        self.assertAlmostEqual(y.A,np.log(115/109))
        self.assertAlmostEqual(y.U,np.log(115/100))
        self.assertEqual(y.D,0.)
        self.assertGreater(y.U+y.D,y.A)
        self.assertEqual(y["T"],1.)
        f.loc[6,"high"] = np.nan
        self.assertEqual(labels(f,11).status[0],"UNKNOWN")

    def test_opposite_path(self):
        x = pd.DataFrame(dict(code=MY,i=range(12),risk=[True]+[False]*11,
                              close=1.,high=1.2,low=.95,sigma=.02))
        q = labels(x,11).iloc[0]
        b = labels(x.assign(high=1/x.low,low=1/x.high),11).iloc[0]
        self.assertAlmostEqual(q.A,b.A)
        self.assertAlmostEqual(q.D,b.U)
        self.assertAlmostEqual(q.U,b.D)
        self.assertAlmostEqual(q.D+q.U,q.A)

    def test_percentile_and_prefix(self):
        a = pd.DataFrame(dict(high=101.,low=99.,close=100.,rv5=np.arange(1,161.),rv60=50.))
        a[INSIDE] = 0.
        a.loc[120,"rv5"] = 24.
        c = compression(a)
        self.assertTrue(np.isnan(c.pct[99]))
        self.assertEqual(c.pct[120],.2)
        self.assertEqual(c.compressed[120],1)
        a.loc[121:,"rv5"] = 0.
        pd.testing.assert_frame_equal(c.iloc[:121],compression(a).iloc[:121])

    def test_tie_and_cooldown(self):
        self.assertFalse(expanded(np.log(110/100),np.log(110)-np.log(100)))
        self.assertTrue(expanded(.2,.19999))
        g = pd.DataFrame(dict(i=[2,3,4,5,12,13,15,17],compressed=[0,1,0,1,0,1,0,1],code=MY))
        self.assertEqual(first_starts(g),[1,5])

    def test_order(self):
        priority = np.array([[.1,.8],[.2,.6],[.5,.2],[.4,.3]])
        a = select(np.array([1,2,3]),priority,2)
        self.assertEqual(set(a[0]),{1,3})
        self.assertEqual(set(a[1]),{2,3})

    def test_corr_clock(self):
        from data56 import POOL
        r = pd.DataFrame(np.random.default_rng(56).normal(size=(150,len(POOL))),columns=POOL)
        a = corr_table(r)
        self.assertTrue(np.isnan(a[99]).all())
        r.iloc[130:] = 0.
        np.testing.assert_allclose(corr_table(r)[:131],a[:131],equal_nan=True)

    def test_shapley_interaction(self):
        vals = {k:2*int(k[0])+4*int(k[1])*int(k[3]) for k in COMBOS}
        result = shapley(vals)
        np.testing.assert_allclose([result[b] for b in BITS],[2.,2.,0.,2.])

    def test_multitarget(self):
        raw = np.random.default_rng(10).normal(size=(100,6))
        f = pd.DataFrame(raw,columns=list("abcAUD"))
        res = predict(f,f.iloc[:10],list("abc"),list("AUD"))
        for i in range(3):
            np.testing.assert_allclose(res[:,i],ridge(raw[:,:3],raw[:,3+i],raw[:10,:3]),atol=1e-12)

    def test_family(self):
        p = dict.fromkeys(FAMILY,1.)
        p["P_A"],p["C_A"] = .005,.007
        self.assertAlmostEqual(holm(p)["P_A"],.03)
        self.assertAlmostEqual(holm(p)["C_A"],.035)


if __name__=="__main__":
    unittest.main()

"""Synthetic invariants, no private inputs."""
import unittest

import numpy as np
import pandas as pd

from inputs57 import FIXED, REVISED, corr, decompose, match
from fit57 import HI, LO, in_window, old_outcomes, spec
from score57 import H, adjust
from explain57 import breakdown


class Tests(unittest.TestCase):
    def test_unequal_weights(self):
        v = np.array([1.,1.,2.,4.,4.,4.])
        d,x,w = decompose(v,np.array([0,0,1,2,2,2]))
        self.assertEqual(w,0)
        self.assertAlmostEqual(x,v.std())
        self.assertEqual(d,x)

    def test_only_within(self):
        v = np.array([1.,-1.,2.,-2.,3.,-3.])
        d,x,w = decompose(v,np.array([0,0,1,1,2,2]))
        self.assertEqual(x,0)
        self.assertEqual(w,d)

    def test_pairwise_history(self):
        x = np.random.default_rng(8).normal(size=(120,4))
        x[:20,0] = np.nan
        x[:21,1] = np.nan
        x[:,2] = 1.
        r = corr(x,x[:,3:])
        self.assertAlmostEqual(r[0,0],np.corrcoef(x[20:,0],x[20:,3])[0,1])
        self.assertTrue(np.isnan(r[1:3]).all())

    def test_code_order_and_shortage(self):
        sect = np.array([0,0,0,0,0])
        size = np.array([1.,1.,1.,1.,0.])
        args = [sect,size,np.zeros(5),np.zeros((5,10))]
        keep = match(np.array([0,1]),{0:np.array([2,3,4])},*args)
        self.assertTrue((keep==[2,3]).all())
        self.assertIsNone(match(np.array([0,1]),{0:np.array([2])},*args))
        size[1] = np.nan
        self.assertIsNone(match(np.array([0,1]),{0:np.array([2,3])},*args))

    def test_overlap(self):
        i = np.array([LO-11,LO-10,LO-1,LO,HI-1,HI])
        self.assertEqual(in_window(i,10).tolist(),[False,True,True,True,True,False])
        self.assertEqual(in_window(i).sum(),2)

    def test_clock(self):
        g = pd.DataFrame(dict(i=range(14),code="test",close=np.exp(np.arange(14)*.01),
                              risk=True,sigma=.02,r20=0.))
        v = old_outcomes(g,11)
        self.assertAlmostEqual(v.V.iloc[0],.01)
        self.assertEqual(v.status.iloc[1],"PENDING")
        g.loc[4,"close"] = np.nan
        self.assertEqual(old_outcomes(g,11).status.iloc[0],"UNKNOWN")

    def test_holm(self):
        z = adjust(dict(zip(H,[1,.002,.004,.005,.02,.3])))
        np.testing.assert_allclose([z[h] for h in H],[1,.012,.020,.020,.06,.6])

    def test_nested_design(self):
        for layer in [FIXED,REVISED]:
            p = spec(layer,"eval")
            self.assertEqual(set(p["H2_plus"]),set(p["H3_plus"]))
            self.assertEqual(set(p["H5_plus"]),set(p["H6_plus"]))
            for j,h in enumerate(H):
                self.assertEqual(len(p[h+"_base"]),52+6*(layer==REVISED)+4*(j>=3)+2*(j%3!=0))
                self.assertEqual(p[h+"_plus"][-2],"orig_"+"DXW"[j%3])
                self.assertNotIn("orig_D",p[h+"_base"])

    def test_bias_identity(self):
        a = np.array([2.,3.,4.])
        np.testing.assert_allclose(breakdown(a,a-1,3),[5.,0.])
        np.testing.assert_allclose(breakdown(a,np.full(3,3.),2),[0.,1.])


if __name__=="__main__":
    unittest.main()

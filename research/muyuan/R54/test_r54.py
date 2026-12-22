import unittest

import numpy as np
import pandas as pd

from audit import AMT, MY, amount_ratio
from fit import atom, exclude, labels, logistic, rolling
from score import contrast, totals


class Checks(unittest.TestCase):
    def test_double_side(self):
        a=pd.DataFrame([[1.]*8],columns=AMT)
        a["amount"]=40000
        self.assertEqual(amount_ratio(a)[0],1)
        a.iloc[0,0]=np.nan
        self.assertTrue(amount_ratio(a).isna().all())

    def test_structure(self):
        a=pd.DataFrame([[1,1,2,4,1,1,1,2],[1,1,1,5,1,1,2,1],
                        [1,1,1,0,1,1,2,0]],columns=AMT)
        a["eligible"]=True
        z=atom(a)
        self.assertEqual(z.L[0],z.L[1])
        self.assertAlmostEqual(z.Z[0],0)
        self.assertGreater(z.Z[1],0)
        self.assertTrue(z.iloc[2].isna().all())
        np.testing.assert_allclose(atom(a.assign(**{k:a[k]*100 for k in AMT})),z)
        a.loc[0,"eligible"]=False
        self.assertTrue(atom(a).iloc[0].isna().all())

    def test_lag_and_prefix(self):
        a=pd.DataFrame({"Z":np.arange(120,dtype=float)})
        b=rolling(a,1,25)
        self.assertTrue(np.isnan(b.Z[14]))
        self.assertEqual(b.Z[15],7)
        self.assertEqual(b.fake[70],b.Z[45])
        a.loc[70:,"Z"]=1e5
        pd.testing.assert_frame_equal(b.loc[:70],rolling(a,1,25).loc[:70])
        a.loc[50:55,"Z"]=np.nan
        self.assertTrue(np.isnan(rolling(a,1,25).Z[70]))

    def test_labels(self):
        g=pd.DataFrame(dict(i=range(12),risk=[True]+[False]*11,code=MY,close=1.,sigma=.01))
        g.loc[[2,3,10],"close"]=1.04
        self.assertEqual(labels(g,10).status[0],"PENDING")
        self.assertEqual(labels(g,11).y[0],1)
        g.loc[10,"close"]=1
        self.assertEqual(labels(g,11).y[0],0)
        g.loc[4,"close"]=np.nan
        self.assertEqual(labels(g,11).status[0],"UNKNOWN")

    def test_exclusion(self):
        tr=pd.DataFrame(dict(code=[MY,"a","b","c","d"],sector=["x","x","y","y","y"]))
        hist=pd.concat([tr,pd.DataFrame(dict(code=["c"],sector=["x"]))])
        self.assertEqual(exclude(tr,hist,"x","d").code.tolist(),["b"])

    def test_scale(self):
        a=np.arange(120).reshape(40,3)
        y=np.arange(40)%2
        np.testing.assert_allclose(logistic(a,y,a),logistic(a*1e6,y,a*1e6))

    def test_resample(self):
        a=np.tile([1.,.25,.25],(83,1))
        self.assertEqual(contrast(a,60)["diagnostic_p"],1)
        np.testing.assert_allclose(totals(a,20,870,5303)[0],870.)
        with self.assertRaises(ValueError):
            totals(a*0,20,870,5303)


if __name__=="__main__":
    unittest.main()

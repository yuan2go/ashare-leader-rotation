import unittest

import numpy as np
import pandas as pd

from panel import MY, augment, cross, power, rms
from forecast import fold_groups, outcomes, ridge
from evaluate import holm, strata


class Checks(unittest.TestCase):
    def test_clock_and_sign(self):
        x = pd.DataFrame(dict(code=MY,i=range(12),close=np.exp([0,.06,-.06]+[.01]*9),
                              sigma=.01,r20=.1,risk=[True]+[False]*11))
        self.assertEqual(outcomes(x,10).status[0],"PENDING")
        y = outcomes(x,11).iloc[0]
        inv = outcomes(x.assign(close=1/x.close),11).iloc[0]
        self.assertEqual((y.E,y.up,y.down,y.U,y.K),(1,1,1,1,1))
        self.assertEqual((inv.E,inv.U,inv.K),(1,0,0))
        self.assertAlmostEqual(y.V,inv.V)
        self.assertAlmostEqual(y.V,np.sqrt((.06**2+.12**2+.07**2)/10))
        x.loc[9,"close"] = np.nan
        self.assertEqual(outcomes(x,11).status[0],"UNKNOWN")

    def test_target_exclusion_and_coverage(self):
        group = np.array(["A"]*6+["B","C","D","B","C"])
        ok = np.ones(len(group),bool)
        r = np.arange(len(group))*.01
        vol = np.full_like(r,.02)
        a = cross(r,vol,ok,group,0,True)
        self.assertEqual(a[2],.4)
        r[0] = 100
        np.testing.assert_allclose(a,cross(r,vol,ok,group,0,True))
        r[1] = np.nan
        self.assertTrue(np.isfinite(cross(r,vol,ok,group,0,True)).all())
        r[2] = np.nan
        self.assertTrue(np.isnan(cross(r,vol,ok,group,0,True)).all())
        self.assertTrue(np.isnan(cross(r,vol,ok,group,0,False)).all())

    def test_blocked_history(self):
        old = pd.DataFrame(dict(code=["x","y","z","x"],sector=["a","b","a","b"]))
        new = pd.DataFrame(dict(code=["y"],sector=["a"]))
        ban,_ = next(fold_groups(new,old))
        self.assertEqual(ban,{MY,"x","y","z"})

    def test_no_lookahead(self):
        a = pd.DataFrame(dict(v=np.arange(130,dtype=float)))
        a.loc[51:53,"v"] = np.nan
        q,lag = augment(a,["a","b"],np.random.default_rng(5501))
        self.assertEqual(q.delay_a[90],89)
        self.assertLessEqual(q.fake_a[90],90-lag)
        a.loc[91:,"v"] = 999
        p,_ = augment(a,["a","b"],np.random.default_rng(5501))
        pd.testing.assert_frame_equal(p.loc[:90],q.loc[:90])
        self.assertTrue(q.iloc[53].isna()[["a","b","fake_a","fake_b"]].all())

    def test_ridge_units(self):
        x = np.arange(120.).reshape(40,3)
        y = np.arange(40)/100
        np.testing.assert_allclose(ridge(x,y,x),ridge(x*1000,y,x*1000))
        np.testing.assert_allclose(ridge(x,2*y,x),2*ridge(x,y,x))
        self.assertAlmostEqual(rms(pd.Series([.03,-.04]),2)[1],np.sqrt(.00125))

    def test_multiplicity(self):
        self.assertEqual(holm(dict(H1=.04,H2=.01,H3=1.,H4=.02)),dict(H1=.08,H2=.04,H3=1.,H4=.06))
        fail = pd.DataFrame(dict(year=[2020,2021]))
        self.assertIsNone(power(pd.DataFrame(dict(year=[2022])),fail)["power"])

    def test_high_probability_not_up(self):
        a = pd.DataFrame(dict(i=range(5),year=2025,code="x",status="READY",
                              E_plus=[.8,.8,.2,.1,.1],E=[1,1,0,0,0],V=.03,up=0,down=1,U=0,K=0))
        high = strata(a)["highest_fifth"]
        self.assertEqual((high["n"],high["event"],high["end_up"]),(1,1.,0.))


if __name__=="__main__":
    unittest.main()

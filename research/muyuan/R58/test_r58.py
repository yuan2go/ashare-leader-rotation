"""Synthetic timing, losses, and baseline invariants. No private market input."""
import unittest

import numpy as np
import pandas as pd

from market58 import market_point, regimes
from features58 import ALL, GROUPS, INTRA, calibration, ewma, features
from fit58 import LAYERS, plans
from score58 import adjust, side


class TestR58(unittest.TestCase):
    def test_ewma_reset(self):
        r = np.r_[np.ones(20),2,np.nan,np.full(20,3.)]
        out = ewma(r)
        self.assertTrue(np.isnan(out[:19]).all() and np.isnan(out[21:41]).all())
        np.testing.assert_allclose(out[[19,20,41]],[1,np.sqrt(1.18),3])

    def test_market_floor(self):
        history = np.arange(20.)[:,None]*np.ones((1,125))
        r = np.r_[np.ones(100),np.full(25,np.nan)]
        z = np.ones(125,bool)
        self.assertEqual(market_point(z,history,r),[125,100,1.,1.])
        r[99] = np.nan
        self.assertIsNone(market_point(z,history,r))

    def test_rank_history_only(self):
        f = pd.DataFrame(dict(sq=np.ones(300),market_ret=.01))
        z = regimes(f)
        self.assertTrue(np.isnan(z.rankM.iloc[203]))
        self.assertEqual(z.rankM.iloc[204],1)
        f.loc[250,"sq"] = .25
        self.assertEqual(regimes(f).rankM.iloc[250],0)

    def test_exact_maturity(self):
        r = pd.Series(np.full(100,.02))
        g = pd.DataFrame(dict(ew=np.full(100,.01),rv20=.03))
        a = calibration(g,r)
        self.assertTrue(np.isnan(a.ew_under.iloc[54]))
        self.assertAlmostEqual(a.ew_under.iloc[55],.01)
        self.assertEqual(a.rv20_freq.iloc[55],1.)
        g.loc[45,"ew"] = 5
        b = calibration(g,r)
        self.assertEqual(a.ew_over.iloc[55],b.ew_over.iloc[55])
        self.assertGreater(b.ew_over.iloc[56],0.)

    def test_prefix(self):
        rng = np.random.default_rng(5)
        g = pd.DataFrame(dict(close=np.exp(rng.normal(0,.01,400).cumsum())))
        r = np.log(g.close).diff()
        for k in [5,20,60]:
            g["rv"+str(k)] = r.pow(2).rolling(k).mean().pow(.5)
        m = regimes(pd.DataFrame(dict(sq=rng.random(400),market_ret=rng.normal(size=400))))
        a = features(g,m,r)
        b = features(g.iloc[:337],m.iloc[:337],r.iloc[:337])
        pd.testing.assert_frame_equal(a.iloc[:337],b)
        self.assertTrue(np.isfinite(a[ALL].iloc[-1]).all())

    def test_sided_crossing(self):
        for e in [pd.Series([-3.,0.,4.]),pd.Series([1.,-2.,-1.])]:
            np.testing.assert_allclose(side(e,4)+side(e,5),side(e,3))
        self.assertEqual(side(pd.Series([-1.,3.]),4).mean(),4.5)

    def test_forecast_design(self):
        for layer in LAYERS:
            a,b = plans(layer),plans(layer,True)
            self.assertEqual(a["Z"]+ALL,a["RDC"])
            self.assertEqual(a["R"]+GROUPS[1],a["RD"])
            self.assertEqual(a["Z"]+INTRA+ALL,b["ZrvAll"])
            self.assertEqual(a["fake3"][:len(a["Z"])],a["Z"])
            self.assertTrue(all(len(v)==len(set(v)) for v in a.values()))
            self.assertFalse(set(INTRA)&set(a["Z"]))

    def test_family(self):
        p = adjust({"H"+str(k):v for k,v in enumerate([.01,.02,.02,.05,.1,1.],1)})
        np.testing.assert_allclose(list(p.values()),[.06,.1,.1,.15,.2,1.])


if __name__=="__main__":
    unittest.main()

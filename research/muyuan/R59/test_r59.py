"""Synthetic invariants for the R59 target, timing and score implementations."""
import unittest

import numpy as np
import pandas as pd

from lake59 import BRIDGE, EXT, POOL, draw
from features59 import EVENTS, design, history, paths, truth
from fit59 import fit_models
from loss59 import distribution
from data56 import logistic


class Tests(unittest.TestCase):
    def one(self,prices):
        return paths(prices,np.full(11,.02),np.full(11,.02)).iloc[0]

    def test_peak_order(self):
        a = self.one([100,95,100,108,110,107,105,103,106,108,104])
        self.assertEqual(a.dd,0)
        self.assertEqual(a.run,1)
        self.assertEqual(a.crash,1)
        b = self.one([100,110,108,105,105,101,99,100,101,102,103])
        self.assertEqual(b.dd,1)
        self.assertEqual(b.run,0)
        self.assertEqual(b.crash,0)

    def test_missing_and_pending(self):
        g = pd.DataFrame(dict(i=range(14),code="test",risk=True,close=10.,rv20=.01,sigma=.01))
        g.loc[1,"close"] = np.nan
        z = truth(g,13)
        self.assertEqual(z.status.tolist()[:4],["UNKNOWN","UNKNOWN","READY","PENDING"])
        self.assertTrue(z.loc[3:,EVENTS+["V"]].isna().all().all())
        self.assertEqual(z.loc[2,"V"],0.)

    def test_first_observable_event(self):
        g = pd.DataFrame(dict(close=np.full(160,10.),rv20=.01,sigma=.01))
        g.loc[119:,"close"] = 9.
        v = history(g)
        self.assertEqual(v.hist_crash.iloc[119],0.)
        self.assertAlmostEqual(v.hist_crash.iloc[120],1/110)
        self.assertTrue(np.isnan(v.hist_crash.iloc[99]))

    def test_prefix(self):
        g = pd.DataFrame(dict(close=np.exp(np.random.default_rng(1).normal(0,.03,500).cumsum()),
                              rv20=.02,sigma=.02))
        pd.testing.assert_frame_equal(history(g).iloc[:304],history(g.iloc[:304]))

    def test_distribution(self):
        x = np.array([.2,.4,.4,.6,.9])
        s = np.array([.1,.5,2.,1.])
        y = np.array([0.,.2,1.9,.55])
        hv = np.array([.2,.1,.3,.1])
        z = distribution(x,s,y,hv)
        for j,a in enumerate(s):
            samples = a*x
            val = np.mean(abs(samples-y[j]))-.5*np.mean(abs(samples[:,None]-samples))
            self.assertAlmostEqual(val,z[j,0])
            lo,hi = np.percentile(samples,[5,95])
            self.assertAlmostEqual(hi-lo+20*max(0,y[j]-hi,lo-y[j]),z[j,1])
            self.assertAlmostEqual(np.mean(samples>=1.5*hv[j]),z[j,4])

    def test_constant_distribution(self):
        q = distribution(np.ones(4),np.array([.03]),np.array([.05]),np.array([.02]))
        np.testing.assert_allclose(q,[[.02,.4,.03,.03,1.]])

    def test_no_market_transfer(self):
        self.assertEqual(design(BRIDGE),design(EXT))
        self.assertFalse(set(design(EXT)["plus"])&{"m","rankM","stress","sector","code"})
        for v in design(EXT).values():
            self.assertEqual(len(v),len(set(v)))

    def test_stratification(self):
        f = pd.DataFrame(dict(l1_code=np.repeat(["A","B"],16),ts_code=np.arange(32),
                              circ_mv=np.repeat([3.,5.,7.,9.],8)))
        p = draw(f)
        self.assertTrue((p.groupby(["l1_code","bucket"]).size()==1).all())
        self.assertEqual(len(p),10)
        self.assertEqual(p.ts_code.tolist(),draw(f.sample(frac=1,random_state=42)).ts_code.tolist())

    def test_penalty(self):
        rng = np.random.default_rng(42)
        x = rng.normal(size=(240,8))
        z = rng.normal(size=(10,8))
        labels = rng.integers(0,2,size=(240,4))
        _,_,p = fit_models(x,np.full(240,.01),z,labels)
        for j in range(4):
            np.testing.assert_allclose(p[:,j],logistic(x,labels[:,j],z),rtol=0,atol=1e-10)


if __name__=="__main__":
    unittest.main()

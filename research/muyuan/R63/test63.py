"""Synthetic regression checks. No API, trading client or file writes."""
from datetime import datetime
from types import SimpleNamespace
import unittest
import numpy as np
import pandas as pd
from signals63 import ARMS,BEGIN,targets
from account63 import NAMES,account,match,weights,rotate
from measure63 import draw
from preflight63 import timing,CN
from gateway63 import classify


class Regression(unittest.TestCase):
    def test_constant(self):
        x = match(np.array([[.4,.4,.4]]),np.array([1.,3.,5.]),np.array([1,3,1]))
        np.testing.assert_allclose(x,.8)
        self.assertIsNone(rotate(x[0],np.ones(3),np.ones(3),np.random.default_rng(1)))

    def test_variation(self):
        rng = np.random.default_rng(9)
        h,d = rng.random(50),rng.integers(1,5,50)
        z = match(rng.random((1,50)),h,d)[0]
        r = rotate(z,h,d,rng)
        np.testing.assert_allclose(np.abs(np.diff(r,axis=0)).sum(0),np.abs(np.diff(z)).sum())
        np.testing.assert_allclose(d@r,.8*d.sum())
        np.testing.assert_allclose((d*h)@r,.8*(d@h))

    def test_close_clock(self):
        g = pd.DataFrame(.5,index=range(3),columns=ARMS)
        g["i"] = [10,11,15]
        g.loc[1,"P"] = 1.
        g.loc[2,"P"] = np.nan
        w = weights(g,10,18)
        np.testing.assert_allclose(w[:,ARMS.index("P")],[.8]+[.5]*8)
        np.testing.assert_allclose(w[:,-1],1.)

    def test_block(self):
        days = [SimpleNamespace(i=BEGIN+i,open=10.,adj_factor=1.,mark=10.,can_buy=i>=2,can_sell=True)
                for i in range(3)]
        x = account(days,np.full((3,len(NAMES)),.8),2)
        self.assertEqual(x[:,0,5].tolist(),[1,1,0])
        self.assertEqual(x[-1,0,4],1800000)
        self.assertEqual(x[-1,0,0],2250000-500-360)

    def test_clip_and_dd(self):
        a = np.array([0.,1.])
        np.testing.assert_allclose(targets(a,a,a,a,.1),[[1.]*4,[.2]*4])
        self.assertAlmostEqual(draw(np.array([-.1,.02])) , .1)

    def test_masked(self):
        self.assertEqual(classify(2002,"Token已过期"),"EXPIRED_TOKEN")
        self.assertEqual(classify(2002,"unknown"),"REJECTED")

    def test_calendar_gate(self):
        days = ["2026-12-30","2026-12-31","2027-01-04","2027-01-05"]
        when = datetime(2027,1,5,18,tzinfo=CN)
        annual = dict(kind="ANNUAL",sessions=days[:2])
        self.assertEqual(timing(annual,days,when,[]),days[1])
        active = [dict(kind="ANNUAL",through=days[1])]
        valid = dict(kind="FORECAST",day=days[-1],sessions=days)
        self.assertEqual(timing(valid,days,when,active),days[-1])
        for packet,now,chain in [(annual,when,active),(valid,when,[]),(valid,when.replace(hour=21),active),
            (dict(valid,sessions=days[:2]+days[-1:]),when,active),(annual,when.replace(year=2026),[]),
            (valid,when,active+[dict(kind="FORECAST",day=days[-1])])]:
            with self.assertRaises(AssertionError):
                timing(packet,days,now,chain)


if __name__=="__main__":
    unittest.main()

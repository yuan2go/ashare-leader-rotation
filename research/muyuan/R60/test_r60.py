"""Synthetic regression checks. No private inputs required."""
import unittest

import numpy as np
import pandas as pd
from scipy.special import expit

from inputs60 import (BRIDGE,EXT,FIXED,LAYERS,REVISED,blocks,design,shift_group,truth)
from events60 import auc,events,first,issue
from fit60 import linear
from data56 import logistic
from score60 import comparisons,holm
from features59 import paths
from inputs60 import CAL, START


class Audit(unittest.TestCase):
    def test_partition(self):
        for layer in LAYERS:
            x = sum(blocks(layer).values(),[])
            self.assertEqual(len(x),len(set(x)))
            self.assertCountEqual(x,design(layer)["plus"])
            self.assertEqual(len(comparisons(layer)),10 if layer in (FIXED,REVISED) else 7)
        self.assertEqual(blocks(BRIDGE),blocks(EXT))

    def test_lags(self):
        x = pd.DataFrame({"v":np.arange(40,dtype=float)})
        x.loc[19,"v"] = np.nan
        f,d = shift_group(x,21)
        self.assertTrue(f.iloc[:22].isna().all().all())
        self.assertEqual(f.iloc[22,0],0.)
        self.assertTrue(pd.isna(d.iloc[20,0]))
        self.assertEqual(d.iloc[22,0],21.)

    def test_objective(self):
        r = np.random.default_rng(60)
        x = r.normal(size=(1300,13))
        x[:,0] = 1
        x[0,1] = 150
        y = (r.random(len(x))<expit(x[:,3]-2)).astype(float)
        a = np.clip((x-x.mean(0))/np.where(x.std(0)>0,x.std(0),1),-5,5)
        np.testing.assert_allclose(linear(a,y,a),logistic(x,y,x),atol=1e-7,rtol=0)

    def test_labels_and_maturity(self):
        c = np.full(13,100.)
        c[1:3] = [95.,90.]
        a = pd.DataFrame(dict(code="x",i=np.arange(len(c)),close=c,rv20=.02,sigma=.02,risk=True))
        self.assertEqual(truth(a,10).iloc[0].status,"PENDING")
        b = truth(a,11).iloc[0]
        self.assertEqual((b.status,b.dd,b.crash),("READY",1,1))
        a.loc[3,"close"] = np.nan
        self.assertEqual(truth(a,11).iloc[0].status,"UNKNOWN")

    def test_group_auc(self):
        a = pd.DataFrame(dict(day=[0,0,1,1,2,2],code=list("ababab"),
                              y=[1,0,1,0,0,0],x=[3,2,1,1,0,0]))
        self.assertEqual(auc(a,"day","y",["x"]),(2,{"x":.75}))
        self.assertEqual(auc(a,"code","y",["x"]),(1,{"x":1.}))

    def test_first_trigger(self):
        x = np.full(80,100.)
        x[[25,30,40,51]] = 89.
        for t in ["dd","crash"]:
            self.assertEqual(first(x,t).tolist(),[25,51])
            a = x.copy()
            a[21] = np.nan
            self.assertEqual(first(a,t).tolist(),[51])

    def test_cooldown(self):
        t = np.arange(100)
        v = pd.DataFrame(dict(x=np.arange(100.)))
        warm,h = issue(t,v)
        self.assertEqual(np.flatnonzero(h).tolist(),[60,70,80,90])
        self.assertEqual(warm.sum(),40)
        np.testing.assert_equal(issue(t[:74],v.iloc[:74])[1],h[:74])

    def test_origin_peak_and_censoring(self):
        start = CAL.get_loc(START)
        n = start+100
        c = np.full(n,100.)
        c[start+60] = 110
        c[start+65] = 95
        g = pd.DataFrame(dict(code="x",close=c,i=np.arange(n)))
        a = g[g.i>=start].copy()
        a["status"] = "READY"
        a["dd"] = paths(c,c,c).dd
        a["early"] = (a.i==start+60).astype(float)
        a["late"] = (a.i==start+61).astype(float)
        info,b = events(g,a,"dd",["early","late"])
        self.assertEqual(info["observable"],1)
        self.assertEqual((b["early"]["lead"],b["late"]["hits"]),(5,0))
        a.loc[start+60,"status"] = "PENDING"
        self.assertEqual(events(g,a,"dd",["early"])[0]["observable"],0)

    def test_holm(self):
        values = {i:1. for i in range(20)}
        values.update({0:.002,1:.00201,2:.003})
        result = holm(values)
        np.testing.assert_allclose([result[i] for i in range(3)],[.04,.04,.054])


if __name__=="__main__":
    unittest.main()

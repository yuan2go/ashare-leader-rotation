"""Isolated synthetic regressions. Never write to a production or research journal."""
from datetime import datetime
from unittest import TestCase,main
from unittest.mock import patch
import numpy as np
import pandas as pd
from signals64 import ARMS,LAYERS,POOL,PROTOCOL,LIMIT,digest,pressure,budgets
from book64 import targets,rotate,match
from score64 import clusters
from journal64 import validate_sequence,CN,prefix,hash_record,forecast
from ledger61 import resolve


class Tests(TestCase):
    def test_rank(self):
        x = np.arange(261,dtype=float)
        x[252] = 125
        self.assertEqual(pressure(x)[252],126/252)
        np.testing.assert_allclose(pressure(x[:256]),pressure(x)[:256],equal_nan=True)
        x[5] = np.nan
        self.assertTrue(np.isnan(pressure(x)[252]))
        self.assertEqual(pressure(x)[259],1)

    def test_gates(self):
        a = np.array([.799,.8,.9])
        r = budgets(np.array([.1,.1,.01]),np.array([.8,.1,.8]),np.array([.1]*3),a)
        np.testing.assert_allclose(r[:,:3],[[.8,.8,.8],[.2,.8,.2],[.8,.2,.2]])

    def test_clock(self):
        g = pd.DataFrame(.5,index=range(3),columns=ARMS)
        g["i"] = [0,1,10]
        g.loc[1,"J"] = .2
        g.loc[2,"J"] = .3
        w = targets(g,0,11)
        np.testing.assert_allclose(w[:,4],[.8]+[.5]*10+[.3])

    def test_clusters(self):
        self.assertEqual(clusters([-2,1,12,22,33],0,38),[(-2,11,False),(12,32,True),(33,43,False)])

    def test_rotation(self):
        n = 25
        rng = np.random.default_rng(6)
        h = rng.random(n)
        a = np.arange(n)
        d = np.ones(n)
        w = rng.uniform(.45,.8,(n,5))
        z = match(w.T,h,d)
        shuf = np.zeros((2,n-1,n,5))
        valid = np.ones(n-1,bool)
        from book64 import MAIN
        rotate(w,(a,d,h,np.ones(n)*MAIN.sum(),a,w.T,z),shuf,valid)
        self.assertTrue(valid.any())
        for lag in range(1,n):
            np.testing.assert_allclose(shuf[0,lag-1],np.roll(w,lag,axis=0))
        np.testing.assert_allclose(shuf[1,valid].mean(1),.8)
        np.testing.assert_allclose(abs(np.diff(shuf[1,valid],axis=1)).sum(1),
            np.tile(abs(np.diff(z)).sum(1),(valid.sum(),1)))

    def test_no_backfill(self):
        days = ["2026-12-31","2027-01-04","2027-01-05"]
        rows = [dict(kind="INIT"),dict(kind="ANNUAL",through=days[0])]
        packet = dict(kind="FORECAST",sessions=days,day=days[-1])
        clock = datetime(2027,1,5,18,tzinfo=CN)
        with self.assertRaises(AssertionError):
            validate_sequence(days,packet,rows,clock)
        rows.append(dict(kind="FORECAST",day=days[1]))
        validate_sequence(days,packet,rows,clock)
        for now in [clock.replace(hour=21),clock.replace(year=2026)]:
            with self.assertRaises(AssertionError):
                validate_sequence(days,packet,rows,now)
        with self.assertRaises(AssertionError):
            validate_sequence(days,dict(packet,sessions=days[::2]),rows,clock)

    def test_anchor(self):
        a = dict(kind="INIT",seq=0,logged="2026-12-01")
        b = dict(a,parent=hash_record(a),previous="0"*64,protocol=digest(PROTOCOL))
        self.assertEqual(prefix([a],[b]),hash_record(b))
        with self.assertRaises(AssertionError):
            prefix([dict(a,year=2026)],[b])

    def test_target_mirror(self):
        # Synthetic frame and scores, no model files and no admissions.
        old = pd.DataFrame(dict(i=np.arange(LIMIT+1),market_rms=.01))
        new = pd.DataFrame([dict(i=LIMIT+1,layer=l,code=POOL[0],sector="s",ew=.01,
                                 market_rms=.04,common=True) for l in LAYERS])
        keys = [l+"|"+POOL[0] for l in LAYERS]
        prior = {k+"|s":.1 for k in keys}
        current = dict(day="2027-01-04",model="synthetic",rows={k:{"B_crash":{"p":.8}} for k in keys})
        with patch("journal64.load",return_value=old),patch("journal64.predict_rows",
                return_value={k:{"B_crash":.8} for k in keys}):
            a = forecast(None,new,{},dict(prior=prior),[],current)
            self.assertTrue(a["update"])
            self.assertEqual(len(a["targets"]),2*len(POOL))
            np.testing.assert_allclose(a["targets"][keys[0]],[.8,.8,.2,.2,.2])
            old_rows = [dict(a,kind="FORECAST")]
            b = forecast(None,new,{},dict(prior=prior),old_rows,current)
            self.assertFalse(b["update"])
            self.assertEqual(a["targets"],b["targets"])
            current["rows"][keys[0]]["B_crash"]["p"] = .5
            with self.assertRaises(AssertionError):
                forecast(None,new,{},dict(prior=prior),[],current)

    def test_outcome(self):
        a = [100.]*20+[94.]*11
        self.assertTrue(resolve(a)["crash"]["label"])
        a[23] = None
        self.assertEqual(resolve(a)["crash"]["status"],"UNKNOWN")


if __name__=="__main__":
    main()

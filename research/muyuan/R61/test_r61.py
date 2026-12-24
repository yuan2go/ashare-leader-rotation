"""Synthetic regression tests. No input, clock override or test record enters the real journal."""
import json
import tempfile
import unittest
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import ledger61 as journal
from source61 import CAL,FIXED,POOL,PROTOCOL,category,coverage,digest,save
from alarm61 import allowed,match,schedule
from stats61 import draw,value
from score61 import paired


class Budget(unittest.TestCase):
    def test_expiry_cooldown(self):
        self.assertFalse(allowed(9,[(0,11)],8))
        self.assertFalse(allowed(10,[(0,11)],1))
        self.assertTrue(allowed(11,[(0,11)],1))
        self.assertFalse(allowed(241,[(0,242)],1))
        self.assertTrue(allowed(242,[(0,242)],1))

    def test_maturity_prefix(self):
        days = np.arange(600)
        cand = np.ones(len(days),bool)
        hit = cand.copy()
        fail = ~hit
        a,b = (schedule(days,cand,y,1) for y in (hit,fail))
        self.assertEqual(a[:3].tolist(),[0,11,22])
        self.assertEqual(b.tolist(),[0,242,484])
        np.testing.assert_array_equal(a[a<11],b[b<11])

    def test_rolling_cap(self):
        r = np.random.default_rng(61)
        t = np.arange(2500)
        a,b = r.random((2,len(t)))<.4
        for budget in (4,8,12):
            k = schedule(t,a,b,budget)
            self.assertTrue((np.diff(k)>=10).all())
            misses = np.zeros(len(t))
            misses[k[~b[k]]] = 1
            self.assertLessEqual(np.convolve(misses,np.ones(242)).max(),budget)

    def test_exact_errors(self):
        e = pd.DataFrame(dict(code=["z","z"],i=[10,50],M2_8=[1,1],M4_8=[0,1]))
        a = pd.DataFrame(dict(code="z",i=[9,20,49,60,9,49],event=[10,0,50,0,0,50],
                              ready=True,arm=["M2"]*4+["M4"]*2,budget=8))
        self.assertEqual(match(e,a),1)
        self.assertEqual(e.M2_equal.tolist(),[1,0])
        self.assertEqual(e.M4_equal.tolist(),[0,0])

    def test_sync(self):
        self.assertEqual(category(1,.25),"mixed")
        self.assertEqual(category(2,.2),"sync")
        self.assertEqual(category(1,.05),"isolated")
        self.assertEqual(category(0,np.nan),"unknown")
        self.assertTrue(np.isnan(coverage(np.ones(5,bool),np.array([1,0,0,np.nan,np.nan]),3)[-1]))

    def test_lead(self):
        p = paired([0,1,4,0],[9,0,6,0])
        self.assertEqual((p["both"],p["delta"],p["paired_median"],p["all_mean"]),(1,0,2,2.5))

    def test_block(self):
        d = np.arange(36).reshape(12,3)
        b = draw(d,5,12,5301)
        starts = np.random.default_rng(5301).integers(12,size=(10000,3))
        days = ((starts[0,:,None]+np.arange(5))%12).ravel()[:12]
        np.testing.assert_equal(b[:,0],d[days].sum(0))
        with self.assertRaises(ValueError):
            value((0,0,0),True)

    def test_outcome(self):
        x = [100.]*31
        x[20] = 90.
        self.assertEqual(journal.resolve(x)["dd"]["lead"],1)
        x[21] = None
        self.assertEqual(journal.resolve(x)["crash"]["status"],"UNKNOWN")


class Journal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.day = datetime(2026,12,24,17,tzinfo=journal.CN)
        self.sessions = pd.bdate_range(journal.ANCHOR,self.day.date()).strftime("%Y-%m-%d").tolist()
        self.code = POOL[0]
        self.item = dict(layer=FIXED,code=self.code,sector="s",features={"x":1.})
        m = dict(year=2026,protocol=digest(PROTOCOL),features={FIXED:{"M2":["x"],"M4":["x"]}},
                 mapping={"|".join([FIXED,self.code,"s"]):"f"},
                 folds={"f":{k:dict(mu=[0],sd=[1],w=[0.,1.])
                            for k in ["M2_dd","M4_dd","M2_crash","M4_crash"]}})
        save(self.out/"models.json",m)
        save(self.out/"freeze.json",dict(sha=digest(self.out/"models.json")))
        with self.clock(self.day-timedelta(days=1)):
            journal.init(self.out)
        self.data = dict(kind="FORECAST",sessions=self.sessions,day=str(self.day.date()),items=[self.item])

    def clock(self,t):
        class Clock(datetime):
            @classmethod
            def now(cls,tz=None):
                return t
        return patch.object(journal,"datetime",Clock)

    def add(self,packet,now,stamp=None):
        path = self.out/"sample.json"
        path.write_text(json.dumps(packet),encoding="utf8")
        proof = {k:stamp or now.isoformat() for k in journal.CLOCKS}
        proof.update(payload_sha256=digest(path),pit_verified=True,versioned=True,
                     universe_verified=True,calendar_verified=True,
                     evidence={"models.json":digest(self.out/"models.json")})
        path.with_suffix(".receipt.json").write_text(json.dumps(proof),encoding="utf8")
        with self.clock(now):
            journal.ingest(self.out,path)

    def test_clock_rejections(self):
        for now in (self.day+timedelta(days=1),self.day+timedelta(hours=4)):
            with self.assertRaises(AssertionError):
                self.add(self.data,now)
        with self.assertRaises(AssertionError):
            self.add(self.data,self.day,str(self.day.date()))
        self.assertEqual(len(journal.audit(self.out)[0]),1)

    def test_append_and_outcome(self):
        self.add(self.data,self.day)
        with self.assertRaises(AssertionError):
            self.add(self.data,self.day)
        row = journal.audit(self.out)[0][-1]
        self.assertFalse(next(iter(row["rows"].values()))["M4_dd"]["alarm"])
        dates = pd.bdate_range(self.day.date(),periods=12)
        packet = dict(kind="OUTCOME",sessions=self.sessions,code=self.code,forecast=1,
                      dates=[],close=[100]*31)
        with self.assertRaises(AssertionError):
            self.add(packet,self.day)
        packet["sessions"] = self.sessions+dates[1:].strftime("%Y-%m-%d").tolist()
        packet["dates"] = packet["sessions"][-31:]
        now = dates[-1].to_pydatetime().replace(hour=17,tzinfo=journal.CN)
        self.add(packet,now)
        with self.assertRaises(AssertionError):
            self.add(packet,now)
        self.assertEqual(len(journal.audit(self.out)[0]),3)

    def test_tamper(self):
        path = self.out/"forward/00000000.json"
        path.write_bytes(path.read_bytes().replace(b"SHADOW",b"ALTERED"))
        with self.assertRaises(AssertionError):
            journal.audit(self.out)

    def test_reject_feature_mismatch(self):
        self.item["features"]["future"] = 3.
        with self.assertRaises(AssertionError):
            self.add(self.data,self.day)

    def test_warmup(self):
        old = [{"kind":"FORECAST","rows":{FIXED+"|"+self.code: {
            k:{"p":.1,"alarm":False} for k in ["M2_dd","M4_dd","M2_crash","M4_crash"]}},
            "index":i,"seq":i+1} for i in range(60)]
        model = journal.read(self.out/"models.json")
        self.assertTrue(journal.decide(model,self.item,60,old)[1]["M4_dd"]["alarm"])
        self.assertFalse(journal.decide(model,self.item,59,old[:59])[1]["M4_dd"]["alarm"])


if __name__=="__main__":
    unittest.main()

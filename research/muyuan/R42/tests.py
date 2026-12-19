"""Deterministic synthetic tests for the research replay, separate from the market sample."""
from types import SimpleNamespace
import unittest
from book import State, replay, advance, np, json, asdict

def tape():
    m=SimpleNamespace(real=True,start=0,stop=12,days=['2025-01-%02d'%(i+1) for i in range(12)])
    m.date=lambda i:m.days[i] if i>=0 else ''
    m.hot={0:SimpleNamespace(F=True),3:SimpleNamespace(F=True)}
    m.quotes={i:(100.,100.,1.,0.,1.,90.,110.,(np.full(48,100.),np.full(48,100.)),1.) for i in range(12)}
    return m
def opening(m,i,p):
    m.quotes[i]=(p,*m.quotes[i][1:])
    m.quotes[i][7][0][0]=p

class Cases(unittest.TestCase):
    def test_lag(self):
        m=tape()
        for r,day in [('A',1),('B',4),('D1',2)]:
            self.assertEqual(replay(m,r)[2][1][0],m.days[day])
        m.hot[4]=m.hot.pop(3)
        self.assertEqual(replay(m,'B')[0].sales,0)
    def test_wave(self):
        m=tape();s=State()
        m.hot={i:SimpleNamespace(F=True) for i in (0,5,11)}
        self.assertEqual([advance(s,m,i,'A',None) for i in m.hot],[0,-1,11])
    def test_expiry(self):
        m=tape();z=replay(m,'A',stop=6)[0]
        self.assertEqual((z.sale,z.buy),(1,6))
        t=replay(m,'A',state=State(**json.loads(json.dumps(asdict(z)))),start=6)
        self.assertEqual(t[0],replay(m,'A')[0])
        self.assertEqual(t[3][0][3:6],(6,0,'expiry'))
    def test_next_bar(self):
        m=tape();m.quotes[1][7][1][0]=97
        self.assertEqual(replay(m,'A')[3][0][3:6],(1,1,'hit'))
        m=tape();opening(m,2,96)
        self.assertEqual(replay(m,'A')[3][0][3:6],(2,1,'hit'))
        m=tape();m.quotes[2][7][1][-1]=97
        self.assertEqual(replay(m,'A')[3][0][3:6],(3,0,'hit'))
    def test_limits(self):
        m=tape();opening(m,1,90)
        s=replay(m,'A')[0]
        self.assertEqual((s.blocks,s.sales),(1,0))
        m=tape();opening(m,6,110)
        self.assertEqual(replay(m,'A')[3][0][3:5],(7,0))
    def test_gap(self):
        m=tape();del m.quotes[1]
        self.assertEqual(replay(m,'A')[3][0][2],2)
        m=tape();del m.quotes[6]
        self.assertEqual(replay(m,'A')[3][0][3],7)
    def test_action(self):
        m=tape()
        m.quotes[2]=(100.,100.,1.,1.,1.,*m.quotes[2][5:])
        r=replay(m,'A')
        self.assertEqual(r[3][0][-1],-r[2][1][5])
if __name__=='__main__':unittest.main()

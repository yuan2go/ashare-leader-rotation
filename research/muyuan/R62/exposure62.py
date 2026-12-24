"""Post hoc passive exposure attribution only. Never generate trades or change a budget."""
from pathlib import Path
import sys

import numpy as np

from inputs62 import read,save
from decision62 import CAPITAL


def match(hold,target):
    start = CAPITAL*hold.shape[1]
    x = hold.sum(1)
    def equity(alpha):
        return (1-alpha)*start+alpha*x[:,0]
    def exposure(alpha):
        return float(np.mean(alpha*x[:,1]/equity(alpha)))
    if target>exposure(1.)+1e-12:
        return None
    low,high = 0.,1.
    for _ in range(56):
        mid = (low+high)/2
        if exposure(mid)<target:
            low = mid
        else:
            high = mid
    eq = np.r_[start,equity(high)]
    assert abs(exposure(high)-target)<1e-10
    return dict(weight=high,net=float(eq[-1]/start-1),
                drawdown=float((1-eq/np.maximum.accumulate(eq)).max()),
                vol=float(np.std(np.diff(eq)/eq[:-1],ddof=1)*np.sqrt(242)))


def run(out):
    d = read(out/"decisions.json")
    compare = {}
    with np.load(out/"books.npz",allow_pickle=False) as books:
        for key in books.files:
            if key.startswith("hold"):
                continue
            layer,t,slip,arm = key.rsplit("_",3)
            hold = books[("hold_MY_" if layer.endswith("_MY") else "hold_")+slip]
            a = d[layer][t][slip][arm]
            m = match(hold,a["exposure"])
            if m:
                m.update(net_delta=a["net"]-m["net"],dd_reduction=m["drawdown"]-a["drawdown"])
            compare[key] = m
    save(out/"exposure.json",compare)
    for k,v in compare.items():
        if "_MY" not in k and "_2_" in k:
            print(k,round(100*v["net_delta"],2),round(100*v["dd_reduction"],2))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    run(Path(sys.argv[1]))

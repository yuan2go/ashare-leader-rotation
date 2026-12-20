"""Isolated historical adapter. No R43/R44 files or production outputs are overwritten."""
from pathlib import Path
import sys, json, tarfile, io
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "R44"
R43 = HERE.parent / "R43"
sys.path.insert(0, str(OLD))
import replay as old
from data43 import MY, COVER, D, DP, PV, universe, read, save, sha, dump
from kernel import Book, Rules, SCENES, STATE, ORDER, local, lock, clone
from admission import guard

OUT = HERE / "report"
TMP = Path("prior45")
ARMS = json.loads((HERE/"design.json").read_text())["arms"]
MODELS = ["Level","D","DP","DPV"]
TRADERS = ["Level","Ridge","D0","D","DP","DPV"]
WIDTH = {"Level":len(D),"D":len(D),"DP":len(D+DP),"DPV":len(D+DP+PV)}
N = 1000
CAL = read(R43/"report/calendar.csv").market_date.to_numpy()
FIRST = int(np.searchsorted(CAL,"2023-01-03"))
def check():
    if not __debug__ or len(sys.argv)!=1:
        raise SystemExit("Enabled assertions and historical-only execution required")
    spec = json.loads((HERE/"design.json").read_text())
    if spec["formal_start_allowed"] or spec["T_lock"] or spec["scope"]!="HISTORICAL_ONLY":
        raise SystemExit("No prospective entry point")
    for root,expected in [(R43,"1f34c99306b9b6919a040001db207d4b4a5062dd66b38df102733d509cee20d0"),
                          (OLD,"e38c9ded06e72e8d434dd5221020061408b58d30aa39331cbbf3d221e84d5bfb")]:
        checksums=root/"SHA256SUMS"
        assert sha(checksums)==expected
        for row in checksums.read_text().splitlines():
            value,name=row.split()
            assert sha(root/name)==value,name
    OUT.mkdir(exist_ok=True)
    TMP.mkdir(exist_ok=True)
    guard("historical")

def panel(ms,mode):
    return {k:m.mode(mode=="raw") for k,m in ms.items() if mode=="pool" or k in COVER}

def previous(mode,scene,file,columns=None):
    with tarfile.open(OLD/"report"/(mode+"_"+scene+".tar.xz"),"r:xz") as tar:
        return read(io.BytesIO(tar.extractfile(file).read()),usecols=columns)

def high_labels(mode):
    data=old.archived(mode,"base",["sell.csv"])
    return read(io.BytesIO(data["sell.csv"]),usecols=["code","t","T","y","status","event"])

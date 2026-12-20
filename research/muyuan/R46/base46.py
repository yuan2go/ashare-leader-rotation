"""Historical research adapter. No changes to any earlier round."""
from pathlib import Path
import sys, io, tarfile,json
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
R45=HERE.parent/"R45"
OUT=HERE/"report"
TMP=Path("prior46")
sys.path.insert(0,str(R45))
import base45 as prev
from base45 import (MY,D,old,Book,Rules,SCENES,STATE,ORDER,local,lock,clone,CAL,FIRST,
                    read,save,sha,dump,universe,panel,N)
from models import Transform,ridge,logistic,sigmoid,gate
CONF=json.loads((HERE/"design.json").read_text())
ARMS=CONF["arms"]
TRADERS=ARMS[4:]
ORDERED=["DOWN","UP","NONE"]
DATES=["2026-08-14","2026-09-04","2026-09-10","2026-10-28","2026-11-06","2026-11-16","2026-11-19"]

def guard():
    if not __debug__ or len(sys.argv)!=1 or CONF["new_oos"] or CONF["T_lock"] is not None or (
        CONF["formal_start_allowed"] or CONF["scope"]!="HISTORICAL_ONLY" or CONF["status"]!="DRAFT_NOT_LOCKED"):
        raise SystemExit("Only unlocked historical diagnostics")
    assert sha(R45/"SHA256SUMS")=="4b0eceaeacc67b72325487927d6fb5b4354be8ae83a4184a6034f9f5a06fbd41"
    for line in (R45/"SHA256SUMS").read_text().splitlines():
        h,name=line.split()
        assert sha(R45/name)==h,name

def check():
    guard()
    prev.check()
    TMP.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)

def archive(mode,scene,name,columns=None):
    with tarfile.open(R45/"report"/(mode+"_"+scene+".tar.xz")) as f:
        return read(io.BytesIO(f.extractfile(name).read()),usecols=columns)

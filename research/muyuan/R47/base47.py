"""Historical research adapter. No changes to any earlier round."""
from pathlib import Path
import sys, io, tarfile,json
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
R46=HERE.parent/"R46"
OUT=HERE/"report"
TMP=Path("prior47")
sys.path.insert(0,str(R46))
import base46 as last
from base46 import (MY,D,old,Book,Rules,SCENES,STATE,ORDER,local,lock,clone,CAL,FIRST,
                    read,save,sha,dump,universe,panel,N)
from models import Transform,ridge,logistic,sigmoid,gate
CONF=json.loads((HERE/"design.json").read_text())
ARMS=CONF["arms"]
TRADERS=ARMS[3:]
DATES=["2026-08-14","2026-09-04","2026-09-10","2026-10-28","2026-11-06","2026-11-16","2026-11-19"]

def guard():
    if not __debug__ or len(sys.argv)!=1 or CONF["new_oos"] or CONF["T_lock"] is not None or (
        CONF["formal_start_allowed"] or CONF["scope"]!="HISTORICAL_ONLY" or CONF["status"]!="DRAFT_NOT_LOCKED"):
        raise SystemExit("Only unlocked historical diagnostics")
    assert sha(R46/"SHA256SUMS")=="ad6902c04fd4990658c148e3618c65f7bb994a3a82c1b247cbf0c1b8cc432bec"
    for line in (R46/"SHA256SUMS").read_text().splitlines():
        h,name=line.split()
        assert sha(R46/name)==h,name

def check():
    guard()
    last.check()
    TMP.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)

def archive(mode,scene,name,columns=None):
    with tarfile.open(R46/"report"/(mode+"_"+scene+".tar.xz")) as f:
        return read(io.BytesIO(f.extractfile(name).read()),usecols=columns)
from kernel import after

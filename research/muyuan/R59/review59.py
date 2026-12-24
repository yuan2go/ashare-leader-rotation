"""Post-hoc attrition and calibration by the original 2019 sampling strata."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from lake59 import CAL, EXT, MY, POOL, START, digest, files, save
from loss59 import join
from score59 import interval


def describe(q):
    p = interval(q,"plus")
    return dict(n=len(q),codes=q.code.nunique(),coverage=p["coverage"],high=p["high"],
                width=p["width"],dd=float(q.dd.mean()),dd_forecast=float(q.plus_dd.mean()),
                crash=float(q.crash.mean()),crash_forecast=float(q.plus_crash.mean()))


def review(out,lake):
    meta = json.loads((out/"inputs.lock").read_bytes())
    for k,p in [("external","raw_external.parquet"),("selection","selection.parquet")]:
        assert digest(out/p)==meta[k]
    raw = pd.read_parquet(out/"raw_external.parquet")
    frame = pd.read_parquet(out/"selection.parquet")
    assert digest(out/"REVISED_PROXY.parquet")==meta["files59"]["REVISED_PROXY"]
    assert not set(frame.code)&set(POOL) and (frame.groupby("l1_code").size()==5).all()
    issued,q = join(out,"eval",EXT)
    q = q.merge(frame[["code","bucket"]],on="code",validate="many_to_one")
    raw = raw[raw.i>=CAL.get_loc(START)]
    source = pd.read_parquet(out/"REVISED_PROXY.parquet",columns=["i","sector","code"])
    occupied = source[source.code!=MY].groupby("sector").i.min()
    raw = raw.assign(overlap=raw.i>=raw.sector.map(occupied).fillna(len(CAL)))
    lost = set(frame.code)-set(q.code)
    assert not lost&set(issued.code)
    base,read,_ = files(lake,"oos")
    manifest = json.loads((base/"snapshot_manifest.json").read_bytes())
    inst = pd.concat([read(x["path"],"ts_code delist_date") for x in manifest["files"]
                      if x["path"].startswith("instruments_all/")])
    dd = inst.set_index(inst.ts_code.str[:6]).delist_date
    lost_stats = {}
    for c in sorted(lost):
        g = raw[raw.code==c]
        if g.eligible.any():
            if (g.eligible&~g.overlap&g.sector.notna()).any():
                key = "no_valid_features"
            else:
                key = "industry_unavailable_or_overlapping"
        elif c in dd.index and dd.loc[c]<START:
            key = "delisted_before_start"
        elif not g.close.notna().any():
            key = "no_price"
        else:
            key = "never_eligible"
        lost_stats[key] = lost_stats.get(key,0)+1
    outflow = dict(no_mature=lost_stats,by_size={str(k+1):describe(v) for k,v in q.groupby("bucket")},
                   by_sector={str(k):describe(v) for k,v in q.groupby("sector")})
    outflow["undercoverage_sectors"] = sum(v["coverage"]<.90 for v in outflow["by_sector"].values())
    outflow["high_miss_sectors"] = sum(v["high"]>.05 for v in outflow["by_sector"].values())
    print(lost_stats,outflow["undercoverage_sectors"],outflow["high_miss_sectors"],outflow["by_size"])
    save(out/"review.json",outflow)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    review(*map(Path,sys.argv[1:]))

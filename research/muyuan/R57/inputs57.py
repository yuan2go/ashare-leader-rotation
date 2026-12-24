"""Reconstruct external baskets from sealed ALR and Alpha Lake files, without labels."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path("research/muyuan")
sys.path.insert(0, str((ROOT/"R56").resolve()))
from data56 import (BAD, CAL, FIXED, GROUP, KEY, LAYERS, LIMIT, MY, POOL, REVISED,
                    digest, locked, raw_prices, save, verify_sources)
from data56 import load as prior_features

PROTOCOL = ROOT/"R57/protocol.md"
TYPES = ["orig", "match"] + [f"rand{i}" for i in range(10)]
GROUPS = pd.factorize(GROUP.reindex(POOL), sort=True)[0]
MEMBER = np.array(POOL) != MY


def audit(ev, lake, alr):
    verify_sources(ev, lake, alr)
    old = locked(ev)
    assert digest(ev/"R54/v1/extras.parquet") == old["r54"]
    m = json.loads((ROOT/"R56/report/manifest.json").read_bytes())
    assert old["sources"] == m["sources"]
    for name, sha in m["sources"].items():
        base = "step1b_catalogs" if name[0].isdigit() else "sidecars"
        assert digest(lake/base/name/"snapshot_manifest.json") == sha
    for name, sha in m["artifacts"].items():
        assert digest(ev/"R56/v1"/name) == sha, name
    return dict(sources=m["sources"], features56=m["features"], panel55=old["panel"],
                protocol=digest(PROTOCOL), r54=old["r54"], sw_clock=[], vintages=[], files=0)


def daily_inputs(lake, meta):
    prev, cap = pd.DataFrame(), pd.DataFrame()
    for split, suffix in [("is","0c4932fcbede084b"), ("oos","8ba027d4663de16e")]:
        base = next((lake/"step1b_catalogs").glob("*-"+suffix))
        sw = lake/"sidecars"/("sw2021_industry_"+split)
        manifests = {}
        for folder in [base, sw]:
            m = json.loads((folder/"snapshot_manifest.json").read_bytes())
            manifests[folder] = {a["path"]:a for a in m["files"]}
            if folder == base:
                meta["vintages"].append(str(m["created_at"])[:10])

        def read(folder, name, fields):
            p = folder/name
            spec = manifests[folder][name]
            assert digest(p) == spec["sha256"]
            pf = pq.ParquetFile(p)
            assert pf.metadata.num_rows == spec["rows"]
            meta["files"] += 1
            return pf.read(columns=fields.split(), use_threads=False).to_pandas(date_as_object=False)

        inst = pd.concat([read(base,k,"ts_code list_date delist_date") for k in manifests[base]
                          if k.startswith("instruments_all/")]).set_index("ts_code").sort_index()
        inst = inst.loc[inst.index.str.startswith(("00","30","60","68"))]
        ids = inst.index
        codes = ids.str[:6]
        pos = codes.get_indexer(POOL)
        assert codes.is_unique and min(pos) >= 0
        first = CAL.searchsorted(inst.list_date)+119
        last = CAL.searchsorted(inst.delist_date.fillna(pd.Timestamp("2100")))
        for y in (range(2016,2023) if split=="is" else range(2023,2027)):
            print("sources", y, flush=True)
            mem = read(sw,f"year={y}/part-000.parquet","trade_date ts_code l1_code ts_precision")
            meta["sw_clock"] = sorted(set(meta["sw_clock"]) | set(mem.ts_precision.unique()))
            mem = mem.set_index(["trade_date","ts_code"],verify_integrity=True).l1_code
            for mo in CAL[CAL.year==y].month.unique():
                days = CAL[(CAL.year==y)&(CAL.month==mo)]
                grid = pd.MultiIndex.from_product([days,ids],names=["trade_date","ts_code"])

                def get(name, fields):
                    file = f"{name}/year={y}/month={mo:02d}/part-000.parquet"
                    return read(base,file,"trade_date ts_code "+fields).set_index(
                        grid.names,verify_integrity=True).reindex(grid)

                bars = get("raw_daily_bars","close adj_factor is_suspended")
                st = get("pit_st_status","is_st is_suspended_at_open")
                mv = get("daily_basic","circ_mv").circ_mv.unstack().reindex(index=days,columns=ids)
                ok = st.is_st.eq(False)&st.is_suspended_at_open.eq(False)&bars.is_suspended.eq(False)
                normal = ok.to_numpy(bool,na_value=False).reshape(len(days),-1)
                sector = pd.factorize(mem.reindex(grid))[0].reshape(len(days),-1)
                adj = (bars.close*bars.adj_factor).where(bars.is_suspended.eq(False)).unstack()
                adj = adj.reindex(index=days,columns=ids)
                for row in BAD[BAD.close_mismatch].itertuples():
                    if row.date in days:
                        adj.loc[row.date,ids[codes.get_loc(row.code)]] = np.nan
                hist = pd.concat([prev.reindex(columns=ids),adj]) if len(prev) else adj
                mv = pd.concat([cap.reindex(columns=ids),mv]) if len(cap) else mv
                prev, cap = hist.tail(121), mv.tail(1)
                lc = np.log(mv.where(mv>0)).shift().loc[days].to_numpy(float)
                ret = np.log(hist).diff().to_numpy(float)
                for t,day in enumerate(days):
                    i = CAL.get_loc(day)
                    k = len(hist)-len(days)+t
                    if i>LIMIT:
                        continue
                    valid = normal[t] & (first<=i) & (last>i) & (codes!=MY)
                    yield i, codes, pos, valid, sector[t], lc[t], ret[max(0,k-120):k], ret[k]


def corr(x, y):
    """Pairwise complete correlations for rows of candidates versus targets (time first)."""
    a, b = np.isfinite(x).astype(float).T, np.isfinite(y).astype(float)
    x, y = np.nan_to_num(x).T, np.nan_to_num(y)
    n = a@b
    sx, sy = x@b, a@y
    vx, vy = n*((x*x)@b)-sx**2, n*(a@(y*y))-sy**2
    good = (n>=100)&(vx>1e-18)&(vy>1e-18)
    out = np.full(n.shape,np.nan)
    out[good] = (n*(x@y)-sx*sy)[good]/np.sqrt((vx*vy)[good])
    return out


def decompose(r, group):
    # Member count weights preserve the exact stock-level identity, even on gaps.
    _, g = np.unique(group, return_inverse=True)
    assert g.max()==2 and np.isfinite(r).all()
    weights = np.eye(3)[g]
    means = r@weights/weights.sum(0)@weights.T
    d = r.std(axis=-1)
    x = means.std(axis=-1)
    w = np.sqrt(np.mean((r-means)**2,axis=-1))
    np.testing.assert_allclose(d*d,x*x+w*w,rtol=0,atol=1e-14)
    return np.stack([d,x,w],axis=-1)


def match(src, donors, sect, size, rho, priorities):
    # src is sorted by original code. Within each arm, donors cannot be reused.
    if (sect[src]<0).any() or not np.isfinite(size[src]+rho[src]).all():
        return None
    picks = np.empty((11,len(src)),dtype=int)
    for s in np.unique(sect[src]):
        loc = np.flatnonzero(sect[src]==s)
        cand = donors[s]
        cand = cand[np.isfinite(rho[cand])]
        if len(cand)<len(loc):
            return None
        cost = ((size[src[loc],None]-size[cand])/.5)**2+((rho[src[loc],None]-rho[cand])/.1)**2
        for j,k in enumerate(loc):
            best = cost[j].argmin()
            picks[0,k] = cand[best]
            cost[:,best] = np.inf
        picks[1:,loc] = cand[priorities[cand].argsort(axis=0,kind="stable")[:len(loc)].T]
    assert (sect[picks]==sect[src]).all() and (np.diff(np.sort(picks),axis=1)>0).all()
    return picks


def assemble(ev,lake,meta,out):
    p = prior_features(ev/"R56/v1")
    r = np.log(raw_prices(ev).c.unstack().reindex(index=CAL,columns=POOL)).diff()
    sd = r.rolling(20).std().shift().to_numpy()
    r = r.to_numpy()
    raw = np.full((LIMIT+1,len(POOL),len(TYPES),3),np.nan)
    rng = np.random.default_rng(5702)
    priority = rng.random((1000000,10))
    logs = []
    old = p[p.layer==FIXED].pivot(index="i",columns="code",values="g4")[POOL].to_numpy()
    previous = None
    for i,codes,pos,valid,sector,cap,past,today in daily_inputs(lake,meta):
        if not np.isfinite(old[i]).any():
            continue
        if previous is not codes:
            previous = codes
            pref = priority[codes.astype(int)]
            outside = ~codes.isin(POOL)
        usable = valid[pos]&MEMBER&np.isfinite(r[i])&(sd[i]>0)
        if len(past)<120:
            # R34 has a 2015 warm-up, whereas the matched lake starts in 2016.
            for j in np.flatnonzero(np.isfinite(old[i])):
                ix = np.flatnonzero(usable&(GROUPS!=GROUPS[j]))
                raw[i,j,0] = decompose(r[i,ix],GROUPS[ix])
            continue
        donors = outside&valid&np.isfinite(cap+today)&(past[-20:].std(0)>0)&(sector>=0)
        sectors = np.unique(sector[pos])
        donor_by = {s:np.flatnonzero(donors&(sector==s)) for s in sectors}
        cand = np.flatnonzero(donors&np.isin(sector,sectors))
        hist = r[i-120:i]
        rho = np.full((len(codes),len(POOL)),np.nan)
        rho[cand] = corr(past[:,cand],hist)
        rho[pos] = corr(hist,hist)
        for j in np.flatnonzero(np.isfinite(old[i])):
            ext = (GROUPS!=GROUPS[j])&MEMBER
            ix = np.flatnonzero(usable&ext)
            assert len(ix)>=.8*sum(ext&valid[pos]) and j not in ix
            src = pos[ix]
            values = decompose(r[i,ix],GROUPS[ix])
            assert abs(values[0]-old[i,j])<1e-10
            raw[i,j,0] = values
            picks = match(src,donor_by,sector,cap,rho[:,j],pref)
            if picks is None:
                continue
            assert outside[picks].all()
            raw[i,j,1:] = decompose(today[picks],GROUPS[ix])
            # Save member-level balance and assignment only to private storage.
            logs.append(np.column_stack([np.full(len(src),i),np.full(len(src),j),ix,
                        codes.to_numpy()[picks.T].astype(int),cap[src],rho[src,j],
                        cap[picks.T],rho[picks.T,j]]))
    mat = np.vstack(logs)
    np.save(out/"pairs.npy",mat,allow_pickle=False)
    meta["pairs"] = digest(out/"pairs.npy")
    np.save(out/"daily.npy",raw,allow_pickle=False)
    meta["daily"] = digest(out/"daily.npy")
    return p,raw


def build(ev,lake,alr,out):
    out.mkdir(parents=True,exist_ok=False)
    meta = audit(ev,lake,alr)
    p,raw = assemble(ev,lake,meta,out)
    assert meta["sw_clock"]==["sw2021_backfilled_interval"]
    frames = []
    rng = np.random.default_rng(5701)
    meta["lags"] = {}
    names = [k+"_"+t for k in TYPES for t in "DXW"]
    for layer in LAYERS:
        for j,code in enumerate(POOL):
            g = p[(p.code==code)&(p.layer==layer)].sort_values("i").reset_index(drop=True)
            assert np.array_equal(g.i,np.arange(len(g)))
            a = pd.DataFrame(raw[:,j].reshape(LIMIT+1,-1),columns=names).reindex(g.index)
            g = pd.concat([g,a,a.rolling(5).mean().add_suffix("5")],axis=1)
            if layer==FIXED:
                np.testing.assert_allclose(g.orig_D,g.g4,equal_nan=True,atol=1e-10,rtol=0)
                np.testing.assert_allclose(g.orig_D5,g.g10,equal_nan=True,atol=1e-10,rtol=0)
            for t in "DXW":
                cols = ["orig_"+t,"orig_"+t+"5"]
                lag = int(rng.integers(21,61))
                meta["lags"][layer+code+t] = lag
                g[["lag_"+v for v in cols]] = g[cols].dropna().shift(lag).reindex(g.index)
                g[["late_"+v for v in cols]] = g[cols].shift()
            frames.append(g)
    f = pd.concat(frames,ignore_index=True)
    # Controls from the original external universe are shared across layers.
    f = f.merge(f[f.layer==FIXED][KEY+["g3","g5","g9","g11"]].rename(
        columns={k:"fixed_"+k for k in ["g3","g5","g9","g11"]}),on=KEY,validate="many_to_one")
    f.to_parquet(out/"features.parquet",index=False)
    meta["features"] = digest(out/"features.parquet")
    save(out/"inputs.lock",meta)
    print(meta["files"],meta["features"],flush=True)


def load(out,dev=False):
    m = json.loads((out/"inputs.lock").read_bytes())
    assert digest(PROTOCOL)==m["protocol"] and digest(out/"features.parquet")==m["features"]
    p = pd.read_parquet(out/"features.parquet")
    from data56 import DEV
    return p[p.i<=DEV].copy() if dev else p


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path,sys.argv[1:]))

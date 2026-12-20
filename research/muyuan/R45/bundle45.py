"""Publish derived evidence only. Keep prices, market data, checkpoints and MC traces private."""
from base45 import (TMP,OUT,MY,SCENES,np,pd,sha,save,read,check,tarfile,io)

def add(tar,name,content):
    if isinstance(content,pd.DataFrame):
        content=content.to_csv(index=False,float_format="%.12g").encode()
    meta=tarfile.TarInfo(name)
    meta.size=len(content)
    tar.addfile(meta,io.BytesIO(content))

def pack(mode,scene):
    h=TMP/(mode+"_"+scene)
    dest=OUT/(mode+"_"+scene+".tar.xz")
    with tarfile.open(dest,"w:xz",preset=4) as tar:
        for name in ("events.csv","ignored.csv","rates.csv","draws.npz","peers_daily.csv","MY_daily.csv"):
            add(tar,name,(h/name).read_bytes())
        z=read(h/"ledger.csv.gz")
        v=z[z.code!=MY].groupby(["i","arm"]).nav.sum().unstack()
        add(tar,"basket.csv",v.reset_index())
        balances=z.drop(columns="nav").sort_values(["code","arm","i"]).fillna({"live":""})
        t=balances.drop(columns=["i"])
        add(tar,"balances.csv",balances.loc[t.ne(t.shift()).any(axis=1)])
        o=read(h/"orders.csv.gz").drop(columns="px")
        o.loc[o.kind.isin(["ex","commit"]),"quantity"]=np.nan
        add(tar,"journal.csv",o)
        ends={sample:np.load(h/(sample+"_mc.npy"))[-1] for sample in ("MY","peers")}
        add(tar,"random_ends.csv",pd.DataFrame(ends).reset_index(names="draw"))
    print(dest.name,dest.stat().st_size,flush=True)

def main():
    check()
    for mode in ["pool","raw"]:
        dest=OUT/(mode+"_predictions.tar.xz")
        with tarfile.open(dest,"w:xz",preset=4) as tar:
            for suffix in ["targets.csv","models.json","choices.csv"]:
                add(tar,suffix,(TMP/(mode+"_"+suffix)).read_bytes())
            import gzip
            add(tar,"forecasts.csv",gzip.decompress((TMP/(mode+"_forecasts.csv.gz")).read_bytes()))
        print(dest.name,dest.stat().st_size,flush=True)
        for scene in SCENES:pack(mode,scene)
    manifest=[[str(p.relative_to(TMP)),p.stat().st_size,sha(p)]
              for p in sorted(TMP.rglob("*")) if p.is_file() and p.suffix!=".log"]
    save(OUT/"private_index.csv",manifest,"file size sha256")

if __name__=="__main__":main()

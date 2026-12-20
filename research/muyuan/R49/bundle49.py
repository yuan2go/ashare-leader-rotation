"""Write only derived, redacted records. Local caches and snapshots remain outside Git."""
from base49 import OUT, TMP, SCENES, MY, read, save, sha, tarfile, np, pd, guard
from bundle47 import add


def pack(mode,scene):
    h=TMP/(mode+"_"+scene)
    with tarfile.open(OUT/(h.name+".tar.xz"),"w:xz",preset=4) as tar:
        for f in ("events.csv","ignored.csv","rates.csv","draws.npz","peers_daily.csv","MY_daily.csv"):
            add(tar,f,(h/f).read_bytes())
        z=read(h/"ledger.csv.gz")
        basket=z[z.code!=MY].groupby(["i","arm"]).nav.sum().unstack()
        add(tar,"basket.csv",basket.reset_index())
        balances=z.drop(columns="nav").sort_values(["code","arm","i"]).fillna({"live":""})
        state=balances.drop(columns=["i"])
        add(tar,"balances.csv",balances[state.ne(state.shift()).any(axis=1)])
        orders=read(h/"orders.csv.gz").drop(columns="px")
        orders.loc[orders.kind.isin(["ex","commit"]),"quantity"]=np.nan
        add(tar,"journal.csv",orders)
        ends={name:np.load(h/(name+"_mc.npy"))[-1] for name in ("peers","MY")}
        add(tar,"random_ends.csv",pd.DataFrame(ends).reset_index(names="draw"))


if __name__=="__main__":
    guard(True)
    for mode in ("pool","raw"):
        with tarfile.open(OUT/(mode+"_models.tar.xz"),"w:xz",preset=4) as tar:
            for name in ("targets.csv","scores.csv","weights.json"):
                add(tar,name,(TMP/(mode+"_"+name)).read_bytes())
        for scene in SCENES:
            pack(mode,scene)
    files=[[str(p.relative_to(TMP)),p.stat().st_size,sha(p)] for p in sorted(TMP.rglob("*")) if p.is_file()]
    save(OUT/"private_index.csv",files,"file bytes sha256")

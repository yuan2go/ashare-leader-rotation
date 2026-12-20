"""Only carry derived evidence. No raw quotes, order prices, private data or state blobs."""
import io,tarfile
from replay import PRIVATE,REPORT,SCENES,MY,save,read,sha,np,pd
def pack(mode,scene):
    root=PRIVATE/(mode+"_"+scene)
    dest=REPORT/(mode+"_"+scene+".tar.xz")
    with tarfile.open(dest,"w:xz",preset=4) as tar:
        def add(name,content):
            if isinstance(content,pd.DataFrame):
                content=content.to_csv(index=False,float_format="%.12g").encode()
            meta=tarfile.TarInfo(name)
            meta.size=len(content)
            tar.addfile(meta,io.BytesIO(content))
        for name in ("events.csv","ignored.csv","rates.csv","draws.npz","peers_daily.csv","MY_daily.csv"):
            add(name,(root/name).read_bytes())
        z=read(root/"ledger.csv.gz")
        v=z[z.code!=MY].groupby(["i","arm"]).nav.sum().unstack()
        add("basket.csv",v.reset_index())
        balances=z.drop(columns=["nav"]).fillna({"live":""})
        t=balances.drop(columns=["i"])
        add("balances.csv",balances.loc[t.ne(t.shift()).any(axis=1)])
        o=read(root/"orders.csv.gz").drop(columns="px")
        o.loc[o.kind.isin(["ex","commit"]),"quantity"]=np.nan
        add("journal.csv",o)
        tape={}
        for sample in ("MY","peers"):
            mc=np.load(root/(sample+"_mc.npy"))
            tape[sample]=mc[-1]
        add("random_ends.csv",pd.DataFrame(tape).reset_index(names="draw"))
    print(dest.name,dest.stat().st_size,flush=True)
def main():
    manifest=[]
    for mode in ["pool","raw"]:
        for scene in SCENES:
            pack(mode,scene)
            for path in sorted((PRIVATE/(mode+"_"+scene)).rglob("*")):
                if path.is_file():
                    manifest.append([str(path.relative_to(PRIVATE)),path.stat().st_size,sha(path)])
    save(REPORT/"private_index.csv",manifest,"file size sha256")
if __name__=="__main__":main()

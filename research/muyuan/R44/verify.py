"""Public verification. Use from a branch checkout, without market snapshots."""
import io,tarfile,json
import numpy as np
from replay import REPORT,PREV,HERE,SETS,read,sha,MY
from stats import growth,bootstrap,classify,paired
from control import plans

def same(a,b,tol=1.e-7):
    np.testing.assert_allclose(np.asarray(a,float),np.asarray(b,float),atol=tol,rtol=1e-7,equal_nan=True)

def main():
    if not __debug__:raise RuntimeError("Enable assertions")
    assert sha(PREV/"SHA256SUMS")=="1f34c99306b9b6919a040001db207d4b4a5062dd66b38df102733d509cee20d0"
    if (HERE/"SHA256SUMS").exists():
        for line in (HERE/"SHA256SUMS").read_text().splitlines():
            h,n=line.split()
            assert sha(HERE/n)==h,n
    conf=json.loads((HERE/"design.json").read_text())
    assert not conf["formal_start_allowed"] and not conf["new_oos"] and conf["t_lock"] is None
    stats={k:read(REPORT/(k+".csv")) for k in ["tests","stress","risk","opportunity","summary"]}
    for mode in ["pool","raw"]:
        for scene in ["base","cost7","slot","day"]:
            with tarfile.open(REPORT/(mode+"_"+scene+".tar.xz")) as tar:
                data={a.name:tar.extractfile(a).read() for a in tar}
            def table(name):return read(io.BytesIO(data[name+".csv"]))
            d=table("events")
            assert (d.end==d.due//48+5).all() and d.key.is_unique
            assert d[d.status.isin(["UNKNOWN","PENDING_END","AWAIT_MATURITY"])].y.isna().all()
            for arm in SETS:
                assert (d[arm].le(0)==d[arm+"_act"].eq("VETO")).all()
            q=table("journal")
            assert not set(q.loc[(q.arm=="D")&(q.kind=="sell"),"event"])&set(d.loc[d.D_act=="VETO","key"])
            draws=np.load(io.BytesIO(data["draws.npz"]))
            for k,group in d.groupby("code"):
                p,mask=plans(d,k,group.group.iloc[0])
                np.testing.assert_array_equal(mask,draws[k])
            for sample in ["peers","MY"]:
                def result(key):
                    s=stats[key]
                    return s[(s["mode"]==mode)&(s.scene==scene)&(s["sample"]==sample)]
                a=d[(d.code==MY)==(sample=="MY")]
                day=table(sample+"_daily")
                mat=day.iloc[:,1:4].to_numpy()
                same(mat.mean(0),result("stress").iloc[0,4:7])
                summary=result("summary").set_index("arm")
                if sample=="peers":
                    v=table("basket").tail(len(day)+1)
                    same(growth(v.D)-growth(v.B),mat[:,0]*1e-4)
                    same(growth(v.D)-growth(v.H_R),mat[:,1]*1e-4)
                    same(growth(v.D)-day.mean_random_log,mat[:,2]*1e-4)
                else:
                    start=(summary.terminal/(1+summary.active_return))
                    for j,b in enumerate(["B","H_R"]):
                        y=np.log1p(summary.active_return)
                        same((y.D-y[b])*1e4,mat[:,j].sum())
                    same(np.log1p(summary.active_return.D)-day.mean_random_log.sum(),mat[:,2].sum()*1e-4)
                ends=table("random_ends")
                same((ends[sample]<summary.terminal.D).mean(),result("stress").iloc[0].share_beating_draws)
                for arm in SETS:
                    same(classify(a,arm),result("opportunity").set_index("arm").loc[arm].iloc[3:])
                if scene!="base":continue
                for L in (60,20,120):
                    s=result("tests")
                    same([v[2:] for v in bootstrap(mat,L)],s[s.block==L].iloc[:,5:])
                risk=paired(a.dropna(subset=["loss","y"]),day.i.min(),len(day),
                    summary.active_mdd.D-summary.active_mdd.B)
                same(risk[:-1],result("risk").iloc[0,3:-1])
                assert risk[-1]==result("risk").iloc[0,-1]
    print("DRAFT_NOT_LOCKED. Eight panels, all vetoes, seeded control decisions, calendar statistics and risk guards verified.")
if __name__=="__main__":main()

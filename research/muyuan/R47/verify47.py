"""Checkout-only reproduction from redacted event and account records."""
from base47 import (HERE, OUT, SCENES, MY, FIRST, CAL, ARMS, read, np, pd, guard,
                    sha, io, tarfile, json, archive)
from accounts47 import plans
from stats47 import matched, risk, test, scores
from stats import mdd, growth


def package(path):
    with tarfile.open(path, "r:xz") as tar:
        blobs = {a.name: tar.extractfile(a).read() for a in tar if a.isfile()}
    return blobs, lambda n: read(io.BytesIO(blobs[n+".csv"]))


def same(x, y, tol=1e-7):
    np.testing.assert_allclose(np.array(x, float), np.array(y, float), atol=tol,
                               rtol=1e-8, equal_nan=True)


def main():
    guard()
    if (HERE/"SHA256SUMS").exists():
        for row in (HERE/"SHA256SUMS").read_text().splitlines():
            h, name = row.split()
            assert h == sha(HERE/name), name
    accounts = read(OUT/"accounts.csv")
    bridge = read(OUT/"bridge.csv")
    for mode in ("pool", "raw"):
        blobs, table = package(OUT/(mode+"_predictions.tar.xz"))
        t, f = table("targets"), table("forecast")
        high = matched(t, f)
        weights = json.loads(blobs["weights.json"])
        for r in read(OUT/(mode+"_fits.csv")).itertuples():
            z = t[t.legal & t.matured.between(1,r.cut-1) & (t.code!=MY) & (t.group!=r.group)]
            assert r.cut == np.searchsorted(CAL, str(r.year))
            assert len(z)==r.n and z.matured.max()==r.latest and r.ready
            for a in ("S","P","V"):
                assert f"{r.year}-{r.group}-{a}" in weights
        for scene in SCENES:
            data, readtab = package(OUT/(mode+"_"+scene+".tar.xz"))
            events, journal = readtab("events"), readtab("journal")
            ref = archive(mode,scene,"events.csv").set_index("key").loc[events.key]
            same(ref.y, events.y)
            assert events.key.is_unique and (events.end==events.due//48+5).all()
            assert "px" not in journal and "nav" not in readtab("balances")
            assert events.loc[events.matured<0,"A"].isna().all()
            assert events.loc[events.legal,"slot"].gt(events.loc[events.legal,"t"]).all()
            for a in ARMS[1:]:
                assert set(journal[(journal.arm==a)&(journal.kind=="intent")].event)==set(events.key)
            for a in ("S","P","V"):
                assert events[a+"_act"].eq(events.legal & (events[a+"_A"]>.001)).all()
            with np.load(io.BytesIO(data["draws.npz"])) as draws:
                for k,g in events.groupby("code"):
                    rows, mask = plans(events,k,g.group.iloc[0])
                    np.testing.assert_array_equal(draws[k], mask)
                    rows, partial = plans(events[events.i<=int(g.i.median())],k,g.group.iloc[0])
                    np.testing.assert_array_equal(draws[k][:,:len(rows)],partial)
            if scene!="base":
                continue
            acct = accounts[(accounts["mode"]==mode)&(accounts.scene==scene)]
            for k,g in acct.groupby("code"):
                v = g.set_index("arm")[["nav","units","cash"]]
                c = bridge[(bridge["mode"]==mode)&(bridge.code==k)]
                same(v.loc["P"]-v.loc["B"],c[["nav","shares","cash"]].sum(),.001)
            for sample in ("peers","MY"):
                def report(name):
                    r = read(OUT/(name+".csv"))
                    return r[(r["mode"]==mode)&(r["sample"]==sample)&(r.scene=="base")]
                q = events[(events.code.eq(MY)==(sample=="MY"))&(events.matured>0)]
                h = high[high.code.eq(MY)==(sample=="MY")]
                d = readtab(sample+"_daily").iloc[:,1:6].values
                s = report("summary").set_index("arm")
                same(d[:,0].mean(),s.loc["P","bp_B"])
                if sample=="peers":
                    b = readtab("basket").set_index("i").loc[FIRST-1:]
                    for a in ARMS:
                        same([b[a].iloc[-1],mdd(b[a].values)],[s.loc[a,"terminal"],s.loc[a,"active_mdd"]])
                    same((growth(b.P)-growth(b.B))*1e4,d[:,0],1e-6)
                for scope,z in (("high",h),("B",q[q.legal])):
                    tab = report("scores")
                    same([r[1:] for r in scores(z)],tab[tab.scope==scope].iloc[:,5:])
                rr = risk(q,len(d),s.loc["P","active_mdd"]-s.loc["B","active_mdd"])
                same(rr[:-1], report("risk").iloc[0,3:-1])
                assert rr[-1]==report("risk").iloc[0,-1]
                for length in (60,20,120):
                    rows = test(d,q,h,length)
                    tab = report("tests")
                    tab = tab[tab.block==length]
                    assert tab.contrast.tolist()==[r[2] for r in rows]
                    same([r[3:] for r in rows],tab.iloc[:,6:])
        print(mode,"verified")


if __name__ == "__main__":
    main()

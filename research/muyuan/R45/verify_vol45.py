"""Public secondary diagnostic check from the archived forecasts only."""
from base45 import OUT,read,np,pd,json
from verify45 import package,same
from vol45 import compare

if __name__=="__main__":
    if not __debug__:raise SystemExit("Assertions required")
    rows=[]
    for mode in ("pool","raw"):
        _,p=package(mode+"_predictions")
        _,e=package(mode+"_base")
        sig=read(OUT/(mode+"_sigma.csv"))
        md=json.loads((OUT/(mode+"_sigma_models.json")).read_text())
        assert all(len(v["scale"]["fill"])==1 and len(v["coef"]["down"])==3 for v in md.values())
        assert sig.event.is_unique and (sig[["up","down"]]>=0).all().all()
        assert set(sig.event)==set(p("forecasts").event)
        rows.extend(compare(p("targets"),p("forecasts"),e("events"),sig,mode))
    ref=read(OUT/"volatility.csv")
    calc=pd.DataFrame(rows,columns=ref.columns)
    assert calc.iloc[:,:6].astype(str).equals(ref.iloc[:,:6].astype(str))
    same(calc.iloc[:,6:],ref.iloc[:,6:])
    print(len(calc),"paired range and asymmetry diagnostics checked. No trading branch.")

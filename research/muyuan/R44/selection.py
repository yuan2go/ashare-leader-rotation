"""Post-run covariance decomposition only. No score changes, new p-values or orders."""
from replay import PRIVATE,REPORT,MY,read,save
import numpy as np
def main():
    decomp=[];symbols=[]
    for mode in ["pool","raw"]:
        data=read(PRIVATE/(mode+"_base")/"events.csv")
        x=data[(data.code!=MY)&data.y.notna()].copy()
        x["skip"]=x.D_act.eq("VETO").astype(float)
        x["year"]=x.date.str[:4]
        overall=x.skip.mean()
        for cols in [["group"],["code"],["code","year"]]:
            local=x.groupby(cols).skip.transform("mean")
            inside=((local-x.skip)*x.y).mean()
            across=((overall-local)*x.y).mean()
            total=((overall-x.skip)*x.y).mean()
            assert abs(inside+across-total)<1e-12
            decomp.append([mode,"+".join(cols),len(x),1e4*total,1e4*inside,1e4*across,
                           int(((local>0)&(local<1)).sum())])
        for k,d in x.groupby("code"):
            symbols.append([mode,k,len(d),int(d.skip.sum()),d.y.mean()*1e4,
                            ((d.skip.mean()-d.skip)*d.y).mean()*1e4])
    save(REPORT/"selection.csv",decomp,"mode level events total_bp within_bp between_bp mixed_events")
    save(REPORT/"by_code.csv",symbols,"mode code events veto scheduled_y_bp within_bp")
if __name__=="__main__":main()

"""User-selected July 2026 restart. Do not fit or select using this window."""
from book import *
def main():
    start='2026-07-31'
    m=Market(MY,start)
    checks=read(out/'restart.csv')
    c=checks[(checks.code==MY)&(checks.reset==start)].set_index('rule')
    legs=[];events=[]
    for rule in rules+['L']:
        st,nav,t,z,a=replay(m,rule)
        assert abs(st.prev-c.loc[rule,'closing'])<.0001
        assert st.shares==c.loc[rule,'units'] and t[0][5]==10200
        legs.extend([[rule,*r] for r in convert(m,z)])
        events.extend([[rule,*r] for r in t])
    save(frame(legs,'rule '+cyccols),'july_cycles')
    save(frame(events,'rule '+fillcols),'july_fills')
    t=read(out/'calendar.csv.gz')
    s=read(out/'signals.csv.gz')
    a=t[(t.code==MY)&(t.date>=start)]
    result=a.merge(s[['code','date','F','markF','pgain','pmiss','basemiss']],on=['code','date'],how='left',validate='1:1')
    save(result,'july_signals')
    print('July restart verified',len(c),len(result),len(legs))
if __name__=='__main__':main()

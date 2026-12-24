"""Research-only Tushare collection with masked errors. Never log settings, URLs or server messages."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
from hashlib import sha256
import json
import re
import sys

sys.path.insert(0,str(Path.cwd()))
from tushare_client import TushareClient,TushareError,DAILY_FIELDS

CN = timezone(timedelta(hours=8))
FIELDS = {"trade_cal":"exchange cal_date is_open","daily":" ".join(DAILY_FIELDS),
          "adj_factor":"ts_code trade_date adj_factor","suspend_d":"ts_code trade_date suspend_type suspend_timing",
          "stock_st":"ts_code trade_date name type type_name","stk_limit":"ts_code trade_date up_limit down_limit",
          "stock_basic":"ts_code symbol name exchange market list_status list_date delist_date",
          "index_classify":"index_code industry_name level industry_code src",
          "index_member_all":"ts_code l1_code l1_name l2_code l2_name l3_code l3_name in_date out_date is_new"}
LIMITS = dict(daily=6000,adj_factor=6000,suspend_d=5000,stock_st=1000,stk_limit=5800,
              stock_basic=6000,index_member_all=2000)


def classify(code,message):
    if code==2002 and "token" in message.lower() and "过期" in message:
        return "EXPIRED_TOKEN"
    return "REJECTED"


def client(root):
    c = TushareClient(root)
    assert c.configured
    return c


def get(c,api,params):
    return c._frame(api,params,FIELDS[api].split(),api)


def collect(alr,aq,out,end):
    assert re.fullmatch("[0-9]{8}",end) and "20261201"<=end<=datetime.now(CN).strftime("%Y%m%d")
    folder = out/"raw"/end
    folder.mkdir(parents=True,exist_ok=True)
    assert not (folder/"capture.lock").exists()
    files = {}
    def fetch(c,tag,api,**params):
        path = folder/(tag+".json")
        if path.exists():
            stored = json.loads(path.read_bytes())
            assert stored["params"]==params and stored["api"]==api
        else:
            data = []
            for j in range(12):
                query = dict(params)
                if j or api=="index_member_all":
                    query.update(offset=str(len(data)),limit=str(LIMITS[api]))
                try:
                    result = get(c,api,query)
                except TushareError as ex:
                    print("not available",tag,re.findall("代码 [0-9]+",str(ex)),flush=True)
                    raise RuntimeError("gateway unavailable") from None
                rows = result["rows"]
                if j and len(rows) and rows[:5]==data[:5]:
                    raise RuntimeError("pagination ignored")
                data.extend(rows)
                if len(rows)<LIMITS.get(api,10000):
                    break
            else:
                raise ValueError("page count")
            stored = dict(api=api,params=params,rows=data,retrieved=result["retrieved"])
            with path.open("x",encoding="utf8") as h:
                json.dump(stored,h,ensure_ascii=False,allow_nan=False)
        files[path.name] = sha256(path.read_bytes()).hexdigest()
        return stored["rows"]
    a,b = client(alr),client(aq)
    days = []
    for exchange,c in [("SSE",a),("SZSE",b)]:
        rows = fetch(c,exchange,"trade_cal",exchange=exchange,start_date="20261201",end_date=end)
        days.append(sorted(r["cal_date"] for r in rows if int(r["is_open"])==1))
    assert days[0] and days[0]==days[1]
    for status in ["L","D","P"]:
        fetch(b,"basic_"+status,"stock_basic",list_status=status)
    for d in days[0]:
        counts = {}
        for api in ("daily","adj_factor","suspend_d","stock_st","stk_limit"):
            c = a if api in ("daily","adj_factor") else b
            rows = fetch(c,d+"_"+api,api,trade_date=d)
            assert all(x["trade_date"]==d for x in rows)
            counts[api] = len(rows)
        print(d,counts,flush=True)
    sectors = fetch(b,"catalog","index_classify",src="SW2021")
    l1 = sorted({s["index_code"] for s in sectors if s["level"]=="L1"})
    assert len(l1)==31
    for j,k in enumerate(l1):
        assert re.fullmatch(r"[0-9]{6}\.SI",k)
        for flag in ("Y","N"):
            rows = fetch(b,"sector_"+k+"_"+flag,"index_member_all",l1_code=k,is_new=flag)
            assert all(x["l1_code"]==k for x in rows) and (flag=="N" or rows)
        if j%5==0:
            print("sectors",j+1,flush=True)
    with (folder/"capture.lock").open("x",encoding="utf8") as h:
        json.dump(dict(days=days[0],files=files,received=datetime.now(CN).isoformat()),h,indent=2)
    print("sealed",len(files),flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    collect(*map(Path,sys.argv[1:4]),sys.argv[4])

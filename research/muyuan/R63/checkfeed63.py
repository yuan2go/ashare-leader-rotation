"""Non-destructive cross-check of the Alpha Lake seam and future calendar availability."""
import json
from datetime import datetime
from pathlib import Path
import sys
from gateway63 import CN,get,client,TushareError
from hashlib import sha256


def probe(alr,aq,out,end):
    assert end==datetime.now(CN).strftime("%Y%m%d")
    folder = out/"checks"/datetime.now(CN).strftime("%Y%m%dT%H%M%S")
    folder.mkdir(parents=True)
    a,b = client(alr),client(aq)
    todo = [(a,"daily",dict(trade_date="20261130")),(b,"adj_factor",dict(trade_date="20261130"))]
    todo.extend((c,"trade_cal",dict(exchange=x,start_date="20261201",end_date="20271231"))
                for c,x in [(a,"SSE"),(b,"SZSE")])
    todo.append((a,"daily",dict(trade_date=end)))
    hashes = {}
    for c,k,params in todo:
        name = params.get("trade_date",params.get("exchange"))+"_"+k
        try:
            data = get(c,k,params)
        except TushareError:
            raise RuntimeError("unavailable "+name) from None
        p = folder/(name+".json")
        with p.open("x",encoding="utf8") as f:
            json.dump(dict(params=params,api=k,retrieved=data["retrieved"],rows=data["rows"]),
                      f,ensure_ascii=False,allow_nan=False)
        hashes[p.name] = sha256(p.read_bytes()).hexdigest()
        print(name,len(data["rows"]),flush=True)
    with (folder/"check.lock").open("x",encoding="utf8") as h:
        json.dump(hashes,h,indent=2)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    probe(*map(Path,sys.argv[1:4]),sys.argv[4])

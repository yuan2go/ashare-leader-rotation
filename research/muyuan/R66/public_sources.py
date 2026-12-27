"""Fetch secondary checks and amount, keeping snapshots outside the repository."""

import json
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

dest = Path(sys.argv[1]).resolve()
assert not dest.is_relative_to(Path.cwd().resolve())
dest.mkdir(parents=True, exist_ok=True)
code = json.loads(Path("policy.json").read_text())["reference"]
urls = {
    "szse": f"https://www.szse.cn/api/market/ssjjhq/getHistoryData?cycleType=32&marketId=1&code={code}",
    "sina": f"https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketDataService.getKLineData?symbol=sz{code}&scale=240&ma=no&datalen=1023",
}
for k, span in [("qq23", "2021-12-01,2024-05-14"), ("qq", "2024-01-01,2026-12-25")]:
    urls[k] = (
        f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=sz{code},day,{span},640,"
    )
for yr in range(2021, 2027):
    end = "1225" if yr == 2026 else "1231"
    urls[f"sohu{yr}"] = (
        f"https://q.stock.sohu.com/hisHq?code=cn_{code}&start={yr}0101&end={yr}{end}&stat=1&order=D&period=d&callback=historySearchHandler&rt=jsonp"
    )
for k, url in urls.items():
    if (dest / k).exists():
        continue
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=18) as f:
        body = f.read()
    assert len(body) > 1000
    (dest / k).write_bytes(body)
    time.sleep(0.4)

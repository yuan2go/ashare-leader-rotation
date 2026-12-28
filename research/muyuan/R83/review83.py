"""Build a local, no-network review from the published case table."""

import csv
import json
import sys
from pathlib import Path

PAGE = """<!DOCTYPE html><html lang="zh"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>R83 牧原底部复盘</title>
<style>
body{margin:3% auto;padding:0 4%;max-width:1200px;font:16px/1.65 system-ui;color:#182f36;background:#f9f9f6}
h1{font-size:clamp(25px,4vw,41px);margin:.18em 0}h2{font-size:19px}small,caption{color:#47636d}
section{background:white;padding:12px 18px;border:1px solid #d6e0dd;border-radius:10px;margin-top:12px}
label{display:inline-block;margin-right:18px}select{font:inherit;padding:4px;margin-left:4px}
table{border-collapse:collapse;width:100%;text-align:right;font:14px/1.6 system-ui;font-variant-numeric:tabular-nums;white-space:nowrap}
th,td{border-bottom:1px solid #eee;padding:8px}th{position:sticky;top:0;background:#153e4a;color:white}
.scroll{overflow:auto;max-height:60vh}tr:hover{background:#eef6f8}.up{color:#06645c}.down{color:#964915}
#counter{font-weight:600;margin:14px 0}summary{cursor:pointer}
</style>
<small>R83　牧原股份　2015–2026　已见历史</small>
<h1>第一次反弹后，底部站稳了吗？</h1>
<p>按首次反弹日期排列，包含后续跌破原低的尝试。7% 是确认线。持续底还要求 20 日内不破低，且次开到第 10、20 日收盘均上涨。</p>
<section>
<label>最终分组<select id="kind"><option value="">全部</option><option value="1">真底</option><option value="0">假底</option></select></label>
<label>20 日内<select id="outcome"><option value="">全部</option><option value="hit">确认</option><option value="break">破低</option><option value="timeout">超时</option><option value="censored">未成熟</option></select></label>
<label>持续底<select id="trend"><option value="">全部</option><option value="1">是</option><option value="0">否</option></select></label>
<label>观察年<select id="year"><option value="">全部</option></select></label>
<div id="counter" aria-live="polite"></div>
<div class="scroll"><table><thead><tr><th>序号</th><th>锚点</th><th>首次反弹</th><th>已反弹</th><th>最终结果</th><th>结算日</th><th>20日内</th><th>10日涨跌</th><th>20日涨跌</th><th>持续底</th><th>基准 B</th><th>加承接 Z</th></tr></thead>
<tbody id="rows"></tbody></table></div></section>
<section><details open><summary>怎样读这张表</summary>
<p>首次反弹为从低点第一次反弹至少 2% 但不足 7%。结算日为先确认或先破低的日期，可能超出 20 日。涨跌均为次开起算的复权毛变化，未扣费。未成熟保留空白。</p>
<p>右端两列仅列固定同行、评价期的受限预测。范围外含期外或缺特征，不算漏报。当天的预警不能使用右侧事后结果。没有通过正式验收。</p></details></section>
<script>
const data=__DATA__,el=id=>document.getElementById(id), names={hit:'确认',break:'破低',timeout:'超时',censored:'未成熟',quiet:'无警',alarm:'预警',outside:'范围外',uncalibrated:'未校准'};
const pct=s=>s===''?'—':(100*Number(s)).toFixed(2)+'%';
for(const y of new Set(data.map(r=>r.watch.slice(0,4))))el('year').add(new Option(y,y));
function draw(){
 const v=id=>el(id).value, match=(id,k)=>!v(id)||v(id)===k;
 const a=data.filter(r=>match('kind',r.confirm)&&match('outcome',r.after)&&match('trend',r.persist)&&match('year',r.watch.slice(0,4)));
 el('counter').textContent='共 '+a.length+' 次　最终真底 '+a.filter(r=>+r.confirm).length+' 次　20 日内确认 '+a.filter(r=>r.after==='hit').length+' 次　持续底 '+a.filter(r=>+r.persist).length+' 次';
 el('rows').replaceChildren();
 for(const r of a){const tr=el('rows').insertRow();
 [r.serial,r.anchor,r.watch,pct(r.bounce),+r.confirm?'真底':'假底',r.settle,names[r.after],pct(r.r10_open),pct(r.r20_open),r.persist===''?'—':+r.persist?'是':'否',names[r.FIXED_ONLY_B],names[r.FIXED_ONLY_Z]].forEach((s,i)=>{const c=tr.insertCell();c.textContent=s;if((i===7||i===8)&&s!=='—')c.className=s.startsWith('-')?'down':'up'})}
}
document.querySelectorAll('select').forEach(x=>x.onchange=draw); draw();
</script></html>"""

if __name__ == "__main__":
    root = Path(sys.argv[1])
    records = list(csv.DictReader((root / "report/cases.csv").read_text().splitlines()))
    assert len(records) == 140
    (root / "review.html").write_text(
        PAGE.replace("__DATA__", json.dumps(records, separators=(",", ":"))),
        encoding="utf8",
        newline="\n",
    )

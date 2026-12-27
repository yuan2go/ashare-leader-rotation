"""Render local account comparisons. Never publish the generated page."""

import json
import sys
from pathlib import Path

from study import ARMS, END, FREEZE, POL, e, inputs, signals, simulate


def build(source, output):
    assert not output.resolve().is_relative_to(Path.cwd().resolve())
    rows, _ = inputs(source)
    sig = signals(rows)
    ds = [q["date"] for q in rows]
    dates = [v for v in ds if v >= "2026-07-01"]
    data = {}
    for j, start in enumerate(dates):
        if not start.startswith("2026-07"):
            break
        for cap in [POL["capital"], 400000]:
            for scene in e.SCENARIOS:
                for arm in ARMS:

                    def replay(skip=None):
                        return simulate(
                            rows,
                            sig,
                            ds.index(start),
                            ds.index(END),
                            cap,
                            arm,
                            scene,
                            skip,
                        )

                    info, legs, day = replay()
                    if arm == "H":
                        base = info["nav"]
                    for z in legs:
                        after, _, _ = replay(ds.index(z["origin"]))
                        z["without"] = [
                            after["delta"],
                            round(after["nav"] - base, 2),
                            after["open_gap"],
                        ]
                    vals = [round((r[3] / cap - 100), 3) for r in day]
                    data[f"{j}-{cap}-{scene}-{arm}"] = [info, legs, vals]
    output.write_text(
        PAGE.replace("@DATA@", json.dumps(data, separators=(",", ":")))
        .replace("@DATES@", json.dumps(dates))
        .replace("@CUT@", FREEZE)
    )


PAGE = """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>牧原股份 · R66 波段复盘</title><style>
body{max-width:1080px;margin:auto;background:#f5f4ee;color:#152e33;font:15px/1.6 system-ui;padding:24px;font-variant-numeric:tabular-nums}
header{border-bottom:2px solid #163e42;display:flex;justify-content:space-between;align-items:center}
h1{font-size:clamp(20px,3vw,32px);letter-spacing:-1px}small,label{color:#456368}
section,.controls,#score{display:flex;gap:18px;flex-wrap:wrap;padding:16px 0}
select{font:inherit;display:block;background:white;color:#163e42;border:1px solid #b9c7c3;padding:8px;border-radius:5px}
#score{border-top:1px solid #bac7c4;justify-content:space-between}strong{font-size:23px;display:block}
article{background:white;padding:18px;border-radius:8px}svg{width:100%;display:block}
table{width:100%;white-space:nowrap;border-collapse:collapse;text-align:right}td,th{border-bottom:1px solid #cad4d3;padding:10px 8px}th{font-size:13px;color:#456368}td:first-child,th:first-child{text-align:left}
b{color:#006f67}i{font-style:normal;color:#af522e}h3{margin-bottom:5px}#note{background:#e0ede8;padding:12px}footer{font-size:13px;margin-top:24px;color:#456368}
</style><header><h1>牧原股份 · 高抛低吸复盘</h1><small>R66　/　2026.07 — 12.25</small></header>
<div class="controls"><label>建仓日<select id="start"></select></label><label>本金<select id="cap"><option value="450000">45 万元</option><option value="400000">40 万元</option></select></label><label>研究方案<select id="arm"><option value="T">T　强趋势等转弱</option><option value="C">C　滚存卖款</option><option value="G">G　只用单次卖款</option><option value="B">B　突破原高接回</option><option value="L">L　可增一手即触发</option><option value="R">R　未经效率过滤</option><option value="G_all">G_all　可动用账户余款</option></select></label><label>成交情景<select id="scene"><option value="base">次开 · 2bp</option><option value="slip7">次开 · 7bp</option><option value="T2">再晚一日 · 2bp</option></select></label></div>
<div id="score"></div><article><b>━ 所选方案</b>　<span style="color:#677881">┄ 全程持有</span>　<i>● 卖出</i>　<b>● 回补</b>　<small>累计净收益，阴影为冻结日后</small><svg id="plot" viewBox="0 0 1000 300"></svg>
<div id="note"></div></article>
<h3>逐笔拆解</h3>屏蔽单次预警后，从头递推同一账户。最后两列显示整段结果，后续成交也会随之变化。
<div style="overflow:auto"><table><thead><tr><th>预警</th><th>卖出日</th><th>卖出股数</th><th>接回日</th><th>接回股数</th><th>净增股</th><th>删后增股</th><th>删后超额（元）</th></tr></thead><tbody id="tbl"></tbody></table></div>
<footer>历史模拟，仅供本地研究。信号在收盘后形成，开盘成交含佣金、印花税与滑点。各起点共享历史，无法视作独立样本。11 月 20 日后仅作已观察行情跟踪。未回补时股数差包含暂时卖出的股份。数据来自搜狐、腾讯、深交所及用户提供的 stock_api。无真实订单。</footer>
<script>
const D=@DATA@,dates=@DATES@,$=id=>document.getElementById(id),fmt=(n,k=0)=>n.toLocaleString('zh-CN',{minimumFractionDigits:k,maximumFractionDigits:k,signDisplay:'exceptZero'});
dates.filter(x=>x.slice(5,7)=='07').forEach((x,i)=>$('start').add(new Option(x,i)));
function draw(){
const j=+$('start').value, key=[j,$('cap').value,$('scene').value].join('-')+'-', [s,legs,v]=D[key+$('arm').value],[h,,u]=D[key+'H'],t=dates.slice(j);
$('score').innerHTML=[['持股变化',s.initial+' → '+s.shares],['实股差',fmt(s.delta)+' 股'],['相对持有',fmt(s.nav-h.nav,2)+' 元'],['累计收益',fmt(s.ret,2)+'%'],['最大回撤',s.dd.toFixed(2)+'%']].map(([k,x])=>'<div><small>'+k+'</small><strong>'+x+'</strong></div>').join('');
const hi=Math.ceil(Math.max(...v,...u)/5)*5,lo=Math.floor(Math.min(...v,...u,0)/5)*5,x=i=>52+i*925/(t.length-1),y=n=>260-(n-lo)*235/(hi-lo),cut=t.indexOf('@CUT@');
let svg='<rect x="'+x(cut)+'" y="12" height="250" width="'+(978-x(cut))+'" fill="#f4ede2"/>';
for(let k=lo;k<=hi;k+=5) svg+='<path stroke="#dae2df" d="M50 '+y(k)+'H978"/><text fill="#476065" x="4" y="'+(y(k)+5)+'">'+k+'%</text>';
for(let i=0;i<t.length;i++) if(i===0||(i>5&&t[i][6]!=t[i-1][6]))svg+='<text x="'+(x(i)-14)+'" y="289" fill="#536d70">'+t[i].slice(5)+'</text>';
for(const line of [u,v])svg+='<polyline fill="none" stroke="'+(line===u?'#76838e':'#006f67')+'" stroke-width="3" stroke-dasharray="'+(line===u?'6 4':'none')+'" points="'+line.map((n,i)=>x(i)+','+y(n)).join(' ')+'"/>';
for(const leg of legs)for(const a of ['sale','cover']){let i=t.indexOf(leg[a]);if(i>=0)svg+='<circle cx="'+x(i)+'" cy="'+y(v[i])+'" r="6" fill="'+(a=='sale'?'#bf512a':'#006f67')+'" stroke="white"><title>'+t[i]+' · '+v[i]+'%</title></circle>'}
$('plot').innerHTML=svg;
$('note').textContent='11 月 20 日累计收益 '+fmt(v[cut],2)+'%，同期持有 '+fmt(u[cut],2)+'%。延伸至 12 月 25 日，持有收益 '+fmt(h.ret,2)+'%，所选方案'+(s.open_gap?'尚有一笔未回补。':'已完成 '+s.closed+' 次卖出接回。');
$('tbl').innerHTML=legs.map(l=>'<tr>'+[l.origin.slice(5),l.sale.slice(5),l.sold,l.cover.slice(5)||'待回补',l.bought||'—',l.cover?fmt(l.change):'—',fmt(l.without[0])+(l.without[2]?'（未补）':''),fmt(l.without[1],2)].map(q=>'<td>'+q+'</td>').join('')+'</tr>').join('');
} document.querySelectorAll('select').forEach(x=>x.onchange=draw);draw();
</script></html>"""
if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))

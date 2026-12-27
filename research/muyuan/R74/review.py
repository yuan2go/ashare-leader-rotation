"""Build a portable offline review from derived R74 tables only."""

import csv
import json
from pathlib import Path

here = Path(__file__).resolve().parent


def load(name):
    with (here / "report" / f"{name}.csv").open() as f:
        return list(csv.DictReader(f))


data = load("decisions_extended")
for row in data:
    row["parts"] = [z for z in load("components") if z["date"] == row["origin"]]
html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>R74 · 牧原股份卖点复盘</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1110px;padding:3vw;background:#f5f6f1;color:#192f36;font:15px/1.65 system-ui;font-variant-numeric:tabular-nums}
header{border-top:4px solid #165751;padding:16px 0;color:#486162;letter-spacing:1px}h1,h2{margin:4px 0;line-height:1.45}h1{font-size:clamp(24px,4vw,34px)}h2{font-size:20px}p{color:#425b61;margin:10px 0}
section{border:1px solid #dbe2da;background:white;border-radius:10px;padding:18px;margin:16px 0}
button,select{font:inherit;background:white;border:1px solid #bececb;border-radius:6px;padding:5px 10px;color:inherit;margin:3px 3px 3px 0;cursor:pointer}
button:hover,button:focus,button.on{background:#14564f;color:white} .row{display:grid;grid-template-columns:1fr 1fr;gap:16px}
table{border-collapse:collapse;width:100%;white-space:nowrap;text-align:right}th,td{padding:7px;border-bottom:1px solid #e2ebe9}th{color:#45635e;font-size:13px}th:first-child,td:first-child{text-align:left}
.scroll{overflow:auto}tr:first-child td{font-weight:650;background:#f5faf6}.neg{color:#b43e1a}.pos{color:#007064}
#bars{display:flex;align-items:center;height:140px;background:linear-gradient(transparent 49.6%,#a0b5ac 49.6% 50.4%,transparent 50.4%);gap:2px}#bars button{height:100%;flex:1;padding:0;border:0;background:none;margin:0;position:relative;min-width:3px}#bars i{position:absolute;left:0;right:0;border-radius:2px;background:currentColor}
#bars button:hover,#bars .on{outline:2px solid #132e34;background:#e7f0ee}#bars button:hover i,#bars .on i{background:#172f41}
small{color:#556871}b{font-weight:650}a{color:#14564f}footer{padding-bottom:30px}
@media(max-width:720px){.row{display:block}section{padding:12px}th,td{padding:6px;font-size:13px}}
</style>
<header>R74　/　牧原股份　·　2015.01.05 — 2026.12.25</header>
<h1>同行共振能帮牧原避开误卖吗？</h1>
<p>主期 51 个确认卖点中，新规则跳过 25 个，避开 7 次减股，也错过 17 次增股。最近三次都放行，7 月仍然卖早。</p>
<section><h2>三笔交易　·　45 万元从 7 月开始</h2>
<div class="scroll"><table><thead><tr><th>预警日</th><th>模拟卖出</th><th>模拟接回</th><th>增减股</th><th>事后形态</th></tr></thead><tbody id="recent"></tbody></table></div>
<p>以上为连续模拟，12 月 25 日已补齐，较持有多 200 股。点击预警日查看当时的信息。</p></section>
<section><h2>逐笔对照　·　每笔独立重置为一万股</h2>
<p>下图按预警先后显示原等待策略的回补股差。各笔独立卖出半仓，不能将柱高相加当成连续账户收益。</p>
<select id="filter" aria-label="卖点筛选"><option>全部确认</option><option>主期全部</option><option>主期跳过</option><option>主期错过增股</option><option>主期避开减股</option><option>主期无一手机会且减股</option><option>2026 年 7 月起</option></select>
<select id="pick" aria-label="预警日期"></select> <small id="count"></small>
<div id="bars"></div>
<small><span class="pos">■ 增股</span>　<span class="neg">■ 减股</span>　灰线为持平　深色为选中　·　点击柱形切换</small>
</section>
<div class="row"><section id="signal"></section><section id="after"></section></div>
<section><h2>当日可用个股明细</h2><div class="scroll"><table><thead><tr><th>证券</th><th>20 日涨幅</th><th>前 5 日涨幅</th><th>近 5 日涨幅</th><th>大单差占比</th><th>较前期变化</th></tr></thead><tbody id="detail"></tbody></table></div>
<p>大单差含特大单，以 5 日买卖金额差除以成交额。变化单位为百分点。缺少足够连续成交的证券不参与投票。同行不包括牧原。</p></section>
<footer>回顾性研究　·　<a href="report/decisions_extended.csv">54 个确认卖点</a>　/　<a href="report/waves_extended.csv">136 个波段</a>　/　<a href="report/accounts.csv">连续账本</a></footer>
<script>
const data=DATA,legs=LEGS,by=id=>document.getElementById(id), label={top:'局部顶',relay:'上涨中继',timeout:'未决'},names=NAMES;
const fmt=(x,u='')=>x===''?'—':(x>0?'+':'')+(+x).toFixed(u?2:0)+u;
let group=[];
function draw(day){
 const z=group.find(a=>a.origin===day);by('pick').value=day;
 [...by('bars').children].forEach(b=>b.classList.toggle('on',b.dataset.day===day));
 by('signal').innerHTML='<h2>'+day+'　预警收盘</h2><p>板块趋势　'+z.up+'/'+z.n+' 家上涨　·　资金改善　'+z.improved+'/'+z.n+' 家</p><p>牧原大单差变化　'+fmt(z.own_improve,' 个百分点')+'<br>相对动能变化　'+fmt(z.accel,' 个百分点')+'</p><b>'+(z.score===''?'信息不足，沿用原规则':z.score+' / 3 票　'+(+z.X?'跳过':'放行'))+'</b>';
 by('after').innerHTML='<h2>事后核对　·　'+label[z.label]+'</h2><p>原策略卖出　'+z.sale+'<br>接回　'+z.t_day+'　原股差 '+fmt(z.t_change)+'</p><p>20 日内'+(+z.opportunity?'有':'没有')+'增一手的机会</p><b>新规则相对持有　'+fmt(z.x_change)+' 股</b>';
 by('detail').innerHTML=z.parts.map(p=>'<tr><td>'+names[p.code]+'</td>'+['ret20','prior5','ret5','flow','improve'].map(k=>'<td>'+fmt(p[k],k==='improve'?' pp':'%')+'</td>').join('')+'</tr>').join('');
}
function choose(mode,day){
 by('filter').selectedIndex=mode;
 group=data.filter(z=>[true,true,+z.X,+z.X&&z.t_change>0,+z.X&&z.t_change<0,!+z.opportunity&&z.t_change<0,true][mode]&&(mode===0||(mode===6)===(z.origin>='2026-07-01')));
 by('count').textContent=group.length+' 笔';
 by('pick').innerHTML=group.map(z=>'<option>'+z.origin+'</option>').join('');
 by('bars').innerHTML=group.map(z=>'<button data-day="'+z.origin+'" title="'+z.origin+' '+fmt(z.t_change)+' 股" onclick="draw(this.dataset.day)"><i class="'+(z.t_change>0?'pos':z.t_change<0?'neg':'')+'" style="height:'+Math.max(2,Math.abs(z.t_change)/18)+'px;'+(z.t_change>0?'bottom':'top')+':50%"></i></button>').join('');
 draw(day||group.at(-1).origin);
}
by('filter').onchange=e=>choose(e.target.selectedIndex);
by('pick').onchange=e=>draw(e.target.value);
by('recent').innerHTML=legs.map(t=>'<tr><td><button data-day="'+t.origin+'" onclick="choose(0,this.dataset.day)">'+t.origin+'</button></td><td>'+t.sale.slice(5)+' · '+t.sold+'</td><td>'+t.cover.slice(5)+' · '+t.final+'</td><td class="'+(t.change>0?'pos':'neg')+'">'+fmt(t.change)+'</td><td>'+label[data.find(z=>z.origin===t.origin).label]+'</td></tr>').join('');
choose(0,legs[0].origin);
</script></html>"""
legs = [
    z
    for z in load("cycles")
    if z["arm"] == "X"
    and z["scene"] == "base"
    and z["window"] == "extended"
    and z["start"] == "2026-07-01"
]
names = dict(
    zip(
        [data[-1]["parts"][0]["code"]] + json.loads((here / "peers.json").read_text()),
        ["牧原股份", "温氏股份", "新希望", "天康生物", "大北农", "海大集团"],
        strict=True,
    )
)
for key, val in [("DATA", data), ("LEGS", legs), ("NAMES", names)]:
    html = html.replace(key, json.dumps(val, ensure_ascii=False))
(here / "review.html").write_text(html + "\n")

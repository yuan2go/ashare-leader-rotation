"""Offline dashboard from published aggregates only."""

import json
import sys
from pathlib import Path

import pandas as pd

PAGE = """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>R85 · 趋势中段复盘</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1140px;background:#f2f5f3;color:#163838;font:15px/1.65 "Microsoft YaHei",sans-serif;padding:3vw}
header{border-top:5px solid #126b60;padding:20px 0}small{color:#526a68}h1{margin:6px 0;font-size:clamp(24px,3vw,37px)}h2{font-size:18px;margin:6px 0 15px}
section{background:white;border:1px solid #dce5e1;border-radius:12px;margin:16px 0;padding:20px;overflow:auto}
label{display:inline-block;margin:0 15px 12px 0}select{margin-left:6px;background:white;color:#163838;border:1px solid #9fafad;border-radius:5px;font-size:15px;padding:8px}
table{border-collapse:collapse;width:100%;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{border-bottom:1px solid #e4eae7;padding:10px}th{font-weight:500;color:#526a68}td:first-child,th:first-child{text-align:left}
.chosen{background:#e4f2ed;font-weight:bold}.bad{color:#9e4527}.bar{height:11px;background:#e8eeeb;margin:3px 0 10px;border-radius:6px}.bar i{background:#16766d;display:block;height:100%;border-radius:6px}strong{color:#106559}p{margin:8px 0}b{float:right}
</style>
<header><small>ALR × Alpha Lake　 /　 R85　 /　 DRAFT_NOT_LOCKED</small>
<h1>突破后，等多久才买，跌到哪里才卖？</h1>
20 股与牧原独立留出 · 历史诊断 · 24 项主检验均未通过</header>
<label>样本<select id="sample"><option value="peers">20 股评价期</option><option value="MY_eval">牧原评价期</option><option value="MY_all">牧原全历史</option></select></label>
<label>入场<select id="entry"><option value="I">突破次开</option><option value="W1">等 1 日</option><option value="C1">守住 1 日</option><option value="W3">等 3 日</option><option value="C3">守住 3 日</option><option value="W5">等 5 日</option><option value="C5">守住 5 日</option></select></label>
<label>退出<select id="exit"><option value="X10">破 10 日低</option><option value="X5">破 5 日低</option><option value="X2">次日仍破位</option></select></label>
<section><h2>连续持仓　·　同股不叠加</h2><div id="bars"></div><div id="book"></div><small id="note"></small></section>
<section><h2>固定交易　·　每笔与原始操作配对</h2><div id="pairs"></div><p id="text"></p><small>未买记 0，未卖按末日收盘。踏空含少赚及多亏，避损含少亏及多赚。逐笔可重叠，不直接复利。</small></section>
<section><h2>首次破位后　·　事后分组</h2><div id="states"></div><small>正常回调与持续破坏要等 20 日才知道，只用于归因。分组差额同时包含所选入场和退出变化。</small></section>
<p>评价期为 2023-01-03 至 2026-06-30。牧原完整历史至 2026-12-28。鱼身按完整波段对数涨幅的 20% 至 80% 评分。全期收益包含波段外损益。持仓比例不同，不能直接视为择时增益。</p>
<script>
const [s,p,c]=DATA85,el=id=>document.getElementById(id),pct=x=>x==null?'—':(100*x).toFixed(2)+'%',names={damage:'持续破坏',pullback:'正常回调',mixed:'中间状态',pending:'尚未成熟'};
function table(id,t,rows){el(id).innerHTML='<table><tr>'+t.map(x=>'<th>'+x+'</th>').join('')+'</tr>'+rows.map((r,i)=>'<tr class="'+(i===0?'chosen':'')+'">'+r.map(x=>'<td class="'+(String(x)[0]==='-'?'bad':'')+'">'+x+'</td>').join('')+'</tr>').join('')+'</table>'}
function draw(){
 const sample=el('sample').value,arm=el('entry').value+'_'+el('exit').value,peer=sample==='peers',match=x=>x.sample===sample&&x.arm===arm;
 const a=s.find(match),b=p.find(x=>match(x)&&x.field==='all'),m=c.find(match);
 el('bars').innerHTML=[['大波段鱼身覆盖 · '+a.big+' 段',a.big_cover],['全部鱼身覆盖 · '+a.waves+' 段',a.cover],['在场时间',a.invested]].map(([k,v])=>k+'<b>'+pct(v)+'</b><div class="bar"><i style="width:'+100*v+'%"></i></div>').join('');
 const arms=Array.from(new Set([arm,'I_X5','I_X2','I_X10','HOLD']));
 table('book',['规则','已平','大段收益占比','已平兑现率','回吐','全期收益','最大回撤'],arms.map(k=>{const v=s.find(x=>x.sample===sample&&x.arm===k);return [k,v.trades,pct(v.signed_share),pct(v.realized),pct(v.giveback),pct(peer?v.gross:v.net),pct(peer?v.mean_dd:v.dd)]}));
 el('note').innerHTML=(peer?'20 股分别计算毛收益与最大回撤后等权平均。':'牧原按 40 万元整手扣费，期末 '+a.equity.toFixed(2)+' 元。')+' 已平兑现率为逐笔毛收益之和除以最高浮盈之和。I_X5 是原始规则，X2 为次日确认，X10 为破十日低，HOLD 为持有。';
 table('pairs',['规则','机会','买入','平均毛收益','踏空','避损','平均差','中位差'],[[arm,b.n,b.buys,pct(b.gross),pct(b.miss),pct(b.save),pct(b.delta),pct(m.median)]]);
 el('text').innerHTML='与 I_X5 相比，<strong>'+m.better+' 笔改善，'+m.worse+' 笔变差</strong>，其余 '+(m.n-m.better-m.worse)+' 笔持平。去掉改善最大的 10 笔，剩余平均差为 '+pct(m.drop10)+'。';
 table('states',['类型','机会','买入','原始毛收益','所选毛收益','平均差'],p.filter(x=>match(x)&&x.field==='decline').map(x=>[names[x.value],x.n,x.buys,pct(x.base),pct(x.gross),pct(x.delta)]));
}
for(let id of ['sample','entry','exit'])el(id).onchange=draw;draw()
</script></html>"""


def build(root):
    out = root / "report"
    summary = pd.read_csv(out / "summary.csv").query("group=='all'")
    paired = pd.read_csv(out / "paired.csv").query("field in ['all','decline']")
    tables = [summary, paired, pd.read_csv(out / "concentration.csv")]
    data = json.dumps(
        [json.loads(t.to_json(orient="records")) for t in tables], separators=(",", ":")
    )
    (root / "review.html").write_text(
        PAGE.replace("DATA85", data) + "\n", encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))

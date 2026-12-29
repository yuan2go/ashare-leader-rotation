"""Published tables only. Split profit forfeiture from principal loss."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PAGE = """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>R86 · 破位后的选择</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1140px;background:#f2f5f3;color:#163838;font:15px/1.65 "Microsoft YaHei",sans-serif;padding:3vw}
header{border-top:5px solid #126b60;padding:20px 0}small{color:#526a68}h1{margin:6px 0;font-size:clamp(24px,3vw,37px)}h2{font-size:18px;margin:6px 0 15px}
section{background:white;border:1px solid #dce5e1;border-radius:12px;margin:16px 0;padding:20px;overflow:auto}
label{display:inline-block;margin:0 15px 12px 0}select{margin-left:6px;background:white;color:#163838;border:1px solid #9fafad;border-radius:5px;font-size:15px;padding:8px}
table{border-collapse:collapse;width:100%;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{border-bottom:1px solid #e4eae7;padding:10px}th{font-weight:500;color:#526a68}td:first-child,th:first-child{text-align:left}
.chosen{background:#e4f2ed;font-weight:bold}.bad{color:#9e4527}.bar{height:11px;background:#e8eeeb;margin:3px 0 10px;border-radius:6px}.bar i{background:#16766d;display:block;height:100%;border-radius:6px}strong{color:#106559}p{margin:8px 0}b{float:right}
</style>
<header><small>ALR × Alpha Lake　/　R86　/　历史研究　/　DRAFT_NOT_LOCKED</small>
<h1>首次破位后，值得买回来吗？</h1>
次日收盘才能确认收复。买回最早从再下一开盘开始。24 项主检验没有通过。</header>
<label>样本<select id="sample"><option value="peers">20 股评价期</option><option value="MY_eval">牧原同期</option><option value="MY_all">牧原全历史</option></select></label>
<label>对照方案<select id="arm"><option value="R1">次日收复买回</option><option value="R3">三日内买回</option><option value="R5">五日内买回</option><option value="PR3">减半后三日内补满</option><option value="P50">减半</option><option value="H">继续持有</option><option value="C">次日未收复才退</option><option value="W">等一天全退</option><option value="E">立即全退</option></select></label>
<section><h2>01　收复信号出现后，还剩多少涨幅？</h2><div id="groups"></div>
<small>等待段从破位次开到第二个开盘。剩余收益从第二个开盘至破位后第 20 个收盘。回调和破坏按新时钟事后判定。</small></section>
<section><h2>02　固定破位，逐笔比较</h2><div id="pairs"></div><p id="note"></p>
<small>均按破位次开全仓为起点，未买回计现金。利润回吐只计正浮盈消失部分，踏空和避损与继续持有比较。未成熟事件不计入。单笔收益不能叠加到账户。</small></section>
<section><h2>03　相同决策规则放进连续账户</h2><div id="bars"></div><div id="book"></div><p id="scope"></p>
<small>新突破覆盖上一轮持仓计划。H 最多延续至破位后第 20 日发令，遇新突破则重置。HOLD 为全程持有。鱼身仅对完整波段对数涨幅的中间 60% 计分。大段为涨幅至少 20%。</small></section>
<section><h2>04　次日收复买回与随机买回</h2><div id="test"></div>
<small>按同股同年同次数抽样 10,000 次，展示的是随机均值分布。连续账户的买回次数另受下一轮突破影响。</small></section>
<p>评价期 2023-01-03 至 2026-06-30。牧原全历史至 2026-12-28。无新增自然样本外。</p>
<script>
const [s,p,g,r]=DATA86,el=id=>document.getElementById(id),pct=x=>x==null?'—':(Math.abs(x)<1e-10?0:100*x).toFixed(2)+'%';
const label={E:'立即全退',H:'继续持有',C:'未收复才退',W:'等一天全退',P50:'减半',PR3:'减半后补满',R1:'次日买回',R3:'三日内买回',R5:'五日内买回',HOLD:'全程持有',X10:'破十日低卖'};
function table(id,t,rows){el(id).innerHTML='<table><tr>'+t.map(x=>'<th>'+x+'</th>').join('')+'</tr>'+rows.map((r,i)=>'<tr class="'+(i===0?'chosen':'')+'">'+r.map(x=>'<td class="'+(String(x)[0]==='-'?'bad':'')+'">'+x+'</td>').join('')+'</tr>').join('')+'</table>'}
function draw(){
 const sample=el('sample').value,k=el('arm').value,peer=sample==='peers',match=x=>x.sample===sample;
 const a=s.find(x=>match(x)&&x.arm===k),b=p.find(x=>match(x)&&x.arm===k),z=r.find(match);
 const keys=Array.from(new Set([k,'E','P50','H','PR3','R1','R3','R5','W','C']));
 table('groups',['次日状态','成熟','正常回调','持续破坏','等待段','剩余均值','剩余中位数','后续低于原线'],g.filter(match).reverse().map(x=>[x.recovered?'收复':'未收复',x.n,pct(x.pullback/x.n),pct(x.damage/x.n),pct(x.wait),pct(x.after),pct(x.median),pct(x.below)]));
 table('pairs',['方案','买回次数','平均毛收益','利润回吐','本金损失','踏空','避损'],keys.map(key=>{let x=p.find(v=>match(v)&&v.arm===key);return [label[key],x.rebuys,pct(x.ret),pct(x.profit),pct(x.loss),pct(x.miss),pct(x.save)]}));
 el('note').innerHTML='所选方案 · '+b.n+' 次成熟机会，剔除毛收益最高的 10 次后，均值为 <strong>'+pct(b.drop10)+'</strong>。';
 el('bars').innerHTML=[['大波段鱼身覆盖 · '+a.big+' 段',a.big_cover],['全波段鱼身覆盖 · '+a.waves+' 段',a.cover],['平均仓位',a.exposure]].map(([n,v])=>n+'<b>'+pct(v)+'</b><div class="bar"><i style="width:'+100*v+'%"></i></div>').join('');
 table('book',['方案','大段鱼身覆盖','大段收益占比','平均仓位',peer?'全期毛收益':'扣费收益',peer?'平均最大回撤':'最大回撤'],[...keys,'X10','HOLD'].map(key=>{let x=s.find(v=>match(v)&&v.arm===key);return [label[key],pct(x.big_cover),pct(x.signed),pct(x.exposure),pct(peer?x.gross:x.net),pct(peer?-x.gross_dd:-x.dd)]}));
 el('scope').innerHTML=peer?'20 股分别计算再等权平均，无交易费用。':'40 万元整手模拟，所选方案期末资产 '+a.equity.toFixed(2)+' 元。';
 el('test').innerHTML='可比机会 '+z.n+' 次，买回 '+z.buys+' 次。每机会 <strong>'+pct(z.observed)+'</strong>，随机均值 '+pct(z.mean)+'，随机 95% 范围 '+pct(z.low)+' 至 '+pct(z.high)+'，单侧 p = '+z.p.toFixed(3)+'。';
}
el('sample').onchange=el('arm').onchange=draw;draw()
</script></html>"""


def build(root):
    out = root / "report"
    events = pd.read_csv(out / "events.csv")
    d = events[events.state != "pending"].copy()
    d["profit"] = np.maximum(0, d.peak - d.ret.clip(lower=0))
    d["loss"] = (-d.ret).clip(lower=0)
    parts = d.groupby(["sample", "arm"])[["profit", "loss"]].mean().reset_index()
    a = (
        pd.read_csv(out / "effects.csv")
        .query("field=='all'")
        .merge(parts, on=["sample", "arm"], validate="1:1")
    )
    np.testing.assert_allclose(a.top - a.profit - a.loss, a.ret, atol=1e-8)
    a.to_csv(
        out / "profits.csv", index=False, lineterminator="\n", float_format="%.10g"
    )
    tables = [
        pd.read_csv(out / "summary.csv").query("group=='all'"),
        a,
        pd.read_csv(out / "groups.csv").query("by=='all'"),
        pd.read_csv(out / "random.csv"),
    ]
    data = json.dumps(
        [json.loads(t.to_json(orient="records")) for t in tables], separators=(",", ":")
    )
    (root / "review.html").write_text(
        PAGE.replace("DATA86", data) + "\n", encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))

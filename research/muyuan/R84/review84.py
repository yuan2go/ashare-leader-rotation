"""Offline review. No market prices, network calls or order interface."""

import csv
import json
import sys
from pathlib import Path

PAGE = """<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>R84　趋势中段与二次确认</title>
<style>
:root{color:#193c3e;background:#f4f5f0;font:16px/1.65 system-ui}body{margin:30px auto 80px;max-width:1120px;padding:0 4%}
h1,h2{margin:.4em 0;line-height:1.3}h1{font-size:clamp(28px,4vw,44px)}h2{font-size:22px}
section{background:#fff;border:1px solid #d8ded8;padding:20px;margin:22px 0;border-radius:12px}
select{font:inherit;background:white;border:1px solid #aac1b9;color:inherit;border-radius:5px;padding:5px;margin:4px 15px 4px 6px}
label{display:inline-block}small,.note{color:#4d6161}strong{color:#0e6056}table{font-variant-numeric:tabular-nums;border-collapse:collapse;min-width:100%;text-align:right;font-size:14px;white-space:nowrap}
th,td{padding:6px 9px;border-bottom:1px solid #e4e7df}th{background:#214f4f;color:#fff;position:sticky;top:0}td:first-child,th:first-child{text-align:left}
tr:hover{background:#f2f8f7}.panel{overflow:auto;max-height:450px}td.bar{min-width:140px;background:linear-gradient(90deg,#c8e9e0 var(--v),transparent var(--v))}
.negative{color:#a34326}.positive{color:#0a7260}footer{font-size:14px}
</style>
<small>ALR　/　R84　/　已见历史　　DRAFT_NOT_LOCKED</small>
<h1>从趋势形成，看到趋势结束</h1>
<p>把一段上涨的对数涨幅分成头部 20%、中段 60%、尾部 20%。只在事后评分时划段。提前卖掉、未能入场和跳空上涨，都影响中段覆盖。</p>
<section><h2>哪条规则能跟住主升段？</h2>
<label>样本<select id="sample"><option value="peers">20 股评价期</option><option value="MY_all">牧原全历史</option><option value="MY_eval">牧原评价期</option></select></label>
<label>波段<select id="range"><option value="big">上涨至少 20%</option><option value="all">全部已确认</option></select></label>
<p id="scope"></p><div class="panel" id="compare"></div>
<p class="note">覆盖率只计算持仓时遇到的首次新高增量。段内收益占比计入持仓回撤，按整段对数涨幅加权。右侧亏损笔数及收益覆盖全部行情，含失效交易。20 股按个股等权列复权毛收益，牧原按 40 万元单股模拟扣费。选择大波段不会改变账户。</p></section>
<section><h2>牧原逐段复盘</h2>
<label>趋势入场<select id="arm"></select></label><label>范围<select id="view"><option value="all">全部波段</option><option value="big">上涨至少 20%</option><option value="empty">中段完全踏空</option></select></label>
<p id="wavecount"></p><div class="panel" id="waves"></div>
<h2>同一规则的实际模拟进出</h2><div class="panel" id="deals"></div>
<p class="note">本区为牧原 2015–2026 全段。底、顶和确认日只供回看。交易表含已结交易，退出回吐从持有期最高收盘或入场开盘的较高者算至卖出开盘。</p></section>
<section><h2>原 140 次反弹，如果等一等再买</h2>
<label>入场条件<select id="wait"></select></label>
<label>原结果<select id="kind"><option value="all">全部</option><option value="1">真底</option><option value="0">假底</option></select></label>
<p id="count"></p><div class="panel" id="detail"></div>
<p class="note">这一部分按原方案固定在观察日后第 20 个交易日收盘比较。未入场记 0，未成熟留空。原低跌破后再收回仍属原假底。上方的趋势退出采用另一套时钟。</p></section>
<footer>原 21 股，牧原独立留出。评价期为 2023 年 1 月 3 日至 2026 年 6 月 30 日。重叠事件不连乘。主检验未通过，补充比较仅供研究。</footer>
<script>
const d=__CONTENT__, get=x=>document.getElementById(x), val=x=>get(x).value, pct=x=>x===''?'—':(100*x).toFixed(1)+'%', num=x=>x===''?'—':(100*x).toFixed(2)+'%';
const titles={B10:'突破前10日',MA:'10/20日均线',K:'反弹确认7%',I:'首次反弹',W1:'等1日',W3:'等3日',V:'V形',D:'双底',R:'破底收复',H:'横盘突破',P:'突破反弹高点',HOLD:'一直持有'};
const reasons={no_pattern:'未触发',rose:'已涨至确认线',broke:'破低未入场',ordered:'已买',blocked:'受限',censored:'未成熟'};
function table(id,head,body){
get(id).innerHTML='<table><thead><tr>'+head.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+body.map(row=>'<tr>'+row.map(x=>typeof x==='object'?'<td class="bar" style="--v:'+pct(x.bar)+'">'+pct(x.bar)+'</td>':'<td class="'+(String(x).startsWith('-')?'negative':'')+'">'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>'}
function compare(){
 const s=val('sample'),m=d.middle.filter(r=>r.sample===s&&r.group===val('range'));
 get('scope').textContent='共 '+m[0].waves+' 段。持有仅作覆盖上限对照。除均线和持有外，均在收盘跌破前 5 日最低收盘后次开退出。';
 table('compare',['规则','中段平均覆盖','覆盖至少一半','完全踏空','段内收益占比','在场天数占比','亏损 / 平仓','全期收益'],Object.keys(titles).map(k=>{
 const t=m.find(r=>r.arm===k),a=d.accounts.filter(r=>r.arm===k&&r.sample===s),mean=f=>a.reduce((x,r)=>x+Number(r[f]),0)/a.length;
 return [titles[k],{bar:t.mean_cover},t.half,t.empty,pct(t.signed_share),pct(mean('invested')),Math.round(mean(s==='peers'?'losses':'net_losses')*a.length)+' / '+Math.round(mean('closed')*a.length),num(mean(s==='peers'?'gross':'net'))]}))}
function waves(){
 const k=val('arm'),v=val('view'), a=d.waves.filter(r=>r.arm===k&&(v==='all'||(v==='big'?+r.rise>=.2:+r.cover<1e-10))).reverse();
 get('wavecount').textContent=a.length+' 段，按时间倒序。';
 table('waves',['低点','7%确认','高点','整段涨幅','覆盖中段','段内收益占比','原序号'],a.map(r=>[r.low,r.confirmed,r.high,num(r.rise),{bar:r.cover},pct(r.signed),r.serial||'—']));
 table('deals',['入场','退出','持有日数','毛收益','扣费收益','退出回吐'],d.deals.filter(r=>r.arm===k).reverse().map(r=>[r.entry,r.exit,r.held,num(r.gross),num(r.net),num(r.giveback)]))}
function watch(){
 const a=d.cases.filter(r=>r.rule===val('wait')&&(val('kind')==='all'||r.original===val('kind'))).reverse();
 get('count').textContent='保留 '+a.length+' 次，实际模拟买入 '+a.filter(r=>r.entry).length+' 次。';
 table('detail',['观察日','锚点','原分组','入场日','判定','立即买','方案收益','再破低'],a.map(r=>[r.watch,r.anchor,+r.original?'真底':'假底',r.entry||'—',reasons[r.reason],num(r.base20),num(r.ret20),r.break_low===''?'—':+r.break_low?'是':'否']))}
for(const [k,t] of Object.entries(titles)){
 get('arm').add(new Option(t,k));if(d.cases.some(r=>r.rule===k))get('wait').add(new Option(t,k))}
get('wait').value='W1';get('arm').value='B10';
get('sample').onchange=get('range').onchange=compare;get('arm').onchange=get('view').onchange=waves;get('kind').onchange=get('wait').onchange=watch;
compare();waves();watch();
</script></html>"""


def build(root):
    def read(k):
        return list(
            csv.DictReader(
                (root / "report" / (k + ".csv")).read_text(encoding="utf8").splitlines()
            )
        )

    def select(k, cols, where=lambda r: True):
        return [{key: r[key] for key in cols.split()} for r in read(k) if where(r)]

    data = {
        "middle": read("middle"),
        "accounts": select(
            "trend_accounts",
            "sample arm invested losses closed gross net net_losses",
            lambda r: r["scene"] == "normal",
        ),
        "waves": select(
            "waves",
            "arm low confirmed high rise cover signed serial",
            lambda r: r["sample"] == "MY_all",
        ),
        "deals": select(
            "trend_trades",
            "arm entry exit held gross net giveback",
            lambda r: r["scene"] == "normal" and r["sample"] == "MY_all",
        ),
        "cases": select(
            "cases", "rule watch anchor original entry reason base20 ret20 break_low"
        ),
    }
    assert len(data["cases"]) == 1120
    (root / "review.html").write_text(
        PAGE.replace("__CONTENT__", json.dumps(data, separators=(",", ":"))),
        encoding="utf8",
        newline="\n",
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))

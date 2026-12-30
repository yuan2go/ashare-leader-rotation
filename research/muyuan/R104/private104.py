"""Local, offline, unpooled reports. Do not distribute the generated directory."""

import html
import json
import sys
from pathlib import Path

import data104 as c
import numpy as np
import pandas as pd
from attribute102 import KEY, read

SHELL = r"""<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>@@TITLE@@</title><style>
*{box-sizing:border-box}body{margin:0;background:#f3f6f9;color:#182e45;font:15px/1.67 "Segoe UI","Microsoft YaHei",system-ui,sans-serif;font-variant-numeric:tabular-nums}
header{background:#113249;padding:28px 0;color:white;border-bottom:4px solid #2cafa0}main,header>div{margin:auto;max-width:1240px;width:94%}
h1{margin:9px 0;font-size:clamp(23px,3vw,34px);line-height:1.3}h2{margin:0 0 10px;font-size:20px}header small{font-size:13px;color:#84dfce;letter-spacing:.1em}header p{color:#d1e2ed;margin:4px 0}a{color:#006e67;font-weight:600;text-underline-offset:3px}
header a{color:#fff}p{color:#48617a;margin:8px 0 12px}small{color:#59728a}.bar,.nav{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px}.nav{justify-content:flex-start;gap:18px;margin:14px 0}
section,.card{border:1px solid #dbe5eb;border-radius:10px;background:#fff;padding:19px 22px;margin:15px 0;min-width:0}aside{background:#e3f3ef;color:#164b4c;padding:14px 19px;border-left:4px solid #078479;margin:16px 0}
.cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.card{margin:0;padding:15px 18px}.card b{font-size:26px;display:block}.card label{font-size:14px;color:#46617b}.card small{font-size:13px}
.pos{color:#00735e}.neg{color:#b44330}.roll{overflow:auto}table{border-collapse:collapse;text-align:right;width:100%;white-space:nowrap;font-size:14px}
th,td{padding:8px 11px;border-bottom:1px solid #e4ebef}th{background:#eef4f7;color:#50667b;font-weight:600}tr>*:first-child{position:sticky;left:0;background:#f3f7fa;text-align:left}tbody tr:hover td{background:#eaf5f4}tr.act td,tr.act td:first-child{background:#d6f2e9;font-weight:600}
select,input,button{font:inherit;color:#12384e;border:1px solid #ccdae4;background:white;border-radius:6px;padding:8px 14px;cursor:pointer}button:hover{background:#ebf5f4}td button{padding:0;border:none;color:#006b65;background:none;text-decoration:underline;text-underline-offset:3px}
svg{width:100%;display:block}#stamp{min-height:27px;font-weight:bold}details{margin:14px 0}summary{cursor:pointer;color:#0a6763;font-weight:bold}.end{padding-bottom:34px;color:#587084;font-size:13px}
@media(max-width:850px){.cards{grid-template-columns:1fr 1fr;gap:7px}.card,section{padding:12px}.card b{font-size:21px}td,th{font-size:13px;padding:7px 9px}select{max-width:95%}}
@media print{body,header{background:#fff;color:#162f45}header p,header small{color:#163449}.nav,header a,button#print{display:none}body{font-size:11px}main,header>div{width:100%}section{padding:9px}td,th,td button{padding:4px;font-size:10px}.roll{overflow:visible}tr,.card,svg{break-inside:avoid}.card b{font-size:19px}*{print-color-adjust:exact}}
</style></head><body><header><div><div class="bar"><small>ALR　/　R104　 ·　逐股回测　　2026.12.30</small>@@BACK@@</div><h1>@@TITLE@@</h1><p>@@DESC@@</p></div></header><main>@@BODY@@<p class="end">历史模拟 · DRAFT_NOT_LOCKED · 新增自然样本外 0 · 不构成真实成交。各账户相互独立，不合并收益。点击打印可保存当前视图。</p></main>@@JS@@</body></html>"""
BODY = r"""<div id="result"><div class="bar nav"><select id="rule" aria-label="选择规则"></select><button id="print" onclick="window.print()">打印本股报告</button></div>
<div class="cards" id="top"></div><aside id="note"></aside>
<section><div class="bar"><h2>同股独立账户</h2><button id="view"></button></div><p id="stamp"></p><svg viewBox="0 0 1100 307" id="graph"><line id="cross"/></svg><small>横轴为市场交易日，底部绿色条显示收盘持股。悬停查看单日数据。期末未平仓按市值计。</small></section>
<section><h2>同一只股票，换一种入场规则</h2><div id="compare"></div><p>点击规则切换下方全部账本。三项要求同时满足大行情捕获率较 K7 增加超过 1 个百分点、赚钱且净值对数差乘 100 超过 1、最大回撤不加深。局部达到仍需其他检验。30 在 10:00 确认，按 10:05 开始柱的开价模拟。AM 在 11:30 确认，按 13:00 柱开价模拟。</p><div id="annual"></div><small>首尾年份只含本窗口，持仓跨年连续结算。同暴露为按整段平均持股比例反求的被动参照，仅作解释。</small></section>
<section><h2>逐次比较原始买入机会</h2><div id="entry"></div><small>¹ 同本金交易差不等于连续账户净收益差。² 用新的入场日、原来的卖出日回看，以分开等待成本和退出日期改变。空间按买后最多 20 个可观察交易日内且截至原卖出的可卖开盘计。K20 是最终赚到 20% 的概率。</small></section>
<section><h2>赚到的钱去了哪里</h2><div id="flow"></div><p>前三项相加等于本股净收益或净损益。成本已计入，各列无需重复扣减。兑现率取已平正收益之和除以全部已平单的峰值浮盈之和。</p><div id="periods"></div><small>全期分成三个互不重叠的区间。各列为对数收益乘 100，可相加。正差表示对应期间多赚或少亏。没有大行情时该项贡献为零，捕获率仍未知。</small></section>
<section><h2>最大回撤是怎样形成的</h2><div id="risk"></div><small>按回撤路径截取持仓，交易只计算落在该区间的部分。对数变动各项乘 100，合计后通过指数换算实际回撤。</small></section>
<section><h2>逐段看错过的涨幅</h2><div id="legs"></div><small>按低收至高收回看，绿色行为 ≥20% 的完整上涨段。各空仓列为区间对数涨幅的百分比，负数代表避开下跌。捕获率已计成本。指定案例不重复计入自动波段统计。退出计卖出笔数。</small></section>
<section><h2>逐笔买卖</h2><div id="deals"></div><small>绿色行为单笔净收益达到 20% 的交易。单笔收益以该笔入场前权益为分母，贡献以整个回测的期初资金为分母。全买全卖，盘中臂保留原 K 日期，在次日分时确认后买入。退出按收盘决定，下一有效可卖开盘执行。</small></section></div>"""
JS = r"""const $=k=>document.getElementById(k),set=(k,v)=>$(k).innerHTML=v;
const pct=(v,sign=false)=>v==null?'—':(sign&&v>0?'+':'')+(v*100).toFixed(2)+'%';
const pp=v=>v==null?'—':(v>0?'+':'')+(v*100).toFixed(2)+' 个百分点';
const money=n=>n.toLocaleString('zh-CN',{minimumFractionDigits:2,maximumFractionDigits:2});
const paint=(x,t)=>x==null?'—':'<span class="'+(x>0?'pos':x<0?'neg':'')+'">'+(t||pct(x,true))+'</span>';
const table=(a,b)=>'<div class="roll"><table><thead><tr>'+a.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+b.map(r=>'<tr class="'+(r.sel?'act':'')+'">'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const cards=b=>set('top',b.map(x=>'<div class="card"><label>'+x[0]+'</label><b>'+x[1]+'</b><small>'+x[2]+'</small></div>').join(''));
const source=JSON.parse($('data').textContent);
function graph(dates,lines,exposure){
 const N=dates.length,x=i=>68+1010*i/(N-1);
 const vals=lines.flatMap(l=>l.z),a=Math.min(0,...vals),b=Math.max(0,...vals)||0;
 const max=b===a ? .01 : b;
 const y=v=>20+(max-v)*222/(max-a);
 let svg='';
 for(let i=0;i<=5;i++){
  const v=max-(max-a)*i/5,j=Math.round((N-1)*i/5);
  svg+='<path d="M68 '+y(v)+' H1078" stroke="#e1e9ee"/><text x="59" y="'+(y(v)+5)+'" text-anchor="end" font-size="14" fill="#587188">'+(100*v).toFixed(1)+'%</text><text x="'+x(j)+'" y="287" text-anchor="'+(i==0?'start':i==5?'end':'middle')+'" font-size="14" fill="#587188">'+dates[j]+'</text>';
 }
 svg+='<path d="M68 '+y(0)+' H1078" stroke="#7b93a2" stroke-dasharray="4 3"/>';
 if(exposure)for(let j=0;j<N;j++){if(exposure[j]>0)svg+='<rect x="'+x(j)+'" y="255" width="'+(1010/N+.2)+'" height="7" fill="#6db9ae"/>'}
 for(const l of [...lines].reverse())svg+='<path fill="none" stroke="'+l.c+'" stroke-width="'+(l===lines[0]?'2.8':'1.7')+'" stroke-linejoin="round" d="'+l.z.map((v,i)=>(i?'L':'M')+x(i).toFixed(2)+' '+y(v).toFixed(2)).join('')+'"/>';
 set('graph',svg+'<line id="cross" y1="10" y2="258" stroke="#486176" stroke-dasharray="3 4"/>');
 function read(i){
  $('cross').setAttribute('x1',x(i));$('cross').setAttribute('x2',x(i));
  set('stamp',dates[i]+'　　 '+lines.map(l=>'<span style="color:'+l.c+'">'+l.n+' '+pct(l.z[i],true)+'</span>').join('　　 ')+(exposure?(exposure[i]>0?'　　 持股':'　　 空仓'):''));
 }
 $('graph').onpointermove=e=>{let box=$('graph').getBoundingClientRect(); read(Math.round(Math.max(0,Math.min(1,((e.clientX-box.left)*1100/box.width-68)/1010))*(N-1)))};
 $('graph').onpointerleave=()=>read(N-1);read(N-1);
}
const draw=x=>{let p=1;return x.map(n=>{p=Math.max(n,p);return n/p-1})}

const titles={K7:'回撤 7% 退出',Early:'首次破位退出',Wait1:'等 1 日确认',Wait3:'等 3 日确认',Clock30:'10:05 直接买',Rise30:'30 分钟站上 K',Quality30:'30 分钟量价与收复',Streak30:'连亏后查 30 分钟',ClockAM:'13:00 直接买',RiseAM:'上午站上 K',QualityAM:'上午量价与收复',StreakAM:'连亏后查上午',Path:'旧幅度模型',Direct:'R101 直接估差',E:'原突破',Hold:'买入持有'};
const {arms,dates,code,valid,ended,ext}=source;
const def=k=>source.pool.startsWith('EXT')?'REVISED_PROXY':'FIXED_ONLY';
const yn=x=>x==null?'未知':x?'达到':'未达到';
const li=v=>v==null?'—':(100*v).toFixed(2);
const amt=v=>v==null?'—':code==='002714'?money(400000*v)+' 元':pct(v,true);
const counts=v=>v??'—';
let dd=false,current='K7';
function show(k){
 current=k;$('rule').value=k;
 const {m,annual,risk,deals,legs,decisions}=arms[k];
 let e=ext.find(x=>x.arm===k);
 cards([['扣费净收益',paint(m.net),'比持有 '+pp(m.vs_hold)],['最大回撤',pct(m.dd),'相对 K7 '+pp(m.dd_diff)],['大行情捕获率',pct(m.major_capture),m.major_count?m.major_count+' 段 · 相对 K7 '+pp(m.cap_diff):'无完整 ≥20% 波段'],['盈利兑现率',pct(m.realized),'已平盈利 '+m.wins+' / '+m.closed+' 笔']]);
 set('note',def(k)+(source.pool.startsWith('EXT')?'　缺分钟，仅日线对照':'')+'　 ·　有效 '+valid+' 日　 ·　'+k+'　'+titles[k]+'。'+(ended?'数据提前结束，按末价保留。停更持股终值归零时收益 '+pct(m.zero_terminal)+'。':'')+(code==='002714'?'期末权益 '+money(400000*(1+m.net))+' 元。':'复权比例账户，起始净值 1。')+(e?' 另算 12 月 30 日收盘快照，收益 '+pct(e.net,true)+'，权益 '+money(e.ending)+' 元。':''));
 const keys=[...new Set([k,'K7','Hold'])],colors=['#007e70','#b76722','#53699d'];
 const lines=keys.map((s,i)=>({n:s,c:colors[i],z:dd?draw(arms[s].nav):arms[s].nav.map(v=>v-1)}));
 graph(dates,lines,arms[k].pos);
 set('view',dd?'查看累计收益':'查看回撤');
 set('compare',table(['切换规则','扣费净收益','最大回撤','大行情捕获','全部段捕获','对持有差','对同暴露差','平均暴露','已平非盈利','7bp 收益','晚一天收益','三项'],Object.entries(arms).map(([s,v])=>{
 const b=v.m;
 let row=['<button onclick="show(\''+s+'\')">'+s+' · '+titles[s]+'</button>',paint(b.net),pct(b.dd),pct(b.major_capture),pct(b.all_capture),pp(b.vs_hold),pp(b.vs_equal),pct(b.exposure),b.closed-b.wins,paint(b.slip7_net),paint(b.delay_net),/30$|AM$/.test(s)?yn(b.three):'对照'];row.sel=k===s;return row})));
 const why={price_limit:'触及限价',inefficient:'效率非正',unrecovered:'末阴未收复',busy:'已有持仓',no_advance:'未超过信号收盘',original_block:'原开盘受阻',expired:'原周期已结束',ineligible:'无买入资格',blocked:'买入受阻',pending:'待开盘',censored:'窗口未满',filled:'已买'};
 set('entry',!decisions.length?'此项仅作对照或本股无 K 机会。':(m.n?table(['原已平','原亏损','避开亏损','转非亏','新增亏损','原大赢家','仍达 20%','大赢家盈利保留'],[[m.n,m.baseline_loss,m.pass_loss,m.turn_positive,m.new_loss,m.big_winners,m.big_keep,pct(m.big_profit_ratio)]]):'')+
 '<p>原 K 机会逐笔配对。绿色为基准净赚至少 20%。盘中概率为确认时的原机会价格层增广估计，缺少校准样本时留空，回看结果只供评价。金额按每笔同等本金比较，跳过时计零。未平、未成交基准和未成熟结果均单列。</p>'+
 table(['原信号','处理','实际买入','执行时点','对原开盘','效率','末阴收复','原收益','本次收益','差额¹','原 D 卖出²','此前连亏','亏损概率','大赢家概率','5% 空间','10% 空间','15% 空间','事后空间'],decisions.map(r=>{
 const row=[r.watch,why[r.reason],r.entry||'—',r.entry?r.execution:'—',pct(r.premium,true),r.eff_v==null?'—':r.eff_v.toFixed(3),r.red===0?'无阴柱':r.repair==null?'—':r.repair?'是':'否',r.original_fill?(r.original_exit?paint(r.late):'未平'):'未成交',r.accepted&&!r.exit?'未平':paint(r.policy),pp(r.delta),paint(r.common),r.loss_count,...[r.KLoss,r.K20,r.K5,r.K10,r.K15,r.space].map(n=>pct(n))];row.sel=r.late>=.20;return row})));
 set('annual',table(['区间','本规则','K7','持有','同暴露被动'],annual.map(a=>[a.year,...[a.net,a.k7,a.hold,a.equal].map(x=>paint(x))])));
 set('flow',table(['已平盈利贡献','已平亏损贡献','未平贡献','交易成本累计','持仓至谷底的亏损笔数','最长连亏'],[[amt(m.gain),amt(m.loss),amt(m.open_gain),amt(m.cost),m.losers+' / '+m.legs,m.streak]]));
 const pieces=['major_log','minor_log','other_log','total_log'];
 set('periods',table(['账户 / 差值','大行情内','其余完整上涨段内','段外','全期'],[[k,...pieces.map(h=>li(m[h]))],...['K7','Hold'].filter(t=>t!==k).map(t=>['相对 '+t,...pieces.map(h=>li(m[h]-arms[t].m[h]))])]));
 set('risk',!m.trough?'无回撤。':'从 '+m.start+' 到 '+m.trough+'，'+(m.back?m.back+' 恢复':'期末仍未恢复')+'。最差一笔占回撤区间各亏损部分合计的 '+pct(m.worst_share)+'。'+table(['隔夜','日内','摩擦','整手和权益差','净对数变动','实际回撤'],[[li(m.gap),li(m.intraday),li(m.fee_log),li(m.basis),li(m.drop),pct(m.dd)]])+table(['原入场','原退出','截取起日','截取止日','性质','对数变动'],risk.map(r=>[r.entry,r.exit||'未平',r.start,r.end,titles[k],li(r.log)])));
 set('legs',!legs.length?'没有完整确认波段。':table(['低点','高点','类型','区间涨幅','净捕获率','首次参与前','中途空仓','最后卖出后','未参与','区间净收益','退出次数'],legs.map(r=>{let row=[r.low,r.high,r.kind!=='auto'?'指定案例':r.move>=.2-1e-12?'大行情':'普通',pct(r.move),pct(r.signed),li(r.before/r.width),li(r.flat_between/r.width),li(r.after/r.width),li(r.absent/r.width),paint(r.earned),r.early_exit];row.sel=r.move>=.2-1e-12;return row})));
 set('deals',!deals.length?'没有成交。':table(['信号','买入','卖出','性质','持有日','单笔收益','单笔最高浮盈','损益贡献'],deals.map(r=>{let row=[r.signal,r.entry,r.exit||'未平',k==='Wait1'||k==='Wait3'?'确认后':k.endsWith('AM')?'13:00':k.endsWith('30')?'10:05':'日线',r.held,paint(r.ret),pct(r.peak/r.capital),amt(r.pnl)];row.sel=r.ret>=.2;return row})));
}
if(valid){
 set('rule',Object.keys(arms).map(k=>'<option value="'+k+'">'+k+'　'+titles[k]+'</option>').join(''));
 $('rule').onchange=()=>show($('rule').value);
 $('view').onclick=()=>{dd=!dd;show(current)};
 const preset=location.hash.slice(1);show(Object.prototype.hasOwnProperty.call(arms,preset)?preset:'K7');
}else set('result','<aside>该股没有有效行情。保留样本名额，收益、回撤和捕获率均未知。</aside>');"""
LABEL = {
    "ORIG": "原池 20 股",
    "MY": "牧原独立留出",
    "EXT59": "外部 A",
    "EXT90": "外部 B",
    "JUL01": "牧原 7 月初",
    "JUL31": "牧原 7 月底",
}


def page(title, desc, body, back="", js=""):
    return (
        SHELL.replace("@@TITLE@@", html.escape(title))
        .replace("@@DESC@@", html.escape(desc))
        .replace("@@BODY@@", body)
        .replace("@@BACK@@", back)
        .replace("@@JS@@", js)
    )


def write(f, s):
    f.write_text(s, encoding="utf8", newline="\n")


def fmt(x):
    return "—" if pd.isna(x) else f"{x:.2%}"


def index(o, rows):
    body = (
        """<div class="nav"><input id="search" type="search" placeholder="输入代码或名称" aria-label="过滤股票"><label>查看规则 <select id="arm">"""
        + "".join(
            f"<option>{s}</option>"
            for s in [
                "K7",
                "Wait1",
                "Wait3",
                "Early",
                *c.NEW,
                "Path",
                "Direct",
                "E",
                "Hold",
            ]
        )
        + """</select></label><a href="stocks/002714.html">牧原留出</a><a href="stocks/002714-JUL01.html">7 月初</a><a href="stocks/002714-JUL31.html">7 月底</a><a href="single.csv">逐股明细 CSV</a><a href="opportunities.csv">原买点与去向 CSV</a></div>
    <aside>先看同一只股票赚了多少、回撤多深，再看它参与了哪些上涨。点击名称可查看全部规则、每次放弃的机会、波段和回撤。原池、留出及两批外部互相独立，两个 7 月窗口复用同一段已知历史。八个盘中规则均未通过正式验收。外部股票缺分钟行情，只展示日线对照。</aside>
    <p>大行情指事后完整涨幅至少 20% 的上涨段。捕获率按每股各段对数涨幅加权。“—”表示无可用数据或无该类波段。停更股票末价仅供估算。外部及行业模型均为 REVISED_PROXY，原池和牧原纯价格规则为 FIXED_ONLY。Clock 仅等待，Rise 要求站上 K，Quality 再查正效率与末阴收复，Streak 仅在连亏至少两次时执行质量筛选。</p>
    <nav class="nav">"""
        + "".join(f'<a href="#{k}">{LABEL[k]}</a>' for k in LABEL)
        + """</nav>"""
    )
    for pool, title in LABEL.items():
        body += (
            f'<section id="{pool}"><h2>{title}</h2><div class="roll"><table><thead><tr>'
            + "".join(
                "<th>" + x + "</th>"
                for x in [
                    "股票",
                    "有效日",
                    "状态",
                    "扣费净收益",
                    "持有收益",
                    "对同暴露差¹",
                    "最大回撤",
                    "大段数",
                    "大段捕获",
                    "已平非盈利",
                ]
            )
            + "</tr></thead><tbody>"
        )
        body += (
            "".join(rows[pool])
            + "</tbody></table></div><small>¹ 收益率相减，以百分点计。点击股票查看所选规则。7 月案例截至 12 月 29 日，次日快照另列在个股页。</small></section>"
        )
    script = """<script>const search=document.getElementById("search"),arm=document.getElementById("arm");function refresh(){for(let r of document.querySelectorAll('tbody tr')){r.hidden=r.dataset.arm!==arm.value||!r.firstChild.textContent.toLowerCase().includes(search.value.trim().toLowerCase())}}search.oninput=arm.onchange=refresh;refresh()</script>"""
    write(
        o / "index.html",
        page(
            "盘中确认与趋势捕获 · 逐股回测",
            "2023 年 1 月 3 日至 2026 年 6 月 30 日　 ·　281 只股票逐只计算　 ·　另列牧原两个 7 月窗口",
            body,
            js=script,
        ),
    )


def build(ev, o):
    root = o / "eval"
    dest = o / "stocks"
    c.verify(o)
    dest.mkdir(exist_ok=True)
    names = {
        e["symbol"]: e["name"].replace(" ", "")
        for tag in "DPL"
        for e in json.loads(
            (ev / "R63/v1/raw/20261224" / ("basic_" + tag + ".json")).read_bytes()
        )["rows"]
    }
    a = read(root, "reviews")
    z = a.astype({"eligible": "boolean"}).copy()
    z["name"] = z.code.map(names)
    z.loc[
        z.valid == 0, z.columns.difference(KEY + ["sector", "valid", "ended", "name"])
    ] = None
    z.to_csv(
        o / "single.csv",
        encoding="utf-8-sig",
        index=False,
        float_format="%.12g",
        lineterminator="\n",
    )
    summary = {
        tuple(v[k] for k in KEY): v
        for v in json.loads(a.to_json(orient="records", double_precision=14))
    }
    decisions = read(root, "decisions")
    scores = read(root, "forecast")
    left = ["pool", "code", "watch", "horizon"]
    scores = scores[scores.study == "Price"]
    decisions["horizon"] = decisions.arm.str[-2:].where(decisions.arm.isin(c.NEW))
    events = read(root, "events")
    decisions = decisions.merge(
        events[left + ["eff_v", "intensity", "red", "repair", "reclaim", "status"]],
        on=left,
        how="left",
        validate="m:1",
    )
    scores["score"] = scores.pOffsetZ.fillna(scores.pOffsetI)
    f = scores.pivot(index=left, columns="task", values="score").reset_index()

    decisions = decisions.merge(f, on=left, how="left", validate="m:1")
    decisions.to_csv(
        o / "opportunities.csv",
        encoding="utf-8-sig",
        index=False,
        float_format="%.12g",
        lineterminator="\n",
    )

    def pack(k):
        frame = decisions if k == "decisions" else read(root, k)
        rows = json.loads(frame.to_json(orient="records", double_precision=13))
        table = {}
        for row in rows:
            key = tuple(row.pop(field) for field in KEY)
            table.setdefault(key, []).append(row)
        return table

    tables = {k: pack(k) for k in ("annual", "risk", "deals", "legs", "decisions")}
    ext = pd.read_csv(o / "report/extension.csv").to_dict("records")
    listings = {p: [] for p in LABEL}
    for pool, g in read(root, "members").groupby("pool", sort=False):
        with np.load(root / (pool + ".npz")) as data:
            bk = dict(data)
        dt = bk["dates"].tolist()
        for j, t in enumerate(g.itertuples()):
            code = t.code
            name = names.get(code, "历史代码")
            filename = code + ("-" + pool if pool.startswith("JUL") else "") + ".html"
            payload = {
                "code": code,
                "dates": dt,
                "pool": pool,
                "valid": t.valid,
                "ended": t.ended,
                "arms": {},
                "ext": [r for r in ext if r["pool"] == pool],
            }
            for arm in [
                "K7",
                "Wait1",
                "Wait3",
                "Early",
                *c.NEW,
                "Path",
                "Direct",
                "E",
                "Hold",
            ]:
                key = (pool, code, arm)
                m = summary.get(key)
                if t.valid and m:
                    v = bk[arm + "_normal"][j]
                    payload["arms"][arm] = dict(
                        m=m,
                        nav=v[0].round(12).tolist(),
                        pos=(v[1] > 0).astype(int).tolist(),
                        **{k: rows.get(key, []) for k, rows in tables.items()},
                    )
                status = (
                    "全空"
                    if not t.valid
                    else "缺分钟"
                    if m is None
                    else "停更"
                    if t.ended
                    else "有数据"
                )
                cells = (
                    ["—"] * 7
                    if not t.valid or m is None
                    else [
                        fmt(m["net"]),
                        fmt(m["hold"]),
                        f"{100 * m['vs_equal']:+.2f}",
                        fmt(m["dd"]),
                        int(m["major_count"]),
                        fmt(m["major_capture"]),
                        int(m["closed"] - m["wins"]),
                    ]
                )
                link = (
                    f'<a href="stocks/{filename}#{arm}">{code}　{html.escape(name)}</a>'
                )
                listings[pool].append(
                    f'<tr data-arm="{arm}"'
                    + (" hidden" if arm != "K7" else "")
                    + ">"
                    + "".join(f"<td>{v}</td>" for v in [link, t.valid, status, *cells])
                    + "</tr>"
                )
            literal = json.dumps(
                payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False
            ).replace("<", r"\u003c")
            script = (
                '<script id="data" type="application/json">'
                + literal
                + "</script><script>"
                + JS
                + "</script>"
            )
            write(
                dest / filename,
                page(
                    code + "　" + name + "　/　" + LABEL[pool],
                    dt[0]
                    + " 至 "
                    + dt[-1]
                    + "　 ·　"
                    + str(t.sector)
                    + "　 ·　全买全卖",
                    "" + BODY,
                    '<a href="../index.html">返回逐股索引</a>',
                    script,
                ),
            )
    index(o, listings)
    assert len(list(dest.glob("*.html"))) == 283
    print("offline individual pages", len(summary), "rule views including empty names")


if __name__ == "__main__":
    assert __debug__
    build(*map(Path, sys.argv[1:]))

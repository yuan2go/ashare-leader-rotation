"""Private offline reader and UTF-8 CSV archive. No raw panel or credentials."""

import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pandas as pd

HEADER = """<!DOCTYPE html><html lang="zh"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>R99 · 上涨波段检索</title>
<style>
body{margin:0;background:#f4f6f7;font:15px/1.55 system-ui,"Microsoft YaHei",sans-serif;color:#18354b}
main{max-width:1500px;margin:auto;padding:30px 3vw}
small{letter-spacing:2px;color:#087970;font-weight:700}
h1{margin:10px 0;font-size:32px}p{color:#456075}
nav{display:flex;flex-wrap:wrap;gap:14px;align-items:end;margin:22px 0}
select,input,button{color:#1a394d;border:1px solid #b8c9d1;background:white;display:block;border-radius:5px;padding:9px;font:inherit}
input{width:130px}button{background:#164661;color:white;cursor:pointer}button:disabled{opacity:.42}
section{max-height:61vh;overflow:auto;border:1px solid #dae1e6;background:white;border-radius:6px}
table{width:100%;border-collapse:separate;border-spacing:0;white-space:nowrap;font-variant-numeric:tabular-nums}
td,th{text-align:right;border-bottom:1px solid #e1e8ed;padding:10px 12px}
th{position:sticky;top:0;background:#173d54;color:white;z-index:1;font-weight:500}
tr:hover{background:#e8f5f3}td:first-child,th:first-child{position:sticky;left:0}td:first-child{background:#e6f0f4}th:first-child{z-index:2}
.pos{color:#057367}.neg{color:#b54231}output{font-size:16px;font-weight:600}footer{display:flex;align-items:center;gap:20px;margin-top:16px}
</style><main><small>ALR　/　R99　·　本地私有研究库</small>
<h1>上涨发生时，账户在做什么？</h1>
<p>全历史按 7% 反转确认极值。开发、评价和两次牧原启动均独立截窗。仅列自动完整段，不能跨视图相加。横向滚动可看峰前退出、峰后回吐和首个信号的事后标签。</p>
<nav><label>视图<select id="view"><option value="library">历史评价及案例</option><option value="history">连续全历史</option><option value="planning">开发期</option></select></label>
<label>研究组<select id="pool"></select></label>
<label>代码前缀<input id="code" placeholder="如 002714"></label>
<label>低点年份<input id="year" placeholder="如 2026"></label>
<label>涨幅<select id="band"><option value="">全部区间</option><option value="7_10">7% 至 10%</option><option value="10_15">10% 至 15%</option><option value="15_20">15% 至 20%</option><option value="20plus">20% 及以上</option></select></label>
<label>账户<select id="arm"></select></label><button id="example">查看牧原两段</button></nav>
<section><table><thead id="cols"></thead><tbody id="rows"></tbody></table></section>
<footer><button id="prev">上一页</button><output id="count"></output><button id="next">下一页</button></footer>
<p>低点与峰值均按收盘。参与日若等于低点，表示当时已有持股。段内账户变化是低收至峰收净值收益。入场贡献按本段新买的全部交易算至各自卖出或期末，占初始资金比例，未计低点带仓。两种口径不可相加。兑现按已平盈利和已平峰值盈利的比值计算。峰后至卖出仅列仍持仓且在下一低点或边界内卖出的情形。E 和 K 标签按各自首张机会单计算，1 表示连续三天开盘有机会净赚 5%，0 表示未达到，空白不代表失败。全历史无成交假设。数据只供本地复核。</p></main>
<script type="application/json" id="records">"""
FOOT = """</script><script>
const $=s=>document.getElementById(s), records=JSON.parse($('records').textContent);
const fmt=(x,f)=>x==null?'—':f=='%'?(x*100).toFixed(2)+'%':x;
let filtered=[], page=0, fields=[];
function options(el,values,first){el.replaceChildren();if(first)el.add(new Option(first,''));for(const x of values)el.add(new Option(x,x))}
function reset(){
 const v=$('view').value, r=records[v].data;
 options($('pool'),[...new Set(r.map(x=>x[1]))],'全部组');
 options($('arm'),v=='history'?['无交易']:['E','Wide','Path','Industry','K5','B7','K7','Hold']);
 $('arm').disabled=v=='history';
 filter()
}
function filter(){
 const v=$('view').value, t=records[v], p=$('pool').value, y=$('year').value.trim(), c=$('code').value.trim(), b=$('band').value;
 fields=t.columns;
 filtered=t.data.filter(r=>(!p||r[1]==p)&&r[0].startsWith(c)&&r[2].startsWith(y)&&(!b||r[3]==b)&&(v=='history'||r[4]==$('arm').value));
 page=0;render()
}
function render(){
 $('cols').replaceChildren();$('rows').replaceChildren();const line=document.createElement('tr');
 for(const [name] of fields){const cell=document.createElement('th');cell.textContent=name;line.append(cell)}$('cols').append(line);
 for(const r of filtered.slice(page*80,(page+1)*80)){
 const tr=document.createElement('tr');
 fields.forEach(([,f],i)=>{const td=document.createElement('td');td.textContent=fmt(r[i],f);if(f=='%'&&r[i]!=null)td.className=r[i]<0?'neg':'pos';tr.append(td)});$('rows').append(tr)}
 $('prev').disabled=page===0;$('next').disabled=(page+1)*80>=filtered.length;
 $('count').textContent=filtered.length+' 段　·　第 '+(page+1)+' / '+Math.max(1,Math.ceil(filtered.length/80))+' 页';
 document.querySelector('section').scrollTop=0
}
$('view').onchange=reset;for(const k of ['code','year','pool','arm','band'])$(k).oninput=filter;
$('prev').onclick=()=>{page--;render()};$('next').onclick=()=>{page++;render()};
$('example').onclick=()=>{$('view').value='library';reset();$('pool').value='JUL31';$('year').value='';$('code').value='002714';$('band').value='';$('arm').value='K5';filter()};
reset()
</script></html>"""


def pack(o):
    assert o.resolve().parent.name == "R99" and (o / "report/audit.json").is_file()
    data = {}
    fields = "code:代码 pool:研究组 low:低点 band:涨幅组"
    details = " start:确认上涨 high:峰值 confirmed:确认见顶 move:涨幅% days:日数 mdd:途中回撤% to_confirm:确认耗时 from_peak:见顶确认耗时 excess:行业超额对数%"
    accounts = " signal:段内首张买单 joined:首次参与 first_sale:首次卖出 early:峰前卖出次数 reentry:重入次数 cover:中段覆盖% signed:捕获率% earned:段内账户变化% cohort_net:入场贡献% realization:利润兑现% open_n:未平数 at_peak:峰收持有 after_exit:峰后卖出 peak_to_exit:峰后至卖出% E_stamp:E机会 E_Body:E标签 K_stamp:K机会 K_Body:K标签"
    with ZipFile(o / "wave_tables.zip", "w") as out:
        for group, files in [
            ("eval", "history boundary labels fills trades accounts signals"),
            ("planning", "waves matched attribution opportunities"),
            ("library", "waves matched attribution opportunities"),
        ]:
            for k in files.split():
                f = pd.read_parquet(o / group / (k + ".parquet"))
                if k == "waves":
                    tx = pd.read_parquet(o / group / "matched.parquet")
                    tx = tx[tx.serial > 0].copy()
                    tx["closed_peak"] = tx.peak.where(tx.exit.notna(), 0.0)
                    tx["win"] = tx.pnl.clip(lower=0).where(tx.exit.notna(), 0.0)
                    tx["open_n"] = tx.exit.isna().astype(int)
                    keys = ["pool", "code", "serial", "arm"]
                    metrics = tx.groupby(keys, as_index=False).agg(
                        cohort_net=("pnl", "sum"),
                        win=("win", "sum"),
                        closed_peak=("closed_peak", "sum"),
                        open_n=("open_n", "sum"),
                    )
                    metrics["realization"] = metrics.win / metrics.closed_peak.where(
                        metrics.closed_peak > 0
                    )
                    f = f.merge(metrics, on=keys, how="left", validate="1:1")
                    assert abs(f.cohort_net.sum() - tx.pnl.sum()) < 1e-8
                    assert (
                        f.loc[f.kind == "auto", "cohort_net"]
                        .notna()
                        .equals(f.loc[f.kind == "auto", "buys"] > 0)
                    )
                entry = ZipInfo(group + "/" + k + ".csv")
                out.writestr(
                    entry,
                    f.to_csv(
                        index=False, float_format="%.12g", lineterminator="\n"
                    ).encode("utf-8-sig"),
                    compress_type=ZIP_DEFLATED,
                )
                if k in ("history", "waves"):
                    hist = k == "history"
                    if not hist:
                        f = f[f.kind == "auto"]
                    spec = fields + (
                        details if hist else " arm:账户" + details + accounts
                    )
                    keys = []
                    cols = []
                    for a in spec.split():
                        col, text = a.split(":")
                        keys.append(col)
                        cols.append(
                            [text.rstrip("%"), "%" if text.endswith("%") else ""]
                        )
                    data["history" if hist else group] = {
                        "columns": cols,
                        "data": json.loads(
                            f[keys].to_json(orient="values", double_precision=7)
                        ),
                    }
    s = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    (o / "waves.html").write_text(HEADER + s + FOOT, encoding="utf8", newline="\n")
    with ZipFile(o / "wave_tables.zip") as z:
        assert z.testzip() is None and len(z.namelist()) == 15
    for f in ["waves.html", "wave_tables.zip"]:
        print(f, hashlib.sha256((o / f).read_bytes()).hexdigest())


if __name__ == "__main__":
    pack(Path(sys.argv[1]))

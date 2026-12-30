"""Private offline reader and UTF-8 CSV archive. No raw panel or credentials."""

import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pandas as pd

HEADER = """<!DOCTYPE html><html lang="zh"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>R100 · 首次破位检索</title>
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
</style><main><small>ALR　/　R100　·　本地私有研究库</small>
<h1>首次破位后，哪些利润值得等？</h1>
<p>每行对应一笔固定 K7 买入。只有先触发五日破位才有等待决策。收益差为等待至 7% 回撤相对立即退出的变化，按独立本金计算。向右滚动可查看模型判断、实际成交和最终波段。</p>
<nav><label>触发顺序<select id="route"><option value="">全部</option><option value="X_first">先五日破位</option><option value="D_first">先回撤 7%</option><option value="same">同时触发</option><option value="unbroken">未破位</option></select></label>
<label>研究组<select id="pool"></select></label>
<label>代码前缀<input id="code" placeholder="如 002714"></label>
<label>买入年份<input id="year" placeholder="如 2026"></label>
<label>涨幅<select id="band"><option value="">全部区间</option><option value="7_10">7% 至 10%</option><option value="10_15">10% 至 15%</option><option value="15_20">15% 至 20%</option><option value="20plus">20% 及以上</option><option value="outside">段外</option></select></label>
<label>账户<select id="arm"></select></label><button id="example">查看牧原两段</button></nav>
<section><table><thead id="cols"></thead><tbody id="rows"></tbody></table></section>
<footer><button id="prev">上一页</button><output id="count"></output><button id="next">下一页</button></footer>
<p>Base 为基础模型，Path 加入价格路径，Peer 加入行业。无分时保留 K7。先回撤或同时触发时所有方案共用原退出。最终涨幅仅事后可见。空白代表未成熟、不可用或该笔无须选择。连续账户收益含期末估值，不能直接累加。牧原两个启动日独立，不合并计数。</p></main>
<script type="application/json" id="records">"""
FOOT = """</script><script>
const $=s=>document.getElementById(s), records=JSON.parse($('records').textContent);
const fmt=(x,f)=>x==null?'—':f=='%'?(x*100).toFixed(2)+'%':x;
let filtered=[], page=0, fields=[];
function options(el,values,first){el.replaceChildren();if(first)el.add(new Option(first,''));for(const x of values)el.add(new Option(x,x))}
function reset(){
 const r=records.data;
 options($('pool'),[...new Set(r.map(x=>x[1]))],'全部组');
 options($('arm'),['Path','Peer','Base','Early','K7']);filter()
}
function filter(){
 const t=records, p=$('pool').value, y=$('year').value.trim(), c=$('code').value.trim(), b=$('band').value;
 fields=t.columns;
 filtered=t.data.filter(r=>(!p||r[1]==p)&&r[0].startsWith(c)&&r[2].startsWith(y)&&(!b||r[3]==b)&&r[4]==$('arm').value&&(!$('route').value||r[5]==$('route').value));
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
for(const k of ['code','year','pool','arm','band','route'])$(k).oninput=filter;
$('prev').onclick=()=>{page--;render()};$('next').onclick=()=>{page++;render()};
$('example').onclick=()=>{$('route').value='';reset();$('pool').value='JUL31';$('year').value='';$('code').value='002714';$('band').value='';$('arm').value='Path';filter()};
reset()
</script></html>"""


def pack(o):
    assert o.resolve().parent.name == "R100" and (o / "report/audit.json").is_file()
    p = o / "eval"
    f = pd.read_parquet(p / "paired.parquet")
    f["action"] = "共用原退出"
    f.loc[f.order == "unbroken", "action"] = "未破位"
    z = f.order == "X_first"
    f.loc[z & f.wait, "action"] = "等回撤"
    f.loc[z & ~f.wait, "action"] = "先卖"
    f.loc[z & f.arm.isin(["Base", "Path", "Peer"]) & f.p.isna(), "action"] = "缺分沿 K7"
    f["cut"] = -f.nonpos / (f.pos - f.nonpos)
    fields = "code:代码 pool:研究组 entry:买入日 band:最终涨幅组 arm:账户 order:触发顺序 x_date:五日破位 d_date:回撤触发 action:决策 p:等待胜率% cut:平衡阈值% estimated:预计多赚% delta:实际多赚% early:早卖净收益% late:等回撤净收益% space:买入后空间% remaining:破位后空间% exit:实际退出 actual_return:实际单笔收益% low:低点 high:峰值"
    cols = []
    keys = []
    for field in fields.split():
        key, label = field.split(":")
        keys.append(key)
        cols.append([label.rstrip("%"), "%" if label.endswith("%") else ""])
    data = {
        "columns": cols,
        "data": json.loads(f[keys].to_json(orient="values", double_precision=8)),
    }
    s = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    (o / "decisions.html").write_text(HEADER + s + FOOT, encoding="utf8", newline="\n")
    with ZipFile(o / "exit_ledger.zip", "w") as out:
        for name in [
            "paired",
            "events",
            "choices",
            "forecast",
            "trades",
            "fills",
            "accounts",
            "waves",
        ]:
            v = f if name == "paired" else pd.read_parquet(p / (name + ".parquet"))
            out.writestr(
                ZipInfo(name + ".csv"),
                v.to_csv(index=False, float_format="%.12g", lineterminator="\n").encode(
                    "utf-8-sig"
                ),
                compress_type=ZIP_DEFLATED,
            )
    with ZipFile(o / "exit_ledger.zip") as z:
        assert z.testzip() is None and len(z.namelist()) == 8
    for file in ["decisions.html", "exit_ledger.zip"]:
        print(file, hashlib.sha256((o / file).read_bytes()).hexdigest())


if __name__ == "__main__":
    pack(Path(sys.argv[1]))

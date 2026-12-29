"""Offline CSS-only reader of the published aggregate tables."""

import sys
from pathlib import Path

import pandas as pd

LABELS = {
    "ORIG": "原池 20 股",
    "EXT59": "外部 R59",
    "EXT90": "外部 R90",
    "MY": "牧原留出",
}
STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f4f5f1;color:#192f37;font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1050px;margin:auto;padding:38px 4%}header{border-top:5px solid #163846;padding-top:14px}
h1{font-weight:720;font-size:clamp(27px,4vw,42px);line-height:1.22;letter-spacing:-.04em;margin:15px 0}
p{margin:9px 0}small,.muted,footer{color:#50646c;font-size:14px}b{color:#096655}
label{display:inline-block;background:#e3e9e5;border-radius:4px;cursor:pointer;margin:16px 3px 0 0;padding:9px 14px;font-weight:600}
input{position:absolute;opacity:0}input:checked+label{background:#163846;color:white}input:focus-visible+label{outline:3px solid #e49054}
article{display:none}section{background:#fff;border:1px solid #dbe0dc;margin:16px 0;padding:18px 22px;border-radius:10px}
h2{font-size:20px;line-height:1.45;margin:0 0 12px}strong{font-size:26px;font-weight:650}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:15px 0}
.stats span{display:flex;flex-direction:column}.bar{display:flex;height:15px;border-radius:3px;overflow:hidden;background:#dfe5e6}
.a{color:#08735f}.b{color:#a95422}.bar .a{background:#08735f}.bar .b{background:#d37c40}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}.grid section{margin:0}table{width:100%;font-size:14px;border-collapse:collapse}
td,th{padding:8px 4px;border-bottom:1px solid #e7ebe9;text-align:right}td:first-child,th:first-child{text-align:left}
svg{width:100%;height:auto;display:block}text{font-size:13px;fill:#50646c}
@media(max-width:800px){.grid{grid-template-columns:1fr}section{padding:16px 12px}label{padding:8px;font-size:14px}.stats{font-size:13px}strong{font-size:21px}}
@media print{article{display:block!important;break-before:page}label{display:none}section{break-inside:avoid}}
"""


def curve(g):
    s = '<svg viewBox="0 0 380 185" role="img" aria-label="到第20日未破位的比例">'
    for v in [0, 50, 100]:
        y = 148 - 1.3 * v
        s += f'<path d="M44 {y}H364" stroke="#dce4e2"/><text x="39" y="{y + 4}" text-anchor="end">{v}%</text>'
    path = "M44 18"
    for row in g[g.day <= 20].itertuples():
        path += f"H{44 + 16 * row.day}V{148 - 130 * row.survival:.2f}"
    s += f'<path d="{path}" fill="none" stroke="#08735f" stroke-width="3"/>'
    for d in [0, 5, 10, 15, 20]:
        s += f'<text x="{44 + 16 * d}" y="170" text-anchor="middle">{d}日</text>'
    return s + "</svg>"


def generate(folder):
    def read(name):
        return pd.read_csv(folder / "report" / (name + ".csv"))

    order = read("order").set_index("sample")
    horizon = read("horizons")
    surv = read("survival")
    model = read("models")
    tabs = panels = ""
    css = STYLE
    for k, name in LABELS.items():
        tabs += f'<input type="radio" id="t{k}" name="s" {"checked" if k == "ORIG" else ""}><label for="t{k}">{name}</label>'
        css += f"#t{k}:checked~#p{k}{{display:block}}"
        row = order.loc[k]
        life = surv[surv["sample"] == k]
        median = life[life.survival <= 0.5].day.min()
        h = horizon[horizon["sample"] == k]
        dist = "".join(
            f"<tr><td>{r.h} 日</td><td>{r.n}</td><td>{r.up50:.2%}</td><td>{r.pre_up50:.2%}</td><td>{r.down50:.2%}</td></tr>"
            for r in h.itertuples()
        )
        layer = "BRIDGE" if k in ("MY", "ORIG") else k
        group = "MY" if k == "MY" else "peers"
        m = model[(model.layer == layer) & (model["sample"] == group)].set_index(
            ["task", "arm"]
        )
        rows = ""
        for task, title in [("Space", "空间"), ("Life", "寿命"), ("Race", "先涨")]:
            b = m.loc[task, "B"]
            z = m.loc[task, "Z"]
            rows += f"<tr><td>{title}</td><td>{z.n:.0f}</td><td>{b.auc:.3f} → {z.auc:.3f}</td><td>{z.gain:+.2f}%</td><td>{b.hits:.0f} → {z.hits:.0f}</td><td>{b.false:.0f} → {z.false:.0f}</td></tr>"
        panels += f"""<article id="p{k}"><section><small>{name}　/　20 日完整观察 {row.n:.0f} 次</small>
<h2>达到 3σ 的 {row.reached:.0f} 次中，{row.after_only / row.reached:.1%} 在首次破位前尚未达标</h2>
<div class="bar"><i class="a" style="width:{100 * row.before / row.n:.4f}%"></i><i class="b" style="width:{100 * row.after_only / row.n:.4f}%"></i></div>
<div class="stats"><span class="a"><strong>{row.before:.0f}</strong>破位前已达标</span><span class="b"><strong>{row.after_only:.0f}</strong>破位当日或之后</span><span><strong>{row.n - row.reached:.0f}</strong>20 日内未达标</span></div>
<p>上下各 2σ 时，先涨 {row.first_up:.0f} 次，先跌 {row.first_down:.0f} 次，均未到 {row.first_none:.0f} 次。改看 +10% 和 −5%，分别为 {row.asym_up:.0f}、{row.asym_down:.0f}、{row.asym_none:.0f} 次。</p></section>
<div class="grid"><section><h2>剩余寿命中位数为 {median} 个交易日</h2>{curve(life)}<small>曲线表示尚未跌破此前五个收盘低点的比例，计入右删失。</small></section>
<section><h2>最高涨幅与最大跌幅的中位数</h2><table><thead><tr><th>窗口</th><th>成熟</th><th>涨幅</th><th>破位前涨幅</th><th>跌幅</th></tr></thead><tbody>{dist}</tbody></table><p class="muted">从次开量至各日收盘，涨跌幅分别取非负值。不同窗口的可用样本略有不同。</p></section></div>
<section><h2>控制波动率后，加入五日价格路径</h2><div style="overflow-x:auto"><table><thead><tr><th>目标</th><th>次数</th><th>AUC</th><th>Brier 改善</th><th>命中</th><th>误报</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="muted">箭头从波动基准指向新增模型。Brier 改善为正表示概率误差下降。命中和误报沿用同一预算上限，实际使用量可不同。牧原样本小，仅供留出核对。</p></section></article>"""
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>R90 · 趋势还能走多远</title><style>{css}</style></head>
<body><main><header><small>牧原隔离研究　 /　R90　　 2023.01 — 2026.06</small><h1>突破第五日，趋势还能走多远？</h1>
<p>第五日仍未破位才计入。从下一开盘观察未来收盘。σ 取过去 20 个交易日的日对数收益标准差。</p><p><b>30 项主检验均未通过。</b> 选择不同样本，查看固定窗口与原趋势之间的差距。</p></header>
{tabs}{panels}<footer>历史诊断 · DRAFT_NOT_LOCKED · 严格 PIT 证据不足 · 新增自然 OOS 为 0。未模拟交易或扣费。</footer></main></body></html>"""
    (folder / "review.html").write_text(html, encoding="utf8", newline="\n")


if __name__ == "__main__":
    generate(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent)

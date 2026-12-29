"""Read-only local review, no scripts or network access."""

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R90"))
from review90 import LABELS, STYLE

TIMES = {
    "U0": "首次破位当天",
    "U3": "破位后第 3 日",
    "U5": "破位后第 5 日",
    "D0": "普通开局第 5 日",
    "D3": "再等 3 日未破位",
    "DS": "二次启动当日",
}
WAITS = {
    "U3": "破位后等 3 日",
    "U5": "破位后等 5 日",
    "reclaim": "三日内首次收复",
    "confirmed": "收复且第 5 日守住",
    "D3": "普通开局再等 3 日",
    "DS": "等待二次启动",
}


def show(x, spec):
    return format(x, spec) if pd.notna(x) else "—"


def generate(root):
    def read(name):
        return pd.read_csv(root / "report" / (name + ".csv"))

    p = read("paired")
    w = read("wait")
    d = read("distribution")
    b = read("breaks")
    css = (
        STYLE
        + """
h1{letter-spacing:0}.caption{font-size:14px;color:#50646c}
section{overflow:auto}table{min-width:520px}td,th{white-space:nowrap}
.comparison{display:grid;grid-template-columns:9em 1fr 6em;align-items:center;gap:9px;font-size:14px;margin:12px 0}
.bar{background:#d5dce1}.keep{background:#067565}.gone{background:#c26834}.num{text-align:right}
em{font-style:normal;color:#08735f;font-weight:650}footer{border-top:1px solid #dbe0dc;padding-top:16px}
"""
    )
    tabs = body = ""
    for key, title in LABELS.items():
        layer = key if key.startswith("EXT") else "BRIDGE"
        sample = "MY" if key == "MY" else "peers"
        tabs += f'<input type="radio" id="t{key}" name="pool" {"checked" if key == "ORIG" else ""}><label for="t{key}">{title}</label>'
        css += f"#t{key}:checked~#p{key}{{display:block}}"
        g = b[b.pool.eq(key)].set_index("group")
        a = p[(p.layer == layer) & (p["sample"] == sample)].set_index(["task", "arm"])
        u = d[
            (d.layer == layer)
            & (d["sample"] == sample)
            & d.group.eq("all")
            & d.arm.eq("FreeZ")
        ].set_index("clock")
        cost = w[(w.pool == key) & w.group.eq("all")].set_index("wait")
        clocks = probs = prices = bars = ""
        for k, label in TIMES.items():
            if k.startswith("U"):
                cells = ""
                for goal in ("H", "L"):
                    for arm in ("FreeB", "FreeZ"):
                        cells += (
                            "<td>"
                            + show(a.loc[(k + "_" + goal, arm), "auc"], ".3f")
                            + "</td>"
                        )
                clocks += f"<tr><td>{label}</td>{cells}</tr>"
            if k in u.index:
                q = u.loc[k]
                cell = "".join(
                    f"<td>{q[j + '_pred']:.1%} / {q[j]:.1%}</td>"
                    for j in ("P5", "P10", "P15")
                )
                probs += f"<tr><td>{label}</td><td>{int(q.n)}</td><td>{q.pred_median:.2f}% / {q.actual_median:.2f}%</td>{cell}</tr>"
        for k, label in WAITS.items():
            r = cost.loc[k]
            pct = float(r.kept10 / r.hit10) if r.hit10 else 0
            lost = float(r.lost10 / r.hit10) if r.hit10 else 0
            if r.hit10:
                bars += f'<div class="comparison"><span>{label}</span><div class="bar"><span class="keep" style="width:{pct:.5%}"></span><span class="gone" style="width:{lost:.5%}"></span></div><span class="num">{int(r.kept10)} / {int(r.hit10)}</span></div>'
            prices += f"<tr><td>{label}</td><td>{int(r.seen)} / {int(r.n)}</td><td>{show(r.price, '.2f')}</td><td>{int(r.no10)}</td><td>{int(r.lost10)}</td><td>{int(r.kept10)}</td><td>{int(r.new10)}</td></tr>"
        n = int(a.loc[("U0_H", "FreeZ"), "n"])
        note = (
            "牧原仅 38 次破位和 5 次普通开局，未出现二次启动。" if key == "MY" else ""
        )
        body += f"""<article id="p{key}"><section><h2>{title} · 第 6–10 日走势</h2>
<div class="stats"><span>首次破位<strong>{int(g.loc["all", "n"]):,}</strong></span>
<span>收复组恢复率<strong class="a">{g.loc["R", "high_rate"]:.1%}</strong></span>
<span>损伤组续跌率<strong class="b">{g.loc["D", "low_rate"]:.1%}</strong></span></div>
<p>恢复要求第 6–10 日超越破位前最高收盘，且第 10 日守住原支撑。续跌要求相对破位收盘再跌至少 1.5 倍日波动且第 10 日仍低于破位收盘。{note}</p>
<table><tr><th>更新时点</th><th>恢复 · 基准</th><th>恢复 · 完整</th><th>续跌 · 基准</th><th>续跌 · 完整</th></tr>{clocks}</table>
<small>同一批 {n:,} 个可评分事件的 AUC。0.5 表示随机排序。比较同一行的基准与完整模型可观察新增特征的作用。</small></section>
<section><h2>等到确认，还剩多少次 10% 的机会？</h2>
<p>绿色表示仍达标，橙色表示确认后剩余空间不足，灰色表示没有等到确认。右栏为仍达标次数与最初机会数。</p>{bars}
<table><tr><th>观察条件</th><th>等到 / 总数</th><th>开盘差 %</th><th>未确认</th><th>余量不足</th><th>保留</th><th>新增</th></tr>{prices}</table>
<small>开盘差按等到信号的样本计算，比较两次观察后的次有效开盘。未确认与余量不足只统计最初可达 10% 的样本。新增单列。</small></section>
<section><h2>剩余上涨空间 · 预测 / 实际</h2><p>中位数比较各次预测中位数的中位数与实际中位数。目标列比较平均预测概率与发生率。</p>
<table><tr><th>更新时点</th><th>样本</th><th>空间中位数</th><th>达到 5%</th><th>达到 10%</th><th>达到 15%</th></tr>{probs}</table>
<small>以更新后次有效开盘重计，截止日固定。普通开局只算首次破位前，破位组统计反弹空间。仅列成熟且可评分样本。</small></section></article>"""
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>R95 · 等待确认的代价</title><style>{css}</style></head>
<body><main><header><small>牧原隔离研究　/　R95　　 2023.01 — 2026.06</small>
<h1>看清趋势时，还剩多少上涨空间？</h1>
<p>原池 170 笔普通开局中，16 笔曾有 10% 空间。等到二次启动后，<em>11 笔仍有 10% 空间</em>，另有 2 笔没等到启动、3 笔余量不足。</p>
<p class="caption">切换下方样本查看同一问题。模型表采用自由校准与共同特征，固定样本分组不用于筛选早期预测。</p></header>
{tabs}{body}<footer>受限历史诊断 · DRAFT_NOT_LOCKED · 严格 PIT 未确认 · 新增自然 OOS 0 · 交易管理冻结。仅用于价格路径研究。</footer></main></body></html>"""
    (root / "review.html").write_text(html, encoding="utf8", newline="\n")


if __name__ == "__main__":
    generate(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)

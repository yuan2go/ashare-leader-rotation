"""Local, script-free comparison of cohorts and calibration choices."""

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R90"))
from review90 import LABELS, STYLE

NAMES = {
    "RawZ": "原始概率",
    "OffsetZ": "只调截距",
    "MonoZ": "非负斜率",
    "FreeZ": "自由校准",
}


def fmt(v):
    return f"{v:.3f}" if pd.notna(v) else "—"


def generate(root):
    def read(name):
        return pd.read_csv(root / "report" / (name + ".csv"))

    m = read("models")
    c = read("conditional")
    summary = read("triggers")
    ranking = read("cross_year")
    late = read("late")
    calls = read("calls")
    equal = read("equal")
    css = (
        STYLE
        + """
h1{letter-spacing:0}section{overflow:auto}table{min-width:540px}td,th{white-space:nowrap}
.band{display:flex;height:22px;border-radius:4px;overflow:hidden;margin-top:5px}.block{margin:14px 0}
.chart{display:flex;align-items:center;gap:10px;margin:8px 0;font-size:14px}
.track{flex:1;position:relative;background:#e1e6e6;height:12px;border-radius:3px}
.track:before{content:"";position:absolute;left:50%;height:20px;top:-4px;border-left:1px solid #1a3844}
.track span{display:block;height:100%;border-radius:3px}.legend span{display:inline-block;margin-right:12px}
label{margin-top:8px}.chart .name{width:76px}.chart .value{width:45px;text-align:right}
.callout{border-left:3px solid #0d7769;padding-left:12px}.legend{font-size:14px;margin:12px 0}
"""
    )
    groups = ""
    colors = {
        "recovered": "#0c7967",
        "damaged": "#b6502a",
        "unclear": "#687989",
        "pending": "#bdc7c9",
    }
    for flag, title in [(1, "只有上移后才破位"), (0, "按前一天的线也破位")]:
        g = summary[summary.moving == flag].set_index("outcome")
        total = g.loc["all", "n"]
        bars = "".join(
            f'<span title="{g.loc[k, "n"]} 笔" style="width:{g.loc[k, "n"] / total:.5%};background:{v}"></span>'
            for k, v in colors.items()
        )
        groups += f'<div class="block"><b>{title} · {total} 笔</b><div class="band">{bars}</div><small>快速收复 {g.loc["recovered", "n"]}　持续损伤 {g.loc["damaged", "n"]}　未明确 {g.loc["unclear", "n"]}　待定 {g.loc["pending", "n"]}</small></div>'
    union = ""
    for r in calls[calls.k.eq(0) & calls.arm.isin(NAMES)].itertuples():
        union += f"<tr><td>{NAMES[r.arm]}</td><td>{r.hits} / 33</td><td>{r.false}</td><td>{r.pending}</td><td>{r.hits / (r.hits + r.false):.1%}</td></tr>"
    tabs = panels = ""
    for key, label in LABELS.items():
        layer = key if key.startswith("EXT") else "BRIDGE"
        sample = "MY" if key == "MY" else "peers"
        tabs += f'<input id="t{key}" name="pool" type="radio" {"checked" if key == "ORIG" else ""}><label for="t{key}">{label}</label>'
        css += f"#t{key}:checked~#p{key}{{display:block}}"
        a = m[(m.layer == layer) & (m["sample"] == sample)].set_index(["task", "arm"])
        b = c[
            (c.layer == layer) & (c["sample"] == sample) & (c.group == "break")
        ].set_index(["task", "arm"])
        bars = table = parts = slow = ""
        for arm, title in NAMES.items():
            row = a.loc["5_Long", arm]
            if sample == "peers":
                pair = ranking[
                    (ranking.layer == layer) & (ranking.k == 5) & (ranking.arm == arm)
                ].iloc[0]
                within = fmt(pair.within)
                color = "#b6502a" if row.auc < 0.5 else "#0c7967"
                bars += f'<div class="chart"><span class="name">{title}</span><div class="track"><span style="background:{color};width:{row.auc:.4%}"></span></div><span class="value">{fmt(row.auc)}</span></div>'
            else:
                within = "—"
            table += f"<tr><td>{title}</td><td>{fmt(row.auc)}</td><td>{within}</td><td>{row.brier:.5f}</td><td>{row.prob:.2%}</td><td>{row.hits} / {row.false}</td></tr>"
        for k in [1, 3, 5]:
            for task, name in [("Tech", "上移后收复"), ("Damage", "持续损伤")]:
                tag = f"{k}_{task}"
                row = a.loc[tag, "FreeZ"]
                cond = b.loc[tag, "FreeZ"]
                parts += f"<tr><td>D{k} · {name}</td><td>{row.positive} / {row.n}</td><td>{fmt(row.auc)}</td><td>{cond.positive} / {cond.n}</td><td>{fmt(cond.auc)}</td></tr>"
            u = late[
                (late.layer == layer)
                & (late["sample"] == sample)
                & late.ordinary
                & late.k.eq(k)
            ].iloc[0]
            task = f"{k}_Late"
            slow += f"<tr><td>D{k}</td><td>{u.n}</td><td>{u.hit10}</td><td>{u.late}</td><td>{u.late15}</td><td>{fmt(a.loc[task, 'RawZ'].auc)} / {fmt(a.loc[task, 'FreeZ'].auc)}</td></tr>"
        row = a.loc["5_Long", "FreeZ"]
        matched = ""
        if sample == "peers":
            g = equal.query(
                "layer==@layer and task=='5_Long' and ref=='FreeZ' and arm=='RawZ'"
            ).iloc[0]
            matched = f"逐股截到相同成熟误报数后，合计各 {g.shared} 次误报，自由校准命中 {g.base} 笔，原始概率命中 {g.new} 笔。"
        note = (
            "牧原未参与拟合，长期趋势没有正例，无法估算排序。"
            if sample == "MY"
            else "竖线为随机排序的 0.5。同年 AUC 只比较同一年内的正负对。"
        )
        panels += f"""<article id="p{key}"><section><h2>{label} · 第 5 日判断长期趋势</h2>
<p>成熟 {row.n} 笔，长期趋势 {row.positive} 笔，实际比例 {row.rate:.2%}。</p>{bars}
<table><tr><th>校准</th><th>AUC</th><th>同年 AUC</th><th>Brier</th><th>平均概率</th><th>命中 / 误报</th></tr>{table}</table>
<p class="muted">{matched} {note} Brier 越低越好，AUC 越高越好。非负约束可能使同一折内所有分数相同。</p></section>
<section><h2>未来三日破位 · 自由校准模型</h2><table><tr><th>时点 · 目标</th><th>正例 / 评分</th><th>全体 AUC</th><th>正例 / 已破位</th><th>已破位 AUC</th></tr>{parts}</table>
<p class="muted">预测均在 D1、D3 或 D5 收盘后形成。右侧两列只在事后确认已破位的子集中检验排序，不能用未来破位筛选实时信号。</p></section>
<section><h2>前期普通的交易 · 后期能加速吗？</h2><table><tr><th>时点</th><th>成熟</th><th>涨到 10%</th><th>晚加速 10%</th><th>晚加速 15%</th><th>晚加速 10% AUC 原始 / 自由</th></tr>{slow}</table>
<p class="muted">普通要求入场后最高收盘涨幅不足 5%，当前净涨跌在一倍日波动内。晚加速要求未来前三日未涨到 5%，随后破位前首达目标且后段平均对数涨速加快。</p></section></article>"""
    page = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>R94 · 校准与破位复盘</title><style>{css}</style></head>
<body><main><header><small>牧原隔离研究　/　R94　　 2023.01 — 2026.06</small><h1>保留排序之后，能认出更多长趋势吗？</h1>
<p class="callout">原始概率和仅调截距能保留同一折内的排序。原池多命中 3 笔长期趋势，增加了 49 次成熟误报。下方可切换原池、两批外部样本及牧原留出。</p></header>
<section><h2>原 745 笔 · 支撑滚动与破位后结果</h2>{groups}
<small>绿色为快速收复，橙色为持续损伤，蓝灰为未明确，浅灰为待定。后续结果到破位后第 5 日才确定。</small></section>
<section><h2>原 33 笔长趋势 · 三时点提示去重</h2><table><tr><th>方案</th><th>命中</th><th>成熟误报</th><th>待定</th><th>成熟提示准确率</th></tr>{union}</table>
<small>各时点分别执行误报限制。并集仅供归因，未形成交易信号。</small></section>{tabs}{panels}
<footer>历史诊断 · DRAFT_NOT_LOCKED · 严格 PIT 证据不足 · 新增自然 OOS 0 · 冻结交易管理</footer></main></body></html>"""
    (root / "review.html").write_text(page, encoding="utf8", newline="\n")


if __name__ == "__main__":
    generate(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)

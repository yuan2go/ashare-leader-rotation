"""Self-contained view of paired outcomes, historical allocation and phase controls."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd


def render(dest):
    folder = dest / "report"

    def read(name):
        return pd.read_csv(folder / (name + ".csv"), dtype={"code": str}).query(
            "sample=='peers'"
        )

    u = read("universe").query("chosen==1 and status=='eligible'")
    f = read("fixed").query("chosen==1")
    k = read("contrasts")
    bands = read("timing").query("scene=='normal'").set_index("arm")
    source = read("sources").groupby("arm").mean(numeric_only=True)
    assert len(u) == 172
    parts = []
    for h in [0, 3, 5, 10]:
        x = u.log_change if not h else f[f.h == h].ret
        assert x.count() == len(u)
        labels = []
        for weight in (0.0, 0.5, 1.0):
            y = np.log1p(weight * np.expm1(x))
            labels.append(
                f"<tr><td>{weight:.0%}</td><td>{y.mean():+.3%}</td><td>{y.median():+.3%}</td><td>{y.min():+.3%}</td><td>{y.max():+.3%}</td></tr>"
            )
        g = k[(k.h == h) & k.metric.isin(["log_change", "ret"])]
        rows = []
        for t in g.itertuples():
            title = {"base": "同股同年", "span": "再配事后时长", "bin": "再配前高距离"}[
                t.control
            ]
            rows.append(
                f"<tr><td>{title}</td><td>{t.n}</td><td>{t.observed:+.3%}</td><td>{t.expected:+.3%}</td><td>{100 * t.difference:+.3f}</td><td>{100 * t.lo60:+.2f} ～ {100 * t.hi60:+.2f}</td></tr>"
            )
        v = u.reset if not h else f[f.h == h].hit
        label = (
            "可变终点，重新同步时结束差额，最迟到期或期末。"
            if not h
            else f"从可买入的开盘起固定 {h} 个交易日。期间再突破也不改终点。"
        )
        parts.append(f"""<section id="p{h}"><p>{label}</p>
        <div class="score"><div>正收益 <b>{(x > 0).sum()} / 172</b></div><div>正收益占比 <b>{(x > 0).mean():.1%}</b></div>
        <div>{"重新同步" if not h else "期间再突破"} <b>{v.mean():.1%}</b></div><div>全额毛均值 <b>{x.mean():+.3%}</b></div></div>
        <h3>同一起点，提前动用多少现金</h3><div class="scroll"><table><tr><th>投入</th><th>平均</th><th>中位</th><th>最差</th><th>最好</th></tr>{"".join(labels)}</table></div>
        <h3>全额相对随机选择</h3><div class="scroll"><table><tr><th>匹配</th><th>笔数</th><th>收复组</th><th>随机期望</th><th>差值（百分点）</th><th>60 日块区间（百分点）</th></tr>{"".join(rows)}</table></div></section>""")
    cards = []
    for a, name in [
        ("E", "破五日低退出"),
        ("Half", "次日收复补半仓"),
        ("R1", "次日收复补全仓"),
        ("X10", "破十日低退出"),
        ("H", "最多多等二十日"),
        ("HOLD", "持续持有"),
    ]:
        t = bands.loc[a]
        s = source.loc[a]
        bars = ""
        for key, title in [
            ("exposure", "平均仓位"),
            ("cover", "大段覆盖"),
            ("cover_mean", "错位覆盖"),
        ]:
            bars += f'<div class="bar">{title}<div><i style="width:{t[key] * 100:.3f}%"></i></div>{t[key]:.1%}</div>'
        cards.append(f"""<details><summary>{name}　·　估费后 {t.proxy:+.2%}</summary>{bars}
        <p>逐股平均最大回撤 {abs(t.gross_dd):.2%}（毛）</p>
        <p>平均累计对数收益拆分<br>大涨段 {s.large:+.2%}　小涨段 {s.small:+.2%}<br>其余 {s.rest:+.2%}　合计 {s.total:+.2%}<br>错位均值 {t.log_mean:+.2%}</p></details>""")
    page = """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>R87 · 趋势识别复盘</title><style>
    body{margin:3em auto;max-width:990px;padding:0 4%;font:16px/1.7 system-ui,"Microsoft YaHei",sans-serif;color:#152f3d;background:#f6f7f3;font-variant-numeric:tabular-nums}
    h1,h2{line-height:1.3}h1{font-size:clamp(26px,5vw,42px)}h2{margin-top:1.6em}
    header,b{color:#046c60}header{letter-spacing:2px;font-weight:600}section{display:none}
    input{opacity:0;position:absolute}label,summary{cursor:pointer;font-weight:600}label{display:inline-block;padding:6px 12px;border-radius:5px}
    input:checked+label{background:#125a57;color:white}input:focus-visible+label{outline:3px solid #cf8725}
    #h0:checked~#p0,#h3:checked~#p3,#h5:checked~#p5,#h10:checked~#p10{display:block}
    .score,.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:12px;align-items:start}
    .score>div,details{background:white;padding:14px;border:1px solid #dce5df;border-radius:7px}
    b{display:block;font-size:24px}.scroll{overflow:auto}table{white-space:nowrap;border-collapse:collapse;width:100%}td,th{text-align:right;border-bottom:1px solid #d2dcdb;padding:8px}
    td:first-child,th:first-child{text-align:left}th{background:#e8eeeb}small{display:block;color:#536571;margin-top:1em}
    .bar{margin-top:.8em;display:grid;align-items:center;grid-template-columns:80px 1fr 68px;gap:7px}.bar div{background:#edf2f1}i{display:block;height:10px;background:#13847a}
    @media(min-width:720px){.score{grid-template-columns:repeat(4,1fr)}}@media(max-width:650px){.grid{grid-template-columns:1fr}}
    </style><header>ALR　/　R87　　历史诊断</header>
    <h1>站回破位线后，能否再吃一段上涨？</h1>
    <p>四行业 20 股，2023-01-03 至 2026-06-30。原 745 次首次破位，723 次独立机会，172 次次日收复。牧原单独留出。切换终点，观察同一批机会的胜率变化。</p>
    <h2>01　什么时候结算</h2>"""
    for h in [0, 3, 5, 10]:
        page += f'<input type="radio" name="clock" id="h{h}" {"checked" if h == 5 else ""}><label for="h{h}">{str(h) + " 日" if h else "原终点"}</label>'
    page += (
        "".join(parts)
        + """<small>均为独立区间毛对数收益。等待基准在区间内留现金。事后时长无法提前使用。随机期望含被选机会，区间按同步市场日块近似，未校正多重比较。</small>
    <h2>02　持仓越久，覆盖越高吗？</h2><p>展开各方案。比较同一持仓路径在真实时间和整体错开后的表现。</p><div class="grid">"""
        + "".join(cards)
        + """</div>
    <small>标题为逐股累计收益的算术平均，按 2bp 滑点和比例费税估算。分段使用逐股累计毛对数收益，合计允许舍入差。错位仅用于回顾性归因。</small>
    <h2>03　识别触线和预测盈利</h2>
    <p>最简单的距十日高点指标对五日内再突破的排序 AUC 约为 0.72，对五日上涨约为 0.47。联合模型分别约为 0.66–0.68、0.47–0.52。达到前高不保证买回后能留下收益。</p>
    <small>24 项主检验均未通过 · DRAFT_NOT_LOCKED · 严格 PIT 未定 · 自然 OOS 0</small></html>"""
    )
    (dest / "review.html").write_text(page, encoding="utf8", newline="\n")


if __name__ == "__main__":
    render(Path(sys.argv[1]))

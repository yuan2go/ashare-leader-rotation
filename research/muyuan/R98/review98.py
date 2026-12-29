"""Self-contained six-view reader, from published aggregates only."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R97"))
from review97 import STYLE, cash, color, meter, pct, table

VIEWS = {
    "ORIG": "原 20 股",
    "JUL31": "牧原 · 7 月底",
    "JUL01": "牧原 · 7 月初",
    "MY": "牧原同窗",
    "EXT59": "外部 A",
    "EXT90": "外部 B",
}
NAMES = {
    "E": "原突破 E",
    "Start": "只改入场",
    "Stay": "只改持有",
    "End": "只改退出",
    "Base": "基础模型",
    "Path": "路径模型",
    "Industry": "同行模型",
    "Wide": "宽退出",
    "Hold": "买入持有",
}
TASKS = {
    "T": "启动",
    "F": "假突破",
    "C5": "第 5 日持续",
    "P": "正常回调",
    "D": "趋势结束",
}
OUTCOMES = {
    "pending": "未成熟",
    "mixed": "混合",
    "failed": "明确失败",
    "sustained": "持续突破",
    "pullback": "正常回调",
    "damage": "持续破坏",
    "advance": "持续推进",
    "stall": "未持续推进",
}
CSS = """
body{background:#f2f4f7;color:#182f46}
main{max-width:1190px}
article{border:0;border-top:4px solid #277a79}
article b{font-size:27px}
label{border-radius:7px}
input:checked+label{background:#172f49}
h1{letter-spacing:0}
h2{margin-top:26px}
strong{color:#174c63}
small{letter-spacing:.04em}
tr.active{background:#dbf0ea;font-weight:600}
.ribbon{display:flex;gap:3px;margin:9px 0 2px;height:13px}
.ribbon i{display:block;min-width:1px}
.duo{display:grid;grid-template-columns:1fr 1fr;gap:12px}
@media(max-width:740px){.duo{display:block}.duo article{margin:10px 0}}
@media print{body{background:white}section{page-break-before:always}}
"""


def render(out):
    def get(name):
        return pd.read_csv(out / "report" / (name + ".csv"))

    style = (
        STYLE + CSS + "".join(f"#t{k}:checked~#p{k}{{display:block}}" for k in VIEWS)
    )
    html = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>R98 · 趋势判断与全买全卖</title><style>{style}</style><main>
    <small>ALR　/　牧原量价研究　　 R98　　 2026.12.29</small>
    <h1>能看对趋势，也能赚到钱吗？</h1>
    <p>每股只允许满仓或空仓。先看完整收益，再核对突破、继续持有和退出时判断对了多少次。</p>"""
    for k, title in VIEWS.items():
        html += f'<input type="radio" name="view" id="t{k}" {"checked" if k == "ORIG" else ""}><label for="t{k}">{title}</label>'
    for k, title in VIEWS.items():

        def subset(name, k=k):
            x = get(name)
            return x[x.pool == k]

        case = k.startswith("JUL")
        s = subset("summary")
        w = subset("waves")
        band = w[w.band == ("case" if case else "20plus")].set_index("arm")
        p = subset("profit").set_index("arm")
        q = s[s.scene == "normal"].set_index("arm")
        path = q.loc["Path"]
        date = (
            "2026-07-" + k[-2:] + " 至 12-29　·　40 万元独立启动，两段指定上涨"
            if case
            else f"2023-01-03 至 2026-06-30　·　{int(band.loc['Path', 'waves'])} 段涨幅至少 20% 的完整上涨"
        )
        html += f'<section id="p{k}"><h2>{title}</h2><p>{date}</p><div class="cards">'
        for label, value in [
            ("路径模型净收益", path.net),
            ("路径模型最大回撤", path.dd),
            ("买入持有净收益", q.loc["Hold", "net"]),
            ("路径模型波段捕获", band.loc["Path", "capture"]),
        ]:
            html += f"<article><small>{label}</small><b>{color(value)}</b></article>"
        html += "</div>"
        rows = []
        for arm, r in q.iterrows():
            a = band.loc[arm]
            b = p.loc[arm]
            rows.append(
                [
                    NAMES[arm],
                    color(r.net),
                    pct(r.dd),
                    color(r.equal_gap),
                    meter(a.capture),
                    pct(a.middle),
                    pct(b.realization),
                    int(b.closed),
                    int(b.open_n),
                ]
            )
        html += table(
            "账户 净收益 最大回撤 对等暴露差 波段捕获 中段覆盖 利润兑现 已平 未平", rows
        ).replace("<tr><td>路径模型", '<tr class="active"><td>路径模型')
        html += "<p>等暴露为事后匹配平均持股比例的被动对照。中段只计算上涨推进的 20%–80%。兑现率分母为已平交易峰值利润合计，未平损益已计入净收益。</p>"
        if not case:
            a = subset("accuracy")
            z = a[(a.model == "Z") & (a["mode"] == "Offset")].set_index("task")
            html += "<h2>路径模型每次判断的质量</h2><p>统一在原突破账户的机会点评分，包括路径模型没有买入的机会。混合状态保留在分母。命中率看发出的判断有多少正确，召回率看真实事件有多少被识别。</p>"
            html += table(
                "判断 成熟有分 真事件 发出 命中 命中率 召回率 平衡准确率 未成熟",
                [
                    [
                        name,
                        int(z.loc[t].eligible),
                        int(z.loc[t].true),
                        int(z.loc[t].selected),
                        int(z.loc[t].hit),
                        meter(z.loc[t].precision),
                        pct(z.loc[t].recall),
                        pct(z.loc[t].balanced),
                        int(z.loc[t].pending),
                    ]
                    for t, name in TASKS.items()
                ],
            )
            html += '<h2>选择的代价</h2><div class="duo">'
            for task, name, miss in [
                ("T", "接受突破", "持续突破被过滤"),
                ("D", "判为趋势结束", "正常回调被判结束"),
            ]:
                r = z.loc[task]
                counts = [
                    int(r.hit),
                    int(r.selected - r.hit - r.selected_mixed),
                    int(r.selected_mixed),
                ]
                bars = "".join(
                    f'<i style="background:{c};width:{n / max(1, r.selected):.4%}"></i>'
                    for n, c in zip(counts, ["#17877b", "#d37145", "#b5c4d0"])
                )
                html += f'<article><strong>{name} {int(r.selected)} 次</strong><div class="ribbon">{bars}</div><small>命中 {counts[0]}　相反 {counts[1]}　混合 {counts[2]}</small><p>{miss} {int(r["miss"] if task == "T" else z.loc["P", "miss"])} 次。</p></article>'
            html += "</div><h2>更高摩擦下还能剩下多少收益？</h2>"
            html += table(
                "账户 标准 滑点7bp 双边迟一日 断更持仓归零",
                [
                    [
                        NAMES[b],
                        color(r.net),
                        color(s[(s.arm == b) & (s.scene == "slip7")].net.iloc[0]),
                        color(s[(s.arm == b) & (s.scene == "delay")].net.iloc[0]),
                        color(r.zero_terminal),
                    ]
                    for b, r in q.iterrows()
                ],
            )
        else:
            html += "<h2>两轮上涨究竟留下多少</h2><p>8 月 4 日至 9 月 4 日、10 月 15 日至 11 月 16 日按收盘划分。单位为元，分段显示取整。</p>"
            html += table(
                "账户 段前 第一轮上涨 两轮之间 第二轮上涨 段后 全期",
                [
                    [
                        NAMES[r.arm],
                        *[
                            color(v, cash)
                            for v in [
                                r.before,
                                r.rise1,
                                r.between,
                                r.rise2,
                                r.after,
                                r.total,
                            ]
                        ],
                    ]
                    for r in subset("bridge").itertuples()
                ],
            )
            dec = (
                subset("decisions")
                .query("model=='Z' and task in ('T','C5','D')")
                .sort_values("day")
            )
            actions = {
                "T": ["跳过", "接受"],
                "C5": ["退出", "持有"],
                "D": ["等待", "退出"],
            }
            html += "<h2>路径模型的逐次判断</h2><p>列示原策略的全部机会。启动和结束取两类概率较大者，持续与训练折中位数比较。未持仓时的后续判断和实际交易分开。</p>"
            html += table(
                "决定日 所属突破 检验 目标概率 判断 后续结果",
                [
                    [
                        r.day,
                        r.signal,
                        TASKS[r.task],
                        pct(r.posterior),
                        actions[r.task][int(r.choice)]
                        if np.isfinite(r.choice)
                        else "缺分",
                        OUTCOMES[r.outcome],
                    ]
                    for r in dec.itertuples()
                ],
            )
            html += "<h2>路径模型的实际模拟成交</h2>"
            html += table(
                "信号 买入 卖出 持有日 峰值盈利（元） 净盈亏（元）",
                [
                    [
                        r.signal,
                        r.entry,
                        r.exit if pd.notna(r.exit) else "未平",
                        int(r.held),
                        cash(r.peak_yuan),
                        color(r.pnl_yuan, cash),
                    ]
                    for r in subset("case_deals").query("arm=='Path'").itertuples()
                ],
            )
        html += "</section>"
    html += "<footer>历史模拟 · DRAFT_NOT_LOCKED · 新增自然 OOS 为 0。原 20 股训练，牧原独立留出，外部各 130 股。回填行业无严格 PIT 认证，7 月后缺行业输入。没有方案通过正式验收。</footer></main></html>"
    (out / "review.html").write_text(html + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    render(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)

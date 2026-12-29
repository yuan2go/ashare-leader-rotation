"""Offline reader built solely from published aggregates."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

NAMES = {
    "E": "原突破",
    "Fast": "提前突破",
    "Wait": "等三天",
    "Peer": "行业确认",
    "Wide": "宽退出",
    "Step": "分步卖",
    "Guard": "浮盈保护",
    "Mix": "提前＋分步",
    "Hold": "买入持有",
}
VIEWS = {
    "JUL31": "牧原 · 7 月底",
    "JUL01": "牧原 · 7 月初",
    "ORIG": "原 20 股",
    "EXT59": "外部 A",
    "EXT90": "外部 B",
    "MY": "牧原同窗",
    "LONG": "牧原长历史",
}
STYLE = """
*{box-sizing:border-box}
body{background:#f3f5f4;color:#162e38;font:15px/1.65 system-ui,"Microsoft Yahei",sans-serif;margin:0}
main{max-width:1150px;margin:auto;padding:38px 24px}h1{font-size:clamp(26px,4vw,43px);margin:3px 0 8px;letter-spacing:-.04em}h2{font-size:20px;margin:28px 0 8px}
small,p{color:#536971}p{margin:5px 0 18px}
label{display:inline-block;border:1px solid #cbd7d8;padding:9px 15px;border-radius:20px;margin:4px;cursor:pointer;background:white}
input{position:absolute;opacity:0}input:focus-visible+label{outline:3px solid #6688ff}
input:checked+label{background:#123a47;color:white;border-color:#123a47}
section{display:none}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:15px 0}
article,.box{background:white;border:1px solid #dee6e6;border-radius:12px;padding:16px}
article b{display:block;font:600 26px/1.5 system-ui}
.box{overflow:auto}table{border-collapse:collapse;font-variant-numeric:tabular-nums;width:100%;text-align:right;white-space:nowrap}
td,th{padding:9px 11px;border-bottom:1px solid #e7ebec}
th{font-size:13px;color:#52656b;font-weight:500}td:first-child,th:first-child{text-align:left}tbody tr:first-child{background:#edf3f6}tr:hover{background:#f3f7f6}
.pos{color:#077461}.neg{color:#b74725}
.meter{display:inline-block;width:76px;background:#e8eeee;vertical-align:middle;height:7px;margin-right:10px;border-radius:4px;overflow:hidden}.meter i{display:block;height:100%;background:#218879}
footer{margin:30px 0 8px;border-top:1px solid #bccdd0;padding-top:18px;color:#52656b;font-size:13px}
@media(max-width:650px){main{padding:22px 12px}.box{padding:7px}.cards{grid-template-columns:repeat(2,1fr)}article b{font-size:20px}label{padding:7px 10px}}
@media print{section{display:block;break-before:page}label{display:none}main{padding:0}.box{padding:0}td,th{padding:5px;font-size:11px}.meter{display:none}}
"""


def pct(x):
    return f"{x:.2%}" if np.isfinite(x) else "—"


def color(x, fmt=pct):
    return f'<span class="{"pos" if x >= 0 else "neg"}">{fmt(x)}</span>'


def cash(x):
    return f"{x:,.0f}"


def meter(x):
    if not np.isfinite(x):
        return "—"
    return (
        f'<span class="meter"><i style="width:{max(0, min(100, x * 100)):.2f}%"></i></span>'
        + pct(x)
    )


def table(names, rows):
    return (
        '<div class="box"><table><thead><tr>'
        + "".join(f"<th>{k}</th>" for k in names.split())
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join("<td>" + str(cell) + "</td>" for cell in row) + "</tr>"
            for row in rows
        )
        + "</tbody></table></div>"
    )


def render(out):
    def get(name):
        return pd.read_csv(out / "report" / (name + ".csv"))

    style = STYLE + "".join(f"#t{k}:checked~#p{k}{{display:block}}" for k in VIEWS)
    html = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>R97 · 上涨行情赚到钱了吗</title><style>{style}</style><main><small>ALR　/　牧原量价研究　　 R97　　 2026.12.29</small>
    <h1>一轮上涨，最后留下多少钱？</h1><p>先看整个账户。切换样本，核对入场、持有和退出怎样影响最终净收益。</p>"""
    for k, text in VIEWS.items():
        html += f'<input type="radio" name="view" id="t{k}" {"checked" if k == "JUL31" else ""}><label for="t{k}">{text}</label>'
    for k, text in VIEWS.items():

        def rows(n, k=k):
            df = get(n)
            return df[df.pool == k].set_index("arm")

        summary = rows("summary")
        normal = summary[summary.scene == "normal"]
        stats = rows("profit")
        metrics = rows("waves")
        july = k.startswith("JUL")
        if july:
            sg = rows("segments")
            w = (
                sg.assign(weighted=sg.signed * sg.width)
                .groupby(level="arm")
                .agg({"weighted": "sum", "width": "sum", "cover": "mean"})
            )
            w["capture"] = w.weighted / w.width
            w["middle"] = w.cover
            period = (
                "2026-07-"
                + k[-2:]
                + " 至 2026-12-29　·　40 万元空仓启动　·　两段指定上涨"
            )
        else:
            w = metrics[metrics.band == "20plus"]
            period = (
                "2015-01-05 至 2026-12-29"
                if k == "LONG"
                else "2023-01-03 至 2026-06-30"
            ) + f"　·　确认上涨 ≥20% 共 {int(w.loc['E', 'waves'])} 段"
        original = normal.loc["E"]
        html += f'<section id="p{k}"><h2>{text}</h2><p>{period}</p><div class="cards">'
        for name, x in zip(
            ["原策略净收益", "买入持有净收益", "原策略最大回撤", "原策略波段捕获率"],
            [
                original.net,
                normal.loc["Hold", "net"],
                original.dd,
                w.loc["E", "capture"],
            ],
        ):
            html += f"<article><small>{name}</small><b>{color(x)}</b></article>"
        html += "</div>"
        data = []
        for a, r in normal.iterrows():
            data.append(
                [
                    NAMES[a],
                    color(r.net),
                    pct(r.dd),
                    color(r.hold_gap),
                    color(r.equal_gap),
                    pct(r.exposure),
                    meter(w.loc[a, "capture"]),
                    pct(w.loc[a, "middle"]),
                    pct(stats.loc[a, "realization"]),
                ]
            )
        html += table(
            "规则 扣费净收益 最大回撤 对持有差 等仓差 日均仓位 波段捕获 中段覆盖 利润兑现",
            data,
        )
        html += "<p>两列差额均按收益率相减。等仓对照按日均股票仓位匹配现金与持有。利润兑现只看已平盈利与全部已平峰值利润之比，空值表示无可比分母。</p>"
        if july:
            html += "<h2>两次上涨与其余时间的盈亏</h2><p>单位为元。按 8 月 4 日至 9 月 4 日、10 月 15 日至 11 月 16 日的收盘界线分段。每一行五段相加等于整期盈亏，显示值四舍五入。</p>"
            html += table(
                "规则 第一段前 第一段上涨 两段之间 第二段上涨 第二段后 全期盈亏",
                [
                    [
                        NAMES[a],
                        *[
                            color(row[c], cash)
                            for c in [
                                "before",
                                "rise1",
                                "between",
                                "rise2",
                                "after",
                                "total",
                            ]
                        ],
                    ]
                    for a, row in rows("bridge").iterrows()
                ],
            )
            html += "<h2>原策略的每笔交易</h2>"
            html += table(
                "信号 买入 卖出 持有日 峰值浮盈（元） 净盈亏（元）",
                [
                    [
                        r.signal,
                        r.entry,
                        r.exit if pd.notna(r.exit) else "未平",
                        r.held,
                        cash(r.peak_yuan),
                        color(r.pnl_yuan, cash),
                    ]
                    for r in rows("case_deals").loc[["E"]].itertuples()
                ],
            )
        else:
            html += "<h2>多少利润被亏损交易抵消？</h2><p>前三列盈亏按期初资金折算，合计为扣费净收益。短持损失已包含在亏损中。压力场景各自独立。</p>"
            slips = summary[summary.scene == "slip7"]
            delay = summary[summary.scene == "delay"]
            html += table(
                "规则 已平盈利 已平亏损 未平盈亏 ≤5日亏损 已平笔数 滑点7bp 迟一日",
                [
                    [
                        NAMES[a],
                        color(r.gain),
                        color(r.loss),
                        color(r.open_gain),
                        pct(r.short_loss),
                        int(r.closed),
                        color(slips.loc[a, "net"]),
                        color(delay.loc[a, "net"]),
                    ]
                    for a, r in stats.iterrows()
                ],
            )
        html += "</section>"
    html += "<footer>历史诊断　·　DRAFT_NOT_LOCKED　·　新增自然 OOS 为 0。原池 20 股与牧原分开，外部各 130 股。回填行业未获严格 PIT 认证，7 月后没有对应行业对照。所有正式检验均未通过。此页无下单功能。</footer></main></html>"
    (out / "review.html").write_text(html + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    render(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent)

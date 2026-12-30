"""Self-contained six-view reader, from published aggregates only."""

import sys
from pathlib import Path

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
    "K7": "K7 确认与回撤",
    "K5": "K5 确认与破位",
    "B7": "B7 突破与回撤",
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
    html = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>R99 · 趋势判断与全买全卖</title><style>{style}</style><main>
    <small>ALR　/　牧原量价研究　　 R99　　 2026.12.30</small>
    <h1>上涨有多少，最后留下多少？</h1>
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
        path = q.loc["K7"]
        date = (
            "2026-07-" + k[-2:] + " 至 12-29　·　40 万元独立启动，两段指定上涨"
            if case
            else f"2023-01-03 至 2026-06-30　·　{int(band.loc['Path', 'waves'])} 段涨幅至少 20% 的完整上涨"
        )
        html += f'<section id="p{k}"><h2>{title}</h2><p>{date}</p><div class="cards">'
        for label, value in [
            ("K7 净收益", path.net),
            ("K7 最大回撤", path.dd),
            ("买入持有净收益", q.loc["Hold", "net"]),
            ("K7 波段捕获", band.loc["K7", "capture"]),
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
        ).replace("<tr><td>K7", '<tr class="active"><td>K7')
        html += "<p>等暴露为事后匹配平均持股比例的被动对照。中段只计算上涨推进的 20%–80%。兑现率分母为已平交易峰值利润合计，未平损益已计入净收益。</p>"
        if not case:
            f = subset("alignment")
            html += "<h2>相同买点，哪种标签更接近最后赚到钱？</h2><p>T 看第 10 和 20 日是否站稳。Touch 要求至少一次有净赚 5% 的机会，Body 要求连续三次。三者均为事后标签，不能用于决定当时的买卖。</p>"
            html += table(
                "退出方式 标签 可比数 命中 错报 漏掉盈利 精确率 盈利召回 平衡准确率",
                [
                    [
                        {"E": "五日破位", "Fixed20": "固定二十日", "Trail7": "回撤 7%"}[
                            r.reference
                        ],
                        r.label,
                        r.paired,
                        r.tp,
                        r.fp,
                        r.fn,
                        pct(r.precision),
                        pct(r.recall),
                        pct(r.balanced),
                    ]
                    for r in f.itertuples()
                ],
            )
            html += "<h2>从发出信号到留住上涨</h2>"
            v = subset("stages").query(
                "view=='library' and field=='band' and band=='20plus'"
            )
            html += table(
                "账户 段内发单 带仓进入 实际参与 参与延迟（日） 峰前卖出 峰收仍持有",
                [
                    [
                        NAMES[r.arm],
                        pct(r.signal),
                        pct(r.carried),
                        pct(r.participation),
                        f"{r.delay:.1f}",
                        pct(r.early),
                        pct(r.at_peak),
                    ]
                    for r in v.itertuples()
                ],
            )
            html += "<p>带仓和发单可重叠。延迟从低点算到首次参与，带仓按零日计。下表按低点和高点分割净值变化，包含该窗口全部完整段和边界。数字均为对初始本金的贡献。</p>"
            html += table(
                "账户 开头 完整上涨 峰后区间 未确认尾段 合计",
                [
                    [
                        NAMES[r.arm],
                        color(r.head),
                        color(r.rise),
                        color(r.post),
                        color(r.open_tail),
                        color(r.net),
                    ]
                    for r in subset("partition").query("view=='library'").itertuples()
                ],
            )
            html += "<h2>用旧预测寻找 Body</h2><p>原校准 Offset，严格超过训练阈值。两组各自比较，同行数据缺失时不填分。</p>"
            html += table(
                "来源 预测 有分 正例 Brier 预警 命中 误报 同误报命中",
                [
                    [
                        r.study,
                        r.model,
                        r.scored,
                        r.positives,
                        f"{r.brier:.4f}",
                        r.alerts,
                        r.hits,
                        r.false_n,
                        r.equal_hits,
                    ]
                    for r in subset("scores").query("mode=='Offset'").itertuples()
                ],
            )
        else:
            html += "<h2>两轮上涨与其余时段分别赚了多少元？</h2>"
            html += table(
                "账户 上涨前 第一轮 两轮之间 第二轮 第二轮后 净盈亏",
                [
                    [NAMES[r.arm]]
                    + [
                        color(x, cash)
                        for x in [
                            r.before,
                            r.rise1,
                            r.between,
                            r.rise2,
                            r.after,
                            r.total,
                        ]
                    ]
                    for r in subset("bridge").itertuples()
                ],
            )
            html += "<h2>当时能看到的入场信号与后来发生的结果</h2><p>三次开盘达到净赚 5% 的日期只能事后回看。标记为未成熟的窗口仍保留真实发生的交易损益。</p>"
            html += table(
                "时钟 提示 入场 旧分类 首次达标 连续第三次 Body 固定二十日 回撤退出",
                [
                    [
                        r.clock,
                        r.stamp,
                        r.entry,
                        OUTCOMES.get(r.truth, "—"),
                        r.first_touch if pd.notna(r.first_touch) else "—",
                        r.third if pd.notna(r.third) else "—",
                        "待定" if pd.isna(r.Body) else "是" if r.Body else "否",
                        pct(r.Fixed20),
                        pct(r.Trail7),
                    ]
                    for r in subset("case_labels").itertuples()
                ],
            )
            html += "<h2>全买全卖的逐笔模拟成交</h2>"
            html += table(
                "账户 信号 买入 卖出 持有日 峰值盈利（元） 净盈亏（元）",
                [
                    [
                        NAMES[r.arm],
                        r.signal,
                        r.entry,
                        r.exit if pd.notna(r.exit) else "未平",
                        r.held,
                        cash(r.peak_yuan),
                        color(r.pnl_yuan, cash),
                    ]
                    for r in subset("case_deals").itertuples()
                ],
            )
        html += "</section>"
    html += "<footer>历史模拟 · DRAFT_NOT_LOCKED · 新增自然 OOS 为 0。原 20 股训练，牧原独立留出，外部各 130 股。回填行业无严格 PIT 认证，7 月后缺行业输入。没有方案通过正式验收。</footer></main></html>"
    (out / "review.html").write_text(html + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    render(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)

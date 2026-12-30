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
    "E": "原突破 E",
    "Hold": "买入持有",
    "K5": "原 K5",
    "K7": "原 K7",
    "Early": "先破先卖",
    "R1": "等 1 天",
    "R2": "等 2 天",
    "R3": "等 3 天",
    "Dynamic": "首日动态幅度",
    "Direct": "直接预测差值",
    "Refresh": "逐日更新",
    "Path": "原路径模型",
    "Lake": "逐日加同行",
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
    html = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>R101 · 趋势判断与全买全卖</title><style>{style}</style><main>
    <small>ALR　/　牧原量价研究　　 R101　　 2026.12.30</small>
    <h1>第一次破位，卖掉还是等？</h1>
    <p>全买全卖。锁定 K7 买点，收盘判断，次可卖开盘全退。比较立即卖、等 1 至 3 天收复、等回撤 7% 以及按盈亏预测退出。</p>"""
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
        path = q.loc["Refresh"]
        date = (
            "2026-07-" + k[-2:] + " 至 12-29　·　40 万元独立启动，两段指定上涨"
            if case
            else f"2023-01-03 至 2026-06-30　·　{int(band.loc['Refresh', 'waves'])} 段涨幅至少 20% 的完整上涨"
        )
        html += f'<section id="p{k}"><h2>{title}</h2><p>{date}</p><div class="cards">'
        for label, value in [
            ("逐日更新净收益", path.net),
            ("逐日更新最大回撤", path.dd),
            ("买入持有净收益", q.loc["Hold", "net"]),
            ("逐日更新波段捕获", band.loc["Refresh", "capture"]),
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
                    color(r.hold_gap),
                    color(r.equal_gap),
                    meter(a.capture),
                    pct(a.middle),
                    pct(b.realization),
                    int(b.closed),
                    int(b.open_n),
                ]
            )
        html += table(
            "账户 净收益 最大回撤 对持有差 对等暴露差 波段捕获 中段覆盖 利润兑现 已平 未平",
            rows,
        ).replace("<tr><td>逐日更新", '<tr class="active"><td>逐日更新')
        html += "<p>等暴露为事后匹配平均持股比例的被动对照。中段只计算上涨推进的 20%–80%。兑现率分母为已平交易峰值利润合计，未平损益已计入净收益。</p>"
        f = subset("decisions").query('period=="all"').set_index("arm")
        a = f.loc["K7"]
        html += f"<h2>等待赚了多少，又让多少笔盈利变亏损？</h2><p>首次破位有 {int(a.n)} 笔，完整对照 {int(a.paired)} 笔。其中 {int(a.beats_early)} 笔等到回撤更赚。立即卖出能赚钱的 {int(a.locked)} 笔里，等到回撤有 {int(a.flip)} 笔由盈转亏。</p>"
        html += table(
            "退出规则 当天 次日 第2天 第3天 等到回撤 盈转亏 比立即卖 比等回撤",
            [
                [
                    NAMES[arm],
                    *[
                        int(r[x])
                        for x in ["day0", "day1", "day2", "day3", "waitD", "flip"]
                    ],
                    color(r.vs_early),
                    color(r.vs_7),
                ]
                for arm, r in f.iterrows()
            ],
        )
        html += "<p>列内天数按提前卖出信号计数，收益差为完整配对的单笔平均值。等收复时，一旦收盘回到破位前五日最低收盘，就继续持有到回撤 7%。</p>"
        if case:
            html += "<h2>逐日重算，两次都在第一天收复</h2>"
            html += table(
                "判断日 序号 站回破位线 等待胜率 等对多赚 等错损失 预计差 实际差",
                [
                    [
                        r.stamp,
                        int(r.step),
                        "是" if r.above else "否",
                        pct(r.p),
                        pct(r.gain),
                        pct(r.loss),
                        color(r.ev),
                        color(r.delta),
                    ]
                    for r in subset("case_forecast").sort_values("stamp").itertuples()
                ],
            )
            html += "<p>逐日更新只在预计差为正时继续等。每笔比较用 40 万元重新起算，实际差需等两种卖法均成交才可见。以下金额按连续账户计算。</p>"
            html += table(
                "账户 买入 卖出 持有日 峰值盈利（元） 净盈亏（元）",
                [
                    [
                        NAMES[r.arm],
                        r.entry,
                        r.exit if pd.notna(r.exit) else "未平",
                        r.held,
                        cash(r.peak_yuan),
                        color(r.pnl_yuan, cash),
                    ]
                    for r in subset("case_deals").itertuples()
                    if r.arm in ["K7", "Early", "R3", "Direct", "Refresh", "Hold"]
                ],
            )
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
                    if r.arm in ["K7", "Early", "R3", "Direct", "Refresh", "Hold"]
                ],
            )
        else:
            html += "<h2>能否同时保住两类行情？</h2>"
            html += table(
                "退出规则 中等行情少回吐 大行情保留 与目标对照",
                [
                    [
                        NAMES[r.arm],
                        color(r.medium_saved),
                        pct(r.big_retention),
                        {"met": "仅分组满足", "miss": "未满足", "unknown": "未知"}[
                            r.condition
                        ],
                    ]
                    for r in subset("conditions").itertuples()
                ],
            )
            html += "<p>按事后完整涨幅分组。中等行情为 15% 至不足 20%，大行情为 20% 及以上。中等行情要求平均回吐下降且同本金净收益增加，大行情须保留原 K7 至少 90% 的同本金利润。</p>"
            html += "<h2>越等越值得吗？</h2>"
            z = subset("calibration").query('study=="Price" and bucket=="all"')
            html += table(
                "时点 成熟 预测胜率 实际胜率 等对多赚 等错损失 预计差 实际差",
                [
                    [
                        r.task,
                        r.n,
                        pct(r.p),
                        pct(r.actual),
                        pct(r.real_gain),
                        pct(r.real_loss),
                        color(r.ev),
                        color(r.truth),
                    ]
                    for r in z.itertuples()
                ],
            )
            html += "<p>每一天的分母都只含当天还没回撤 7% 的影子交易。胜率指继续等到回撤比当下退出多赚的概率。条件盈亏是事后分组的实际均值。</p>"
            html += table(
                "日序 窗口完整 上行≥5% ≥10% ≥15% 下行≥5% ≥10% ≥15%",
                [
                    [
                        r.step,
                        r.window,
                        *[
                            pct(a / r.window)
                            for a in (
                                r.up5,
                                r.up10,
                                r.up15,
                                r.down5,
                                r.down10,
                                r.down15,
                            )
                        ],
                    ]
                    for r in subset("update_distribution").itertuples()
                ],
            )
            html += "<p>上行和下行以当下可卖净额为基准，观察到第 21 个有效日，最晚止于回撤卖出。两种情况可能重叠。</p>"
        html += "</section>"
    html += "<footer>历史诊断 · DRAFT_NOT_LOCKED · 自然 OOS 0 · 牧原及外部未训练。回填同行未获得严格 PIT 认证。案例缺锁定的同行序列。没有真实交易。</footer></main></html>"
    (out / "review.html").write_text(html + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    render(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)

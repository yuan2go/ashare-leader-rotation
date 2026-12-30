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
    "Base": "基础模型",
    "Path": "路径模型",
    "Peer": "同行模型",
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
    html = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>R100 · 趋势判断与全买全卖</title><style>{style}</style><main>
    <small>ALR　/　牧原量价研究　　 R100　　 2026.12.30</small>
    <h1>第一次破位，卖掉还是等？</h1>
    <p>全买全卖。三个模型和先破先卖都锁定原 K7 买点。先看账户，再看哪些利润靠等待赚到，哪些利润被等待消耗。</p>"""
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
        f = subset("wait").query('band=="all"').iloc[0]
        html += f"<h2>还能涨，不等于等到最后能多赚</h2><p>首次五日破位且尚未回撤 7% 的机会中，{f.paired} 笔有完整卖出对照，{f.wait_better} 笔等待更赚。若立即卖出有利润的 {f.lockable} 笔里，{f.to_loss} 笔等到亏损才卖。等待相对立即卖出的收益差均值 {color(f['mean'])}，中位数 {color(f['median'])}。</p>"
        html += table(
            "观察点 成熟 中位空间 上一成分界 ≥5% ≥10% ≥15%",
            [
                [
                    "入场确认" if r.clock == "K" else "首次破位",
                    r.mature,
                    pct(r.median),
                    pct(r.q90),
                    pct(r.hit5 / r.mature),
                    pct(r.hit10 / r.mature),
                    pct(r.hit15 / r.mature),
                ]
                for r in subset("space").itertuples()
            ],
        )
        html += "<p>空间取 20 日内且尚能持有时的最佳可卖开盘。买入后以本金为参照，破位后以立即卖出的净额为参照。分母随观察点变化。</p>"
        if case:
            html += "<h2>两轮上涨分别怎样退出</h2>"
            z = subset("case_choices").query("arm=='Path'")
            html += table(
                "买入 五日破位 立即卖出 等待卖出 额外空间 等待胜率 预计多赚 实际多赚",
                [
                    [
                        r.entry,
                        r.x_date,
                        r.sale5,
                        r.sale7,
                        pct(r.remaining),
                        pct(r.p),
                        color(r.estimated),
                        color(r.delta),
                    ]
                    for r in z.itertuples()
                ],
            )
            html += "<p>两次都选择等待。预计与实际多赚按每笔重新用 40 万元起算的收益差列示。下表按连续账户复利计算。</p>"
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
                    if r.arm in ["K7", "Early", "Path", "Hold"]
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
                ],
            )
        else:
            html += "<h2>中等行情少回吐，大行情至少留住九成</h2>"
            html += table(
                "账户 中等上涨减少回吐 大行情收益保留 附加条件",
                [
                    [
                        NAMES[r.arm],
                        color(r.medium_saved),
                        pct(r.big_retention),
                        {"met": "满足", "miss": "未满足", "unknown": "缺样本"}[
                            r.condition
                        ],
                    ]
                    for r in subset("conditions").itertuples()
                ],
            )
            html += "<p>按最终涨幅分为 15%–20% 和 ≥20%，只用于事后诊断。回吐差按存在选择且已平的同买点单次收益差均值计算。大行情保留率按同本金交易合计净收益除以 K7 合计净收益。</p>"
            html += "<h2>模型的等待决策</h2>"
            html += table(
                "账户 完整对照 选择等 等错次数 错过上涨 判断准确率 等待组增量 卖出组若等待",
                [
                    [
                        NAMES[r.arm],
                        r.done,
                        r.waits,
                        r.bad_wait,
                        r.missed,
                        pct(r.accuracy),
                        color(r.wait_impact),
                        color(r.sell_impact),
                    ]
                    for r in subset("decisions").query("period=='all'").itertuples()
                    if r.arm in ["Base", "Path", "Peer"]
                ],
            )
            html += "<h2>加入价格路径或同行后，概率判断有改善吗？</h2><p>主宽 60 日，Offset 校准。正数为 Brier 误差相对减少，单位为百分比。目标为等待更赚或额外达到相应幅度。正式检验均未通过。</p>"
            v = (
                subset("inference")
                .query("width==60 and mode=='Offset' and metric=='Brier'")
                .pivot(index="task", columns="study", values="effect")
            )
            html += table(
                "任务 加价格路径 加同行",
                [
                    [
                        label,
                        color(v.loc[t, "Price"] / 100),
                        color(v.loc[t, "Lake"] / 100),
                    ]
                    for t, label in [
                        ("W", "等待更赚"),
                        ("K5", "入场后 5%"),
                        ("K10", "入场后 10%"),
                        ("K15", "入场后 15%"),
                        ("U5", "破位后 5%"),
                        ("U10", "破位后 10%"),
                        ("U15", "破位后 15%"),
                    ]
                ],
            )
        html += "</section>"
    html += "<footer>历史诊断 · DRAFT_NOT_LOCKED · 自然 OOS 0 · 牧原及外部未训练。回填同行未获得严格 PIT 认证。案例缺锁定的同行序列。没有真实交易。</footer></main></html>"
    (out / "review.html").write_text(html + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    render(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)

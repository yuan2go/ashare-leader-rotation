"""Self-contained, script-free comparison of three prediction times."""

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R90"))
from review90 import LABELS, STYLE

MORE = """
.steps{margin:14px 0 19px;display:grid;grid-template-columns:54px 1fr;gap:12px;align-items:center}
.bar{margin-bottom:3px;height:12px}.steps small{font-size:13px;display:block}
section{overflow:auto}.row{display:grid;grid-template-columns:repeat(11,1fr);gap:5px;margin-top:12px}
.row span{font-size:13px;background:#e9edeb;padding:6px 2px;text-align:center;border-radius:3px}
.row .hit{background:#0e705d;color:white}.wide{min-width:520px}summary{cursor:pointer}
"""


def format_auc(x):
    return "—" if pd.isna(x) else f"{x:.3f}"


def cases(folder):
    g = pd.read_csv(folder / "report/long33.csv")
    cells = ""
    for t in g.itertuples():
        first = next((k for k in (1, 3, 5) if getattr(t, f"Z{k}_alert")), None)
        mark = f"D{first}" if first else "·"
        css = "hit" if first else "miss"
        cells += (
            f'<span class="{css}" title="案例 {t.case}，持有 {t.held} 日">{mark}</span>'
        )
    return f"""<section><h2>原 33 笔长趋势，哪天首次提示？</h2><div class="row">{cells}</div>
<p class="muted">每格为一笔交易，绿色标首次提示日，圆点为漏报。鼠标悬停可看原案例序号与持期。三时点去重后命中 5 笔，另有 65 笔短于 21 日的交易收到提示。并集只作归因。</p></section>"""


def generate(folder):
    def read(name):
        return pd.read_csv(folder / "report" / (name + ".csv"))

    p = read("paths")
    models = read("models")
    distances = read("distance")
    duration = read("duration")
    tabs = panels = ""
    css = STYLE + MORE
    for key, name in LABELS.items():
        tabs += f'<input id="t{key}" name="cohort" type="radio" {"checked" if key == "ORIG" else ""}><label for="t{key}">{name}</label>'
        css += f"#t{key}:checked~#p{key}{{display:block}}"
        layer = key if key.startswith("EXT") else "BRIDGE"
        sample = "MY" if key == "MY" else "peers"

        def subset(frame, layer=layer, sample=sample):
            return frame[
                (frame.layer == layer) & (frame["sample"] == sample)
            ].set_index(["task", "arm"])

        g = subset(models)
        dist = subset(distances)
        life = subset(duration)
        flow = table = summary = ""
        for t in p[p["sample"] == key].itertuples():
            k = t.k
            flow += f"""<div class="steps"><strong>D{k}</strong><div><div class="bar"><i class="a" style="width:{100 * t.hit / t.n:.4f}%"></i><i class="b" style="width:{100 * t.break_first / t.n:.4f}%"></i></div>
<small><b>{t.hit / t.n:.1%}</b>　{t.hit:.0f} 次先达标　/　{t.break_first} 次先破位　/　{t.none:.0f} 次均未到</small></div></div>"""
            mae = dist.loc[f"{k}_First", "Z"].mae_pp
            err = life.loc[f"{k}_Life", "Z"].mae
            summary += f"<tr><td>D{k}</td><td>{t.before_median:.2%}</td><td>{mae:.2f}</td><td>{t.km_median} 日</td><td>{err:.2f}</td></tr>"
            for task, title in (
                ("First", "先达标"),
                ("Life", "再守 10 日"),
                ("Long", "守到第 20 日"),
            ):
                b = g.loc[f"{k}_{task}", "B"]
                z = g.loc[f"{k}_{task}", "Z"]
                delta = "—" if key == "MY" and task == "Long" else f"{z.gain:+.2f}%"
                table += f"<tr><td>D{k} · {title}</td><td>{z.events:.0f} / {z.n:.0f}</td><td>{format_auc(b.auc)} → {format_auc(z.auc)}</td><td>{delta}</td><td>{b.hits:.0f} → {z.hits:.0f}</td><td>{b.false:.0f} → {z.false:.0f}</td></tr>"
        panels += f"""<article id="p{key}"><section><small>{name}　/　各时点只考察仍未破位且有完整 20 日后续数据的机会</small>
<h2>先涨到目标，还是先跌破前五日收盘低点？</h2>{flow}
<small>绿色为先达到 3 倍日波动，橙色为先破位，灰色为均未到。距离从下一有效开盘起算。</small></section>
<section><h2>剩余上涨空间和寿命</h2><table><tr><th>时点</th><th>破位前涨幅中位</th><th>涨幅误差</th><th>寿命中位</th><th>寿命误差</th></tr>{summary}</table>
<p class="muted">涨幅误差为平均绝对误差，单位为百分点。寿命中位数计入右删失，预测误差按 10 日截尾，单位为交易日。</p></section>
<section><h2>加入价格路径后的变化</h2><table class="wide"><tr><th>时点及目标</th><th>正例 / 成熟</th><th>AUC</th><th>Brier 改善</th><th>命中</th><th>误报</th></tr>{table}</table>
<p class="muted">箭头从波动基准指向新增路径模型，正改善表示误差下降。各时点分别执行误报上限，实际提醒次数会变化。牧原没有长期正例，无法评价长期排序。</p></section>
{cases(folder) if key == "ORIG" else ""}</article>"""
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>R91 · 第 1、3、5 日追踪</title><style>{css}</style></head>
<body><main><header><small>牧原隔离研究　 /　R91　　 2023.01 — 2026.06</small><h1>突破之后，能提前认出长趋势吗？</h1>
<p><b>原 33 笔长趋势，三个时点合计提前识别 5 笔。</b> 同批交易的平均概率更准确，个股之间仍难区分。90 项正式检验通过 0 项。</p></header>
{tabs}{panels}<footer>仅作历史诊断 · DRAFT_NOT_LOCKED · 严格 PIT 证据不足 · 新增自然 OOS 为 0。原交易管理机制保持冻结。</footer></main></body></html>"""
    (folder / "review.html").write_text(html, encoding="utf8", newline="\n")


if __name__ == "__main__":
    generate(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)

"""Self-contained, script-free comparison of the R92 historical results."""

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R90"))
from review90 import LABELS, STYLE

MORE = """
.good{background:#e4f4ed;color:#095c4b}.bad{background:#fff1e5;color:#903b12}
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
<p class="muted">每格为一笔交易，绿色标首次提示日，圆点为漏报。鼠标悬停可看原案例序号与持期。三时点去重后命中 7 笔，另有 58 笔短于 21 日的交易收到提示。并集只作归因。</p></section>"""


def generate(folder):
    def read(name):
        return pd.read_csv(folder / "report" / (name + ".csv"))

    models = read("models")
    distances = read("distance")
    duration = read("duration")
    tests = read("tests").query("block == 60 and metric == 'brier'")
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
        table = summary = cells = ""
        for k in (1, 3, 5):
            space = dist.loc[f"{k}_First"]
            time = life.loc[f"{k}_Life"]
            summary += f"""<tr><td>D{k}</td><td>{space.loc["B"].mae_pp:.3f} → {space.loc["Z"].mae_pp:.3f}</td>
<td>{space.loc["B"].norm_rank:.3f} → {space.loc["Z"].norm_rank:.3f}</td><td>{time.loc["B"].mae:.3f} → {time.loc["Z"].mae:.3f}</td></tr>"""
            for task, title in (
                ("First", "先达标"),
                ("Life", "再守 10 日"),
                ("Long", "守到第 20 日"),
            ):
                label = f"{k}_{task}"
                b = g.loc[label, "B"]
                z = g.loc[label, "Z"]
                delta = "—" if key == "MY" and task == "Long" else f"{z.gain:+.3f}%"
                table += f"<tr><td>D{k} · {title}</td><td>{z.events:.0f} / {z.n:.0f}</td><td>{format_auc(b.auc)} → {format_auc(z.auc)}</td><td>{delta}</td><td>{b.hits:.0f} → {z.hits:.0f}</td><td>{b.false:.0f} → {z.false:.0f}</td></tr>"
                if key == "MY":
                    continue
                effects = (
                    tests[(tests.layer == layer) & (tests.task == label)]
                    .set_index("arm")
                    .effect
                )
                cells += f"<tr><td>D{k} · {title}</td>"
                for arm in ["Push", "Recover", "High", "Relative", "B"]:
                    v = effects[arm]
                    color = "good" if v > 0 else "bad"
                    cells += f'<td class="{color}">{v:+.3f}%</td>'
                cells += "</tr>"
        if key != "MY":
            panel = f"""<section><h2>控制破位距离后，哪一组信息有帮助？</h2>
<table class="wide"><tr><th>时点及目标</th><th>持续推进</th><th>回调再攻</th><th>新高与支撑</th><th>行业相对强度</th><th>四组联合</th></tr>{cells}</table>
<p class="muted">Brier 相对改善，绿色表示概率误差减少，橙色表示增加。前四列逐组移除再比较，不能相加。末列比较全模型和强基准。颜色仅标方向，通过门槛要求超过 1% 并满足全部统计条件。</p></section>"""
        else:
            panel = "<section><h2>牧原独立留出</h2><p>未参与训练、校准和选模。三次观察均没有长期正例，无法检验长期排序。个股不参与四组检验。</p></section>"
        panels += f"""<article id="p{key}">{panel}
<section><h2>{name} · 强基准与完整模型</h2><table class="wide"><tr><th>时点及目标</th><th>正例 / 成熟</th><th>AUC</th><th>Brier 改善</th><th>命中</th><th>误报</th></tr>{table}</table>
<p class="muted">D 为突破后有效交易日。先达标指未来 20 日内在首次破位前达到 3 倍日波动的对数涨幅，起点为下一有效开盘。守到第 20 日从原突破日计。仅比较同行数据完整且有预测的记录，各目标分开判定成熟。各时点分别限制误报，实际次数会变化。</p></section>
<section><h2>预测剩余空间及寿命的误差</h2><table class="wide"><tr><th>时点</th><th>涨幅误差（百分点）</th><th>标准化空间秩相关</th><th>寿命误差（日）</th></tr>{summary}</table>
<p class="muted">箭头从强基准指向完整模型。误差按绝对值取平均，越小越好。寿命按 10 日截尾。</p></section>
{cases(folder) if key == "ORIG" else ""}</article>"""
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>R92 · 突破后的剩余空间</title><style>{css}</style></head>
<body><main><header><small>牧原隔离研究　 /　R92　　 2023.01 — 2026.06</small><h1>突破后的推进，能预示趋势走多远吗？</h1>
<p><b>原池 33 笔长趋势，三个时点合计命中 7 笔，误报 58 笔。</b> 第 5 日新高与支撑对先达标概率有小幅帮助，等误报优势未能在外部复现。450 项主检验通过 0 项。</p></header>
{tabs}{panels}<footer>历史诊断 · DRAFT_NOT_LOCKED · 申万行业使用回填数据 · 严格 PIT 证据不足 · 新增自然 OOS 为 0 · 交易管理保持冻结</footer></main></body></html>"""
    (folder / "review.html").write_text(html, encoding="utf8", newline="\n")


if __name__ == "__main__":
    generate(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)

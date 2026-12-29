"""Offline reader for the aggregate stage, target and transfer diagnostics."""

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R90"))
from review90 import LABELS, STYLE


def fmt(x):
    return "—" if pd.isna(x) else f"{x:.3f}"


def generate(root):
    def read(name):
        return pd.read_csv(root / "report" / (name + ".csv"))

    m = read("models")
    phase = read("phases")
    haz = read("hazards")
    space = read("space")
    targets = read("targets")
    t = read("tests").query('block==60 and metric=="brier"')
    steps = read("rank_steps").query("year==0")
    css = (
        STYLE
        + """
section{overflow:auto}table{min-width:540px}td,th{white-space:nowrap}
td.pos{background:#e0f2e9;color:#136149}td.neg{background:#fdf0e5;color:#9b4522}
.row{display:flex;align-items:center;gap:13px;margin:11px 0}.row b{width:52px;flex:none}
.band{display:flex;flex:1;background:#eee;height:24px;border-radius:4px;overflow:hidden}
.legend{display:inline-block;padding:0 5px;border-radius:3px;margin:0 4px 5px 0;color:white}
"""
    )
    tabs = panels = ""
    periods = {3: "1–3 日", 10: "4–10 日", 20: "11–20 日"}
    colors = ["#ad4c27", "#ad740e", "#687890", "#147660"]
    for key, name in LABELS.items():
        layer = key if key.startswith("EXT") else "BRIDGE"
        sample = "MY" if key == "MY" else "peers"
        tabs += f'<input type="radio" name="pool" id="t{key}" {"checked" if key == "ORIG" else ""}><label for="t{key}">{name}</label>'
        css += f"#t{key}:checked~#p{key}{{display:block}}"

        def pick(a, layer=layer, sample=sample):
            return a[
                (a.layer == layer) & (a["sample"] == sample) & a.arm.eq("Z") & a.k.eq(5)
            ]

        p = pick(phase)
        rows = ""
        if len(p):
            legend = "".join(
                f'<span class="legend" style="background:{c}">{v}</span>'
                for c, v in zip(colors, [*periods.values(), "20 日未破位"], strict=True)
            )
            for field, label in [("rate", "实际"), ("prob", "预测")]:
                cells = "".join(
                    f'<span style="background:{c};width:{v:.5%}" title="{v:.2%}"></span>'
                    for c, v in zip(colors, p[field], strict=True)
                )
                rows += f'<div class="row"><b>{label}</b><div class="band">{cells}</div></div>'
            table = "".join(
                f"<tr><td>{periods.get(int(r.end), '未破位') if r.end != 'survive' else '未破位'}</td><td>{r.events:.0f}</td><td>{r.rate:.2%}</td><td>{r.prob:.2%}</td><td>{fmt(r.auc)}</td></tr>"
                for r in p.itertuples()
            )
            rows = f'<h2>第 5 日观察 · 首次破位落在哪一段？</h2>{legend}{rows}<table><tr><th>未来区间</th><th>笔数</th><th>实际</th><th>平均预测</th><th>AUC</th></tr>{table}</table><p class="muted">仅含三段都可评分且满 20 日的 {p.n.iloc[0]} 笔。各段无条件概率与未破位概率之和为 100%。</p>'
        else:
            rows = "<h2>完整三段的共同样本不足</h2>"
        hrows = "".join(
            f"<tr><td>{periods[r.end]}</td><td>{r.scored} / {r.mature}</td><td>{r.positive:.0f} / {r.alive}</td><td>{r.conditional:.1%}</td><td>{r.q:.1%}</td><td>{fmt(r.auc)}</td></tr>"
            for r in pick(haz).itertuples()
            if r.alive
        )
        table = ""
        for r in pick(targets).itertuples():
            table += f"<tr><td>{r.x}%</td><td>{periods[r.end]}</td><td>{r.stage_n:.0f} / {r.n}</td><td>{r.actual:.2%}</td><td>{r.pred:.2%}</td></tr>"
        distance = "".join(
            f"<tr><td>{r.end} 日</td><td>{r.n}</td><td>{r.median:.2%}</td><td>{r.upper_quartile:.2%}</td><td>{r.mae_pp:.2f}</td><td>{fmt(r.normalized)}</td></tr>"
            for r in pick(space).itertuples()
        )
        panels += f"""<article id="p{key}"><section>{rows}</section>
<section><h2>已经守到各阶段时，谁会破位？</h2><table><tr><th>未来区间</th><th>评分 / 成熟</th><th>破位 / 存活入段</th><th>实际风险</th><th>平均预测</th><th>AUC</th></tr>{hrows}</table>
<p class="muted">按实际存活到入段的交易复盘条件风险。各行成熟样本不同。所有预测都在突破后第 5 日做出。</p></section>
<section><h2>首次破位前 · 涨幅目标</h2><table><tr><th>目标</th><th>区间</th><th>本段首次达到</th><th>累计实际</th><th>累计预测</th></tr>{table}</table>
<p class="muted">从下一有效开盘到未来收盘，破位当日不计。使用同一批满 20 日的交易。预测为历史平均值。</p></section>
<section><h2>剩余上涨空间</h2><table><tr><th>期限</th><th>笔数</th><th>实际中位</th><th>上四分位</th><th>误差（百分点）</th><th>除波动后秩相关</th></tr>{distance}</table></section>"""
        if key != "MY":
            heat = ""
            for k in [1, 3, 5]:
                for target, label in [
                    ("Break3", "三日内破位"),
                    ("First", "先达 3σ"),
                    ("Long", "长期趋势"),
                ]:
                    task = f"{k}_{target}"
                    row = t[(t.layer == layer) & (t.task == task)].set_index("arm")
                    heat += f"<tr><td>D{k} · {label}</td>"
                    for arm in ["Peak", "Raise", "Peer", "B"]:
                        value = row.loc[arm].effect
                        color = "pos" if value > 0 else "neg"
                        heat += f'<td class="{color}">{value:+.3f}%</td>'
                    heat += "</tr>"
            labels = {
                "R91": "R91",
                "Filter": "匹配训练键",
                "Control": "加入控制变量",
                "Path": "替换价格路径",
                "Peer": "加入行业相对强度",
            }
            rank = "".join(
                f"<tr><td>{labels[r.step]}</td><td>{r.raw_auc:.3f}</td><td>{r.auc:.3f}</td><td>{r.negative_slope} / {r.n}</td></tr>"
                for r in steps[steps.layer == layer].itertuples()
            )
            panels += f"""<section><h2>独立贡献 · Brier 相对改善</h2><table><tr><th>时点与任务</th><th>新高质量</th><th>支撑抬升</th><th>行业相对强度</th><th>完整对基准</th></tr>{heat}</table>
<p class="muted">前三列分别移除单组再与完整模型比较。绿色为误差减少，仅标方向。D 为突破后的有效交易日。</p></section>
<section><h2>第 5 日长期趋势 · 排序在哪一步变化？</h2><table><tr><th>步骤</th><th>原始 AUC</th><th>校准后 AUC</th><th>负斜率记录 / 全部</th></tr>{rank}</table>
<p class="muted">评价键完全一致。若校准斜率为负，同一折内原始分越高，输出概率越低。跨年混合还受截距变化影响。</p></section>"""
        else:
            b = m[
                (m["sample"] == "MY")
                & m.layer.eq(layer)
                & m.arm.eq("Z")
                & m.task.eq("5_Long")
            ].iloc[0]
            panels += f"<section><h2>独立留出</h2>长期趋势正例 {b.positive:.0f} / {b.n}，无法检验长期排序。牧原未参与拟合或选模。</section>"
        panels += "</article>"
    page = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>R93 · 趋势分段诊断</title><style>{css}</style></head>
<body><main><header><small>牧原隔离研究　/　R93　　2023.01 — 2026.06</small><h1>突破之后，哪一段最难预测？</h1>
<p><b>支撑抬升对近期破位的贡献更一致。</b> 长趋势的外部排序受负校准斜率影响。1,680 项正式检验均未通过。</p></header>
{tabs}{panels}<footer>历史诊断 · DRAFT_NOT_LOCKED · 严格 PIT 证据不足 · 自然 OOS 0 · 交易管理冻结</footer></main></body></html>"""
    (root / "review.html").write_text(page, encoding="utf8", newline="\n")


if __name__ == "__main__":
    generate(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)

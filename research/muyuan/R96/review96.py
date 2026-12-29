"""Read-only local review, no scripts or network access."""

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "R90"))
from review90 import LABELS, STYLE

TIMES = {"D3": "普通开局 +3", "D5": "普通开局 +5", "U3": "首破 +3", "U5": "首破 +5"}


def show(x, spec):
    return format(x, spec) if pd.notna(x) else "—"


def generate(root):
    def read(name):
        return pd.read_csv(root / "report" / (name + ".csv"))

    c, m, r, w, p = (
        read(k) for k in ("coverage", "models", "races", "waiting", "peaks")
    )
    mt = read("matched")
    tests = read("tests")
    css = (
        STYLE
        + """
h1{letter-spacing:0}.caption{font-size:14px;color:#50646c}
section{overflow:auto}table{min-width:520px}td,th{white-space:nowrap}
.comparison{display:grid;grid-template-columns:9em 1fr 6em;align-items:center;gap:9px;font-size:14px;margin:12px 0}
.bar{background:#d5dce1}.keep{background:#067565}.gone{background:#c26834}.num{text-align:right}
em{font-style:normal;color:#08735f;font-weight:650}footer{border-top:1px solid #dbe0dc;padding-top:16px}
"""
    )
    tabs = body = ""
    for key, title in LABELS.items():
        layer = key if key.startswith("EXT") else "BRIDGE"
        sample = "MY" if key == "MY" else "peers"
        tabs += f'<input type="radio" id="t{key}" name="pool" {"checked" if key == "ORIG" else ""}><label for="t{key}">{title}</label>'
        css += f"#t{key}:checked~#p{key}{{display:block}}"

        cohorts = c[c.pool.eq(key)].set_index("clock")
        rows = m[
            (m.layer == layer)
            & (m["sample"] == sample)
            & m.task.str.endswith("_Long")
            & m.arm.eq("FreeZ")
        ].set_index("task")
        stats = alarms = bars = racing = cost = peaks = paired = ""
        for k in ("D0", "D3", "D5"):
            n = int(cohorts.at[k, "mature"]) if k in cohorts.index else 0
            y = int(cohorts.at[k, "long_fixed"]) if n else 0
            pct = f"{y / n:.1%}" if n else "—"
            stats += f'<span>{k}　{y} / {n}<strong class="a">{pct}</strong></span>'
            if k + "_Long" in rows.index:
                v = rows.loc[k + "_Long"]
                alarms += f"<tr><td>{k}</td><td>{int(v.n)}</td><td>{int(v.positive)}</td><td>{show(v.auc, '.3f')}</td><td>{int(v.hits)}</td><td>{int(v.false)}</td><td>{int(v.positive - v.hits)}</td></tr>"
        for k, label in TIMES.items():
            a = r[
                (r.pool == key)
                & (r.clock == k)
                & (r.group == "all")
                & (r.window == "anchor20")
            ]
            if a.empty:
                continue
            for q in a.itertuples():
                racing += f"<tr><td>{label}</td><td>{q.target}%</td><td>{q.n}</td><td><b>{q.up}</b></td><td>{q.risk}</td><td>{q.X5}</td><td>{q.timeout}</td><td>{q.after_risk}</td></tr>"
            q = p[(p.pool == key) & (p.clock == k) & (p.group == "all")].iloc[0]
            peaks += f"<tr><td>{label}</td><td>{q.n}</td><td>{q.returned} / {q.below}</td><td>{q.touch} / {q.over}</td><td>{q.high}</td><td>{q.new5}</td><td>{q.after5} / {q.next}</td><td>{show(q.after_median, '.2f')}</td></tr>"
        for v in w[
            (w.pool == key)
            & (w.group == "all")
            & (w.window == "anchor20")
            & (w.basis == "safe")
        ].itertuples():
            label = "普通开局" if v.kind == "D" else "首次破位"
            for goal in ("5", "10", "15"):
                n, keep, lost = [
                    getattr(v, k + goal) for k in ("start", "keep", "lost")
                ]
                if n:
                    bars += f'<div class="comparison"><span>{label} · {goal}%</span><div class="bar"><span class="keep" style="width:{keep / n:.5%}"></span><span class="gone" style="width:{lost / n:.5%}"></span></div><span class="num">{keep} / {n}</span></div>'
            cost += f"<tr><td>{label}</td><td>{v.left} / {v.n}</td><td>{show(v.opening, '+.2f')}</td><td>{v.loss:.2f}</td><td>{v.gain:.2f}</td><td>{v.keep10}</td><td>{v.new10}</td></tr>"
        for v in mt[
            (mt.layer == layer)
            & (mt["sample"] == sample)
            & (mt.from_clock == "D3")
            & mt.arm.isin(["FreeZ", "OffsetZ"])
        ].itertuples():
            q = tests[
                (tests.layer == layer)
                & (tests.task == "TD_Long")
                & (tests.block == 60)
                & (tests.arm == v.arm)
                & (tests.metric == "brier")
            ].iloc[0]
            paired += f"<tr><td>{v.arm}</td><td>{v.n}</td><td>{v.auc_before:.3f} → {v.auc_after:.3f}</td><td>{v.change:+.2f}%</td><td>{v.bias_contribution:+.2f}</td><td>{v.variance_contribution:+.2f}</td><td>{q.effect:+.2f}%</td></tr>"
        if paired:
            paired = f"""<h2>同一批存活者，再看两日有帮助吗？</h2>
<table><tr><th>校准</th><th>笔数</th><th>排序 AUC · 3 → 5</th><th>两次预测</th><th>均值贡献</th><th>其余贡献</th><th>仅更新特征</th></tr>{paired}</table>
<small>两次预测列为 Brier 相对改善，正值表示概率误差下降。均值贡献与其余贡献相加得到这列的改善幅度，单位为百分点。末列将两臂都放在第 5 日，固定同一批样本和预测终点，只更换第 3 日与第 5 日的特征。</small>"""
        else:
            paired = (
                "<p>牧原独立留出没有第 5 日仍合格的普通开局，无法估计长趋势辨别力。</p>"
            )
        body += f"""<article id="p{key}"><section><h2>{title} · 存活交易中的长趋势占比</h2>
<div class="stats">{stats}</div>
<p>突破后第 5 日确定普通开局 D0。再等 3 日、5 日仍未破位，分别进入 D3、D5。长趋势必须撑过突破后第 20 日，分母会随时间缩小。</p>
<table><tr><th>预测时点</th><th>有效预测</th><th>长趋势</th><th>排序 AUC</th><th>命中</th><th>误报</th><th>漏报</th></tr>{alarms}</table>
<small>上方比例按固定满窗路径统计。表内用共同特征 FreeZ 的成熟预测，长趋势标签比完整路径早 5 日成熟，预测还需特征齐备。样本不足时留空。</small></section>
<section>{paired}</section>
<section><h2>多等两天，原有机会还剩几次？</h2>
<p>在第 3 日目标先达的样本中，绿色表示第 5 日仍可达，橙色表示余量不足，灰色表示已破位。新增机会另计。</p>{bars}
<table><tr><th>路径</th><th>保留资格</th><th>开盘差 %</th><th>踏空 pp</th><th>改善 pp</th><th>保留 10%</th><th>新增 10%</th></tr>{cost}</table>
<small>开盘差取两次确认后次开盘的平均变化。踏空与改善分别取风险前空间缩小和增加的正部均值，已破位按零空间计。缺少状态的样本不参与配对。</small></section>
<section><h2>上涨目标、下行风险和首次破位，谁先到？</h2>
<p>用观察后次开盘起算，到锚点后第 20 日。风险线为锚点日波动率的负 1.5 倍，按收盘对数收益判断。普通开局在首次破位结束，首破路径跟踪其后的反弹。</p>
<table><tr><th>锚点与等待日</th><th>目标</th><th>样本</th><th>上涨先到</th><th>风险先到</th><th>破位</th><th>到期</th><th>风险后才达标</th></tr>{racing}</table>
<small>最后一列包含在风险先到中。风险与首次破位同日时归风险。</small></section>
<section><h2>从重返旧高到突破后的剩余空间</h2>
<table><tr><th>观察日</th><th>样本</th><th>回到 / 原低于</th><th>触及 / 越过</th><th>创新高</th><th>多涨 5%</th><th>后涨 5% / 可看</th><th>中位 %</th></tr>{peaks}</table>
<p>第三列仅看观察日低于旧高者，第四列统计全组。创新高要求超过截至观察日的最高收盘。多涨 5% 从该峰与次开盘较高者起算。</p>
<small>末两列等到首次创新高的次开盘重新计量，仅看仍有剩余路径者。此表允许先遇风险，普通开局仍限于首次破位前。事后分组仅用来解释路径。</small></section></article>"""
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>R96 · 等待确认的代价</title><style>{css}</style></head>
<body><main><header><small>牧原隔离研究　/　R96　　 2023.01 — 2026.06</small>
<h1>多等两天，能认出长趋势吗？</h1>
<p>普通开局再等 3 日、5 日，原池从 98 笔减至 68 笔，14 笔长趋势全部留下。共同特征模型 FreeZ 只命中 <em>1 笔 → 2 笔</em>，两批外部样本的命中数均下降。</p>
<p class="caption">切换样本查看预测、踏空与风险先后。600 项主检验均未获正式通过。交易管理机制继续冻结。</p></header>
{tabs}{body}<footer>受限历史诊断 · DRAFT_NOT_LOCKED · 严格 PIT 未确认 · 新增自然 OOS 0 · 交易管理冻结。仅用于价格路径研究。</footer></main></body></html>"""
    (root / "review.html").write_text(html, encoding="utf8", newline="\n")


if __name__ == "__main__":
    generate(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)

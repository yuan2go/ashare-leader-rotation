"""Offline viewer with descriptive, outcome-conditioned attribution for All5."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from effects88 import read
from score83 import table


def run(dest):
    root = dest / "report"

    def peers(name):
        return read(root, name).query("sample=='peers'")

    p = peers("pairs")
    risk = peers("risk")
    cases = p.query("arm=='All5' and held>5").merge(
        risk[risk.k == 5],
        left_on=["code", "signal"],
        right_on=["code", "watch"],
        validate="1:1",
    )
    assert len(cases) == 469
    # Holding duration is known only on exit. These groups never affect the signals.
    cases["duration"] = pd.cut(
        cases.held, [5, 10, 20, np.inf], labels=["6-10", "11-20", "21+"]
    )
    cases["state"] = np.select(
        [cases.weak.eq(1), cases.strong.eq(1)], ["weak", "strong"], default="middle"
    )
    rows = []
    for field in ["duration", "state"]:
        for value, g in cases.groupby(field, observed=True):
            rows.append(
                {
                    "group": field,
                    "value": value,
                    "n": len(g),
                    "base": g.base.mean(),
                    "five": g.gross.mean(),
                    "gain": g.delta.mean(),
                    "total": g.delta.sum(),
                    "large_wins": (g.base >= 0.2).sum(),
                }
            )
    table(root / "day5.csv", rows)
    comp = peers("random").set_index("k")
    stats = peers("summary").query("scene=='normal'").set_index("arm")
    my = (
        read(root, "summary")
        .query("sample=='MY_eval' and scene=='normal'")
        .set_index("arm")
    )
    state = peers("states").set_index(["k", "state"])
    labels = {
        "E": "原规则",
        "Exit": "弱则全退",
        "Trim": "弱则减半",
        "Back": "弱退后收复再买",
        "Extend": "强则延长",
        "All": "届时统一退出",
        "First": "三日点首次弱退",
    }
    page = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>R88 · 突破后的去留</title><style>
    body{max-width:1060px;margin:0 auto;padding:3% 4%;font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif;background:#f4f6f6;color:#142d40;font-variant-numeric:tabular-nums}
    h1,h2{line-height:1.3}h1{font-size:clamp(25px,5vw,42px)}h2{font-size:21px;margin-top:1.5em}
    small{display:block;color:#455c6d;margin:12px 0}header{font-weight:bold;letter-spacing:2px;color:#086d64}
    input{position:absolute;opacity:0}label{display:inline-block;cursor:pointer;padding:8px 20px;border-radius:6px;font-weight:bold}input:checked+label{background:#143751;color:white}input:focus-visible+label{outline:3px solid #ef9a47}
    section{display:none}#a1:checked~#s1,#a3:checked~#s3,#a5:checked~#s5{display:block}
    .tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:10px;margin-top:1em}
    .tiles div{background:white;padding:14px;border-radius:8px;border:1px solid #dee5e9}b{display:block;font-size:26px;color:#126c63}
    .scroll{overflow:auto}table{width:100%;white-space:nowrap;border-collapse:collapse;background:white}
    th,td{text-align:right;border-bottom:1px solid #e6eaed;padding:10px}th{background:#e1e9ee}th:first-child,td:first-child{text-align:left}
    .pos{color:#006459}.neg{color:#98441a}tr:hover{background:#fff5e5}aside{padding:10px 18px;border-left:4px solid #cc7e38;background:#fff9ee;margin:1.4em 0}
    </style></head><body><header>ALR　/　R88　·　历史研究</header>
    <h1>早退能省下多少亏损，又错过多少上涨？</h1>
    <p>四行业 20 股，2023-01-03 至 2026-06-30。固定 745 笔已平突破。选择观察日，查看收盘后仍来得及改变的交易。</p>"""
    for k in [1, 3, 5]:
        page += f'<input type="radio" name="clock" id="a{k}" {"checked" if k == 1 else ""}><label for="a{k}">第 {k} 日</label>'
    for k, t in comp.iterrows():
        page += f"""<section id="s{k}"><div class="tiles">
        <div>仍可干预<b>{int(t.eligible)} / 745</b></div><div>短单仍可干预<b>{int(t.short_eligible)} / 276</b></div>
        <div>同时跌破两条线<b>{int(t.selected)} 笔</b></div><div>其中短单<b>{int(t.short_selected)} 笔</b></div></div>
        <small>两条线为入场开盘价与原突破门槛。短单按原退出后才知道，不能事前挑选。弱退相对同股年同次数随机退出的单侧 p 为 {t.p:.3f}。</small>
        <h2>01　改变退出方式，比较同一批交易</h2>
        <div class="scroll"><table><tr><th>机制</th><th>短单差</th><th>长单差</th><th>大段覆盖</th><th>段内留存</th><th>估费后收益</th><th>毛回撤</th><th>牧原净收益</th></tr>"""
        for key, label in labels.items():
            arm = key if key in ["E", "First"] else key + str(k)
            x = stats.loc[arm]
            z = p[p.arm == arm].groupby("short").delta.mean()
            page += f"<tr><td>{label}</td>"
            for diff in [z[1], z[0]]:
                v = 0 if abs(diff) < 1e-9 else diff
                page += f'<td class="{"pos" if v >= 0 else "neg"}">{100 * v:+.3f}</td>'
            page += f"<td>{x.cover:.2%}</td><td>{x.retained:.2%}</td><td>{x.proxy:+.2%}</td><td>{-x.gross_dd:.2%}</td><td>{my.loc[arm, 'net']:+.2%}</td></tr>"
        page += """</table></div><small>短单和长单差为相对原规则的逐笔平均毛收益差，单位为百分点。三日点首次弱退同时检查第 1、3、5 日。连续账户含未平，20 股按股平均。牧原单列同期 40 万整手模拟。</small>
        <h2>02　当时的强弱能预示后续五天吗？</h2><div class="scroll"><table><tr><th>收盘状态</th><th>已成熟 / 全部</th><th>快速失败</th><th>五日后下跌</th><th>晚五日卖出均值差</th></tr>"""
        for kind, name in [("strong", "强"), ("middle", "中间"), ("weak", "弱")]:
            x = state.loc[k, kind]
            page += f"<tr><td>{name}</td><td>{int(x.mature)} / {int(x.n)}</td><td>{x.failure:.1%}</td><td>{x.down:.1%}</td><td>{x.hold_net:+.3%}</td></tr>"
        page += """</table></div><small>含未平信号。下一开盘起五日内触发原退出且下一开盘卖价低于起点才算快速失败。晚卖差按卖出费后对数差估算。</small></section>"""
    page += """<aside>第五日统一退出没有挽回任何原短单。它避开了一部分中期回吐，也提早卖出了最大的赢家。</aside>
    <h2>03　第五日统一退出，改善来自哪里？</h2><div class="scroll"><table><tr><th>原持期（日）</th><th>笔数</th><th>原均值</th><th>第五日退出均值</th><th>差（百分点）</th></tr>"""
    for x in rows[:3]:
        page += f"<tr><td>{x['value']}</td><td>{x['n']}</td><td>{x['base']:+.2%}</td><td>{x['five']:+.2%}</td><td>{100 * x['gain']:+.2f}</td></tr>"
    page += """</table></div><small>上表按事后持期解释历史损益。严格 PIT 未定，新增自然 OOS 为零，24 项主检验无通过项。DRAFT_NOT_LOCKED</small></body></html>"""
    (dest / "review.html").write_text(page, encoding="utf8", newline="\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))

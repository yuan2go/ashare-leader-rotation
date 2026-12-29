"""A self-contained result viewer. Uses aggregate tables only."""

import csv
import sys
from pathlib import Path

LABELS = {
    "E": "原退出",
    "All5": "统一清仓",
    "Half": "统一减半",
    "Profit": "有浮盈减半",
    "Trail": "动态保护",
    "Hybrid": "减半再保护",
    "Extend5": "强则延长",
    "Split": "强延长、其余减半",
    "AllExtend": "统一延长",
}


def render(dest):
    def rows(name):
        with (dest / "report" / (name + ".csv")).open(encoding="utf8") as f:
            return list(csv.DictReader(f))

    balance = {r["arm"]: r for r in rows("balance") if r["sample"] == "peers"}
    accounts = {(r["sample"], r["scene"], r["arm"]): r for r in rows("summary")}

    def num(d, key):
        return float(d[key])

    def pct(d, key):
        return f"{num(d, key):.2%}"

    ref = balance["E"]
    panel = []
    buttons = []
    for i, (arm, title) in enumerate(LABELS.items()):
        b = balance[arm]
        a = accounts["peers", "normal", arm]
        buttons.append(
            f'<input id="a{i}" type="radio" name="method" {"checked" if arm == "Profit" else ""}><label for="a{i}">{title}</label>'
        )
        status = (
            "达到两项目标"
            if b["both"] == "1"
            else "原规则"
            if arm == "E"
            else "未同时达到"
        )
        body = f"""<section id="p{i}"><h2>{title}　<small>{status}</small></h2><div class="cards">
        <div>288 笔平均回吐<b>{100 * num(b, "giveback_mid"):.3f} 个百分点</b>平均收益 {pct(b, "mean_mid")}</div>
        <div>33 笔长趋势收益保留<b>{pct(b, "retention")}</b>平均收益 {pct(b, "mean_long")}</div>
        <div>114 段大涨中段覆盖<b>{pct(a, "cover")}</b>实际段内留存 {pct(a, "retained")}</div></div>"""
        for k, name, scale in [
            ("giveback_mid", "利润回吐", 0.021),
            ("mean_long", "长单收益", 0.18),
        ]:
            for cap, d in [("原规则", ref), ("所选方案", b)]:
                body += f'<div class="track">{name} · {cap}<div><i style="width:{100 * num(d, k) / scale:.2f}%"></i></div>{pct(d, k)}</div>'
        body += """<h3>从交易到连续账户</h3><div class="scroll"><table><tr><th>范围</th><th>正常</th><th>7bp 滑点</th><th>双边迟一天</th><th>正常回撤</th></tr>"""
        for sample, label in [
            ("peers", "20 股等权"),
            ("MY_eval", "牧原同期"),
            ("MY_all", "牧原完整期"),
        ]:
            key = "proxy" if sample == "peers" else "net"
            dd = "gross_dd" if sample == "peers" else "dd"
            body += f"<tr><td>{label}</td>"
            for scene in ["normal", "slip7", "delay"]:
                body += f"<td>{pct(accounts[sample, scene, arm], key)}</td>"
            body += f"<td>{-num(accounts[sample, 'normal', arm], dd):.2%}</td></tr>"
        panel.append(body + "</table></div></section>")
    css = (
        ",".join(f"#a{i}:checked~#p{i}" for i in range(len(LABELS))) + "{display:block}"
    )
    html = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>R89 · 第五日的取舍</title>
    <style>body{max-width:1000px;margin:3% auto;padding:0 4%;font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif;background:#f6f6f1;color:#183342;font-variant-numeric:tabular-nums}
    header,b{color:#076956}header{letter-spacing:2px;font-weight:700}h1{font-size:clamp(26px,5vw,42px);line-height:1.3}
    input{position:absolute;opacity:0}label{background:#e4ebe8;display:inline-block;padding:7px 14px;border-radius:6px;cursor:pointer;margin:0 6px 7px 0}
    input:checked+label{background:#15485b;color:white}input:focus-visible+label{outline:3px solid #be6519}section{display:none}
    small{font-size:14px;color:#506373}section small{color:#994d17}
    .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(214px,1fr));gap:12px;margin-bottom:24px}
    .cards div{background:white;border-radius:9px;border:1px solid #dce4df;padding:15px}b{font-size:24px;display:block}
    .track{display:grid;grid-template-columns:158px 1fr 70px;gap:10px;align-items:center;font-size:14px;padding:3px 0}.track div{background:#e1e8e5}i{display:block;height:11px;background:#91a7b0}
    .track:nth-of-type(odd) i{background:#16806d}.scroll{overflow:auto}table{background:white;white-space:nowrap;border-collapse:collapse;width:100%}
    th,td{text-align:right;padding:10px;border-bottom:1px solid #e1e6e5}th:first-child,td:first-child{text-align:left}th{background:#e6eceb}"""
    html += (
        css
        + """</style></head><body><header>ALR　/　R89　·　历史研究</header>
    <h1>第五天要兑现多少，才能保住长趋势？</h1><p>固定 745 笔突破，其中 469 笔第五日仍可调整。切换方案，观察中期回吐和长单收益的取舍。</p>
    <p>描述性目标要求原持仓 6–10 日的 288 笔少回吐，同时保留原持仓超过 20 日的 33 笔平均收益的至少 80%。两个分组都只在退出后才知道。</p>"""
    )
    html += (
        "".join(buttons + panel)
        + """<p><small>20 股按比例费税估算，回撤为逐股毛最大回撤的平均值。牧原为 40 万元独立整手模拟。同期 2023-01-03 至 2026-06-30，完整期 2015-01-05 至 2026-12-28，窗口有重叠。</small></p>
    <p>统一延长能保住长单，平均仓位也提高了。浮盈减半的中期回吐较小，但长单收益保留未达到 80%。两项目标仅用于历史描述。</p>
    <small>24 项主检验无通过项 · 严格 PIT 未定 · 自然 OOS 0 · DRAFT_NOT_LOCKED</small></body></html>"""
    )
    (dest / "review.html").write_text(html, encoding="utf8", newline="\n")


if __name__ == "__main__":
    render(Path(sys.argv[1]))

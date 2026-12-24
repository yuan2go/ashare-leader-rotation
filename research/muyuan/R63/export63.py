"""Export only aggregate statistics, hashes and inventory. Never copy per-day private input files."""
from pathlib import Path
import sys
import json
from signals63 import ARMS,LAYERS,DYNAMIC,digest,read,PROTOCOL
from verify63 import verify,REPORT


def save(path,data):
    text = json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)
    path.write_text(text+"\n",encoding="utf8",newline="\n")


def pct(x):
    return f"{100*x:.3f}"


def tables(r):
    lines = ["# R63 分层结果","",
        "收益、回撤、暴露、波动和功效为 %，差值和区间为百分点，费用为元。回撤为正幅度，减少为正改善。"
        "年化差按日均差乘 242。主表为配平归因，实际列来自整手模拟。所有正式项均为 INCONCLUSIVE，正式 p 占位 1。",""]
    for layer in LAYERS:
        x = r[layer]
        lines += ["## "+layer,"","### 主归因与功效","",
            "|臂与终点|主差值|基本 95% 区间|单侧 p|Holm 20/60/120|功效|实际差值|",
            "|---|---:|---:|---:|---:|---:|---:|"]
        for k,t in x["tests"].items():
            lo,hi = t["60"]["interval"]
            h = "/".join(f'{t["holm"+w]:.3f}' for w in ("20","60","120"))
            lines.append(f'|{k}|{pct(t["effect"])}|[{pct(lo)}, {pct(hi)}]|{t["60"]["diagnostic_p"]:.4f}|'
                         f'{h}|{pct(t["power"])}|{pct(t["actual"])}|')
        lines += ["","### 随机等换手对照","",
                  "999 次随机错位达到或超过相应真实规则的比例，未作正式检验。","",
                  "|臂|年化差|回撤减少|同时达到|","|---|---:|---:|---:|"]
        for k,d in x["random"].items():
            if d:
                lines.append("|"+k+"|"+"|".join(pct(d["fraction_ge_"+m]) for m in ("return","dd","both"))+"|")
        lines += ["","### 分组归因","",
            "每格依次为年化收益差和回撤减少。drop 表示剔除组，drop_i 为去掉共同键最多的首个日期。","",
            "|组|HV|EW|HAR|P|","|---|---:|---:|---:|---:|"]
        for g,d in x["groups"]["differences"].items():
            lines.append("|"+g+"|"+"|".join(pct(d[k+"_return"])+" / "+pct(d[k+"_dd"]) for k in DYNAMIC)+"|")
        for label,tag in [("20 股","replay"),("牧原","muyuan")]:
            lines += ["","### "+label+"整手模拟","",
                "|滑点 bp|臂|累计净收益|最大回撤|波动|平均仓位|成交倍数|佣税|滑点成本|",
                "|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
            for s,v in x[tag].items():
                for k in ["HOLD","F",*DYNAMIC]:
                    t = v["actual"][k]
                    lines.append(f"|{s}|{k}|{pct(t['net'])}|{pct(t['dd'])}|{pct(t['vol'])}|{pct(t['exposure'])}|"
                                 f"{t['turnover']:.3f}|{t['fees']:.2f}|{t['impact']:.2f}|")
            lines += ["","### "+label+"等费对照","",
                "每格依次为累计净收益和最大回撤。fake 为因果错位，late 为迟一日。","",
                "|臂|2bp 未投影|2bp 配平|7bp 配平|","|---|---:|---:|---:|"]
            for k in ARMS:
                values = [x[tag][s][a][k] for s,a in [("2","unmatched"),("2","matched"),("7","matched")]]
                lines.append("|"+k+"|"+"|".join(pct(t["net"])+" / "+pct(t["dd"]) for t in values)+"|")
        lines.append("")
    return "\n".join(lines)


def export(ev,out,end,stamp):
    cross = verify(ev,out,end,stamp)
    r = read(out/"results.json")
    REPORT.mkdir(exist_ok=True)
    if (REPORT/"manifest.json").exists():
        assert read(REPORT/"results.json")==r and read(REPORT/"crosscheck.json")==cross
        assert read(REPORT/"bridge.json")==read(out/"packet"/stamp/"audit.json")
    for name,data in [("results",r),("power",read(out/"power.json")),("crosscheck",cross),
                      ("bridge",read(out/"packet"/stamp/"audit.json"))]:
        save(REPORT/(name+".json"),data)
    (REPORT.parent/"tables.md").write_text(tables(r),encoding="utf8",newline="\n")
    inv = read(out/"raw"/end/"capture.lock")["files"]
    save(REPORT/"manifest.json",dict(input=read(out/"inputs.lock"),private=read(out/"score.lock"),
          raw=inv,probe=read(out/"checks"/stamp/"check.lock"),
          public={f.name:digest(f) for f in REPORT.glob("*.json") if f.name!="manifest.json"},
          methods={f.name:digest(f) for f in REPORT.parent.iterdir() if f.suffix in (".py",".md")},
          registration="3a72101800bc0acf02591fd81d932df7b7e43f15",status="DRAFT_NOT_LOCKED",
          T_lock=None,natural_oos=0))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    export(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])

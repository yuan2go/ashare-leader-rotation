"""One-way export of report aggregates and file digests, never raw panels or private credentials."""
import json
import sys
from pathlib import Path
from signals65 import ARMS,NAMES,BASE,LAYERS,PROTOCOL,STAMP,PREV,read,digest
from verify65 import REPORT,verify


def pct(x):
    return f"{100*x:.3f}"



def pair(x,k):
    return pct(x[k+"_return"])+" / "+pct(x[k+"_dd"])


def tables(results,diag):
    lines = ["# R65 逐层结果","",
             "比例为 %，差值为百分点。每项 X_vs_Y 取 X 减 Y 的年化算术收益差和 Y 减 X 的回撤幅度，均为正才有利。"
             "检验为历史诊断，正式 p 占位 1，正式判定全部 INCONCLUSIVE。",""]
    for l,r in results.items():
        lines.extend(["## "+l,"","### 配平检验","",
            "|比较|差值|60 日块基本 95% 区间|单侧 p|Holm 20/60/120|功效|整手差|事件改善数|逐事件剔除最小值|",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for k,t in r["tests"].items():
            x = t["60"]
            h = "/".join(f'{t["holm"+w]:.3f}' for w in ("20","60","120"))
            lo,hi = x["interval"]
            lines.append(f'|{k}|{pct(t["effect"])}|[{pct(lo)}, {pct(hi)}]|{x["diagnostic_p"]:.4f}|'
                         f'{h}|{pct(t["power"])}|{pct(t["actual"])}|{t["crisis_wins"]}|{pct(t["minimum_leave_one_out"])}|')
        rand = r["random"]
        lines.extend(["","### 共同错位","",
            f'所有 {rand["all_offsets"]} 个非零偏移用于未投影对照。配平后可行 {rand["eligible"]} 个，'
            f'999 次抽样中有 {rand["unique"]} 个不同偏移。各列为达到或超过原差值的次数。',"",
            "|组|对照|分母|年化差|回撤减少|同时达到|","|---|---|---:|---:|---:|---:|"])
        for tag,n in [("unmatched",rand["all_offsets"]),("matched",rand["draws"])]:
            for k,t in rand[tag].items():
                lines.append(f'|{tag}|{k}|{n}|{t["ge_return"]}|{t["ge_dd"]}|{t["ge_both"]}|')

        main = diag[l]["main"]
        lines += ["","### 新警报与事件","",
                  "提前数表示首日前 1–10 个市场日出现新警报的事件数。同日、事后均只计没有更早新警报的事件。"
                  "在防指首日开盘前目标已不高于 75%。末列为 869 种平移中提前覆盖不低且误报不高的次数。","",
                  "|臂|警报|提前|至少两日|中位提前日|在防|同日|事后|误报|待定|平移|",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for k,t in main["warning"].items():
            lines.append("|"+k+"|"+"|".join(str(t[f]) for f in
                "alarms early lead2 median active same_day_only after_only false pending joint".split())+"|")
        lines += ["","下表提前量以决定日至冲击首日的市场日数表示，空白表示没有提前新警报。"
                  "各差值格为配平收益差 / 回撤减少，短窗口年化差只能在同一时间段比较。","",
                  "|起止|P 提前|H 提前|E 提前|P 在防|P 对 F|P 对 U|T 对 P|S 对 P|去该段 P 对 F|",
                  "|---|---:|---:|---:|---|---:|---:|---:|---:|---:|"]
        for j,e in enumerate(r["crisis"]["events"]):
            a = [main["warning"][k]["events"][j] for k in ("P","H","E")]
            fields = [str(t["lead"] or "") for t in a]+["是" if a[0]["open_cut"] else "否"]
            fields += [pair(e["whole"],k) for k in ("P_vs_F","P_vs_U","T_vs_P","S_vs_P")]
            lines.append("|"+e["start"]+" 至 "+e["end"]+"|"+"|".join(fields)+"|"+pair(e["drop"],"P_vs_F")+"|")
        lines += ["","### 分组归因","",
                  "每格为年化差 / 回撤减少。drop 为去该组，drop_i 为去共同键最多的首个日期。","",
                  "|组|"+"|".join(BASE)+"|","|---|"+"---:|"*len(BASE)]
        groups = dict(events=r["crisis"]["pooled"],outside=r["crisis"]["normal"],**r["groups"]["differences"])
        for key,x in groups.items():
            lines.append("|"+key+"|"+"|".join(pair(x,k) for k in BASE)+"|")
        for name,tag in [("20 股","main"),("牧原","muyuan")]:
            lines += ["","### "+name+"盈亏分解","",
                      "单位元。净差等于下跌日毛差减上涨损失加其他毛差，再减佣税差及滑点差。"
                      "最后两列为上涨损失子集，可重叠。负成本代表节省。","",
                      "|bp|比较|下跌日毛差|上涨损失|其他毛差|佣税差|滑点差|净差|首冲后五日|恢复后五日|",
                      "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
            for s in ("2","7"):
                for key,t in diag[l][tag][s].items():
                    lines.append("|"+s+"|"+key+"|"+"|".join(f"{t[f]:.2f}" for f in
                        "down lost other fees impact net after_shock after_release".split())+"|")
        for label,tag in [("20 股","replay"),("牧原","muyuan")]:
            lines.extend(["","### "+label+"分账","",
                "净收益为累计值。费用含佣税和滑点，单位元。成交倍数为双边名义额累计绝对值除以初始资本。","",
                "|滑点 bp|臂|整手净收益|回撤|波动|平均仓位|成交倍数|成本|配平净收益 / 回撤|等费未投影净收益 / 回撤|",
                "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
            for s,book in r[tag].items():
                for k in NAMES:
                    t = book["actual"][k]
                    cells = []
                    for variant in ("matched","unmatched"):
                        if k in ARMS:
                            v = book[variant][k]
                            cells.append(pct(v["net"])+" / "+pct(v["dd"]))
                        else:
                            cells.append("—")
                    lines.append(f'|{s}|{k}|{pct(t["net"])}|{pct(t["dd"])}|{pct(t["vol"])}|{pct(t["exposure"])}|'
                                 f'{t["turnover"]:.3f}|{t["fees"]+t["impact"]:.2f}|'+"|".join(cells)+"|")
        lines.append("")
    return "\n".join(lines)


def write(p,data):
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8",newline="\n")



def export(ev,out):
    cross = verify(ev,out)
    data = {k:read(out/(k+".json")) for k in ("results","diagnostics","power","genesis")}
    data["crosscheck"] = cross
    content = tables(data["results"],data["diagnostics"])
    REPORT.mkdir(exist_ok=True)
    for k,x in data.items():
        p = REPORT/(k+".json")
        assert not p.exists() or read(p)==x
        write(p,x)
    (REPORT.parent/"tables.md").write_text(content,encoding="utf8",newline="\n")
    write(REPORT/"manifest.json",dict(registration="f9b94e17add9b155e951af63daf2ce805ae28249",
        status="DRAFT_NOT_LOCKED",T_lock=None,natural_oos=0,inputs=read(out/"inputs.lock"),
        private=read(out/"score.lock"),diagnostics=digest(out/"diagnostics.json"),
        bridge=digest(PREV.parent/"bridge.json"),stamp=STAMP,
        public={p.name:digest(p) for p in REPORT.glob("*.json") if p.name!="manifest.json"},
        methods={p.name:digest(p) for p in PROTOCOL.parent.iterdir() if p.suffix in (".py",".md")}))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    export(*map(Path,sys.argv[1:]))

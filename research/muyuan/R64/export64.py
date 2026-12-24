"""One-way export of report aggregates and file digests, never raw panels or private credentials."""
import json
import sys
from pathlib import Path
from signals64 import ARMS,NAMES,BASE,LAYERS,PROTOCOL,read,digest
from verify64 import REPORT,verify


def pct(x):
    return f"{100*x:.3f}"


def pair(x,k):
    return pct(x["J_vs_"+k+"_return"])+" / "+pct(x["J_vs_"+k+"_dd"])


def tables(results,check):
    lines = ["# R64 逐项结果","",
             "比例为 %，差值为百分点。收益差为日均净收益差乘 242，回撤减少取对照幅度减联合幅度，均以正为佳。"
             "每个主比较为联合 J 对该列对照。报告的 p 和区间为历史诊断。正式 p 占位 1，判定均为 INCONCLUSIVE。",""]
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
        lines.extend(["","### 独立事件","",
            "前置数为首日开盘前 J 目标低于 F 的股票数。首日收盘与全段净差采用整手 J 相对 F 的净值。"
            "其余各列为配平回撤减少。首日后按收益入账日筛选，剔除列用全期去掉该事件。","",
            "|起止|冲击日|前置数|首日收盘差|全段净差|对 F|首日后对 F|剔除后对 F|对 E|对 P|对 A|",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for e,a in zip(r["crisis"]["events"],check["diagnostics"][l]["onset"]):
            assert e["start"]==a["start"]
            comp = [e["whole"]["J_vs_F_dd"],e["after"]["J_vs_F_dd"],e["drop"]["J_vs_F_dd"]]
            comp += [e["whole"]["J_vs_"+k+"_dd"] for k in BASE[1:]]
            lines.append(f'|{e["start"]} 至 {e["end"]}|{e["shocks"]}|{e["below_F"]}|{pct(a["first_close_diff"])}|'
                         f'{pct(a["episode_net_diff"])}|'+"|".join(map(pct,comp))+"|")
        lines.extend(["","### 分组配平差值","",
            "每格为收益差 / 回撤减少。drop 表示剔除，drop_i 为去掉共同预测最多的首个日期。","",
            "|组|对 F|对 E|对 P|对 A|","|---|---:|---:|---:|---:|"])
        groups = dict(events=r["crisis"]["pooled"],outside=r["crisis"]["normal"],**r["groups"]["differences"])
        for key,x in groups.items():
            lines.append("|"+key+"|"+"|".join(pair(x,k) for k in BASE)+"|")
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


def export(ev,out,stamp):
    cross = verify(ev,out,stamp)
    results = read(out/"results.json")
    data = {name:read(out/(name+".json")) for name in ("power","genesis","results")}
    data.update(crosscheck=cross,bridge=read(out/"packet"/stamp/"audit.json"))
    content = tables(results,cross)
    REPORT.mkdir(exist_ok=True)
    for k,x in data.items():
        p = REPORT/(k+".json")
        assert not p.exists() or read(p)==x
        write(p,x)
    (REPORT.parent/"tables.md").write_text(content,encoding="utf8",newline="\n")
    write(REPORT/"manifest.json",dict(registration="eabf129677b65451bb71d7345d88f4e1def5db8e",
         status="DRAFT_NOT_LOCKED",T_lock=None,natural_oos=0,inputs=read(out/"inputs.lock"),
         private=read(out/"score.lock"),probe=read(out/"checks"/stamp/"check.lock"),
         raw=read(out/"raw"/stamp[:8]/"capture.lock")["files"],
         public={p.name:digest(p) for p in REPORT.glob("*.json") if p.name!="manifest.json"},
         methods={p.name:digest(p) for p in PROTOCOL.parent.iterdir() if p.suffix in (".py",".md")}))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    export(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])

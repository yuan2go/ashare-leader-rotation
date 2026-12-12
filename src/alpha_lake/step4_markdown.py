"""Readable mirrors of the sealed Step 4 statistics."""

from .step3b import CASES, CHARGES, POOLS
from .step4_output import publish


def pct(v):
    return "—" if v is None else f"{100*v:.2f}%"


def num(v):
    return "—" if v is None else f"{v:.3f}"


def table(header, rows):
    lines = [header, "|".join("---" for _ in header.split("|"))]
    lines.extend("|".join(map(str, row)) for row in rows)
    return "\n".join(f"|{line}|" for line in lines)


def annual(r):
    return [f"{pct(a['return'])} / {pct(a['max_drawdown'])}" for a in r["annual"]]


def stats(pool, name, case, r, test=None):
    return [pool, name, case, pct(r["gross_cagr"]), pct(r["cagr"]), pct(r["excess_cagr"]),
            pct(r["max_drawdown"]), num(r["sharpe"]), num(r["calmar"]), num(r["annualized_oneway_turnover"]),
            *([num(test["raw_p"]), num(test["holm_p"]), "通过" if test["test_pass"] else "未过"]
              if test else ["—"] * 3)]


def render(root, report):
    pools = report["pools"]
    promoted = report["promoted"]
    verdict = ("、".join(promoted) + " 达到样本内门槛，候选锁等待人工签批。" if promoted
               else "没有变体达到双池晋级门槛，未签发候选锁。")
    bench = pools[POOLS[0]]["benchmark"]
    head = "池|策略|场景|毛 CAGR|净 CAGR|超额 CAGR|最大回撤|Sharpe|Calmar|年单边换手 ×|原始 p|Holm p|主检验"
    checks = {"primary_positive": "主净收益", "stress_positive": "压力净收益", "holm": "主检验",
              "four_wins": "年度胜数", "top3_robust": "留三后超额"}
    main, gate, cap, attribution, costs, limits, years = [], [], [], [], [], [], []
    years.append(["共同基准", *annual(bench)])
    for pool, data in pools.items():
        for name, row in data["variants"].items():
            years.append([pool + " " + name, *annual(row["primary"])])
            for case in CASES:
                r = row[case]
                main.append(stats(pool, name, case, r, row if case == "primary" else None))
                delta = row["increment"][case]
                attribution.append([pool, name, row["increment_vs"], case, pct(delta["net_cagr_delta"]),
                                    num(delta["turnover_reduction"]), pct(delta["turnover_reduction_fraction"]),
                                    pct(delta["max_drawdown_delta"])])
                a = r["independent_audit"]
                limits.append([pool, name, case, a["sessions"], a["buys"], pct(float(a["max_weight_at_buy"])),
                               pct(float(a["max_event_weight_at_event_buy"])), r["events"]["max_slots"],
                               pct(float(a["max_close_weight"])), pct(r["events"]["max_close_weight"]),
                               a["single_close_over_10pct_days"], a["event_close_over_30pct_days"],
                               a["minimum_commission_extra_yuan"]])
            gate.append([pool, name, pct(row["mean_active"] * 242), len(row["winning_years"]),
                         "、".join(row["primary"]["top3_positive_contributors"]),
                         pct(row["without_top3"]["excess_cagr"]),
                         "、".join(checks[k] for k in row["failed"]) or "全部满足"])
        for name, row in [("3A B", data["baseline"]), *data["variants"].items()]:
            for case in CASES:
                r = row[case]
                drag = r["cost"]["cagr_drag"]
                costs.append([pool, name, case, num(r["annualized_oneway_turnover"]),
                              *[f"{drag[k]*100:.3f}" for k in CHARGES], f"{sum(drag.values())*100:.3f}",
                              *([f"{row['vs_step3a'][case]['cost_relief'][k]*100:.3f}" for k in CHARGES]
                                if name != "3A B" else ["—"] * 4)])
        for name, row in data["capacity"].items():
            cap.extend(stats(pool, name, case, row[case]) for case in CASES)

    decision = [verdict + " OOS 保持锁定。",
                f"2016-01-04 至 2022-12-30 共 1,703 个交易日。45 万元主账户共同使用无摩擦中证 500 与 1000 "
                f"滞后月末并集等权基准，基准 CAGR {pct(bench['cagr'])}，最大回撤 {pct(bench['max_drawdown'])}。",
                table("池|变体|日净差 ×242|胜年数 / 7|留出的正贡献前三|重放净超额 CAGR|未满足条件", gate),
                "主检验只看主场景日均净差正且联合 Holm p < 0.05。晋级还要求双池各自主、压力净 CAGR 为正，"
                "主场景至少四年胜出且排除前三贡献股并重新撮合后仍有正超额。两池重叠，假设源于同一历史样本。",
                "## 200 万元容量诊断",
                ("按晋级名单复算。" if promoted else "无人晋级。仅按预注册规则复算双池较低主超额最高的变体。")
                + " 独立按整手执行，不新增检验。没有估算大单冲击。",
                table(head, cap)]
    body = ["# Step 4 · 七年双池样本内研究", *decision, "## 六项主检验与压力对照",
            "按首日锚定的 20 会话块配对符号置换，999 次，种子 173，六项统一 Holm。压力使用原主场景信号带多延迟一个会话。"
            "主场景和压力每侧分别计 7 和 14 bp。超额 CAGR 为策略净值与基准的 CAGR 之差。",
            table(head, main), "## 主场景逐年净收益 / 年内最大回撤",
            table("账户|2016|2017|2018|2019|2020|2021|2022", years),
            "## 同池同场景增量", "回撤差为新减旧，正数表示回撤变浅。换手降幅为旧减新。",
            table("池|变体|对照|场景|净 CAGR 差|换手减少 ×|换手降幅|回撤差", attribution),
            "## 真实成交成本", "同路径逐日加回成本复合为毛 CAGR，再依次扣除四项费用。下表为 CAGR 百分点，节省相对同场景 3A B。",
            table("池|变体|场景|换手 ×|佣金|过户费|印花税|滑点|合计|省佣金|省过户|省税|省滑点", costs),
            "## 成交约束与独立复核", "开盘逐笔检查新仓权重。存量随价格漂移，收盘超限不强平。"
            "低消增量按逐笔实际佣金减去无最低收费时的按分佣金计算。总收益代理未单列个人红利税。",
            table("池|变体|场景|核对日|买入|买后单票峰值|事件买后合计峰值|事件最多槽|收盘单票峰值|收盘事件峰值|单票超限日|事件超限日|低消增量元", limits)]
    for pool, data in pools.items():
        court = data["court"]
        names = court["correlation_factors"]
        factors = court["summary"]
        body.extend([f"## {pool} · 10 日因子法庭",
                     "按信号年归属，t+1 至 t+11 复权开盘。五分位相对当日可计算标签样本均值，乘 242/10。"
                     "各单因子使用各自有效样本，两式使用各自完整样本。只作诊断。",
                     table("因子|有效日|Rank IC|ICIR|HAC(9) t|Q1|Q2|Q3|Q4|Q5",
                           [[k, f["ic_sessions"], num(f["mean_rank_ic"]), num(f["icir"]), num(f["hac_t"]),
                             *map(pct, f["annualized_quintile_excess"])] for k, f in factors.items()]),
                     table("信号年 IC|2016|2017|2018|2019|2020|2021|2022",
                           [[k, *[num(a["mean_rank_ic"]) for a in f["annual_ic"].values()]] for k, f in factors.items()]),
                     "日截面 Spearman 相关均值",
                     table("因子|" + "|".join(names), [[k, *map(num, values)]
                           for k, values in zip(names, court["mean_rank_correlation"])]),
                     f"[逐日因子证据]({pool}/factor_court_10d.json)"])
    body.extend(["## 证据与范围", f"[预注册](../../docs/step4_preregistration.md) · 提交 `{report['preregistration']}`",
                 f"清单 `{report['snapshot_id']}`，共 {report['verified_partitions']} 个分区文件。"
                 f"双池共载入 {report['bars']:,} 行行情。市场 HTTP 请求 0。"
                 "各池信号带、逐日账本、费用、拒单、转账与留出重放均可按 [机器报告](report.json) 中的 SHA-256 复核。"])
    for filename, sections in (("report.md", body), ("findings.md", ["# Step 4 · 晋级裁决", *decision,
                               "## 主场景和压力结果", table(head, main), "[完整研究报告](report.md)"])):
        publish(root / filename, ("\n\n".join(sections) + "\n").encode("utf-8"))

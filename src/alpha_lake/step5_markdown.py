"""Readable Step 5B results from a single sealed report, with no trading logic."""

from .step3b import CASES, CHARGES, POOLS
from .step4_markdown import annual, num, pct, stats, table
from .step4_output import publish
from .step5 import COMBINED, PV_ONLY, VARIANTS


def pp(x):
    return "—" if x is None else f"{100*x:+.2f}"


def curve(name, summary):
    m = summary["monotonicity"]
    return [name, summary["ic_sessions"], f"{summary['mean_rank_ic']:.5f}", num(summary["icir"]),
            num(summary["hac_t"]), *map(pct, summary["annualized_quintile_excess"]),
            str(m["up_steps"]) + "/4", pp(m["q5_minus_q4"]), pp(m["q5_minus_q1"])]


def render(root, report):
    pools = report["pools"]
    promoted = report["promoted"]
    verdict = ("、".join(promoted) + " 满足全部门槛，候选锁等待人工签批。" if promoted
               else "无变体满足双池全部门槛，未签发候选锁。")
    bench = pools[POOLS[0]]["benchmark"]
    head = "池|变体|场景|毛 CAGR|净 CAGR|超额 CAGR|最大回撤|Sharpe|Calmar|年单边换手 ×|原始 p|Holm p|主检验"
    checks = {"primary_positive": "主净收益", "stress_positive": "压力净收益", "holm": "主检验",
              "four_wins": "年度胜数", "top3_robust": "留三后超额"}
    main, gates, costs, controls, capacity, screening, accounts = [], [], [], [], [], [], []
    years = [["共同基准", *annual(bench)]]
    points, court_tables = [], []
    for pool in POOLS:
        data = pools[pool]
        n = data["coverage"]
        screening.append([pool, *[f"{n[k]:,}" for k in ("base", "hot", "volatile", "hot_and_volatile", "bad_pe",
                          "missing_risk", "healthy", "no_report", "stale", *VARIANTS)]])
        factors = data["court"]["summary"]
        combined = factors[COMBINED]["monotonicity"]
        row = data["variants"][COMBINED]
        points.append(f"- {pool} 的联合式有 {combined['up_steps']}/4 个分位上升，"
                      f"Q5 与 Q4 之差为 {pp(combined['q5_minus_q4'])} 个百分点。"
                      f"主场景净 CAGR {pct(row['primary']['cagr'])}，压力 {pct(row['stress']['cagr'])}。"
                      f"相对纯 PV 的主场景净 CAGR 变化 {pp(row['versus'][PV_ONLY]['primary']['net_cagr_delta'])} 个百分点。")
        for name in VARIANTS:
            row = data["variants"][name]
            years.append([pool + " " + name, *annual(row["primary"])])
            gates.append([pool, name, pct(row["mean_active"] * 242), len(row["winning_years"]),
                          "、".join(row["primary"]["top3_positive_contributors"]),
                          pct(row["without_top3"]["excess_cagr"]),
                          "、".join(checks[k] for k in row["failed"]) or "通过"])
            for case in CASES:
                r = row[case]
                main.append(stats(pool, name, case, r, row if case == "primary" else None))
                drag, amounts = r["cost"]["cagr_drag"], r["cost"]["cost_yuan"]
                costs.append([pool, name, case, num(r["annualized_oneway_turnover"]),
                              *[f"{drag[k]*100:.3f}" for k in CHARGES], f"{sum(drag.values())*100:.3f}",
                              f"{sum(map(float, amounts.values())):,.2f}"])
                a = r["independent_audit"]
                accounts.append([pool, name, case, a["sessions"], r["fills"], pct(float(a["max_weight_at_buy"])),
                                 pct(float(a["max_close_weight"])), a["single_close_over_10pct_days"],
                                 a["minimum_commission_extra_yuan"]])
                for control, pair in row["versus"].items():
                    d = pair[case]
                    controls.append([pool, name, control, case, pp(d["net_cagr_delta"]), pp(d["max_drawdown_delta"]),
                                     num(d["turnover_reduction"]), pct(d["turnover_reduction_fraction"]),
                                     pp(sum(d["cost_relief"].values()))])
        for name, row in data["capacity"].items():
            capacity.extend(stats(pool, name, case, row[case]) for case in CASES)
        names = data["court"]["correlation_factors"]
        court_tables.extend([f"### {pool}",
            table("因子|IC 日数|Rank IC|ICIR|HAC t|Q1|Q2|Q3|Q4|Q5|上升步数|Q5−Q4 pp|Q5−Q1 pp",
                  [curve(k, factors[k]) for k in names]),
            table("信号年 Rank IC|2016|2017|2018|2019|2020|2021|2022",
                  [[k, *[num(factors[k]["annual_ic"][str(y)]["mean_rank_ic"]) for y in range(2016, 2023)]]
                   for k in names]),
            "日截面 Spearman 秩相关均值",
            table("因子|" + "|".join(names), [[k, *map(num, values)]
                  for k, values in zip(names, data["court"]["mean_rank_correlation"], strict=True)])])
    intro = [verdict + "样本外仍锁定。",
             f"两池共用 2016-01-04 至 2022-12-30 的 1,703 个交易日。无摩擦中证 500 与 1000 滞后月末并集"
             f"等权基准 CAGR {pct(bench['cagr'])}，最大回撤 {pct(bench['max_drawdown'])}。",
             "\n".join(points),
             "## 六项主检验与压力对照",
             "45 万元，主场景每侧 7 bp。压力场景每侧 14 bp，原主信号带多延迟一会话。"
             "主场景与基准的日均收益差须为正，首日锚定 20 会话块单侧配对符号置换 999 次，种子 173，"
             "六项联合 Holm p < 0.05。压力不另作检验。",
             table(head, main), "## 逐池晋级条件",
             table("池|变体|日均净差 ×242|胜年数 / 7|正贡献前三|排除后重放超额 CAGR|未满足条件", gates),
             "同一变体须双池各自主、压力净 CAGR 为正，主检验通过，至少四年净收益超过基准，"
             "剔除前三正贡献股并重新撮合后超额 CAGR 仍正。样本来自先前研究，双池有重叠。",
             "## 200 万元容量诊断",
             ("复算全部晋级者。" if promoted else "无人晋级，仅按预注册规则复算双池较低主场景超额最高的变体。")
             + "独立按整手执行，未加入额外市场冲击模型，不新增主检验。", table(head, capacity)]
    body = ["# Step 5B · 双池过滤与右尾排序研究", *intro,
            "## 主场景逐年净收益 / 年内最大回撤", table("账户|2016|2017|2018|2019|2020|2021|2022", years),
            "## 每日过滤和排名覆盖",
            "单位为证券日。排雷项并列计算，有重叠。无财报、过期及三式排名数均以健康池为起点。",
            table("池|基础|过热|高波|两者重合|PE 无效|风险缺值|健康池|无财报|过期|纯 PV|纯财报|联合", screening),
            "## 健康池 10 日因子法庭",
            "原始因子与标准化策略分数分别列示。各自按 t+1 至 t+11 有效复权开盘标签取日截面 IC，"
            "ICIR 为日均除以样本标准差，HAC 使用 9 阶 Bartlett 权重。五组相对当日有效样本均值的超额乘 242/10。"
            "四个相邻差全部严格为正才算单调。单因子与组合的有效样本可能不同。",
            *court_tables, "## 成本分解", "按模拟成交逐日加回成本复合为毛 CAGR，再依次扣费。拖累为 CAGR 百分点。",
            table("池|变体|场景|换手 ×|佣金|过户费|印花税|滑点|总拖累|全期成本元", costs),
            "## 同池同场景对照", "净 CAGR 和回撤为新减旧，正回撤差表示回撤变浅。换手和成本节省为旧减新。"
            "对照同时改变了多个筛选与排序条件，无法单独识别某一项过滤的作用。",
            table("池|变体|对照|场景|净 CAGR 差 pp|回撤差 pp|换手减少 ×|换手降幅|成本节省 pp", controls),
            "## 独立账本复核", "单票上限按买后检查，收盘漂移不强平。低消增量为最低佣金造成的额外成本。",
            table("池|变体|场景|核对日|成交笔数|买后峰值|收盘峰值|收盘超限日|低消增量元", accounts),
            "## 可追溯范围", f"[预注册](../../docs/step5_preregistration.md) · `{report['preregistration']}`",
            f"行情清单 `{report['market_snapshot_id']}`，{report['bars']:,} 行。"
            f"财报清单 `{report['financial_snapshot_id']}`，{report['financial_versions']:,} 个版本。"
            "只消费当日已可见的公告，同日冲突字段置空，最新季超过 200 天失效。不能排除供应商未留下版本记录的改值。",
            "[逐日标签及过滤计数](factor_court_10d.json) · [机器结果与账本哈希](report.json)"]
    for name, sections in (("report.md", body), ("findings.md", ["# Step 5B · 晋级裁决", *intro,
                           "[完整分析](report.md) · [机器报告](report.json)"])):
        publish(root / name, ("\n\n".join(sections) + "\n").encode("utf-8"))

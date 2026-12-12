"""Render the final IS verdict and comparison tables from the signed JSON."""

from .step3b import CASES, CHARGES, POOLS
from .step4_markdown import annual, num, pct, table
from .step4_output import publish
from .step5_markdown import curve, pp
from .step6 import CORE, FACTORS, prev
from .step6_court import SUBSETS


def render(root, report):
    pools = report["pools"]
    benchmark = pools[POOLS[0]]["benchmark"]
    verdict = ("双池全部过关，已签发候选锁，等待人工签批。" if report["promoted"]
               else "未满足双池全部门槛，未签发候选锁。")
    checks = {"primary_positive": "主净 CAGR", "stress_positive": "压力净 CAGR", "primary_test": "主检验",
              "four_wins": "年度胜数", "top3_robust": "留三后超额"}
    conclusion = verdict + "2016–2022 IS 架构迭代正式收官，不再在同一段样本上反复试错。OOS 继续封存。"
    main, gates, costs, controls, screens, notes, tables, omissions = [], [], [], [], [], [], [], []
    years = [["共同基准", *annual(benchmark)]]
    for pool in POOLS:
        data = pools[pool]
        row = data["main"]
        years.append([pool, *annual(row["primary"])])
        omit = row["without_top3"]
        gates.append([pool, f"{row['mean_active'] * 10000:.3f}", len(row["winning_years"]),
                      "、".join(map(str, row["winning_years"])) or "—", pct(omit["excess_cagr"]),
                      "、".join(checks[k] for k in row["failed"]) or "全部通过"])
        omissions.append([pool, "、".join(row["primary"]["top3_positive_contributors"]),
                          pct(omit["gross_cagr"]), pct(omit["cagr"]), pct(omit["excess_cagr"]),
                          pct(omit["max_drawdown"]), num(omit["annualized_oneway_turnover"])])
        for size in ("main", "capacity"):
            sample = data[size]
            for case in CASES:
                r = sample[case]
                test = size == "main" and case == "primary"
                main.append([pool, sample["capital"] // 10000, case, pct(r["gross_cagr"]), pct(r["cagr"]),
                             pct(r["excess_cagr"]), pct(r["tracking_error"]), num(r["information_ratio"]),
                             pct(r["max_drawdown"]), num(r["sharpe"]), num(r["calmar"]),
                             num(r["annualized_oneway_turnover"]),
                             *([num(row["raw_p"]), num(row["holm_p"]), "通过" if row["test_pass"] else "未过"]
                               if test else ["—", "—", "诊断"])])
                a = r["independent_audit"]
                orders = r["cost"]["buy_attempts"]
                costs.append([pool, sample["capital"] // 10000, case, r["fills"], r["max_open_slots"],
                              pct(a["mean_cash_fraction"]), *[num(100 * r["cost"]["cagr_drag"][k]) for k in CHARGES],
                              num(100 * r["cagr_drag"]), a["minimum_commission_extra_yuan"],
                              orders.get("weight_cap", 0), orders.get("cash_or_lot", 0),
                              a["lot_above_slot"], a["insufficient_cash_only"]])
        for case in CASES:
            for name in (prev.COMBINED, prev.FUND_ONLY, CORE):
                c = data["comparison"][case][name]
                d = c.get("s6_minus_previous", {})
                controls.append([pool, case, name, pct(c["net_cagr"]), pct(c["tracking_error"]), num(c["ir"]),
                                 pct(c["max_drawdown"]), num(c["turnover"]), num(100 * c["total_drag"]),
                                 c["extra_commission"], c["weight_cap"], c["cash_or_lot"],
                                 pp(-d["tracking_error"]) if d else "—"])
        court = data["court"]
        n, summary = court["coverage"], court["summary"]
        screens.append([pool, *[f"{n[k]:,}" for k in ("base", "hot", "volatile", "bad_pe", "expensive",
                         "excluded", "healthy")], pct(n["retention"]), f"{n[CORE]:,}", n["guard_days"],
                         n["first_rotation"]])
        m = summary[CORE]["monotonicity"]
        delta = data["comparison"]["primary"][prev.COMBINED]["s6_minus_previous"]
        notes.append(f"- {pool} 主场景净 CAGR {pct(row['primary']['cagr'])}，压力 {pct(row['stress']['cagr'])}，"
                     f"Holm p 为 {num(row['holm_p'])}。相对 S5_PV_FUND，TE 变化 {pp(delta['tracking_error'])} "
                     f"个百分点，总成本拖累变化 {pp(delta['total_drag'])} 个百分点。"
                     f"合成分位上升 {m['up_steps']}/4 步，Q5 减 Q4 为 {pp(m['q5_minus_q4'])} 个百分点，"
                     f"双核平均秩相关为 {num(court['mean_rank_correlation'][0][1])}。")
        tables.extend([f"### {pool}",
                       table("因子|IC 日数|Rank IC|ICIR|HAC t|Q1|Q2|Q3|Q4|Q5|上升步数|Q5−Q4 pp|Q5−Q1 pp",
                             [curve(k, summary[k]) for k in FACTORS]),
                       table("年度 Rank IC|2016|2017|2018|2019|2020|2021|2022",
                             [[k, *[f"{v['mean_rank_ic']:.5f}" if v["mean_rank_ic"] is not None else "—"
                               for v in summary[k]["annual_ic"].values()]] for k in FACTORS]),
                       "日截面 Spearman 秩相关均值",
                       table("因子|" + "|".join(FACTORS), [[k, *[f"{v:.5f}" for v in values]]
                             for k, values in zip(FACTORS, court["mean_rank_correlation"], strict=True)])])
    header = [conclusion, "两池共用 2016-01-04 至 2022-12-30 的 1,703 个会话。"
              f"无摩擦中证 500 与 1000 滞后月末并集等权基准 CAGR {pct(benchmark['cagr'])}，"
              f"最大回撤 {pct(benchmark['max_drawdown'])}。", "\n".join(notes),
              "## 主检验、压力与独立容量重放",
              "45 万元 primary 每侧 7 bp，stress 每侧 14 bp 且对应主信号延迟一会话。200 万元从空仓独立重放，"
              "仅衡量整手、佣金与资金约束，不含新增冲击模型。TE 为全期主动收益样本标准差乘 √242。"
              "超额 CAGR 为净 CAGR 减基准 CAGR。换手按 242 会话单边年化。",
              table("池|万元|场景|毛 CAGR|净 CAGR|超额 CAGR|TE|IR|MaxDD|Sharpe|Calmar|换手 ×|原始 p|Holm p|主检验", main),
              "## 双池门槛",
              "仅 45 万元主场景两项检验。全日历日均差须为正，20 会话首日锚定配对块符号置换 999 次，"
              "种子 173，联合 Holm p < 0.05。双池还须主、压力净 CAGR 均正，至少 4/7 年跑赢，"
              "排除正贡献前三后超额 CAGR 仍正。双池存在重叠，校正未覆盖历次 IS 探索。",
              table("池|日均差 bp|胜年数|胜年|留三后超额 CAGR|未满足条件", gates)]
    coverage = [pools[k]["court"]["coverage"] for k in POOLS]
    details = ["## 45 万元主场景逐年净收益 / 年内最大回撤",
               table("账户|2016|2017|2018|2019|2020|2021|2022", years),
               "## 剔除前三正贡献股后的独立重放",
               "以全期贡献选取，属于事后敏感性。固定原分数，排除后重算名次、缓冲与交易。",
               table("池|剔除代码|毛 CAGR|净 CAGR|超额 CAGR|MaxDD|换手 ×", omissions),
               "## 四项并行过滤",
               "均为证券日。过热和高波各含对应指标缺失。完整数在截面守卫前统计。",
               table("池|基础|过热|高波|亏损或无效 PE|高估值|并集|健康|保留率|完整|N<40 日数|首次轮换信号", screens),
               table("池|收益有效|收益缺失|波动有效|波动缺失|正 PE",
                     [[k, *[n[f] for f in ("ret_valid", "missing_ret", "ivol_valid", "missing_ivol", "positive_pe")]]
                      for k, n in zip(POOLS, coverage, strict=True)]),
               "hot 为过热，volatile 为高波，bad_pe 为非正或无效 PE，expensive 为高估值。"
               "交集允许同时命中其他项，独占仅命中所列项。",
               table("命中项|指数交集|规则交集|指数独占|规则独占",
                     [[name, *[n[name] for n in coverage], *[n["only_" + name] for n in coverage]]
                      for _, name in SUBSETS]),
               "## 健康池 20 日因子诊断",
               "使用 t+1 至 t+21 复权开盘。ICIR 为日均 IC 除以样本标准差，HAC t 用 19 阶 Bartlett 权重。"
               "Q1–Q5 为各日组均减有效配对总体均值后跨日平均乘 242/20。严格单调须 4/4 步上升。", *tables,
               "## 成本与执行",
               "逐日按实际成交加回费用复合算毛 CAGR。各项拖累及合计单位为百分点。低消增量已计入佣金。"
               "现金比为含预热的日均比例，拒单按买入尝试计。末两列拆分 cash_or_lot。",
               table("池|万元|场景|成交|峰值槽数|现金比|佣金|过户|印花|滑点|合计|低消增量元|weight_cap|cash_or_lot|槽窄|仅缺现金", costs),
               "## Step 5B 至 Step 6 架构对照",
               "45 万元，同一池、场景与基准。TE 降幅为旧值减新值。多项规则一起变化，只能解释整体差异。",
               table("池|场景|策略|净 CAGR|TE|IR|MaxDD|换手 ×|总拖累 pp|低消增量元|weight_cap|cash_or_lot|TE 降幅 pp", controls),
               "## 证据链",
               "各池保留两档资金的主信号带、主压力逐日账本及留三信号带和账本。独立重建每笔成交与每天现金、"
               "持股数量、估值、轮换组及全期贡献。详见 report.json、factor_court_20d.json 及各池文件。",
               table("身份|值", [[k, report[k]] for k in ("preregistration", "protocol_sha256", "research_identity",
                     "market_snapshot_id", "financial_snapshot_id", "benchmark_sha256", "step3_archive_sha256",
                     "step4_archive_sha256", "step5_report_sha256", "step5_archive_sha256", "court_sha256")])]
    for file, text in (("findings", ["# Step 6 · IS 收官裁决", *header]),
                       ("report", ["# Step 6 · 40 槽统一账户与 PV、ΔROE 双核", *header, *details])):
        publish(root / (file + ".md"), ("\n\n".join(text) + "\n").encode("utf-8"))

"""Render the two fixed IS attribution tables from the machine-readable report."""

from .step3b import CASES, CHARGES, b
from .step3b_attribution import BRIDGE, EXPOSURES, STAGES

LABELS = {"index_proxy": "指数代理池", "rule_pool": "规则中小盘池"}
EVENTS = ("业绩预告", "业绩快报", "正式财报")


def pct(value):
    return "—" if value is None else f"{value:.2%}"


def yuan(value):
    return f"{value:,.2f}"


def table(lines, headers, rows):
    for row in (headers, ["---"] * len(headers), *rows):
        lines.append("| " + " | ".join(map(str, row)) + " |")
    lines.append("")


def track_b(lines, report):
    chain = report["bridge"]
    lines += ["### Track B · 从排序到实际持仓", "",
              "使用信号后第一至第六个交易日的动态复权开盘收益。分组超额相对同日有效样本，按 242/5 年化。", ""]
    rows = []
    for name in (*b.FACTORS, b.COMPOSITE):
        f = report["factors"][name]
        q = f["annualized_quintile_excess"]
        rows.append((name, f["ic_sessions"], f"{f['mean_rank_ic']:.4f}", f"{f['icir']:.3f}", f"{f['hac_t']:.2f}",
                     *map(pct, q), pct(q[-1] - q[0])))
    table(lines, ("因子", "天数", "Rank IC", "ICIR", "HAC t", "Q1", "Q2", "Q3", "Q4", "Q5", "Q5−Q1"), rows)
    lines += [f"下表在 {chain['windows']} 次已成熟轮换中匹配 {chain['matched']} 次，"
              "统一按五日绝对收益均值乘以 242/5。Q5−Q1 含低分组的反向贡献。账户只做多，"
              "比较起点为合成因子有效样本的绝对收益。", ""]
    labels = ("全体有效样本等权", "Q5 等权", "原始前 4 名等权", "轮换目标等权（有标签）",
              "目标按 4 槽分配", "实际持有的目标按 4 槽分配", "实际开盘权重的可观测目标", "到期子仓实际五日毛收益")
    table(lines, ("环节", "算术年化", "较上一步变化（百分点）"), [
        (title, pct(chain["levels"][k]), f"{100*chain['step_changes'][k]:+.2f}" if k in chain["step_changes"] else "—")
        for k, title in zip(BRIDGE, labels)])
    parts = chain["held_components"]
    rounding = parts["labeled"] - chain["levels"]["funded_weighted"]
    lines += [f"从可观测目标到实际子仓，缺失五日标签的在手目标贡献 {100*parts['unlabeled']:+.3f} 个百分点，"
              f"目标外旧仓贡献 {100*parts['legacy']:+.3f} 个百分点，"
              f"可观测目标的估值舍入差 {100*rounding:+.5f} 个百分点。"
              "按股数及复权因子计算开盘市值，期间退出按实际卖出前市值或退市结算款计入。", ""]
    orders = report["track_b"]["primary"]["buy_attempts"]
    lines += [
        f"前 4 名缺失 {chain['missing_top4']} 个标签。经过持仓缓冲与跨子仓去重，"
        f"实际目标平均排名 {chain['mean_rank']:.2f}，原始前 4 名占 {pct(chain['top4_share'])}。"
        f"目标缺失标签 {chain['missing_labels']} 个，未持有目标 {chain['unfunded']} 个，"
        f"目标外旧仓 {chain['legacy_positions']} 个。按轮换中的股票次数计，各项可能重叠。"
        f"轮换后子仓平均现金占比 {pct(chain['mean_sleeve_cash'])}。", "",
        "前 4 名只用于解释集中度，未据此回测新策略。等权步骤仅使用可观测股票。按槽步骤将无可观测贡献的槽位留空，"
        "不补价格。实际权重按轮换开盘成交后的子仓权益计算。末步按下次轮换前的开盘估值计入旧仓、期间退出、"
        "缺失标签对应的实际估值及舍入差，并加回两次轮换之间的费用。这是顺序分解，各步不能单独解释为因果效应。", "",
        "七年主场景买入尝试按状态计数，" + "，".join(f"`{k}` {v}" for k, v in sorted(orders.items())) + "。", "",
        "### Track B · 逐日组合与成本", "",
        "账户 CAGR 含预热、五个子仓的资金差异、空余现金和期末估值。五日重叠窗口的算术年化与账户复合年化分开报告。"
        "按实际成交逐日加回所有成本求毛 CAGR，再依次扣除佣金、过户、印花税、滑点，拖累单位为年化百分点。"
        "压力场景额外延迟一日，交易路径会改变。", ""]
    primary = report["track_b"]["primary"]
    lines += [f"45 万元主账户逐日毛收益按 242 日算术年化为 {pct(primary['gross_arithmetic'])}，"
              f"年化波动为 {pct(primary['gross_volatility'])}，按自然日复合为 {pct(primary['gross_cagr'])}。"
              "子仓与账户的差额含权重、计量窗口和现金占用。算术与复合年化的差额含收益路径和年化口径差异。", ""]
    rows = []
    for name, title in (("track_b", "45 万"), ("track_b_capacity", "200 万")):
        for case in CASES:
            c = report[name][case]
            rows.append((title, case, c["trade_count"], f"{c['annual_turnover']:.2f}", pct(c["gross_cagr"]),
                         *(f"{100*c['cagr_drag'][key]:.3f}" for key in CHARGES), pct(c["net_cagr"]),
                         yuan(sum(c["cost_yuan"].values()))))
    table(lines, ("资金", "场景", "成交笔数", "年单边换手倍数", "毛 CAGR", "佣金", "过户", "印花", "滑点",
                  "净 CAGR", "累计成本（元）"), rows)
    lines += ["下表五日窗口按信号年分组，允许在样本内跨年。账户按损益发生年计量。", ""]
    rows = []
    for year, a in report["track_b"]["primary"]["annual"].items():
        levels = a["bridge"]["levels"]
        rows.append((year, *(pct(levels[k]) for k in ("q5", "top4", "selected", "sleeve_gross")),
                     pct(a["gross"]), pct(a["net"])))
    table(lines, ("年份", "Q5", "前 4", "目标", "子仓毛", "账户毛收益", "账户净收益"), rows)


def track_c(lines, report):
    lines += ["### C2 · 收益集中度与事件损益", "",
              "以各年正对数收益之和为分母，计算表现最好的两个年份占比。其余五年取年度收益的几何均值，"
              "只描述集中度。事件类型由首发公告 ID、修订号及首个可交易日确认。C2 用反应日价格和成交额筛选。", ""]
    for case, c in report.items():
        lines += [f"**{case}** 的最佳两年为 {'、'.join(c['best_two'])}，占正对数收益 {pct(c['share_positive_log_returns'])}，"
                  f"其余年份几何均值 {pct(c['other_years_geometric_mean'])}。"
                  f"前三只正贡献股票占全部正贡献 {pct(c['top3_positive_share'])}。", ""]
    rows = []
    for y, a in report["primary"]["annual"].items():
        rows.append((y, pct(a["return"]), pct(report["stress"]["annual"][y]["return"]), pct(a["max_drawdown"]),
                     pct(a["benchmark_return"]), pct(a["risk"]["invested"]), f"{a['risk']['beta']:.3f}",
                     *(yuan(a["net_by_stage_yuan"][k]) for k in STAGES), yuan(a["pnl_yuan"])))
    table(lines, ("年份", "主收益", "压力收益", "主回撤", "基准", "平均仓位", "Beta", *EVENTS, "净损益（元）"), rows)
    lines += ["损益归到实际发生日，跨年仓位按收盘市值拆分。除压力收益外均为主场景。"
              "下表按买入事件追踪至退出或期末，胜率只用已平仓交易。信号与买入之差含槽位、重复持仓及开盘约束。", ""]
    rows = []
    for case, c in report.items():
        for name, key in zip(EVENTS, STAGES):
            s = c["sources"][key]
            rows.append((case, name, s["signals"], s["buys"], s["closed"], pct(s["win_rate"]),
                         yuan(s["gross_yuan"]), yuan(s["cost_yuan"]), yuan(s["net_yuan"])))
    table(lines, ("场景", "首发来源", "信号", "买入", "平仓", "胜率", "毛损益（元）", "成本（元）", "净损益（元）"), rows)
    lines += ["### C2 · 风险暴露", "",
              "两池使用同一指数等权基准。Beta 为日净收益与基准的协方差除以基准方差。"
              "超额拆为前收现金权重乘负基准收益，以及组合净收益减去前收股票权重乘基准收益。"
              "两者均按日均值乘以 242，余项包括选股、行业、日内调仓和成本。尾部为最差 5% 交易日的平均净收益。", ""]
    rows = []
    for case, c in report.items():
        r = c["risk"]
        rows.append((case, pct(r["invested"]), r["cash_only_days"], f"{r['beta']:.3f}", f"{r['correlation']:.3f}",
                     *(pct(r[k]) for k in ("annual_volatility", "mean_worst_5pct", "arithmetic_excess", "cash_effect", "residual"))))
    table(lines, ("场景", "均仓", "前收空仓日", "Beta", "相关", "年化波动", "尾部日均", "算术超额", "现金效应", "余项"), rows)
    lines += ["按每次实际买入等权，在反应日的原机会池内取升序百分位。总市值取反应日收盘，"
              "20 日成交额均值、波动和动量截至前一交易日。每项按百分位 50% 划分上下半区，"
              "损益为对应交易累计净额，受交易次数影响。四个维度分别覆盖相同交易，不相加。无行业分类数据。", ""]
    rows = []
    for case, c in report.items():
        for name, key in zip(("总市值", "成交额", "波动率", "动量"), EXPOSURES):
            e = c["exposure"][key]
            rows.append((case, name, e["n"], pct(e["mean_percentile"]), e["lower_n"], yuan(e["lower_net"]),
                         e["upper_n"], yuan(e["upper_net"]), yuan(e["unknown_net"])))
    table(lines, ("场景", "指标", "有效数", "平均百分位", "下半次数", "下半净额", "上半次数", "上半净额", "缺值净额"), rows)


def render(report):
    lines = ["# Step 3B · 七年样本内归因", "",
             "仅诊断 2016–2022 年两池各 1,703 个交易日，沿用 Step 3A 的 45 万元主账户与 200 万元 B 容量对照。"
             "未调整策略参数或发送新委托。市场 HTTP 请求为 0。主场景为每侧 7 bp，压力场景为 14 bp 加一天延迟。", "",
             f"IS 主清单 `{report['snapshot_id']}`。结果采用复权因子经济敞口，未单列个人红利税。", "",
             "## 双池对照", ""]
    rows = []
    for pool, title in LABELS.items():
        item = report["pools"][pool]
        tr = item["track_b"]
        c = item["track_c2"]["primary"]
        bridge = tr["bridge"]["levels"]
        cost = tr["track_b"]["primary"]
        rows.append((title, pct(bridge["q5"]), pct(bridge["selected"]), pct(bridge["sleeve_gross"]),
                     pct(cost["gross_cagr"]), pct(cost["net_cagr"]), pct(c["cost"]["net_cagr"]),
                     pct(c["share_positive_log_returns"]), pct(c["other_years_geometric_mean"])))
    table(lines, ("池", "Q5 年化", "目标年化", "子仓毛年化", "B 毛 CAGR", "B 净 CAGR",
                  "C2 净 CAGR", "最佳两年占比", "其余五年几何均值"), rows)
    lines += ["主场景前三个收益列为五日算术年化。持仓约束、成本和事件来源均来自已冻结的历史成交。"
              "两池有重叠，Step 3A 的 Holm 检验均未通过 5% 门槛。本报告不增加策略检验。", ""]
    for pool, title in LABELS.items():
        lines.extend([f"## {title}", ""])
        track_b(lines, report["pools"][pool]["track_b"])
        track_c(lines, report["pools"][pool]["track_c2"])
    return "\n".join(lines)

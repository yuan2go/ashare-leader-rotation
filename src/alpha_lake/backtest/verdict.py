"""Render the Step 2 JSON metrics as an offline Markdown verdict."""

STRATEGIES = {
    "track_b": "Track B",
    "track_c1": "Track C1",
    "track_c2": "Track C2（ORJ）",
    "track_bc_blend": "Track B+C 协同",
    "benchmark": "池等权基准",
}
SCENARIOS = ("primary", "stress")


def _pct(value):
    return "—" if value is None else f"{value:.2%}"


def _number(value, digits=3):
    return "—" if value is None else f"{value:.{digits}f}"


def _table(lines, headers, rows):
    for row in (headers, ("---",) * len(headers), *rows):
        lines.append("| " + " | ".join(map(str, row)) + " |")
    lines.append("")


def _strategy_tables(lines, report):
    strategies = {**report["strategies"], "benchmark": dict.fromkeys(SCENARIOS, report["benchmark_performance"])}
    comparison, annual = [], []
    for key, label in STRATEGIES.items():
        if key not in strategies:
            continue
        result = strategies[key]
        top3 = result.get("leave_top3_out")
        for scenario in SCENARIOS:
            p = result[scenario]
            sensitivity = "—" if not top3 else f"{_pct(top3[scenario]['cagr'])} / {_pct(top3[scenario]['max_drawdown'])}"
            comparison.append((label, scenario, _pct(p["cagr"]), _pct(p["excess_cagr"]), _number(p["sharpe"]),
                               _pct(p["max_drawdown"]), _number(p["calmar"]), _pct(p["annualized_oneway_turnover"]),
                               _pct(p["fees_to_traded_notional"]), _pct(p["costs_to_average_equity"]), sensitivity))
            annual.extend((a["year"], label, scenario, a["sessions"], _pct(a["return"]), _pct(a["max_drawdown"]))
                          for a in p["annual"])
    lines.extend(["## 核心策略对比", "",
                  "费用占比采用佣金、过户费和印花税之和除以成交额。总成本含滑点，以日均权益为分母。"
                  "基准两场景均按无摩擦的理论等权再平衡计算。留出检验剔除主场景贡献前三的正贡献证券。", ""])
    _table(lines, ("策略", "场景", "CAGR", "超额 CAGR", "Sharpe", "MaxDD", "Calmar", "年化单边换手",
                   "费用／成交额", "总成本／日均权益", "留出 Top-3 CAGR / MaxDD"), comparison)
    if blend := report["coverage"].get("track_bc_blend"):
        lines.extend([f"协同事件源 `{report['settings']['blend_events']}`。事件入场资金上限为账户权益的 30%，"
                      "单票买入上限为 10%，最多持有 3 只事件票。收盘市值占比随价格波动。", ""])
        _table(lines, ("场景", "事件买入", "事件卖出", "事件持仓峰值", "事件收盘市值占比峰值"), [
            (scenario, result["buy_fills"], result["sell_fills"], result["max_slots"], _pct(result["max_close_weight"]))
            for scenario, result in blend.items()
        ])
    lines.extend(["## 分自然年收益与最大回撤", "",
                  "各年以前一交易日收盘净值为基准，首年从初始资金起算。回撤按该年起始净值和年内峰值计算。", ""])
    _table(lines, ("年份", "策略", "场景", "会话数", "区间收益", "MaxDD"), sorted(annual))


def _factor_tables(lines, court):
    lines.extend(["## Track B 单因子法庭", ""])
    if court is None:
        lines.extend(["本次运行未选择 Track B 因子诊断。", ""])
        return
    lines.extend([f"标签为信号次日开盘起 {court['label_sessions']} 个会话的动态复权收益，"
                  f"仅纳入窗口内成熟的样本。ICIR 为日均 Rank IC 除以日 IC 样本标准差。HAC 使用 {court['hac_lags']} 阶 Bartlett 权重。", "",
                  "Q1 为低分组，Q5 为高分组。各组五日收益减去同日同因子的有效样本等权收益，"
                  "再将日均值乘以 242／5。单调性为四个相邻分组中超额收益严格递增的步数。", ""])
    rows = []
    for factor, result in court["summary"].items():
        steps = result["monotonic_steps"]
        rows.append((factor, result["ic_sessions"], _number(result["mean_rank_ic"], 4), _number(result["icir"]),
                     _number(result["hac_t"]), result["quintile_sessions"],
                     *map(_pct, result["annualized_quintile_excess"] or [None] * 5),
                     "—" if steps is None else f"{steps}/4"))
    _table(lines, ("因子", "IC 日数", "日均 Rank IC", "ICIR", "HAC t", "分组日数", "Q1", "Q2", "Q3", "Q4", "Q5", "递增步数"), rows)
    lines.extend(["### 截面平均秩相关", ""])
    names = court["correlation_factors"]
    _table(lines, ("因子", *names), [(name, *map(_number, values)) for name, values in zip(names, court["mean_rank_correlation"])])


def _regime_table(lines, regime):
    lines.extend(["## P0-3 广度四状态滚动验证", ""])
    if regime is None:
        lines.extend(["本次运行未选择 P0-3。", ""])
        return
    lines.extend([f"整体 G_LL 为 {_pct(regime['G_LL'])}。有效分母为实际计分的周样本数。"
                  "广度分母列为这些周样本的平均有效成分数和池成分数。", ""])
    _table(lines, ("验证期", "训练周数", "候选验证周数", "有效分母", "G_LL", "P0 Log-Loss", "P1 Log-Loss",
                   "平均有效／池成分", "Bull", "Correction", "Bear", "Rebound"), [
        (row["block"], row["train"], row["validation"], row["effective_n"], _pct(row["G_LL"]),
         _number(row["log_loss_p0"]), _number(row["log_loss_p1"]),
         f"{_number(row['breadth_valid_mean'], 1)} / {_number(row['breadth_denom_mean'], 1)}",
         *(row["state_counts"][state] for state in ("Bull", "Correction", "Bear", "Rebound")))
        for row in regime["folds"]
    ])


def render_markdown(report):
    lines = ["# Step 2 策略裁决报告", "",
             f"`{report['mode']}` · `{report['settings']['universe']}` · {report['first_session']} 至 {report['last_session']}"
             f" · {report['sessions']} 个交易日 · 市场 HTTP {report['market_http_requests']} 次", "",
             f"快照 `{report['snapshot_id']}`。初始资金 ¥{report['settings']['capital']:,}。"
             "主场景每侧 7 bp，压力场景每侧 14 bp 并额外延迟一会话。", ""]
    _strategy_tables(lines, report)
    _factor_tables(lines, report.get("factor_court"))
    _regime_table(lines, report["strategies"].get("regime_p03"))
    return "\n".join(lines)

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


def _execution_tables(lines, report):
    lines.extend(["## 逐日对账与受限卖出", "",
                  "按实际成交、退市结算和持仓逐日核对现金与权益。受限卖出按尝试次数计，"
                  "常规卖出下一会话重试，协同组合为事件临时筹资的减持委托仅当次有效。", ""])
    audited, costs = [], []
    portfolios = dict(report["strategies"])
    if "track_b_capacity" in report:
        portfolios["track_b_capacity"] = report["track_b_capacity"]
    for key, pair in portfolios.items():
        if "primary" not in pair:
            continue
        for scenario in SCENARIOS:
            result = pair[scenario]
            audit = result["ledger_audit"]
            audited.append((STRATEGIES.get(key, "Track B 容量"), scenario, audit["verified_sessions"],
                            sum(audit["restricted_sells"].values()), audit["next_session_retries"],
                            audit["expired_funding_trims"], audit["pending_at_end"], audit["delist_settlements"]))
            if key in ("track_b", "track_b_capacity"):
                fees = result["fees_by_type_yuan"]
                costs.append((f"{pair.get('capital', report['settings']['capital']):,}", scenario,
                              _pct(result["annualized_oneway_turnover"]), _pct(result["gross_cagr"]),
                              _pct(result["cagr"]), _pct(result["max_drawdown"]),
                              *(f"{v:,.2f}" for v in (fees["commission"], fees["transfer_fee"],
                                                       fees["stamp_tax"], result["slippage_yuan"]))))
    _table(lines, ("组合", "场景", "核对日数", "受限", "重试", "筹资单失效", "期末待售", "摘牌结算"), audited)
    if costs:
        lines.extend(["## Track B 换手成本与容量", "",
                      "毛 CAGR 按相同成交逐日加回费用和滑点，以前一日净权益为分母复利链接。"
                      "费用列为全期累计元。第二档资金仅作容量敏感性核验。", ""])
        _table(lines, ("初始资金", "场景", "年化单边换手", "毛 CAGR", "净 CAGR", "MaxDD",
                       "佣金", "过户费", "印花税", "滑点"), costs)
    express = report["coverage"].get("track_c", {}).get("express_by_year")
    if express:
        lines.extend(["## 快报同比来源", "", "按首次可交易年统计全目录快报，末列为当日入池且首发、"
                      "衍生同比达到 30% 的 C1 信号，未要求成交。", ""])
        _table(lines, ("年份", "快报数", "可衍生", "比例", "express_derived_yoy 信号"), [
            (r["year"], r["publications"], r["derivable"], _pct(r["derivable"] / r["publications"]),
             r["derived_c1_signals"]) for r in express])
    perm = report["permutation"]
    if perm["n_perm"]:
        lines.extend(["## 置换检验", "",
                      f"主场景相对指数等权基准的日收益差及 P0-3 的损失差，按 {perm['block_sessions']} 会话块置换 "
                      f"{perm['n_perm']} 次。池内 Holm 校正，检验族大小 {report['settings']['family_size']}。", ""])
        _table(lines, ("检验", "原始 p", "Holm p"), [
            (k, _number(v), _number(perm["holm_p"][k])) for k, v in perm["raw_p"].items()])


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
        q = result["annualized_quintile_excess"]
        rows.append((factor, result["ic_sessions"], _number(result["mean_rank_ic"], 4), _number(result["icir"]),
                     _number(result["hac_t"]), result["quintile_sessions"],
                     *map(_pct, q or [None] * 5), _pct(q[-1] - q[0] if q else None),
                     "—" if steps is None else f"{steps}/4"))
    _table(lines, ("因子", "IC 日数", "日均 Rank IC", "ICIR", "HAC t", "分组日数", "Q1", "Q2", "Q3", "Q4", "Q5", "Q5−Q1", "递增步数"), rows)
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
    lines.extend([f"完整 IS 覆盖 `complete_is_coverage = {str(report['complete_is_coverage']).lower()}`。"
                  "两池均用滞后指数成分等权基准和广度。", ""])
    _strategy_tables(lines, report)
    _execution_tables(lines, report)
    _factor_tables(lines, report.get("factor_court"))
    _regime_table(lines, report["strategies"].get("regime_p03"))
    return "\n".join(lines)

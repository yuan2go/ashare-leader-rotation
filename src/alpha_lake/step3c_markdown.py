"""Markdown presentation of the registered tests, including any failed gates."""

from .step3b import CASES
from .step3b_report import table, pct, yuan, LABELS, EVENTS
from .step3b_attribution import STAGES

NAMES = {"b": "B 扩大保留范围", "c2": "C2 匹配净差"}
GATES = {"positive_mean": "日均差", "holm_below_005": "Holm",
         "lower_turnover": "换手", "better_cagr": "净 CAGR", "matched_and_balanced": "匹配覆盖或平衡"}


def pp(value):
    return f"{100*value:+.2f}"


def verdict(value):
    return "通过" if value else "未通过"


def b_tables(lines, pools):
    lines += ["## Track B · 只改变持仓保留范围", "",
              "保留上限从第 40 名变成第 max(40, ⌈当日有排名证券数/5⌉) 名。开仓排序、五子仓各四槽、轮换日历、"
              "缓冲外退出、交易约束和成本不变。每池逐日用旧规则复核 1,703 条原始目标，再用新规则生成一条信号带供两个场景共用。"
              "上限由当时的完整排名确定，未用未来收益标签。", ""]
    rows, decomposition, audit = [], [], []
    for pool, title in LABELS.items():
        for case in CASES:
            r = pools[pool]["b"][case]
            for k, variant in (("base", "3A"), ("variant", "3C")):
                s = r[k]
                rows.append((title, case, variant, f"{s['annualized_oneway_turnover']:.2f}",
                             pct(s["gross_cagr"]), pct(s["cagr"]), pct(s["excess_cagr"]), pct(s["max_drawdown"]),
                             f"{s['sharpe']:.3f}", s["fills"], yuan(s["fees_yuan"]+s["slippage_yuan"])))
            decomposition.append((title, case, pct(r["turnover_delta"]/r["base"]["annualized_oneway_turnover"]),
                                  pp(r["gross_delta"]), pp(r["cost_relief"]), pp(r["net_delta"]),
                                  pp(r["variant"]["max_drawdown"] - r["base"]["max_drawdown"])))
            a = r["variant"]["ledger_audit"]
            audit.append((title, case, a["verified_sessions"], sum(a["restricted_sells"].values()),
                          a["next_session_retries"], a["pending_at_end"], a["delist_settlements"]))
    table(lines, ("池", "场景", "版本", "年单边换手倍数", "毛 CAGR", "净 CAGR", "对基准超额",
                  "最大回撤", "Sharpe", "成交笔数", "累计成本（元）"), rows)
    lines += ["下表对比 3C 与同场景 3A，除换手相对变化外单位均为百分点。净变化等于毛变化加成本拖累的减轻。"
              "按实际逐日成交加回成本，毛收益变化包含持仓路径差异。回撤变化为正表示回撤变浅。", ""]
    table(lines, ("池", "场景", "换手相对变化", "毛变化", "成本拖累减轻", "净变化", "回撤变化"), decomposition)
    lines += ["### B 逐年主场景", ""]
    rows = []
    for pool, title in LABELS.items():
        r = pools[pool]["b"]["primary"]
        for before, after in zip(r["base"]["annual"], r["variant"]["annual"], strict=True):
            rows.append((title, after["year"], pct(before["return"]), pct(after["return"]),
                         pp(after["return"]-before["return"]), pct(before["max_drawdown"]), pct(after["max_drawdown"])))
    table(lines, ("池", "年份", "3A 净收益", "3C 净收益", "变化（百分点）", "3A 回撤", "3C 回撤"), rows)
    lines += ["### B 账本核对", "", "逐日核对成交现金流、持仓股数、收盘总权益和受限卖单。重试次数包括连续多日受限。", ""]
    table(lines, ("池", "场景", "核对日", "受限尝试", "下一会话重试", "期末待售", "摘牌结算"), audit)


def event_tables(lines, pools):
    lines += ["## C2 · 固定实际仓位，匹配入场时无近期事件的对照", "",
              "复用签发的 C2 成交，按反应日池内排序匹配此前 20 会话波动率和动量。要求连续 21 个有效收盘，"
              "每维差至多 10 个百分位点。按欧氏距离取五只，入场开盘须可买。排除事件股及从反应日前 14 个交易日到入场开盘"
              "已有预告、快报或正式财报进入可交易时钟的股票。允许对照跨笔重复，不按后来公告或退出状态改变匹配。", "",
              "5 只对照在实际入场开盘等权，此后自然漂移。各日按事件仓实际区间起始金额计算对照损益，"
              "买入日从开盘算起，退出日止于开盘。实际一侧扣全部成本，对照不扣费。"
              "对照缺价沿用最后估值，受限退出仍按开盘估值，属于统计对照，不代表可实施的交易组合。", ""]
    rows, balance, results, event_types, equity = [], [], [], [], []
    for pool, title in LABELS.items():
        for case in CASES:
            c = pools[pool]["c2"][case]
            missing = sum(v for k, v in c["statuses"].items() if k.startswith("missing_"))
            rows.append((title, case, f"{c['matched']}/{c['buys']}", pct(c["count_fraction"]), pct(c["amount_fraction"]),
                         missing, c["statuses"].get("insufficient_peers", 0), verdict(c["coverage_pass"])))
            d = c["styles"]
            balance.append((title, case, *(f"{d[k][metric]*100:+.3f}" for k in ("vol20", "momentum20")
                                           for metric in ("bias", "mae")),
                            c["unique_controls"], c["carried_marks"], c["blocked_exits"]))
            results.append((title, case, pct(c["gross_annualized_difference"]), pct(c["annualized_difference"]),
                            pct(c["other_years"]), yuan(c["actual_net_yuan"]), yuan(c["control_yuan"]),
                            yuan(c["unmatched_net_yuan"])))
            for stage, label in zip(STAGES, EVENTS):
                item = c["sources"][stage]
                event_types.append((title, case, label, item["n"], yuan(item["actual_net_yuan"]),
                                    yuan(item["control_yuan"]), yuan(item["difference_yuan"])))
        equity.append((title, *(pct(x) for x in pools[pool]["c2"]["primary"]["annualized_by_year"].values())))
    table(lines, ("池", "场景", "匹配/买入", "笔数覆盖", "金额覆盖", "历史不足", "对照不足", "质量门槛"), rows)
    lines += ["金额覆盖按所有持仓区间起始市值累计。笔数与金额均须覆盖至少 90%。"
              "两维事件减对照的平均偏差绝对值均须不超过 2 个百分位点。下表偏差和平均绝对差均以百分位点计。", ""]
    table(lines, ("池", "场景", "波动偏差", "波动绝对差", "动量偏差", "动量绝对差",
                  "不同对照股数", "沿用估值次数", "对照退出受限次数"), balance)
    lines += ["### 对照公告时点补充审计", "",
              "按每笔配对的每只对照股计一次，跨笔重复计数。经核对，入场前规定窗口内均无事件。"
              "下表统计入场次日至退出日（含）有新公告进入可交易时钟的对照。"
              "这项事后审计不参与筛选或检验，因此无法据此推断相对全程无公告股票的超额。", ""]
    rows = []
    for pool, title in LABELS.items():
        for case in CASES:
            audit = pools[pool]["c2"][case]["control_audit"]
            n, total = audit["with_later_disclosures"], audit["control_legs"]
            rows.append((title, case, total, n, pct(n / total if total else None)))
    table(lines, ("池", "场景", "对照总笔数", "入场后有新公告", "占比"), rows)
    lines += ["### C2 全日历配对差", "",
              "以原账户前收总权益为分母，未匹配和空仓部分配对差记零。毛差加回事件端交易成本。"
              "年化为全日历日均差乘 242。其余年份仅剔除 2020、2021 两个日历年，不重跑。"
              "右侧三列为全期累计元，已匹配事件净额与未匹配净额之和等于 Step 3A 原账户的净损益。", ""]
    table(lines, ("池", "场景", "毛差年化", "净差年化", "其余五年净差年化", "匹配净额", "对照损益", "未匹配净额"), results)
    lines += ["按自然年分别计算主场景的日均净差乘 242，与买入持有的年度复合收益口径不同。", ""]
    table(lines, ("池", *range(2016, 2023)), equity)
    lines += ["### C2 按首发来源分解已匹配金额", ""]
    table(lines, ("池", "场景", "来源", "匹配笔数", "事件净损益（元）", "对照损益（元）", "差额（元）"), event_types)


def render(report):
    pools = report["pools"]
    lines = ["# Step 3C · 预注册双池样本内检验", "",
             f"[预注册协议](../../docs/step3c_preregistration.md) · 提交 `{report['preregistration'][:7]}` · "
             "[Step 3A 基线](../step3a_is_baseline.md) · [机器可读结果](report.json)", "",
             f"仅限 `is-only`，{report['first']} 至 {report['last']}，每池 {report['sessions']:,} 个交易日，"
             "初始 45 万元，市场 HTTP 0 次。主场景每侧 7 bp，压力场景每侧 14 bp 且多延迟一会话。"
             "复权因子用于经济敞口估值，未单列个人红利税，期末不强平。", "",
             f"IS 主清单 `{report['snapshot_id']}`。", "", "## 主检验", "",
             "B 比较新旧净收益，C2 比较已匹配事件端扣费损益与同风险金额的无摩擦对照。"
             "主统计量按日均差乘 242 展示。以首日为起点每 20 会话分块，尾块保留，单侧配对符号置换 999 次，"
             "种子 173。两池共四项统一 Holm 校正，要求校正 p < 0.05。压力场景不参与裁决。", ""]
    rows = []
    for pool, title in LABELS.items():
        for key, label in NAMES.items():
            x = pools[pool][key]
            test = x["test"]
            failed = "、".join(GATES[k] for k, passed in test["checks"].items() if not passed)
            rows.append((title, label, pct(x["primary"]["annualized_difference"]),
                         pct(x["stress"]["annualized_difference"]), f"{test['raw_p']:.3f}",
                         f"{test['holm_p']:.3f}", verdict(test["pass"]), failed or "—"))
    table(lines, ("池", "问题", "主差年化", "压力差年化", "原始 p", "Holm p", "裁决", "未满足条件"), rows)
    lines += [f"双池联合条件下，B {verdict(report['both_pools_pass']['b'])}，"
              f"C2 {verdict(report['both_pools_pass']['c2'])}。B 同时要求两池各自换手下降、净 CAGR 提高。"
              "C2 同时要求笔数、金额覆盖与风格平衡达标。两项均要求日均净差为正。", ""]
    b_tables(lines, pools)
    event_tables(lines, pools)
    lines += ["## 解释范围", "",
              "历史 IS 已用于形成假设，两个机会池有重叠。结果不能充当样本外证据。"
              "C2 条件于已发生的入场和持仓路径，尚未隔离行业、跳空、流动性等影响，不作公告因果推断。"
              "分年、分来源与压力结果仅作诊断，未据此修改规则。", ""]
    return "\n".join(lines)

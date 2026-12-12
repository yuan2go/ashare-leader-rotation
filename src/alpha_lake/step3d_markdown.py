"""Human-readable tables for the registered Step 3D comparisons."""

from .step3b import CASES
from .step3b_attribution import STAGES
from .step3b_report import EVENTS, pct, table, yuan
from .step3d import FEATURES
from .step3d_analysis import YEARS

LABELS = {"index_proxy": "指数池", "rule_pool": "规则池"}
VERSIONS = {"original": "3C", "expanded": "3D"}
CASES_CN = {"primary": "主", "stress": "压力"}
DIMENSIONS = dict(zip(FEATURES, ("波动率", "动量", "总市值", "日均成交额")))
GROUPS = {"common": "共同匹配", "other_unmatched": "另一池有成交但未匹配", "exclusive": "独有成交"}


def pp(value):
    return "—" if value is None else f"{100*value:+.2f}"


def verdict(value):
    return "通过" if value else "未通过"


def cases(pools):
    for pool, label in LABELS.items():
        for case in CASES:
            yield label, CASES_CN[case], pools[pool][case]


def main_tests(lines, report):
    lines += ["## 预注册主检验", "",
              "每池检验新匹配下未污染的日净差在全期和其余五年是否为正。其余五年保留原会话编号，"
              "剔除 2020、2021 年损益，不重置持仓。单侧配对符号置换以首日为锚，每 20 会话一块，"
              "保留尾块。种子 173，999 次，四项 Holm 校正，须校正 p < 0.05。压力场景仅检查方向。", ""]
    rows = []
    for pool, label in LABELS.items():
        results = report["pools"][pool]
        for k, title in (("full", "全期"), ("other", "其余五年")):
            t = results["tests"][k]
            stress = results["stress"]["expanded"]["clean"][k]
            rows.append((label, title, t["sessions"], pct(t["annualized"]), pct(stress),
                         f"{t['raw_p']:.3f}", f"{t['holm_p']:.3f}", verdict(t["pass"])))
    table(lines, ["池", "窗口", "交易日", "主净差年化", "压力净差年化", "原始 p", "Holm p", "统计门槛"], rows)
    gates = {"count": "笔数覆盖", "amount": "金额覆盖", "retained": "未污染金额保留率"}
    for k, label in DIMENSIONS.items():
        gates[k + "_bias"] = label + "偏差"
        gates[k + "_mae"] = label + "平均绝对差"
    rows = []
    for pool, label in LABELS.items():
        result = report["pools"][pool]
        failures = [gates[k] for k, ok in result["primary"]["quality_checks"].items() if not ok]
        rows.append((label, "、".join(failures) or "无", verdict(result["pass"])))
    table(lines, ["池", "未满足的质量要求", "两项检验与质量联合裁决"], rows)
    lines += [f"双池稳健性裁决为**{verdict(report['both_pools_pass'])}**。"
              "要求两池各自通过两项统计检验和全部质量条件，两个池的样本重叠。", ""]


def disclosure(lines, pools):
    lines += ["## 对照后续公告与重新匹配", "",
              "每笔五只对照在入场开盘等权，随后权重按复权价格漂移。沿用原 C2 入退场时点和起始市值，"
              "事件端全额扣费，对照无摩擦。预告、快报和实际财报以首次可交易会话计，排除仅有预约的记录。"
              "对照股入场次日至退出日（含）如出现公告，从首个对应收益区间开始拆出该股，"
              "按区间期初权重同时拆出对应事件端净损益。此前区间保留，不换股或重新分权。"
              "下文“未污染”仅指尚无上述后续公告进入时钟，不能排除信息提前泄漏。", "",
              "完整差额等于未污染差额与公告后差额之和。各部分都除以同一日原 C2 前收总权益，"
              "未匹配与空仓部分记零。年化均为日均差乘 242，非复合收益率。", ""]
    rows = []
    for title, case, info in cases(pools):
        for name, model in VERSIONS.items():
            c = info[name]
            rows.append((title, case, model, f"{c['later']}/{c['legs']}", pct(c["later"]/c["legs"]),
                         pct(1 - c["clean_fraction"]), pct(c["complete"]["full"]),
                         pct(c["clean"]["full"]), pct(c["post"]["full"])))
    table(lines, ["池", "场景", "匹配", "后续公告/对照笔数", "笔数占比", "公告后金额占比",
                  "完整净差", "未污染净差", "公告后贡献"], rows)
    lines += ["同一对照跨交易重复计数。金额是逐持仓区间累计的起始市值，公告后金额占比的分母为已匹配金额。"
              "下表按预注册顺序拆分主场景，变化以百分点计。共同匹配变化同时包含对照收益和截断权重的改变。", ""]
    rows = []
    for pool, title in LABELS.items():
        info = pools[pool]["primary"]
        old, new = info["original"], info["expanded"]
        ch = info["rematch"]["changes"]
        rows.append((title, pct(old["complete"]["full"]), pp(-old["post"]["full"]), pct(old["clean"]["full"]),
                     pp(ch["common"]), pp(ch["other_unmatched"]), pct(new["clean"]["full"])))
    table(lines, ["池", "3C 完整", "拆出公告后", "3C 未污染", "共同匹配变化", "匹配范围变化", "3D 未污染"], rows)


def coverage(lines, pools):
    lines += ["## 暴露控制与覆盖", "",
              "反应日池内以反应日前的数据计算四维百分位。原 3C 匹配 20 日波动率与动量，每维差不超过 10 个百分位点。"
              "3D 保留这两项限制，加入前一日总市值和 20 日均成交额。控制距离为四个百分位差的平方和加 0.04 × (1 − ρ)。"
              "ρ 为过去 60 会话两股分别扣除各日池内等权收益后的相关性，至少 40 个共同有效会话。"
              "排除自身及反应日前第 14 个会话至入场日已进入交易时钟的事件股，入场开盘可买，"
              "按距离和代码选前五只。缺少五只对照则整笔不匹配。", "",
              "**IS 无历史行业分类。** ρ 只衡量共同涨跌，无法验证真实行业内的超额或行业中性。", ""]
    rows = []
    for title, case, info in cases(pools):
        for name, label in VERSIONS.items():
            c = info[name]
            rows.append((title, case, label, f"{c['matched']}/{c['buys']}", pct(c["coverage"]),
                         pct(c["amount_coverage"]), pct(c["clean_fraction"]), yuan(c["unmatched_net_yuan"]),
                         c["carried_marks"], c["blocked_exits"]))
    table(lines, ["池", "场景", "匹配", "匹配/买入", "笔数覆盖", "金额覆盖", "未污染金额保留率",
                  "未匹配净额（元）", "沿用估值次数", "退出受限次数"], rows)
    lines += ["主场景笔数和金额覆盖均须达到 90%，未污染金额保留率须达到 50%。"
              "下表按未污染金额加权，每格为事件减对照的平均偏差 / 平均绝对差，单位为百分位点。"
              "四维偏差绝对值上限 2 点，平均绝对差上限 10 点。ρ 为加权平均，仅统计有效项。", ""]
    rows = []
    for pool, title in LABELS.items():
        for name, label in VERSIONS.items():
            c = pools[pool]["primary"][name]["clean_styles"]
            gaps = [f"{pp(c[k]['mean'])} / {100*c[k]['mae']:.2f}" for k in FEATURES]
            missing = "/".join(str(c[k]["missing"]) for k in (*FEATURES, "rho"))
            rows.append((title, label, *gaps, f"{c['rho']['mean']:.3f}", missing))
    table(lines, ["池", "匹配", *DIMENSIONS.values(), "ρ", "左列五项缺失笔数"], rows)
    lines += ["对照缺价沿用最后估值，退出受限按可用估值核算。配对与公告截断用于事后统计，不代表可成交的组合。", ""]


def concentration(lines, pools):
    lines += ["## 2020–2021 年集中度", "",
              "按损益发生日而非入场年归属。两年、其余五年各用自身日数年化。"
              "贡献列统一以 1,703 日为分母，二者相加为全期年化值。集中度为两年日收益之和占七年总和的比例，"
              "总和非正时不计算。原账户列为全仓实际净收益，其余列为配对净差。均为主场景。", ""]
    rows, annual, sources = [], [], []
    for pool, title in LABELS.items():
        info = pools[pool]["primary"]
        items = [("原 C2 账户", info["account"]), ("3C 完整", info["original"]["complete"]),
                 ("3C 未污染", info["original"]["clean"]), ("3D 完整", info["expanded"]["complete"]),
                 ("3D 未污染", info["expanded"]["clean"])]
        for name, r in items:
            rows.append((title, name, *(pct(r[x]) for x in ("full", "special", "other", "special_contribution",
                                                            "other_contribution", "special_share")),
                         r["positive_years"]))
            annual.append((title, name, *(pct(r["annual"][y]) for y in YEARS)))
        for stage, label in zip(STAGES, EVENTS, strict=True):
            r = info["expanded"]["sources"][stage]
            sources.append((title, label, pct(r["full"]), pct(r["special_contribution"]),
                            pct(r["other_contribution"]), pct(r["other"])))
    table(lines, ["池", "口径", "全期", "两年", "其余五年", "两年贡献", "五年贡献", "两年占比", "正年份数"], rows)
    table(lines, ["池", "口径", *YEARS], annual)
    lines += ["### 按事件来源拆分 3D 未污染净差", "", "每列按来源相加，对应同一窗口的 3D 未污染净差或其贡献。", ""]
    table(lines, ["池", "来源", "全期贡献", "两年贡献", "五年贡献", "其余五年单独年化"], sources)


def pool_gap(lines, gap):
    lines += ["## 双池差异", "",
              "以代码、事件标识、反应日、实际入场日与退出日完全相同定义共同成交。"
              "独有成交按这五项判断，包含同一标的但路径不同的情形。"
              "按两池各自前收权益标准化，拆分主场景未污染年化净差。下表单位为百分点。", ""]
    rows, detail = [], []
    for name, version in VERSIONS.items():
        g = gap["primary"][name]
        for group, label in GROUPS.items():
            left, right = g["left"][group], g["right"][group]
            rows.append((version, label, left["n"], right["n"], pp(left["difference"]),
                         pp(right["difference"]), pp(g["changes"][group])))
            if group == "common":
                detail.append((version, pp(left["event"]), pp(right["event"]), pp(left["control"]),
                               pp(right["control"]), pp(right["event"] - left["event"]),
                               pp(left["control"] - right["control"])))
        rows.append((version, "合计", *(sum(r["n"] for r in g[side].values()) for side in ("left", "right")),
                     *(pp(sum(r["difference"] for r in g[side].values())) for side in ("left", "right")), pp(g["total"])))
    table(lines, ["匹配", "构成", "指数笔数", "规则笔数", "指数贡献", "规则贡献", "规则减指数"], rows)
    lines += ["共同匹配成交的池间差额等于事件端贡献之差减去对照端贡献之差。最后两列相加为共同匹配的池间差额。", ""]
    table(lines, ["匹配", "指数事件", "规则事件", "指数对照", "规则对照", "事件差", "对照差取负"], detail)


def render(report):
    lines = ["# Step 3D · C2 事件超额稳健性检验", "",
             "[预注册协议](../../docs/step3d_preregistration.md) · [3C 原对照](../step3c_is_validation/report.md) · "
             "[机器可读结果](report.json) · [逐日序列](daily.json) · [证据清单](evidence.json)", "",
             f"预注册提交 `{report['preregistration'][:7]}`。仅运行 `is-only`，{report['first']} 至 {report['last']}，"
             f"每池 {report['sessions']:,} 个交易日。初始 45 万元，主场景每侧 7 bp，压力场景每侧 14 bp 并额外延迟一日。"
             "市场 HTTP 0 次。沿用 3A 实际模拟成交，保留全部未匹配交易的原账本损益。", "",
             f"固定 IS 主清单 `{report['snapshot_id']}`。", ""]
    main_tests(lines, report)
    disclosure(lines, report["pools"])
    coverage(lines, report["pools"])
    concentration(lines, report["pools"])
    pool_gap(lines, report["rule_minus_index"])
    lines += ["## 复核范围", "",
              "逐池核对 3A 的 12 项签发输入和 3C 配对哈希，逐笔核对成交、费用和累计起始市值，逐日还原账户权益与 3C 配对差。"
              "四个逐笔文件按入场日至退出日连续交易日排列，actual 为区间起始市值和事件净损益，"
              "intervals 为未污染期初权重、未污染对照损益和公告后对照损益，金额均为元。"
              "逐日核对两段加总、按来源加总及两池差额。四项统计检验使用相同校正家族。", "",
              "假设和特殊年份来自既有样本内观察，无法据此推断样本外稳定性。"
              "匹配未消除行业、跳空及所有其他混杂因素，后续公告同时可能反映季节性。"
              "拆分贡献不解释为公告造成的因果效应。", ""]
    return "\n".join(lines)

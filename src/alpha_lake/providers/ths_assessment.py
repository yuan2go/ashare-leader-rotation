"""Derive field coverage, history limits and PIT decisions solely from probe evidence."""

from datetime import datetime
import json

from .ths_financial import HOST
from .ths_probe import BREAK, DOWN, INDEX, MEMBERS, NAMES, UP

POOLS = {UP: "涨停", DOWN: "跌停", BREAK: "炸板"}


def timing(records):
    times = [datetime.fromisoformat(r["utc"]) for r in records]
    intervals = [(b - a).total_seconds() for a, b in zip(times, times[1:])]
    return {"clock": "UTC before request, not wire timestamps", "minimum_required_seconds": .5,
            "min_recorded_seconds": min(intervals, default=None),
            "below_threshold": sum(x < .5 for x in intervals),
            "intervals": len(intervals), "wire_compliance_verified": False}


def assess(group, samples, attempts, notes):
    usable = [r for r in samples if r.get("rows") and r.get("anchor_match") is not False]
    first = min((r["anchor"] for r in usable if r["anchor"] and r["anchor_match"]), default=None)
    evidence = {"nonempty_samples": len(usable), "errors": sum("error" in r for r in samples),
                "successful_empty": sum(r.get("rows") == 0 for r in samples)}
    verdict = "PARTIAL" if usable else "NO-GO"
    if group == "A":
        blocked = [r["anchor"] for r in samples if r.get("message") == "date must be within one year"]
        evidence.update(one_year_rejections=blocked,
                        first_by_board={k: min((r["anchor"] for r in usable if r["anchor_match"]
                                        and r["params"].get("board_type") == k), default=None)
                                        for k in ("all", "org", "hot_money")},
                        seen_000748=any(r["known_delisted_seen"] for r in usable),
                        delisting_label_rows=sum(r.get("delisting_label_rows", 0) for r in usable))
        if blocked:
            verdict = "NO-GO"
        pit = "仅可考虑近一年补录和向前留存，缺首次发布时间及历史修订证据"
        budget = "理论全期约 7,926 次。三个榜单每天各一次，滚动一年约 726 次，早期历史无法按现契约回填"
    elif group == "B":
        per_pool = {}
        for path, name in POOLS.items():
            good = [r for r in usable if r["endpoint"] == path]
            per_pool[name] = {"first_nonempty_request": min((r["anchor"] for r in good), default=None),
                              "sample_pages": [r["pagination"].get("pages") for r in good]}
        evidence["pools"] = per_pool
        evidence["first_nonempty_request"] = min((r["anchor"] for r in usable), default=None)
        pit = "只能确认指定参数下的响应。就绪时间不能证明交易日、发布时间或历史版本"
        budget = ("约 7,926 次起，三池每天各取一页。每页 200 行，按各池各日 max(1, ceil(总数/200)) 相加，"
                  "未计失败重试。历史可回填范围未证实")
    elif group == "C":
        members = [r for r in usable if r["endpoint"] == MEMBERS]
        catalogs = {r["params"].get("tag"): r["rows"] for r in usable if r["endpoint"] == INDEX
                    and r["params"].get("tag")}
        fields = sorted({k for r in members for k in r["fields"]})
        evidence.update(catalog_rows=catalogs, member_fields=fields,
                        has_in_out_dates={"in_date", "out_date"} <= set(fields),
                        historical_date_parameter=False if members and not any(r["anchor"] for r in members) else None)
        verdict = "NO-GO"
        pit = "NO-GO for historical PIT industry"
        budget = (f"当前一次快照约 {2 + sum(catalogs.values()):,} 次，两张目录加每指数一次，按目录行数未去重。"
                  "当前成分不能恢复历史进出，历史回填无可行预算")
    else:
        first = min((r["dates"]["ex_date_ms"][0] for r in usable if "ex_date_ms" in r["dates"]), default=None)
        evidence["unavailable_codes"] = [r["params"].get("thscode") for r in samples if "error" in r]
        evidence["post_fetch_ex_dates"] = [day for r in usable for day in r.get("post_fetch_ex_dates", [])]
        pit = "缺公告、登记、支付及版本时钟，送股与转增未独立列示。不能替换 adj_factor_total_return_proxy"
        budget = "每个历史证券代码一次，无日期筛选。N 个代码约 N 次，例如 6,000 个约 6,000 次，退市代码仍可能失败"
    return {"name": NAMES[group], "attempts": attempts, "first_verified": first,
            "earliest_verified_year": int(first[:4]) if first else None, "verdict": verdict,
            "pit": pit, "estimated_backfill": budget, "evidence": evidence,
            "notes": list(dict.fromkeys(notes)), "samples": samples}


def table(head, rows):
    lines = [head, "|".join("---" for _ in head.split("|"))]
    lines.extend("|".join(str(x) if x is not None else "—" for x in row) for row in rows)
    return "\n".join("|" + line + "|" for line in lines)


def rate(row, key):
    return f"{row['fields'][key]:.2%}" if key in row.get("fields", {}) else "—"


def render(result):
    d = result["domains"]
    a, b, c, actions = [d[k]["samples"] for k in "ABCD"]
    audit, snapshot = result["timing"], result["snapshot"]
    auth = sum(r["group"] == "auth" for r in result["attempts"])
    minimum = audit["min_recorded_seconds"]
    intro = ["# 同花顺 Financial-API 历史数据能力核验",
             f"最后回执时间 {result['fetched_at_utc']}。目标区间为 2016-01 至 2026-11。仅审计历史深度、"
             "字段完整性与可见时点，未进行收益或因子检验。最早日期仅指本次可核实的非空样本，未证明连续覆盖。",
             "## 请求与审计",
             f"数据尝试共 {result['requests']}/35 次，计入重试。快照认证尝试 {auth} 次，"
             + "，".join(f"{k} 域 {v['attempts']} 次" for k, v in d.items())
             + f"。归档 {result['receipt_count']} 个不同查询回执。官方契约请求单列，不占数据配额。",
             table("认证标的|HTTP|业务码|返回行数|未收到回执的认证尝试",
                   [["600519.SH", r.get("http_status"), r.get("code"), r.get("rows"),
                     auth - int("sha256" in r)] for r in snapshot])]
    if minimum is not None:
        intro.append(f"**间隔审计未通过。** 发送前 UTC 记账间隔中有 {audit['below_threshold']}/{audit['intervals']} "
                     f"次短于 0.5 秒，最短 {minimum:.6f} 秒。记账时间与上网发送时间有差异，"
                     "无法逐次证明实际间隔符合要求。已停止联网，后续仅从不可变回执重建报告。"
                     if audit["below_threshold"] else f"发送前 UTC 记账最短间隔 {minimum:.6f} 秒。")
    intro += ["## 历史数据裁决",
              "GO 要求有可核实的历史覆盖和可见时钟。PARTIAL 仅支持有限用途，NO-GO 表示无法满足历史用途。"
              "请求估算按 131 个月、每年约 242 会话，合计约 2,642 日，不含失败重试。",
              table("数据域|裁决|最早核实日期|PIT 判断|回填估算",
                    [[v["name"], v["verdict"], v["first_verified"], v["pit"], v["estimated_backfill"]]
                     for v in d.values()])]
    boards = ["## A · 龙虎榜",
              "交易日以返回的 trade_date 为准。all、org 用股票行，hot_money 展开各游资的 rows，"
              "保留相同股票出现在不同游资或区间榜的记录。买卖和净额指股票行字段。",
              table("请求日|榜单|HTTP|业务码|实际交易日|行数|不同 ticker|游资组|净额|买入|卖出|涨跌停原因|完整代码",
                    [[r["anchor"], r["params"].get("board_type"), r.get("http_status"), r.get("code"),
                      r.get("trade_date"), r.get("rows"), r.get("unique_tickers"), r.get("groups"),
                      *[rate(r, k) for k in ("net_value", "buy_value", "sell_value", "limit_reason", "thscode")]]
                     for r in a]),
              f"官方仅提供一年内数据。实测 {len(d['A']['evidence']['one_year_rejections'])} 个锚点因超出一年被拒。"
              "limit_reason 对应涨跌停原因，不能替代交易所披露的上榜原因。",
              f"000748 样本{'有' if d['A']['evidence']['seen_000748'] else '无'}命中，名称含退字的行数为 "
              f"{d['A']['evidence']['delisting_label_rows']}。缺完整代码的 ticker 为 "
              f"{'、'.join(sorted({code for r in a for code in r.get('missing_thscode_tickers', [])})) or '无'}。"
              "本次未核实退市老股覆盖，不能据此排除幸存者偏差。",
              "机构榜专用净额 org_net_value 和游资分股净额 hot_money_item_net_value 的非空率见附录。"
              "普通买卖额不能直接视为机构或游资席位的独立买卖额。"]
    pools = ["## B · 涨停、跌停和炸板",
             "请求 date_ms 为上海零点毫秒，page=1、size=200。10 次上限下涨停池取六日，跌停与炸板各取首尾。"
             "timestamp 表示数据就绪时间，缺交易日回显。业务错误不算零行，零行也无法证明当日市场无记录。",
             table("池|请求日|HTTP|业务码|行数|总数|页数|就绪日期|交易日回显",
                   [[POOLS.get(r["endpoint"], r["endpoint"].split("/")[-1]), r["anchor"], r.get("http_status"),
                     r.get("code"), r.get("rows"), r.get("pagination", {}).get("total"),
                     r.get("pagination", {}).get("pages"), r.get("timestamp_day"), r.get("trade_date")] for r in b]),
             table("非空请求日|池|连板计数|封单额|涨停时间|开板次数|首次封板|首次跌停|末次跌停",
                   [[r["anchor"], POOLS.get(r["endpoint"], r["endpoint"].split("/")[-1]),
                     *[rate(r, k) for k in ("continue_day_cnt", "seal_money", "limit_up_time", "open_times",
                       "first_seal_time", "first_limit_time", "last_limit_time")]] for r in b if r.get("rows")]),
             "涨停时间字段 limit_up_time 未注明是首次封板。炸板池另有首次、末次封板时间。"
             "按官方参数传入仍出现 1002，具体原因未核实。非空样本均只有一页，未实测跨页衔接。"]
    classification = ["## C · 行业与概念", "🔴 **NO-GO for historical PIT industry**",
                      "官方成分查询仅接受 thscode，返回当前成分。未发送未声明的日期参数，"
                      "实测成分不含 in_date 或 out_date。无法比较 2016-06-30 与 2026-11-20，不能把当前成分回填到历史。",
                      table("目录或指数|业务码|行数|字段", [[next(iter(r["params"].values())), r.get("code"),
                            r.get("rows"), "、".join(r.get("fields", {}))] for r in c])]
    events = ["## D · 显式公司行动",
              "按单一 thscode 查询全部事件，ex_date_ms 按上海日期解析。全历史统计保留供应商已列出的未来事件。"
              "窗口内只计 2016-01-01 至 2026-11-30。现金、送股分别统计每股分红和送股比例大于零的行数。",
              table("证券|业务码|全量|最早除息日|最晚除息日|现金正值|送股正值|窗口行数|窗口现金|窗口送股|采集后除息日",
                    [[r["params"].get("thscode"), r.get("code"), r.get("rows"),
                      *r.get("dates", {}).get("ex_date_ms", [None, None]), r.get("cash_positive"),
                      r.get("bonus_positive"), r.get("window_events"), r.get("window_cash_positive"),
                      r.get("window_bonus_positive"), "、".join(r.get("post_fetch_ex_dates", [])) or "—"]
                     for r in actions]),
              "未知代码错误不能解释为零分红。per_share_bonus 不能单独证明转增、配股已完整覆盖。"
              "将除息日当作公告日会造成错误的历史可见时钟，保留现有复权口径。",
              table("证券|窗口首日|窗口末日|除权除息日|每股现金分红|每股送股比例",
                    [[r["params"].get("thscode"), r.get("window_first"), r.get("window_last"),
                      *[rate(r, k) for k in ("ex_date_ms", "dividend_per_share", "per_share_bonus")]]
                     for r in actions])]
    appendix = ["## 字段与回执索引",
                "零和 false 计作有效。缺值、空字符串、占位符和空集合不计入有效值。"
                "每份回执的参数、SHA-256、分页和字段计数保存在同目录 JSON 中。",
                *[f"- [{k}]({HOST}/{k}) · SHA-256 `{v}`" for k, v in result["documentation"].items()]]
    for k in "ABCD":
        for r in d[k]["samples"]:
            label = r["endpoint"].split("/")[-1] + " " + json.dumps(r["params"], ensure_ascii=False, sort_keys=True)
            if "error" in r:
                appendix.append(f"- {label} · {r.get('code', '—')} · {r.get('message', r['error'])}")
            elif r["rows"]:
                appendix.append(f"- {label} · " + "，".join(f"{key} {rate(r, key)}" for key in sorted(r["fields"])))
    return "\n\n".join(intro + boards + pools + classification + events + appendix) + "\n"

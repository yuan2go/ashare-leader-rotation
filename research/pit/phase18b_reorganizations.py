"""Verified reorganizations whose security-level capital changes differ from holder rights."""

from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path

from research.pit import pit_dataset as pit

DATA = Path("data/verified/phase18b_reorganizations.json")
COMPENSATION = Path("data/verified/phase18b_pre_membership_compensation.json")
INITIAL_SUSPENSIONS = Path("data/verified/phase18b_initial_suspensions.json")
DEFERRED_TRANSFERS = Path("data/verified/phase18b_deferred_transfers.json")
ACTION = "VERIFIED_PHASE18B_REORGANIZATION"
COMPENSATION_ACTION = "VERIFIED_PHASE18B_PRE_MEMBERSHIP_COMPENSATION"
SUSPENSION_ACTION = "VERIFIED_PHASE18B_INITIAL_LISTING_SUSPENSION"
TRANSFER_ACTION = "VERIFIED_PHASE18B_DEFERRED_HOLDER_TRANSFER"


def load_evidence(repo, spec=DATA):
    path = repo / spec
    if not path.is_file():
        return {}, None
    raw = path.read_bytes()
    records = json.loads(raw)
    result = {row["ts_code"]: row for row in records}
    pit.require(len(result) == len(records), "Phase18B 权益证据代码重复")
    return result, pit.digest(raw)


def verified_documents(documents, raw_dir):
    pit.require(bool(documents), "缺少官方公告取证凭证")
    source_hashes = {}
    for document in documents:
        name = document["file"]
        source = document["source"]
        pit.require(Path(name).name == name and name.endswith(".pdf") and
                    source.startswith("https://static.cninfo.com.cn/finalpage/"), "公告证据路径不符")
        path = raw_dir / "official_notices" / name
        receipt = path.with_suffix(".receipt.json")
        try:
            body = path.read_bytes()
            proof = receipt.read_bytes()
        except OSError:
            raise pit.Invalid("重整公告 PDF 或获取凭证缺失") from None
        meta = json.loads(proof)
        pit.require(body.startswith(b"%PDF-") and pit.digest(body) == document["sha256"] ==
                    meta["sha256"] and meta["file"] == name and meta["url"] == source,
                    "重整公告身份或摘要不符")
        source_hashes[path.relative_to(raw_dir).as_posix()] = document["sha256"]
        source_hashes[receipt.relative_to(raw_dir).as_posix()] = pit.digest(proof)
    return source_hashes


def normalize(frames, evidence, days, raw_dir):
    """Check archived official documents and independent price witnesses before isolating provider rows."""
    source_hashes = verified_documents(evidence["documents"], raw_dir)
    announcement = pit.stamp(evidence["holder_announcement"])
    record = pit.stamp(evidence["record_date"])
    ex_date = pit.stamp(evidence["event_date"])
    reference_ann = pit.stamp(evidence["reference_announcement"])
    resume = pit.stamp(evidence["resume_date"])
    pit.require(announcement < record < ex_date <= resume and reference_ann < ex_date and
                {record, ex_date, resume} <= set(days), "重整公告、登记、除权或复牌日期不符")

    expected = Counter(evidence["vendor_row_sha256"])
    kept, seen = [], Counter()
    for row in frames["dividend"]:
        identity = pit.digest(pit.csv_bytes(pit.APIS["dividend"], [row]))
        if identity in expected:
            pit.require(row["ts_code"] == evidence["ts_code"] and row["record_date"] == record
                        and row["div_proc"] == "实施", "重整源行证券、登记或进度不符")
            seen[identity] += 1
        else:
            kept.append(row)
    pit.require(seen == expected and bool(seen), "重整底稿未精确匹配本次回包")
    frames["dividend"] = kept

    daily = {row["trade_date"]: row for row in frames["daily"]}
    latest = max((day for day in daily if day < ex_date), default=None)
    next_open = min((day for day in daily if day >= ex_date), default=None)
    pit.require(latest == evidence["last_open"] and next_open == resume, "重整前后真实开盘日期不符")
    previous = pit.number(daily[latest]["close"], "pre_reorganization_close")
    reference = pit.number(daily[resume]["pre_close"], "resume_reference")
    limits = {row["trade_date"]: row["pre_close"] for row in frames["stk_limit"]}
    pit.require(previous == pit.number(evidence["last_close"], "announced_previous_close")
                and reference == pit.number(evidence["reference_price"], "announced_reference")
                == pit.number(limits.get(resume), "limit_reference") > 0, "官方参考价与实际行情不符")
    factors = {row["trade_date"]: pit.number(row["adj_factor"], "adj_factor") for row in frames["adj_factor"]
               if row["trade_date"] in (latest, ex_date, resume)}
    pit.require(latest in factors and resume in factors, "重整缺少行情前后复权实证")
    bounds = pit.factor_reference_bounds(previous, factors[latest], factors[resume])
    pit.require(bounds and bounds[0] - Decimal(".005") <= reference <= bounds[1] + Decimal(".005"),
                "重整参考价与复权因子不符")

    issued = Decimal(evidence["holder_bonus_shares"])
    eligible = Decimal(evidence["eligible_old_shares"])
    pit.require(0 <= issued < eligible, "普通股东获配基数或股数不符")
    bonus = issued / eligible
    formula = evidence.get("official_formula")
    if formula:
        old_shares = formula["total_shares_before"]
        numerator = previous * old_shares + sum(Decimal(x) for x in formula["capital_terms_rmb"])
        denominator = old_shares + sum(formula["conversion_shares"])
        theoretical = numerator / denominator
        pit.require(theoretical.quantize(Decimal(".01"), rounding=ROUND_HALF_UP) == reference
                    and factors.get(ex_date) == factors[resume]
                    and evidence["share_date"] == (resume if bonus else None),
                    "公告除权公式、普通股东上市或复权时点不符")
    else:
        pit.require(not bonus and previous == reference and factors[latest] == factors[resume],
                    "无除权重整的复牌参考价或因子发生变化")
    return dict(announce_date=announcement, cash_per_share=Decimal(0), bonus_per_share=bonus,
                ref_cash_per_share=Decimal(0), pay_date=None, share_date=evidence["share_date"],
                reference_price=reference, resume_date=resume), source_hashes


def isolate_pre_membership_compensation(frames, evidence, days, first_member, raw_dir):
    """Keep documented compensation outside the simulated holdings' eligibility period."""
    documents = verified_documents(evidence["documents"], raw_dir)
    expected = {}
    sessions = set(days)
    for payment in evidence["payments"]:
        record, pay = (pit.stamp(payment[field]) for field in ("record_date", "pay_date"))
        implementation = pit.stamp(payment["implementation_date"])
        pit.require(record < implementation <= pay < first_member and {record, pay} <= sessions,
                    "业绩补偿缺少日期实证或存在于可持有期内")
        for identity in payment["vendor_row_sha256"]:
            pit.require(identity not in expected, "补偿源行重复配置")
            expected[identity] = payment
    kept, seen = [], Counter()
    for row in frames["dividend"]:
        identity = pit.digest(pit.csv_bytes(pit.APIS["dividend"], [row]))
        payment = expected.get(identity)
        if payment is None:
            kept.append(row)
            continue
        pit.require(row["ts_code"] == evidence["ts_code"] and row["div_proc"] == "实施"
                    and not row["ex_date"] and row["record_date"] == payment["record_date"]
                    and row["pay_date"] == payment["pay_date"] and row["imp_ann_date"] == payment["implementation_date"]
                    and not any(pit.number(row[key] or "0", key) for key in ("stk_bo_rate", "stk_co_rate"))
                    and pit.number(row["cash_div_tax"], "vendor_cash") == pit.number(payment["cash_per_share"], "cash"),
                    "业绩补偿金额或日期与回包不符")
        seen[identity] += 1
    pit.require(expected and seen == Counter(expected.keys()), "业绩补偿底稿未精确匹配本次回包")
    frames["dividend"] = kept
    return documents


def restore_initial_suspension(item, frames, evidence, days, first_member, raw_dir):
    """Apply official no-trading sessions without filling any price or volume."""
    sources = verified_documents(evidence["documents"], raw_dir)
    start, resume = (pit.stamp(evidence[key]) for key in ("suspended_from", "resume_date"))
    notice = pit.stamp(evidence["resume_announcement"])
    pending = [d for d in days if d < resume]
    pit.require(item["ts_code"] == evidence["ts_code"] and item["list_date"] < start <= days[0]
                and start < notice <= resume < first_member and resume in days and pending
                and min((r["trade_date"] for r in frames["daily"]), default=None) == resume,
                "暂停上市公告区间与行情或首次成分日不符")
    explicit = pit.suspended_days(frames["suspend_d"], item["ts_code"])
    added = [d for d in pending if d not in explicit]
    reference = pit.number(evidence["resume_reference"], "resume_reference")
    opens = [r for r in frames["daily"] if r["trade_date"] == resume]
    bounds = [r for r in frames["stk_limit"] if r["trade_date"] == resume]
    pit.require(len(opens) == len(bounds) == 1, "恢复上市首日缺行情或有重复回包")
    opening, limits = opens[0], bounds[0]
    identity = pit.digest(pit.csv_bytes(pit.APIS["stk_limit"], [limits]))
    pit.require(reference == pit.number(opening["pre_close"], "daily_pre_close")
                == pit.number(limits["pre_close"], "limit_pre_close") > 0
                and identity == evidence["unlimited_vendor_row_sha256"], "恢复上市参考价或涨跌停回包不符")
    frames["suspend_d"].extend(dict(ts_code=item["ts_code"], trade_date=d, suspend_type="S", suspend_timing="")
                               for d in added)
    frames["stk_limit"] = [dict(r, up_limit="", down_limit="") if r["trade_date"] == resume else r
                           for r in frames["stk_limit"]]
    return added, sources


def isolate_deferred_transfer(frames, evidence, days, raw_dir):
    """Separate issuer capital conversion from later ordinary-account delivery."""
    sources = verified_documents(evidence["documents"], raw_dir)
    announcement, record, vendor_ex, confirmed, credit = (pit.stamp(evidence[key]) for key in (
        "disclosure_date", "record_date", "vendor_ex_date", "confirmation_date", "conservative_credit_date"))
    pit.require(announcement < record < vendor_ex < confirmed < credit and
                {announcement, record, vendor_ex, confirmed, credit} <= set(days) and
                days[days.index(record) + 1] == vendor_ex and days[days.index(confirmed) + 1] == credit,
                "过户登记或普通账户确认时间不符")
    fields = pit.APIS["dividend"]
    target = evidence["vendor_row_sha256"]
    matched = [r for r in frames["dividend"] if pit.digest(pit.csv_bytes(fields, [r])) == target]
    pit.require(len(matched) == 1, "延后过户底稿未精确匹配本次回包")
    row = matched[0]
    pit.require(row["ts_code"] == evidence["ts_code"] and row["div_proc"] == "实施"
                and row["imp_ann_date"] == announcement and row["record_date"] == record
                and row["ex_date"] == vendor_ex and not row["div_listdate"]
                and not any(pit.number(row[key] or "0", key) for key in ("cash_div_tax", "stk_bo_rate"))
                and Decimal(0) < pit.number(evidence["per_ten_shares"], "holder_ratio") / 10
                < pit.number(row["stk_co_rate"], "issuer_ratio"), "延后过户源行、时点或股数不符")
    wanted = {record, vendor_ex}
    bars = {r["trade_date"]: r for r in frames["daily"] if r["trade_date"] in wanted}
    factors = {r["trade_date"]: r["adj_factor"] for r in frames["adj_factor"] if r["trade_date"] in wanted}
    bounds = [r["pre_close"] for r in frames["stk_limit"] if r["trade_date"] == vendor_ex]
    pit.require(bars.keys() == factors.keys() == wanted and len(bounds) == 1
                and pit.number(bars[record]["close"], "record_close")
                == pit.number(bars[vendor_ex]["pre_close"], "next_pre_close")
                == pit.number(bounds[0], "limit_pre_close") > 0
                and pit.number(factors[record], "factor_before") == pit.number(factors[vendor_ex], "factor_after"),
                "不除权安排与实际日线、涨跌停及复权因子不符")
    frames["dividend"] = [r for r in frames["dividend"] if r is not row]
    notice = {k: evidence[k] for k in ("notice_id", "record_date", "disclosure_date", "per_ten_shares")}
    return notice | dict(possible_credit_dates=[credit]), sources

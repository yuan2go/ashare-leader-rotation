"""Verified reorganizations whose security-level capital changes differ from holder rights."""

from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path

from research.pit import pit_dataset as pit

DATA = Path("data/verified/phase18b_reorganizations.json")
ACTION = "VERIFIED_PHASE18B_REORGANIZATION"


def load_evidence(repo):
    path = repo / DATA
    if not path.is_file():
        return {}, None
    raw = path.read_bytes()
    records = json.loads(raw)
    result = {row["ts_code"]: row for row in records}
    pit.require(len(result) == len(records), "Phase18B 重整证据代码重复")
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

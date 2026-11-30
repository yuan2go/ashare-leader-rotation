"""Run the offline Muyuan divergence study or explicitly acquire the one permitted stock."""

import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research.pit import pit_csi800_dataset as ds
from research.pit import pit_dataset as pit
from research.v2 import phase18b_muyuan_flow_divergence as study
from research.v2 import phase18b_muyuan_t as base
from scripts.fetch_phase18b_csi800 import BudgetReached, Provider, ProviderFailure, RateLimited
from scripts.run_phase5a_multi_shadow import forbid_http
from scripts.run_phase18b_muyuan_t_study import write_csv

DATA = ROOT / "data/pit_phase18b"
OUT = ROOT / "reports/phase18b_csi800_and_muyuan_t"
LEGACY = ROOT / "data/verified/legacy_002714.csv"
CODE = "002714.SZ"
PARAMS = dict(ts_code=CODE, start_date="20150105", end_date="20261120")
VOLS = tuple(f"{side}_{level}_vol" for level in ("sm", "md", "lg", "elg") for side in ("buy", "sell")) + ("net_mf_vol",)
FIELDS = (("ts_code", "trade_date")
          + tuple(f"{side}_{level}_{measure}" for level in ("sm", "md", "lg", "elg")
                  for side in ("buy", "sell") for measure in ("vol", "amount"))
          + ("net_mf_vol", "net_mf_amount"))


def receipt_flow(archive, request=None):
    """Prefer already verified caches, preserving the single-stock budget if data is needed."""
    for fields in (FIELDS, ds.FLOW):
        try:
            rows = ds.dated(archive.read, "moneyflow", PARAMS, fields)
        except ds.Missing:
            continue
        if rows:
            return rows, fields
    if request is None:
        raise ds.Missing("牧原资金流缺已核验本地凭证")
    try:
        rows = ds.dated(request, "moneyflow", PARAMS, FIELDS)
        if rows:
            return rows, FIELDS
    except (BudgetReached, RateLimited):
        raise
    except (ProviderFailure, pit.Invalid):
        pass
    rows = ds.dated(request, "moneyflow", PARAMS, ds.FLOW)
    pit.require(rows, "牧原资金流空表")
    return rows, ds.FLOW


def fetch(args):
    with pit.writer_lock(args.data):
        archive = ds.Archive(args.data)
        provider = Provider(archive, args.settings_root, 5, args.rate_interval)
        try:
            rows, fields = receipt_flow(archive, provider.get)
        except (BudgetReached, ProviderFailure, pit.Invalid):
            print(json.dumps(dict(status="blocked", market_http_requests=provider.requests)), file=sys.stderr)
            return 2
        print(json.dumps(dict(status="available", rows=len(rows), full_requested_fields=fields == FIELDS,
                              market_http_requests=provider.requests, reused_cache=provider.requests == 0)))
        return 0


def validate(rows, bars, fields):
    sessions = {b.day.replace("-", ""): b.tradable for b in bars}
    aligned = {}
    for row in rows:
        day = pit.stamp(row["trade_date"])
        pit.require(row["ts_code"] == CODE and day in sessions and day not in aligned, "资金流代码或会话重复、越界")
        aligned[day] = row
    return aligned, dict(price_sessions=len(bars), tradable_sessions=sum(sessions.values()), flow_rows=len(aligned),
                         missing_open_sessions=sum(tradable and d not in aligned for d, tradable in sessions.items()),
                         flow_fields_mode=("full_volume_and_amount" if fields == FIELDS
                                           and all(any(r.get(v) for r in rows) for v in VOLS) else "amount_only"))


def value(x):
    return "—" if x is None else f"{x:.2f}"


def report_text(record, rows, wave_rows):
    metadata = record["coverage"]
    lines = ["# 牧原股份价升大单负背离验真", "",
             f"**{record['verdict']}**。裁决使用 IS 与 OOS 的 +1% 涨幅、±3% 大单净额占比、次日开盘至 T+5 收盘口径。",
             "", f"签发行情有 {metadata['price_sessions']:,} 个会话，资金流凭证有 {metadata['flow_rows']:,} 行。"
             f"可交易日缺资金流 {metadata['missing_open_sessions']} 天。可计算涨跌和资金流方向 {metadata['signal_eligible_days']:,} 天。"
             f"资金流字段口径为 {metadata['flow_fields_mode']}。离线验真 0 HTTP。", "",
             "信号使用全天收盘价和全天日频资金流。收盘到收盘是 14:30 观察的日线代理。"
             "严格执行结果使用下一交易日开盘。各窗口尾部标签留空，收益终点未越过窗口末日。", "",
             "A 和 B 先用相同当日涨幅门槛，再按两组共同覆盖的涨幅桶加权。表内下跌率为各组有效样本的实际比例，"
             "收益差为分层后的 A−B。HAC 的滞后阶数取 4 与持有天数减 1 的较大值。"
             "显著性同时使用 2,000 次成对循环移动块自助法，每块 5 个交易日。表列下尾 p 值。"
             "样本数、原始收益差、两尾和另一侧 p 值在完整 CSV。", ""]
    for criterion, threshold, title in (("AMOUNT_SIGN", .5, "大单净额正负，同涨幅至少 0.5%"),
                                        ("RATIO_3", 1., "裁决组，大单净额占比 ±3%，同涨幅至少 1%")):
        lines.extend([f"## {title}", "",
                      "| 窗口 | 执行 | 期限 | n A/B | A 下跌率 % | B 下跌率 % | 分层收益差 pp | HAC p | 块 p |",
                      "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for r in rows:
            if r["window"] not in ("IS", "OOS") or r["criterion"] != criterion or r["threshold_pct"] != threshold:
                continue
            lines.append(f"| {r['window']} | {r['execution']} | {r['horizon']} | {r['a_n']}/{r['b_n']} | "
                         f"{value(r['a_prob_down_pct'])} | {value(r['b_prob_down_pct'])} | {value(r['matched_diff_pp'])} | "
                         f"{value(r['nw_p_lower'])} | {value(r['bootstrap_p_lower'])} |")
        lines.append("")
    peaks = record["wave_peaks"]
    lines.extend(["## 2026 年两波行情", "",
                  f"按两个预设日历区间取复权收盘最高点，分别为 {peaks['LATE_AUG_EARLY_SEP']} 和 {peaks['LATE_OCT_EARLY_NOV']}。"
                  f"8 月至冻结日共有 {len(wave_rows)} 个触发日，完整逐日表含 1、3、5、10 日两种执行结果。", "",
                  "## 底仓减仓回放", "",
                  "等资本持有 10,000 股及 3,000 股等值现金。信号次日开盘卖出 30% 机动仓，"
                  "卖出后第五个交易日开盘回补，期间的反向正流入信号可提前触发。费用沿用 Phase 18B 标准佣金、"
                  "分段卖出印花税、一分钱滑点与 FIFO 红利税。停牌或开盘在任一涨跌停价时跳过撮合。", "",
                  "| 窗口 | BH 年化 % | 策略年化 % | 年化差 pp | BH 最大回撤 % | 策略最大回撤 % | 完成轮次 | 佣金及印花税 ¥ |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for name, data in record["strategy"].items():
        a, b = data["strategy"], data["bh"]
        lines.append(f"| {name} | {value(b['cagr_pct'])} | {value(a['cagr_pct'])} | {value(data['excess_cagr_pp'])} | "
                     f"{value(b['max_dd_pct'])} | {value(a['max_dd_pct'])} | {a['completed_t']} | {a['fee_and_stamp_rmb']:.2f} |")
    return "\n".join((*lines, ""))


def run(args, guard):
    bars = base.read_bars(LEGACY)
    archive = ds.Archive(args.data)
    archived, fields = receipt_flow(archive)
    flow, coverage = validate(archived, bars, fields)
    moves, amounts, ratios = study.signals(bars, flow)
    coverage["signal_eligible_days"] = int(np.isfinite(ratios).sum())
    pit.require(coverage["signal_eligible_days"] > 0, "牧原行情与资金流无有效对齐日")
    labels = {(execution, horizon): study.forward(bars, horizon, execution)
              for execution in study.EXITS for horizon in study.HORIZONS}
    rows = study.compare(bars, moves, amounts, ratios, labels)
    peaks, wave_rows = study.waves(bars, moves, amounts, ratios, labels)
    strategy = study.replay_divergence(bars, moves, amounts, ratios)
    bh = base.replay(bars, base.BH, base.STANDARD, 1, 0., "conservative", [((), ())] * len(bars))
    results = {}
    for name, span in study.WINDOWS.items():
        a, b = (base.statistics(*book, span) for book in (strategy, bh))
        results[name] = dict(strategy=a, bh=b, excess_cagr_pp=a["cagr_pct"] - b["cagr_pct"])
    record = dict(study.verdict(rows), coverage=coverage, wave_peaks=peaks, strategy=results,
                  bootstrap_draws=study.DRAWS, bootstrap_block_sessions=study.BLOCK, wave_trigger_days=len(wave_rows),
                  market_http_requests=guard["attempts"], legacy_sha256=pit.digest(LEGACY.read_bytes()),
                  moneyflow_receipt_sha256=archive.used)
    assert guard["attempts"] == 0
    args.output.mkdir(parents=True, exist_ok=True)
    summary = args.output / "muyuan_flow_divergence_summary.csv"
    for row in rows:
        row["strata_weights"] = json.dumps(row["strata_weights"], ensure_ascii=False, separators=(",", ":"))
    write_csv(summary, rows)
    waves = args.output / "muyuan_flow_2026_waves.csv"
    if wave_rows:
        write_csv(waves, wave_rows)
    else:
        with waves.open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream).writerow(("date", "close", "ret_t_pct", "big_net_ratio_pct"))
    report = args.output / "muyuan_flow_divergence_report.md"
    pit.atomic(report, report_text(record, rows, wave_rows).encode("utf8"))
    hashes = {p.name: pit.digest(p.read_bytes()) for p in (summary, waves, report)}
    record["report_sha256"] = hashes
    decision = args.output / "muyuan_flow_verdict.json"
    pit.write_json(decision, record)
    release_file = args.output / "phase18b_manifest.json"
    if release_file.is_file():
        release = json.loads(release_file.read_bytes())
        pit.require(len(release["before"]) == len(release["after"]) == 426, "保护清单数量不符")
        for name, digest in release["before"].items():
            r = Path(name)
            pit.require(not r.is_absolute() and ".." not in r.parts and
                        pit.digest((ROOT / r).read_bytes()) == digest == release["after"][name],
                        f"保护资产摘要不符 {name}")
        release["report_sha256"].update(hashes | {decision.name: pit.digest(decision.read_bytes())})
        release["muyuan_flow_divergence"] = record
        pit.write_json(release_file, release)
    print(json.dumps(dict(verdict=record["verdict"], summary_rows=len(rows), wave_rows=len(wave_rows),
                          market_http_requests=guard["attempts"]), ensure_ascii=False))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--rate-interval", type=float, default=1.15)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--settings-root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    if args.fetch:
        return fetch(args)
    with forbid_http() as guard:
        try:
            return run(args, guard)
        except (OSError, pit.Invalid) as exc:
            print(f"牧原资金流本地验收失败。{exc}", file=sys.stderr)
            return 2
        finally:
            assert guard["attempts"] == 0


if __name__ == "__main__":
    raise SystemExit(main())

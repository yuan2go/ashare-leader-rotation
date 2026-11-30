
"""Publish the zero-HTTP Muyuan base-position trading replay."""

import csv
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.run_phase5a_multi_shadow import forbid_http

OUT = ROOT / "reports/phase18b_csi800_and_muyuan_t"
SOURCE = ROOT / "data/verified/legacy_002714.csv"


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, tuple(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def verdict(rows):
    w1, oos, bull = (rows[k] for k in ("W1", "OOS", "PIG_BULL_2019_2020"))
    return ("CANDIDATE_FOR_UI_HINT" if w1["excess_cagr_pp"] >= .50 and oos["excess_cagr_pp"] >= .50
            and bull["excess_net_return_pp"] >= -5 else "ARCHIVE_ONLY")


def main():
    with forbid_http() as guard:
        from research.v2.phase18b_muyuan_t import (
            BH, LOW, STANDARD, STRATEGIES, WINDOWS, orders, read_bars, replay, statistics,
        )

        bars = read_bars(SOURCE)
        schedules = {k: [orders(bars, i, k) for i in range(len(bars))] for k in (BH, *STRATEGIES)}
        summary, transactions = [], []
        decision_rows = {}
        for annual, slip, rate in product((0., 1.5), (1, 2), (STANDARD, LOW)):
            baseline = replay(bars, BH, rate, slip, annual, "conservative", schedules[BH])
            stats = {k: statistics(*baseline, span) for k, span in WINDOWS.items()}
            common = dict(level="L3" if annual == 0 else "L4", cash_yield_pct=annual, slip_ticks=slip,
                          commission_pct=float(rate * 100), initial_equity_rmb=baseline[0] / 100)
            for key, base in stats.items():
                summary.append(dict(common, strategy=BH, path="conservative", window=key, **base,
                                    excess_cagr_pp=0., excess_net_return_pp=0., max_dd_improvement_pp=0.,
                                    relative_drawdown_pct=0., optimistic_minus_conservative_cagr_pp=0., verdict=""))
            for strategy in STRATEGIES:
                outcomes = {path: replay(bars, strategy, rate, slip, annual, path, schedules[strategy])
                            for path in ("conservative", "optimistic")}
                rows = {path: {} for path in outcomes}
                for path, (initial, daily, trades) in outcomes.items():
                    transactions.extend(dict(common, strategy=strategy, path=path, **r) for r in trades)
                    for key, span in WINDOWS.items():
                        current, base = statistics(initial, daily, trades, span), stats[key]
                        relative_dd = 0.
                        bdays = baseline[1]
                        anchor = next(i - 1 for i, row in enumerate(daily) if row["date"] >= span[0])
                        relative_base = daily[anchor]["equity"] / bdays[anchor]["equity"]
                        peak = 1.
                        for j in range(anchor + 1, len(daily)):
                            if daily[j]["date"] > span[1]:
                                break
                            relative = daily[j]["equity"] / bdays[j]["equity"] / relative_base
                            peak = max(peak, relative)
                            relative_dd = min(relative_dd, 100 * (relative / peak - 1))
                        rows[path][key] = dict(common, strategy=strategy, path=path, window=key, **current,
                                               excess_cagr_pp=current["cagr_pct"] - base["cagr_pct"],
                                               excess_net_return_pp=current["net_return_pct"] - base["net_return_pct"],
                                               max_dd_improvement_pp=current["max_dd_pct"] - base["max_dd_pct"],
                                               relative_drawdown_pct=relative_dd)
                control = annual == 0 and rate == STANDARD
                decision = verdict(rows["conservative"]) if control else ""
                for key in WINDOWS:
                    delta = rows["optimistic"][key]["cagr_pct"] - rows["conservative"][key]["cagr_pct"]
                    for path in rows:
                        summary.append(dict(rows[path][key], optimistic_minus_conservative_cagr_pp=delta,
                                            verdict=decision if path == "conservative" else ""))
                if control:
                    decision_rows[strategy, slip] = rows["conservative"], decision
        assert guard["attempts"] == 0
        OUT.mkdir(parents=True, exist_ok=True)
        write_csv(OUT / "muyuan_t_summary.csv", summary)
        write_csv(OUT / "muyuan_t_trades.csv", transactions)
        intro = f"""# Phase 18B 牧原 002714 底仓做 T

签发底稿为 2015-01-05 至 2026-11-20，共 {len(bars):,} 个交易日。SHA-256 为 `{sha256(SOURCE.read_bytes()).hexdigest()}`。本次 `market_http_requests = {guard['attempts']}`。

首个开盘以相同初始市值入账 10,000 股，加 3,000 股等额现金，合计 ¥{baseline[0] / 100:,.2f}。初始入账视为公允市值实物入仓。固定底仓 70%，机动仓最多 30%。各切片使用全历史连续账本，从切片前一交易日净值计算收益。含现金储备的 BH_10000 与策略共用相同初始资金和现金收益假设。

ATR20 采用 20 个已结束交易日的真实波幅简单平均，停牌日波幅为零。除权前投影使用底稿已知公司行为。停牌和一字涨跌停全日停撮合，跳空按开盘，盘中触发按门槛成交并扣滑点，同侧格子按价位推进。双触且开盘无方向时保守路径不成交，有开盘方向时只执行该方向。乐观敏感性在符合开盘方向的顺序中选当日收盘净值较高者。两条路径都遵守 T+1 和仓位上限。

底稿提供除权日、每股现金和送转比例，现金及送转均按除权日入账。FIFO 税期沿用 v2 的 30/365 自然日口径，首次入仓日为 2015-01-05。单次 T 按回补成交归组，净收益扣实际买卖费用和空仓期间少收的分红。相对净值回撤以策略净值除以 BH 净值计算。

下表为 L3 标准佣金保守路径。W1 和 OOS 门槛为年化超额 ≥0.50 pp，主升浪门槛为累计超额 ≥−5.0 pp。

| 策略 | 双边滑点 | W1 年化超额 pp | OOS 年化超额 pp | 2019–2020 累计超额 pp | 2019–2020 相对净值最大回撤 % | 裁决 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
"""
        lines = []
        for (strategy, slip), (rows, decision) in decision_rows.items():
            bull = rows["PIG_BULL_2019_2020"]
            lines.append(f"| {strategy} | {slip} tick | {rows['W1']['excess_cagr_pp']:.2f} | "
                         f"{rows['OOS']['excess_cagr_pp']:.2f} | {bull['excess_net_return_pp']:.2f} | "
                         f"{bull['relative_drawdown_pct']:.2f} | {decision} |")
        (OUT / "muyuan_t_report.md").write_text(intro + "\n".join(lines) + "\n", encoding="utf-8")
        print(f"牧原 {len(summary)} 条汇总，{len(transactions)} 笔成交，market_http_requests=0")


if __name__ == "__main__":
    main()

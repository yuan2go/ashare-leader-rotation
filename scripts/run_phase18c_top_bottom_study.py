"""Run the protected Phase 18C top/bottom study without network access."""

import argparse
import csv
from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.pit import pit_dataset as pit
from research.v2 import phase18c_top_bottom_study as study
from scripts.run_phase5a_multi_shadow import forbid_http

PIT = ROOT / "data/pit_csi300/compiled"
LEGACY = "data/verified/legacy_002714.csv"
REPORT = ROOT / "reports/phase18c_top_bottom"
BASE = "dad5e6219c7b35143dda0749b77409678696523a"
MANIFEST = "phase18c_manifest.json"
ARTIFACTS = ("top_bottom_report.md", "top_bottom_summary.csv", "top_bottom_2026_muyuan.csv",
             "cross_stock_generalization.csv", "phase18c_verdict.json")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def protected_baseline():
    inherited = ROOT / "reports/phase18a_automation_and_vwap/phase18a_manifest.json"
    before = json.loads(inherited.read_bytes())["before"]
    return before | {
        "backend/openapi_phase18a.json": "2780076defa224824065e1674e3dbaeeb2dd399869573e971b78e27a08c11e6e",
        LEGACY: "c154a335de84a16789fcfdf87e2a61baf1b97de131a51371642aee2d4a981cae",
    }


def check_protected(before):
    after = {}
    for name, digest in before.items():
        path = ROOT / name
        pit.require(path.is_file(), f"保护文件缺失 {name}")
        after[name] = sha(path)
        pit.require(after[name] == digest, f"保护文件 SHA-256 不符 {name}")
    return after


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def flow_ratio(path, tape):
    rows = read_csv(path)
    by_day = {}
    fields = [f"{side}_{size}_amount" for size in ("sm", "md", "lg", "elg") for side in ("buy", "sell")]
    for row in rows:
        if row["ts_code"] != "002714.SZ":
            continue
        day = row["trade_date"].replace("-", "")
        pit.require(len(day) == 8 and day.isdecimal(), "牧原资金流日期格式错误")
        date = f"{day[:4]}-{day[4:6]}-{day[6:]}"
        pit.require(date not in by_day, "牧原资金流存在重复日期")
        amounts = np.asarray([float(row[field]) if row[field] else np.nan for field in fields])
        total = amounts.sum() / 2
        by_day[date] = (amounts[4::2].sum() - amounts[5::2].sum()) / total if total > 0 and all(amounts >= 0) else np.nan
    ratio = np.asarray([by_day.get(day, np.nan) for day in tape.days])
    pit.require(np.isfinite(ratio).any(), "资金流 CSV 中无有效的牧原资金流")
    return ratio


def write_csv(path, rows):
    fields = tuple(dict.fromkeys(k for row in rows for k in row))
    pit.atomic(path, pit.csv_bytes(fields, [{k: row.get(k) for k in fields} for row in rows]))


def wave_rows(tape, signals, measures, books):
    adjusted = tape.close * tape.factor
    returns = {h: study.forward(tape, h) for h in study.HORIZONS}
    rows = []
    trades = {name: {fill["day"]: fill for fill in book["trades"]} for name, book in books.items()}
    for wave, (start, end) in study.WAVES.items():
        indices = np.flatnonzero((tape.days >= start) & (tape.days <= end) & tape.opened)
        peak = indices[np.argmax(adjusted[indices])]
        trough = indices[np.argmin(adjusted[indices])]
        for i in indices:
            day = str(tape.days[i])
            fills = {name: per_day[day] for name, per_day in trades.items() if day in per_day}
            rows.append(dict(
                wave=wave, day=day, close=float(tape.close[i]), close_adjusted=float(adjusted[i]),
                ret_day_pct=float(100 * (tape.close[i] / tape.ref[i] - 1)),
                window_peak=i == peak, window_trough=i == trough,
                **{k: float(v[i]) for k, v in measures.items()},
                **{k: int(v[i]) for k, v in signals.items()},
                **{f"forward_{h}d_pct": float(v[i] * 100) if np.isfinite(v[i]) else None for h, v in returns.items()},
                **{f"fill_{name}": f'{fills[name]["side"]} {fills[name]["shares"]}' if name in fills else ""
                   for name in study.TOPS}))
    return rows


def replay_rows(tape, books):
    rows = []
    for window in study.WINDOWS:
        ref = study.metrics(tape, books[study.BH], window)
        for key, book in books.items():
            m = study.metrics(tape, book, window)
            rows.append(dict(signal=key, **m, excess_cagr_pp=m["cagr_pct"] - ref["cagr_pct"],
                             drawdown_improvement_pp=m["max_dd_pct"] - ref["max_dd_pct"]))
    return rows


def adjudicate(tape, books, replay, cross, bottom):
    is_rows = [r for r in replay if r["window"] == "IS" and r["signal"] in study.TOPS]
    winner = max(is_rows, key=lambda r: (r["cagr_pct"] / abs(r["max_dd_pct"]), r["signal"]))["signal"]
    oos = next(r for r in replay if r["window"] == "OOS" and r["signal"] == winner)
    dd, p = study.paired_drawdown(tape, books[winner], books[study.BH])
    net_gate = oos["excess_cagr_pp"] > 0 or (dd >= 2 and p <= .10)
    portability = {key: all(w["passes"] for w in per_window.values()) for key, per_window in cross.items()}
    verdict = ("CANDIDATE_FOR_TOP_BOTTOM_RADAR" if net_gate and all(portability.values())
               else "ALERT_ONLY_NO_AUTO_T" if any(portability.values()) else "ARCHIVE_ONLY")
    return dict(verdict=verdict, is_selected_top=winner, is_selected_bottom=bottom,
                oos_excess_cagr_pp=oos["excess_cagr_pp"], oos_drawdown_improvement_pp=dd,
                drawdown_p_upper=p, drawdown_block_sessions=20, drawdown_permutations=200,
                significant_dd_improvement_min_pp=2, significant_dd_p_upper_max=.10,
                passes_oos_economic_gate=net_gate, passes_portability_by_signal=portability,
                portability=cross, market_http_requests=0)


def number(value, digits=2):
    return "—" if value is None else f"{value:.{digits}f}"


def report(events, replay, cohort, waves, verdict, flow_sessions):
    lines = [
        "# Phase 18C 牧原逃顶与底部研究", "",
        f'自动裁决为 **{verdict["verdict"]}**。按 IS Calmar 锁定 {verdict["is_selected_top"]}，'
        f'其 OOS 年化超额为 {verdict["oos_excess_cagr_pp"]:+.2f} pp，'
        f'最大回撤改善 {verdict["oos_drawdown_improvement_pp"]:+.2f} pp'
        f'（20 日配对块置换单尾 p={verdict["drawdown_p_upper"]:.3f}）。',
        "",
        "牧原签发价格覆盖 2015-01-05 至 2026-11-20 共 2,887 个交易所会话。"
        "各组合于 2015 年首日建立等资本基线，指标成熟后可成交。W1 从 2016 年开始观察连续净值。"
        "IS 截至 2023-01-20，OOS 自 2023-01-21 至冻结日。"
        "因子由当日及已过去的可交易日计算，收益标签从下一市场会话开盘到 T+h 收盘。"
        "开仓或目标会话停牌、或标签跨分窗和冻结日时剔除。均值基准为同标的同窗的全部合格会话。"
        "相邻信号与持有期重叠，频率和胜率为描述统计。", "",
        f"牧原资金流有效会话 {flow_sessions} 个。" if flow_sessions else
        "本次未获隔离工作树可独立读取的牧原资金流输入，未计算 BOT_FLOW_ABSORB。",
        "",
        "## 信号事件", "",
        "顶侧胜率为未来下跌比例，底侧胜率为未来上涨比例。单元格为胜率与有效样本数。", "",
        "| 信号 | IS 5/10/20D | OOS 5/10/20D |", "|---|---|---|",
    ]
    for key in dict.fromkeys(e["signal"] for e in events):
        field = "win_down_pct" if key in study.TOPS else "win_up_pct"
        cells = [" / ".join(f'{number(r[field], 1)} ({r["n"]})' for r in events
                           if r["signal"] == key and r["window"] == window) for window in ("IS", "OOS")]
        lines.append(f"| {key} | {cells[0]} | {cells[1]} |")
    lines += ["", "## 实摩擦闭环", "",
              "全部组合从同一 10,000 股初始仓位和 3,000 股市值等额闲置现金出发。"
              "卖出后以固定 BOT_RIGHT_RECLAIM 回补，冲突日优先顶侧保护。"
              "前三种方案减至 70%，混合方案的左侧减 30%，ATR 保护可退出余下 70%。"
              "停牌或开盘价、滑点后成交价触及涨跌停时订单延后。成交滑点 1 分、T+1、卖出印花税分段、"
              "万 2.5 最低 5 元佣金。"
              "按签发底稿除权日入账现金分红，卖出按 FIFO 持有期限结算红利税。"
              "绩效从连续净值切片，期末未强制清仓。", "",
              "| 窗口 | 策略 | CAGR % | 最大回撤 % | 年化超额 pp | 回撤改善 pp | 买入/卖出笔数 | 摩擦元 |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in replay:
        lines.append(f'| {r["window"]} | {r["signal"]} | {r["cagr_pct"]:.2f} | {r["max_dd_pct"]:.2f} |'
                     f' {r["excess_cagr_pp"]:+.2f} | {r["drawdown_improvement_pp"]:+.2f} |'
                     f' {r["buys"]}/{r["sells"]} | {r["costs_rmb"]:.2f} |')
    lines += ["", "## 2026 年两波审计", "",
              "按 8–9 月和 10 月至冻结日记录。高低点为事后复核标记，逐日信号与开盘成交见 CSV。", ""]
    for wave in study.WAVES:
        rows = [r for r in waves if r["wave"] == wave]
        lines.append(f'- {wave} 的低点在 {next(r["day"] for r in rows if r["window_trough"])}，'
                     f'高点在 {next(r["day"] for r in rows if r["window_peak"])}。'
                     f'左侧过热 {sum(r[study.TOP_LEFT] for r in rows)} 日，'
                     f'放量收复 MA10 {sum(r[study.BOTTOM_CONFIRM] for r in rows)} 日。')
    lines += ["", "## 跨股泛化", "",
              "截至 2015-12-31 从当日 PIT 沪深 300 主板、上市至少十年、可交易且有流通市值的股票中分十个等频档，"
              "每档取流通市值最大的股票，以代码排序裁决并列。行业名称仅作描述。样本按基准日锁定。", "",
              "十只样本为 " + "、".join(f"{code} {name}（{sector}）" for code, _, name, sector, _ in cohort) + "。", "",
              f'候选底侧 {verdict["is_selected_bottom"]} 依牧原 IS 的 10 日平均超额收益锁定，要求至少 12 个有效样本。'
              "跨股以相同阈值和 10 日持有期检验，单股至少 5 个标签。两窗分别要求至少六只方向一致，且测试样本中位超额同向。", "",
              "| 信号 | 窗口 | 同方向/可检验/固定样本 | 中位超额 pp | 达标 |", "|---|---|---:|---:|---|"]
    for key, windows in verdict["portability"].items():
        for window, w in windows.items():
            lines.append(f'| {key} | {window} | {w["expected_direction"]}/{w["testable"]}/10 |'
                         f' {number(w["median_excess_pp"])} | {"是" if w["passes"] else "否"} |')
    lines += ["", "研究入口强制禁止联网，market_http_requests 为 0。"]
    return "\n".join(lines) + "\n"


def run(out, moneyflow=None):
    with forbid_http() as guard:
        try:
            before = protected_baseline()
            check_protected(before)
            tape = study.load_muyuan(ROOT / LEGACY)
            ratio = flow_ratio(moneyflow, tape) if moneyflow is not None else None
            signals, measures = study.features(tape, ratio)
            events = study.event_rows("002714.SZ", tape, signals)
            bottom = study.select_bottom(events)
            snapshot = pit.load_pit_snapshot(PIT)
            cohort = study.select_cohort(snapshot, read_csv(PIT / "pit_universe_catalog.csv"))
            cross_rows = []
            for code, j, name, industry, cap in cohort:
                cross_tape = study.panel_tape(snapshot, j)
                cross_signals, _ = study.features(cross_tape)
                cross_rows += [dict(name=name, industry=industry, anchor_circ_mv=cap, **r)
                               for r in study.event_rows(code, cross_tape, cross_signals)]
            cross = study.generalization(cross_rows, bottom)
            books = {key: study.replay(tape, signals, key) for key in (study.BH, *study.TOPS)}
            replay = replay_rows(tape, books)
            waves = wave_rows(tape, signals, measures, books)
            verdict = adjudicate(tape, books, replay, cross, bottom)
            after = check_protected(before)
            out.mkdir(parents=True, exist_ok=True)
            pit.atomic(out / ARTIFACTS[0], report(events, replay, cohort, waves, verdict,
                                                 int(np.isfinite(ratio).sum()) if ratio is not None else 0).encode())
            write_csv(out / ARTIFACTS[1], [dict(record_type="signal", **r) for r in events]
                      + [dict(record_type="replay", **r) for r in replay])
            write_csv(out / ARTIFACTS[2], waves)
            write_csv(out / ARTIFACTS[3], cross_rows)
            pit.write_json(out / ARTIFACTS[4], verdict)
            pit.write_json(out / MANIFEST, dict(
                base_commit=BASE, protected_paths=len(before), before=before, after=after,
                market_http_requests=guard["attempts"], muyuan_sessions=len(tape.days),
                panel_market_sessions=len(snapshot["dates"]), sample_codes=[r[0] for r in cohort],
                pit_panel_validated_stocks=snapshot["manifest"]["validated_stocks"],
                pit_panel_signed_failure_count=len(snapshot["manifest"]["failed_stock_checks"]),
                moneyflow_sha256=sha(moneyflow) if moneyflow is not None else None,
                production_replay=False, etf_replay_scope=False,
                artifacts_sha256={name: sha(out / name) for name in ARTIFACTS}))
            return verdict
        finally:
            if guard["attempts"] != 0:
                raise RuntimeError("Phase 18C 研究必须保持 market_http_requests == 0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=REPORT)
    parser.add_argument("--moneyflow-csv", type=Path, help="独立核验的本地牧原 moneyflow CSV")
    args = parser.parse_args()
    verdict = run(args.out, args.moneyflow_csv)
    print(f'Phase 18C {verdict["verdict"]} | market_http_requests=0')
